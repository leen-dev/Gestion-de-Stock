"""Calculs pour la page de graphiques (lecture seule, aucune donnée modifiée)."""
from datetime import date, datetime, timedelta

import pandas as pd

import db

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def _debut(d: date) -> datetime:
    return datetime.combine(d, datetime.min.time())


def evolution_stock() -> pd.DataFrame:
    """Stock total jour par jour : unités et valeur (au prix d'achat actuel)."""
    df = db.query(
        """SELECT m.date_heure::date AS jour, SUM(m.quantite)::bigint AS unites,
                  SUM(m.quantite * p.prix_achat)::bigint AS valeur
           FROM mouvements m JOIN produits p ON p.id = m.produit_id
           WHERE p.actif = 1
           GROUP BY 1 ORDER BY 1"""
    )
    if df.empty:
        return df
    df["jour"] = pd.to_datetime(df["jour"])
    jours = pd.date_range(df["jour"].min(), pd.Timestamp(date.today()))
    df = df.set_index("jour").reindex(jours, fill_value=0).cumsum()
    df.index.name = "jour"
    return df.reset_index()


def ventes_par_jour(debut: date, fin: date) -> pd.DataFrame:
    """Ventes (mouvements de type Sortie) valorisées au prix de vente actuel."""
    df = db.query(
        """SELECT m.date_heure::date AS jour,
                  SUM(-m.quantite * p.prix_vente)::bigint AS ca,
                  SUM(-m.quantite * (p.prix_vente - p.prix_achat))::bigint AS marge,
                  SUM(-m.quantite)::bigint AS quantite
           FROM mouvements m JOIN produits p ON p.id = m.produit_id
           WHERE m.type = 'Sortie' AND m.date_heure >= %s AND m.date_heure < %s
           GROUP BY 1 ORDER BY 1""",
        (_debut(debut), _debut(fin + timedelta(days=1))),
    )
    df["jour"] = pd.to_datetime(df["jour"])
    return df


def ventes_du_mois() -> pd.DataFrame:
    """Une ligne par jour du mois en cours, avec le cumul."""
    aujourd_hui = date.today()
    df = ventes_par_jour(aujourd_hui.replace(day=1), aujourd_hui)
    jours = pd.DataFrame({"jour": range(1, aujourd_hui.day + 1)})
    df["num"] = df["jour"].dt.day
    out = jours.merge(df[["num", "ca", "quantite"]], left_on="jour", right_on="num", how="left").fillna(0)
    out["ca"] = out["ca"].astype("int64")
    out["cumul"] = out["ca"].cumsum()
    return out[["jour", "ca", "cumul"]]


def derniers_mois(nb: int = 6) -> list:
    t = date.today()
    mois = []
    for i in range(nb - 1, -1, -1):
        m, a = t.month - i, t.year
        while m <= 0:
            m, a = m + 12, a - 1
        mois.append(date(a, m, 1))
    return mois


def ventes_et_marge_par_mois(nb: int = 6) -> pd.DataFrame:
    mois = derniers_mois(nb)
    df = ventes_par_jour(mois[0], date.today())
    df["debut"] = df["jour"].dt.to_period("M").dt.to_timestamp()
    par_mois = df.groupby("debut")[["ca", "marge"]].sum()
    lignes = []
    for d in mois:
        r = par_mois.loc[pd.Timestamp(d)] if pd.Timestamp(d) in par_mois.index else None
        etiquette = f"{MOIS[d.month - 1]} {d.year}"
        lignes.append({"mois": etiquette, "Ventes": int(r["ca"]) if r is not None else 0,
                       "Marge brute": int(r["marge"]) if r is not None else 0})
    return pd.DataFrame(lignes).melt("mois", var_name="mesure", value_name="montant")


def top_produits_vendus(debut: date, fin: date, n: int = 10) -> pd.DataFrame:
    return db.query(
        """SELECT p.reference || ' ' || p.nom AS produit, SUM(-m.quantite * p.prix_vente)::bigint AS ca,
                  SUM(-m.quantite)::bigint AS quantite
           FROM mouvements m JOIN produits p ON p.id = m.produit_id
           WHERE m.type = 'Sortie' AND m.date_heure >= %s AND m.date_heure < %s
           GROUP BY p.id, p.reference, p.nom ORDER BY ca DESC LIMIT %s""",
        (_debut(debut), _debut(fin + timedelta(days=1)), n),
    )


def flux_hebdomadaires(debut: date, fin: date) -> pd.DataFrame:
    """Unités entrées et sorties par semaine (les ajustements d'inventaire sont exclus)."""
    df = db.query(
        """SELECT date_trunc('week', date_heure)::date AS semaine,
                  SUM(CASE WHEN quantite > 0 THEN quantite ELSE 0 END)::bigint AS "Entrées",
                  SUM(CASE WHEN quantite < 0 THEN -quantite ELSE 0 END)::bigint AS "Sorties"
           FROM mouvements
           WHERE type <> 'Ajustement' AND date_heure >= %s AND date_heure < %s
           GROUP BY 1 ORDER BY 1""",
        (_debut(debut), _debut(fin + timedelta(days=1))),
    )
    if df.empty:
        return df
    df["semaine"] = pd.to_datetime(df["semaine"]).dt.strftime("%d/%m")
    return df.melt("semaine", var_name="sens", value_name="unites")
