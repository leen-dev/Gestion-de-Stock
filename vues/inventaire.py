import pandas as pd
import streamlit as st

import auth
import db
from utils import fcfa

st.title("Inventaire")

stock = db.stock_produits()
nouveau, historique = st.tabs(["Nouvel inventaire", "Historique"])

with nouveau:
    if stock.empty:
        st.info("Aucun produit à compter.")
    elif not auth.exiger_ecriture():
        pass
    else:
        st.caption("Saisissez la quantité réellement comptée. Les écarts créent un mouvement d'ajustement à la validation.")
        version = st.session_state.get("inv_version", 0)
        cat = st.selectbox("Catégorie à compter", ["Tous les produits"] + db.categories())
        base = stock if cat == "Tous les produits" else stock[stock["categorie"] == cat]
        table = pd.DataFrame({
            "produit_id": base["id"].values,
            "Réf.": base["reference"].values,
            "Produit": base["nom"].values,
            "Stock théorique": base["stock"].astype(int).values,
            "Stock compté": base["stock"].astype(int).values,
        })
        saisie = st.data_editor(
            table, hide_index=True, width="stretch", key=f"inv_{cat}_{version}",
            disabled=["Réf.", "Produit", "Stock théorique"],
            column_order=["Réf.", "Produit", "Stock théorique", "Stock compté"],
            column_config={"Stock compté": st.column_config.NumberColumn(min_value=0, step=1, required=True)},
        )
        saisie["Écart"] = saisie["Stock compté"] - saisie["Stock théorique"]
        ecarts = saisie[saisie["Écart"] != 0]
        prix = base.set_index("id")["prix_achat"]
        valeur_ecart = float((ecarts["Écart"] * ecarts["produit_id"].map(prix)).sum()) if not ecarts.empty else 0.0

        m1, m2 = st.columns(2)
        m1.metric("Produits avec un écart", len(ecarts))
        m2.metric("Valeur de l'écart", fcfa(valeur_ecart))
        if not ecarts.empty:
            st.dataframe(ecarts[["Réf.", "Produit", "Stock théorique", "Stock compté", "Écart"]], hide_index=True, width="stretch",
                         column_config={"Écart": st.column_config.NumberColumn(format="%+d")})
        commentaire = st.text_input("Commentaire", placeholder="Ex. : inventaire de fin de mois, entrepôt principal")
        if st.button("Valider l'inventaire", type="primary"):
            try:
                comptages = dict(zip(saisie["produit_id"].astype(int), saisie["Stock compté"].astype(int)))
                res = db.valider_inventaire(auth.utilisateur()["id"], comptages, commentaire)
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                st.session_state["inv_version"] = version + 1
                st.toast(f"Inventaire n° {res['inventaire_id']} validé : {res['nb_ecarts']} écart(s) corrigé(s).", icon=":material/check_circle:")
                st.rerun()

with historique:
    inventaires = db.liste_inventaires()
    if inventaires.empty:
        st.caption("Aucun inventaire enregistré.")
    else:
        st.dataframe(inventaires, hide_index=True, width="stretch",
                     column_config={"id": "N°", "date": "Date", "utilisateur": "Fait par", "commentaire": "Commentaire",
                                    "nb_produits": "Produits comptés", "nb_ecarts": "Écarts"})
        choix = st.selectbox("Voir le détail", inventaires["id"].tolist(),
                             format_func=lambda i: f"Inventaire n° {i} du {inventaires.set_index('id').loc[i, 'date']:%d/%m/%Y}")
        lignes = db.lignes_inventaire(choix)
        st.dataframe(lignes, hide_index=True, width="stretch",
                     column_config={"reference": "Réf.", "produit": "Produit", "stock_theorique": "Théorique",
                                    "stock_compte": "Compté", "ecart": st.column_config.NumberColumn("Écart", format="%+d"),
                                    "valeur_ecart": st.column_config.NumberColumn("Valeur de l'écart", format="%d")})
