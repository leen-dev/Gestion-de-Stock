from datetime import date, timedelta

import pandas as pd
import streamlit as st

import db
import graphiques as g
import stats

st.title("Vue d'ensemble")

stock = db.stock_produits()
if stock.empty:
    st.info("Aucun produit pour le moment. Ajoutez votre premier produit dans la page Produits.")
    st.stop()

PERIODES = {"30 jours": 30, "90 jours": 90, "Tout l'historique": None}
choix = st.segmented_control("Période des graphiques d'évolution", list(PERIODES), default="90 jours", label_visibility="collapsed")
jours = PERIODES[choix or "90 jours"]
fin = date.today()
debut = fin - timedelta(days=jours) if jours else date(2000, 1, 1)

# ------------------------------------------------------------------ évolution du stock
evolution = stats.evolution_stock()
if not evolution.empty and jours:
    evolution = evolution[evolution["jour"] >= pd.Timestamp(debut)]

a, b = st.columns(2)
with a:
    st.subheader("Valeur du stock")
    if evolution.empty:
        st.caption("Pas encore de mouvements.")
    else:
        st.altair_chart(g.evolution_valeur(evolution), width="stretch")
with b:
    st.subheader("Unités en stock")
    if evolution.empty:
        st.caption("Pas encore de mouvements.")
    else:
        st.altair_chart(g.evolution_unites(evolution), width="stretch")

# ------------------------------------------------------------------ ventes
a, b = st.columns(2)
with a:
    st.subheader("Ventes du mois en cours")
    mois = stats.ventes_du_mois()
    if mois["ca"].sum() == 0:
        st.caption("Aucune vente enregistrée ce mois-ci.")
    else:
        st.altair_chart(g.ventes_du_mois(mois), width="stretch")
with b:
    st.subheader("Ventes et marge sur 6 mois")
    par_mois = stats.ventes_et_marge_par_mois(6)
    if par_mois["montant"].sum() == 0:
        st.caption("Aucune vente sur la période.")
    else:
        st.altair_chart(g.ventes_et_marge(par_mois), width="stretch")
st.caption("Les ventes sont les sorties de stock, valorisées au prix de vente actuel de chaque produit.")

# ------------------------------------------------------------------ flux et meilleurs produits
a, b = st.columns(2)
with a:
    st.subheader("Entrées et sorties par semaine")
    flux = stats.flux_hebdomadaires(debut, fin)
    if flux.empty:
        st.caption("Aucun mouvement sur la période.")
    else:
        st.altair_chart(g.flux(flux), width="stretch")
with b:
    st.subheader("Produits les plus vendus")
    top = stats.top_produits_vendus(debut, fin)
    if top.empty:
        st.caption("Aucune vente sur la période.")
    else:
        st.altair_chart(g.top_produits(top), width="stretch")

# ------------------------------------------------------------------ état du stock
a, b = st.columns(2)
with a:
    st.subheader("État des produits")
    statuts = stock.groupby("statut", as_index=False).size().rename(columns={"size": "produits"})
    st.altair_chart(g.statuts(statuts), width="stretch")
with b:
    st.subheader("Valeur du stock par catégorie")
    par_cat = stock.groupby("categorie", as_index=False)["valeur"].sum()
    if par_cat["valeur"].sum() == 0:
        st.caption("Le stock est vide.")
    else:
        st.altair_chart(g.stock_par_categorie(par_cat), width="stretch")

st.subheader("Produits les plus proches de la rupture")
suivis = stock[stock["seuil"] > 0].assign(
    produit=lambda d: d["reference"] + " " + d["nom"],
    ratio=lambda d: d["stock"] / d["seuil"],
).sort_values("ratio").head(10)
st.altair_chart(g.proches_rupture(suivis[["produit", "stock", "seuil", "ratio"]]), width="stretch")
st.caption("Le trait noir marque le seuil d'alerte. Les barres rouges sont au niveau du seuil ou en dessous.")
