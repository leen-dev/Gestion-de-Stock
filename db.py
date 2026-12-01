"""Accès à la base PostgreSQL et règles de gestion du stock."""
import hashlib
import hmac
import os
import secrets
from contextlib import closing
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
import psycopg

try:  # lit un fichier .env s'il existe (DATABASE_URL=...)
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/gestion_stock")

ROLES = ("administrateur", "magasinier", "lecture")
TYPES_MOUVEMENT = ("Entrée", "Sortie", "Retour client", "Perte")
SIGNES = {"Entrée": 1, "Retour client": 1, "Sortie": -1, "Perte": -1}

SCHEMA = """
CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    identifiant TEXT UNIQUE NOT NULL,
    nom_complet TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('administrateur', 'magasinier', 'lecture')),
    sel TEXT NOT NULL,
    mot_de_passe TEXT NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS fournisseurs (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom TEXT UNIQUE NOT NULL,
    telephone TEXT,
    ville TEXT,
    delai_jours INTEGER DEFAULT 7
);
CREATE TABLE IF NOT EXISTS produits (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference TEXT UNIQUE NOT NULL,
    nom TEXT NOT NULL,
    categorie TEXT NOT NULL,
    fournisseur_id INTEGER REFERENCES fournisseurs(id),
    prix_achat BIGINT NOT NULL DEFAULT 0,
    prix_vente BIGINT NOT NULL DEFAULT 0,
    seuil INTEGER NOT NULL DEFAULT 0,
    actif INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS mouvements (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_heure TIMESTAMP NOT NULL,
    produit_id INTEGER NOT NULL REFERENCES produits(id),
    type TEXT NOT NULL CHECK (type IN ('Entrée', 'Sortie', 'Retour client', 'Perte', 'Ajustement')),
    quantite INTEGER NOT NULL,
    commentaire TEXT,
    utilisateur_id INTEGER REFERENCES utilisateurs(id)
);
CREATE TABLE IF NOT EXISTS inventaires (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_heure TIMESTAMP NOT NULL,
    utilisateur_id INTEGER REFERENCES utilisateurs(id),
    commentaire TEXT
);
CREATE TABLE IF NOT EXISTS inventaire_lignes (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    inventaire_id INTEGER NOT NULL REFERENCES inventaires(id),
    produit_id INTEGER NOT NULL REFERENCES produits(id),
    stock_theorique INTEGER NOT NULL,
    stock_compte INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mouvements_produit ON mouvements(produit_id);
CREATE INDEX IF NOT EXISTS idx_mouvements_date ON mouvements(date_heure);
"""


def maintenant() -> datetime:
    return datetime.now().replace(microsecond=0)


def connexion() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL)


def _params(params) -> tuple:
    """Convertit les types numpy (venant de pandas) en types Python."""
    return tuple(p.item() if hasattr(p, "item") else p for p in params)


def init_db() -> None:
    with closing(connexion()) as c, c:
        c.execute(SCHEMA)


def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    with closing(connexion()) as c, c.cursor() as cur:
        cur.execute(sql, _params(params))
        colonnes = [d.name for d in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=colonnes)


def execute(sql: str, params: tuple = ()):
    """Exécute une requête. Si elle se termine par RETURNING id, renvoie cet identifiant."""
    with closing(connexion()) as c, c:
        cur = c.execute(sql, _params(params))
        ligne = cur.fetchone() if cur.description else None
        return ligne[0] if ligne else None


# ------------------------------------------------------------------ utilisateurs
def _hash(mot_de_passe: str, sel: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode(), bytes.fromhex(sel), 200_000).hex()


def creer_utilisateur(identifiant: str, nom_complet: str, role: str, mot_de_passe: str) -> int:
    if role not in ROLES:
        raise ValueError("Rôle inconnu.")
    if len(mot_de_passe) < 6:
        raise ValueError("Le mot de passe doit contenir au moins 6 caractères.")
    sel = secrets.token_hex(16)
    try:
        return execute(
            """INSERT INTO utilisateurs (identifiant, nom_complet, role, sel, mot_de_passe)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (identifiant.strip().lower(), nom_complet.strip(), role, sel, _hash(mot_de_passe, sel)),
        )
    except psycopg.IntegrityError:
        raise ValueError("Cet identifiant existe déjà.")


def verifier_connexion(identifiant: str, mot_de_passe: str):
    df = query("SELECT * FROM utilisateurs WHERE identifiant = %s AND actif = 1", (identifiant.strip().lower(),))
    if df.empty:
        return None
    u = df.iloc[0]
    if hmac.compare_digest(_hash(mot_de_passe, u["sel"]), u["mot_de_passe"]):
        return {"id": int(u["id"]), "identifiant": u["identifiant"], "nom_complet": u["nom_complet"], "role": u["role"]}
    return None


def liste_utilisateurs() -> pd.DataFrame:
    return query("SELECT id, identifiant, nom_complet, role, actif FROM utilisateurs ORDER BY nom_complet")


def desactiver_utilisateur(utilisateur_id: int) -> None:
    execute("UPDATE utilisateurs SET actif = 0 WHERE id = %s", (utilisateur_id,))


# ------------------------------------------------------------------ fournisseurs
def liste_fournisseurs() -> pd.DataFrame:
    return query(
        """SELECT f.id, f.nom, f.telephone, f.ville, f.delai_jours,
                  (SELECT COUNT(*) FROM produits p WHERE p.fournisseur_id = f.id AND p.actif = 1) AS nb_produits
           FROM fournisseurs f ORDER BY f.nom"""
    )


def ajouter_fournisseur(nom: str, telephone: str, ville: str, delai_jours: int) -> int:
    if not nom.strip():
        raise ValueError("Le nom du fournisseur est obligatoire.")
    try:
        return execute(
            "INSERT INTO fournisseurs (nom, telephone, ville, delai_jours) VALUES (%s, %s, %s, %s) RETURNING id",
            (nom.strip(), telephone.strip(), ville.strip(), int(delai_jours)),
        )
    except psycopg.IntegrityError:
        raise ValueError("Ce fournisseur existe déjà.")


# ------------------------------------------------------------------ produits et stock
def stock_produits(inclure_archives: bool = False) -> pd.DataFrame:
    filtre = "" if inclure_archives else "WHERE p.actif = 1"
    df = query(
        f"""SELECT p.id, p.reference, p.nom, p.categorie, f.nom AS fournisseur, p.fournisseur_id,
                   p.prix_achat, p.prix_vente, p.seuil, p.actif,
                   COALESCE(SUM(m.quantite), 0) AS stock
            FROM produits p
            LEFT JOIN fournisseurs f ON f.id = p.fournisseur_id
            LEFT JOIN mouvements m ON m.produit_id = p.id
            {filtre}
            GROUP BY p.id, f.nom ORDER BY p.reference"""
    )
    for colonne in ("prix_achat", "prix_vente", "seuil", "stock"):
        df[colonne] = df[colonne].astype("int64")
    df["valeur"] = df["stock"] * df["prix_achat"]
    df["statut"] = np.select([df["stock"] <= 0, df["stock"] <= df["seuil"]], ["Rupture", "À commander"], "OK")
    return df


def categories() -> list:
    return query("SELECT DISTINCT categorie FROM produits ORDER BY categorie")["categorie"].tolist()


def ajouter_produit(reference, nom, categorie, fournisseur_id, prix_achat, prix_vente, seuil) -> int:
    if not reference.strip() or not nom.strip() or not categorie.strip():
        raise ValueError("La référence, le nom et la catégorie sont obligatoires.")
    try:
        return execute(
            """INSERT INTO produits (reference, nom, categorie, fournisseur_id, prix_achat, prix_vente, seuil)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (reference.strip().upper(), nom.strip(), categorie.strip(), fournisseur_id, int(prix_achat), int(prix_vente), int(seuil)),
        )
    except psycopg.IntegrityError:
        raise ValueError("Cette référence existe déjà.")


def modifier_produit(produit_id, nom, categorie, fournisseur_id, prix_achat, prix_vente, seuil) -> None:
    if not nom.strip() or not categorie.strip():
        raise ValueError("Le nom et la catégorie sont obligatoires.")
    execute(
        """UPDATE produits SET nom = %s, categorie = %s, fournisseur_id = %s, prix_achat = %s, prix_vente = %s, seuil = %s
           WHERE id = %s""",
        (nom.strip(), categorie.strip(), fournisseur_id, int(prix_achat), int(prix_vente), int(seuil), produit_id),
    )


def archiver_produit(produit_id: int) -> None:
    execute("UPDATE produits SET actif = 0 WHERE id = %s", (produit_id,))


# ------------------------------------------------------------------ mouvements
def _stock_de(c: psycopg.Connection, produit_id: int) -> int:
    ligne = c.execute("SELECT COALESCE(SUM(quantite), 0) FROM mouvements WHERE produit_id = %s", (produit_id,)).fetchone()
    return int(ligne[0])


def enregistrer_mouvement(produit_id, type_mouvement, quantite, commentaire, utilisateur_id, date_heure=None) -> int:
    """Enregistre un mouvement et renvoie le nouveau stock du produit."""
    if type_mouvement not in SIGNES:
        raise ValueError("Type de mouvement inconnu.")
    if int(quantite) <= 0:
        raise ValueError("La quantité doit être supérieure à 0.")
    delta = int(quantite) * SIGNES[type_mouvement]
    with closing(connexion()) as c, c:
        # on verrouille la ligne du produit : deux sorties simultanées ne peuvent pas rendre le stock négatif
        c.execute("SELECT id FROM produits WHERE id = %s FOR UPDATE", (int(produit_id),))
        stock = _stock_de(c, int(produit_id))
        if stock + delta < 0:
            raise ValueError(f"Stock insuffisant : {stock} en stock, {int(quantite)} demandé.")
        c.execute(
            """INSERT INTO mouvements (date_heure, produit_id, type, quantite, commentaire, utilisateur_id)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (date_heure or maintenant(), int(produit_id), type_mouvement, delta, commentaire.strip(), utilisateur_id),
        )
        return stock + delta


def historique_mouvements(debut: date, fin: date, types=None, produit_id=None) -> pd.DataFrame:
    clauses = ["m.date_heure >= %s", "m.date_heure < %s"]
    params = [datetime.combine(debut, datetime.min.time()), datetime.combine(fin + timedelta(days=1), datetime.min.time())]
    if types:
        clauses.append("m.type = ANY(%s)")
        params.append(list(types))
    if produit_id:
        clauses.append("m.produit_id = %s")
        params.append(produit_id)
    return query(
        f"""SELECT m.id, m.date_heure AS date, p.reference, p.nom AS produit, m.type, m.quantite,
                   COALESCE(m.commentaire, '') AS commentaire, COALESCE(u.nom_complet, '') AS utilisateur
            FROM mouvements m
            JOIN produits p ON p.id = m.produit_id
            LEFT JOIN utilisateurs u ON u.id = m.utilisateur_id
            WHERE {' AND '.join(clauses)}
            ORDER BY m.date_heure DESC, m.id DESC""",
        tuple(params),
    )


# ------------------------------------------------------------------ inventaires
def valider_inventaire(utilisateur_id, comptages: dict, commentaire: str = "", date_heure=None) -> dict:
    """comptages = {produit_id: quantité comptée}.

    L'écart est calculé par rapport au stock au moment de la validation.
    Chaque écart crée un mouvement de type Ajustement.
    """
    if not comptages:
        raise ValueError("Aucun produit à valider.")
    if any(int(q) < 0 for q in comptages.values()):
        raise ValueError("Une quantité comptée ne peut pas être négative.")
    quand = date_heure or maintenant()
    with closing(connexion()) as c, c:
        inv_id = c.execute(
            "INSERT INTO inventaires (date_heure, utilisateur_id, commentaire) VALUES (%s, %s, %s) RETURNING id",
            (quand, utilisateur_id, commentaire.strip()),
        ).fetchone()[0]
        nb_ecarts = 0
        for produit_id, compte in comptages.items():
            produit_id = int(produit_id)
            c.execute("SELECT id FROM produits WHERE id = %s FOR UPDATE", (produit_id,))
            theorique = _stock_de(c, produit_id)
            c.execute(
                "INSERT INTO inventaire_lignes (inventaire_id, produit_id, stock_theorique, stock_compte) VALUES (%s, %s, %s, %s)",
                (inv_id, produit_id, theorique, int(compte)),
            )
            ecart = int(compte) - theorique
            if ecart != 0:
                nb_ecarts += 1
                c.execute(
                    """INSERT INTO mouvements (date_heure, produit_id, type, quantite, commentaire, utilisateur_id)
                       VALUES (%s, %s, 'Ajustement', %s, %s, %s)""",
                    (quand, produit_id, ecart, f"Inventaire n° {inv_id}", utilisateur_id),
                )
    return {"inventaire_id": inv_id, "nb_produits": len(comptages), "nb_ecarts": nb_ecarts}


def liste_inventaires() -> pd.DataFrame:
    df = query(
        """SELECT i.id, i.date_heure AS date, COALESCE(u.nom_complet, '') AS utilisateur,
                  COALESCE(i.commentaire, '') AS commentaire,
                  COUNT(l.id) AS nb_produits,
                  COALESCE(SUM(CASE WHEN l.stock_compte <> l.stock_theorique THEN 1 ELSE 0 END), 0) AS nb_ecarts
           FROM inventaires i
           LEFT JOIN utilisateurs u ON u.id = i.utilisateur_id
           LEFT JOIN inventaire_lignes l ON l.inventaire_id = i.id
           GROUP BY i.id, u.nom_complet ORDER BY i.date_heure DESC, i.id DESC"""
    )
    df["nb_ecarts"] = df["nb_ecarts"].astype("int64")
    return df


def lignes_inventaire(inventaire_id: int) -> pd.DataFrame:
    return query(
        """SELECT p.reference, p.nom AS produit, l.stock_theorique, l.stock_compte,
                  l.stock_compte - l.stock_theorique AS ecart,
                  (l.stock_compte - l.stock_theorique) * p.prix_achat AS valeur_ecart
           FROM inventaire_lignes l JOIN produits p ON p.id = l.produit_id
           WHERE l.inventaire_id = %s ORDER BY p.reference""",
        (inventaire_id,),
    )
