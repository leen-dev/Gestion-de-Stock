"""Graphiques Altair de la page Vue d'ensemble."""
import altair as alt
import pandas as pd

BLEU = "#1F4E9C"
ORANGE = "#E07B39"
ROUGE = "#C0392B"
VERT = "#2E8B57"
HAUTEUR = 280
FCFA_AXE = alt.Axis(format="~s")


def evolution_valeur(df: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_line(color=BLEU, strokeWidth=2.5, interpolate="monotone")
        .encode(
            x=alt.X("jour:T", title=None, axis=alt.Axis(format="%d/%m")),
            y=alt.Y("valeur:Q", title="FCFA", axis=FCFA_AXE, scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("jour:T", title="Date", format="%d/%m/%Y"), alt.Tooltip("valeur:Q", title="Valeur (FCFA)", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def evolution_unites(df: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_line(color=VERT, strokeWidth=2.5, interpolate="monotone")
        .encode(
            x=alt.X("jour:T", title=None, axis=alt.Axis(format="%d/%m")),
            y=alt.Y("unites:Q", title="Unités", scale=alt.Scale(zero=False)),
            tooltip=[alt.Tooltip("jour:T", title="Date", format="%d/%m/%Y"), alt.Tooltip("unites:Q", title="Unités", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def ventes_du_mois(df: pd.DataFrame) -> alt.LayerChart:
    base = alt.Chart(df).encode(x=alt.X("jour:O", title="Jour du mois", axis=alt.Axis(labelAngle=0)))
    barres = base.mark_bar(color=BLEU).encode(
        y=alt.Y("ca:Q", title="Ventes du jour (FCFA)", axis=FCFA_AXE),
        tooltip=[alt.Tooltip("jour:O", title="Jour"), alt.Tooltip("ca:Q", title="Ventes (FCFA)", format=",.0f")],
    )
    cumul = base.mark_line(color=ORANGE, strokeWidth=2.5, point=True).encode(
        y=alt.Y("cumul:Q", title="Cumul du mois (FCFA)", axis=alt.Axis(format="~s", orient="right")),
        tooltip=[alt.Tooltip("jour:O", title="Jour"), alt.Tooltip("cumul:Q", title="Cumul (FCFA)", format=",.0f")],
    )
    return alt.layer(barres, cumul).resolve_scale(y="independent").properties(height=HAUTEUR)


def ventes_et_marge(df: pd.DataFrame) -> alt.Chart:
    ordre = list(dict.fromkeys(df["mois"]))
    return (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("mois:N", sort=ordre, title=None, axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("mesure:N"),
            y=alt.Y("montant:Q", title="FCFA", axis=FCFA_AXE),
            color=alt.Color("mesure:N", title=None, scale=alt.Scale(domain=["Ventes", "Marge brute"], range=[BLEU, VERT])),
            tooltip=[alt.Tooltip("mois:N", title="Mois"), alt.Tooltip("mesure:N", title=""), alt.Tooltip("montant:Q", title="FCFA", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def top_produits(df: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_bar(color=BLEU)
        .encode(
            y=alt.Y("produit:N", sort="-x", title=None, axis=alt.Axis(labelLimit=260)),
            x=alt.X("ca:Q", title="Ventes (FCFA)", axis=FCFA_AXE),
            tooltip=[alt.Tooltip("produit:N", title="Produit"), alt.Tooltip("ca:Q", title="Ventes (FCFA)", format=",.0f"),
                     alt.Tooltip("quantite:Q", title="Unités vendues", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def flux(df: pd.DataFrame) -> alt.Chart:
    ordre = list(dict.fromkeys(df["semaine"]))
    return (
        alt.Chart(df)
        .mark_bar()
        .encode(
            x=alt.X("semaine:N", sort=ordre, title="Semaine du", axis=alt.Axis(labelAngle=0)),
            xOffset=alt.XOffset("sens:N"),
            y=alt.Y("unites:Q", title="Unités"),
            color=alt.Color("sens:N", title=None, scale=alt.Scale(domain=["Entrées", "Sorties"], range=[BLEU, ORANGE])),
            tooltip=[alt.Tooltip("semaine:N", title="Semaine du"), alt.Tooltip("sens:N", title=""), alt.Tooltip("unites:Q", title="Unités", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def statuts(df: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_arc(innerRadius=62, outerRadius=105)
        .encode(
            theta=alt.Theta("produits:Q"),
            color=alt.Color("statut:N", title=None, scale=alt.Scale(domain=["OK", "À commander", "Rupture"], range=[VERT, ORANGE, ROUGE])),
            tooltip=[alt.Tooltip("statut:N", title="Statut"), alt.Tooltip("produits:Q", title="Produits")],
        )
        .properties(height=HAUTEUR)
    )


def stock_par_categorie(df: pd.DataFrame) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_arc(innerRadius=62, outerRadius=105)
        .encode(
            theta=alt.Theta("valeur:Q"),
            color=alt.Color("categorie:N", title=None, scale=alt.Scale(scheme="blues", reverse=False)),
            tooltip=[alt.Tooltip("categorie:N", title="Catégorie"), alt.Tooltip("valeur:Q", title="Valeur (FCFA)", format=",.0f")],
        )
        .properties(height=HAUTEUR)
    )


def proches_rupture(df: pd.DataFrame) -> alt.LayerChart:
    base = alt.Chart(df).encode(y=alt.Y("produit:N", sort=alt.EncodingSortField("ratio", order="ascending"), title=None,
                                       axis=alt.Axis(labelLimit=260)))
    barres = base.mark_bar().encode(
        x=alt.X("stock:Q", title="Unités en stock"),
        color=alt.condition("datum.stock <= datum.seuil", alt.value(ROUGE), alt.value(BLEU)),
        tooltip=[alt.Tooltip("produit:N", title="Produit"), alt.Tooltip("stock:Q", title="Stock"), alt.Tooltip("seuil:Q", title="Seuil d'alerte")],
    )
    seuil = base.mark_tick(color="#1B2433", thickness=3, size=22, orient="vertical").encode(x="seuil:Q")
    return alt.layer(barres, seuil).properties(height=HAUTEUR)
