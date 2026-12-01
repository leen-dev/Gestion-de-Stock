from datetime import datetime, timedelta

import altair as alt
import pandas as pd
import streamlit as st

import db
from utils import BLEU, ORANGE, fcfa, nombre

st.title("Tableau de bord")

stock = db.stock_produits()
if stock.empty:
    st.info("Aucun produit pour le moment. Ajoutez votre premier produit dans la page Produits.")
    st.stop()

a_commander = stock[stock["statut"] != "OK"]
depuis = datetime.now() - timedelta(days=30)
mouv_30j = db.query(
    "SELECT date_heure::date AS jour, type, quantite FROM mouvements WHERE date_heure >= %s AND type <> 'Ajustement'",
    (depuis,),
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Produits suivis", nombre(len(stock)))
c2.metric("Valeur du stock", fcfa(stock["valeur"].sum()))
c3.metric("Produits à réapprovisionner", nombre(len(a_commander)), f"{(stock['statut'] == 'Rupture').sum()} en rupture", delta_color="inverse")
c4.metric("Mouvements sur 30 jours", nombre(len(mouv_30j)))

gauche, droite = st.columns(2)

with gauche:
    st.subheader("Entrées et sorties sur 30 jours")
    if mouv_30j.empty:
        st.caption("Aucun mouvement sur la période.")
    else:
        jours = mouv_30j.assign(
            sens=lambda d: d["quantite"].apply(lambda q: "Entrées" if q > 0 else "Sorties"),
            quantite=lambda d: d["quantite"].abs(),
        ).groupby(["jour", "sens"], as_index=False)["quantite"].sum()
        jours["jour"] = pd.to_datetime(jours["jour"])
        graphique = (
            alt.Chart(jours)
            .mark_bar()
            .encode(
                x=alt.X("jour:T", title=None, axis=alt.Axis(format="%d/%m")),
                y=alt.Y("quantite:Q", title="Unités"),
                color=alt.Color("sens:N", title=None, scale=alt.Scale(domain=["Entrées", "Sorties"], range=[BLEU, ORANGE])),
                xOffset="sens:N",
                tooltip=["jour:T", "sens:N", "quantite:Q"],
            )
            .properties(height=300)
        )
        st.altair_chart(graphique, width="stretch")

with droite:
    st.subheader("Valeur du stock par catégorie")
    par_cat = stock.groupby("categorie", as_index=False)["valeur"].sum().sort_values("valeur", ascending=False)
    graphique = (
        alt.Chart(par_cat)
        .mark_bar(color=BLEU)
        .encode(
            y=alt.Y("categorie:N", sort="-x", title=None),
            x=alt.X("valeur:Q", title="FCFA", axis=alt.Axis(format="~s")),
            tooltip=["categorie:N", alt.Tooltip("valeur:Q", format=",.0f")],
        )
        .properties(height=300)
    )
    st.altair_chart(graphique, width="stretch")

st.subheader("Produits à réapprovisionner")
if a_commander.empty:
    st.success("Tous les produits sont au-dessus de leur seuil d'alerte.")
else:
    st.dataframe(
        a_commander.sort_values(["statut", "stock"], ascending=[False, True])[
            ["reference", "nom", "categorie", "fournisseur", "stock", "seuil", "statut"]
        ],
        hide_index=True,
        width="stretch",
        column_config={
            "reference": "Réf.", "nom": "Produit", "categorie": "Catégorie", "fournisseur": "Fournisseur",
            "stock": st.column_config.NumberColumn("Stock", format="%d"),
            "seuil": st.column_config.NumberColumn("Seuil", format="%d"),
            "statut": "Statut",
        },
    )

st.subheader("Derniers mouvements")
derniers = db.query(
    """SELECT m.date_heure AS date, p.reference, p.nom AS produit, m.type, m.quantite,
              COALESCE(m.commentaire, '') AS commentaire
       FROM mouvements m JOIN produits p ON p.id = m.produit_id
       ORDER BY m.date_heure DESC, m.id DESC LIMIT 10"""
)
st.dataframe(
    derniers, hide_index=True, width="stretch",
    column_config={"date": "Date", "reference": "Réf.", "produit": "Produit", "type": "Type",
                   "quantite": st.column_config.NumberColumn("Quantité", format="%+d"), "commentaire": "Commentaire"},
)
