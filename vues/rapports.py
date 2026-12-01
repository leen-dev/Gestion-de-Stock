from datetime import date, timedelta

import streamlit as st

import db
import exports
from utils import fcfa

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.title("Rapports et exports")

stock = db.stock_produits()
etat, mouvements = st.tabs(["État du stock", "Mouvements par période"])

with etat:
    if stock.empty:
        st.info("Aucun produit.")
    else:
        statut = st.multiselect("Statuts à inclure", ["OK", "À commander", "Rupture"], default=["OK", "À commander", "Rupture"])
        vue = stock[stock["statut"].isin(statut)]
        c1, c2, c3 = st.columns(3)
        c1.metric("Produits", len(vue))
        c2.metric("Unités en stock", f"{int(vue['stock'].sum()):,}".replace(",", " "))
        c3.metric("Valeur du stock", fcfa(vue["valeur"].sum()))
        export = vue[["reference", "nom", "categorie", "fournisseur", "prix_achat", "prix_vente", "stock", "seuil", "valeur", "statut"]].rename(columns={
            "reference": "Réf.", "nom": "Produit", "categorie": "Catégorie", "fournisseur": "Fournisseur",
            "prix_achat": "Prix d'achat", "prix_vente": "Prix de vente", "stock": "Stock", "seuil": "Seuil",
            "valeur": "Valeur (FCFA)", "statut": "Statut"})
        st.dataframe(export, hide_index=True, width="stretch")
        a, b, c = st.columns(3)
        a.download_button("Excel", exports.excel({"État du stock": export}), file_name="etat_du_stock.xlsx", mime=XLSX, width="stretch")
        b.download_button("CSV", exports.csv(export), file_name="etat_du_stock.csv", mime="text/csv", width="stretch")
        c.download_button("PDF", exports.pdf_stock(vue), file_name="etat_du_stock.pdf", mime="application/pdf", width="stretch")

with mouvements:
    periode = st.date_input("Période", value=(date.today() - timedelta(days=30), date.today()), format="DD/MM/YYYY", key="rapport_periode")
    if len(periode) != 2:
        st.caption("Choisissez une date de début et une date de fin.")
    else:
        hist = db.historique_mouvements(periode[0], periode[1]).drop(columns=["id"])
        st.caption(f"{len(hist)} mouvement(s) sur la période")
        if hist.empty:
            st.info("Aucun mouvement sur cette période.")
        else:
            synthese = hist.groupby(["reference", "produit", "type"], as_index=False)["quantite"].sum()
            st.dataframe(synthese, hide_index=True, width="stretch",
                         column_config={"reference": "Réf.", "produit": "Produit", "type": "Type",
                                        "quantite": st.column_config.NumberColumn("Quantité", format="%+d")})
            st.download_button("Excel (détail et synthèse)", exports.excel({"Détail": hist, "Synthèse": synthese}),
                               file_name="rapport_mouvements.xlsx", mime=XLSX)
