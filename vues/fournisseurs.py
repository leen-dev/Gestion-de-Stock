import streamlit as st

import auth
import db

st.title("Fournisseurs")

liste = db.liste_fournisseurs()
st.dataframe(
    liste.drop(columns=["id"]), hide_index=True, width="stretch",
    column_config={"nom": "Fournisseur", "telephone": "Téléphone", "ville": "Ville",
                   "delai_jours": st.column_config.NumberColumn("Délai (jours)", format="%d"),
                   "nb_produits": st.column_config.NumberColumn("Produits", format="%d")},
)

if auth.exiger_ecriture():
    st.divider()
    st.subheader("Ajouter un fournisseur")
    with st.form("ajout_fournisseur", clear_on_submit=True):
        a, b = st.columns(2)
        nom = a.text_input("Nom")
        ville = b.text_input("Ville")
        c, d = st.columns(2)
        tel = c.text_input("Téléphone")
        delai = d.number_input("Délai de livraison (jours)", min_value=0, step=1, value=7)
        envoye = st.form_submit_button("Ajouter le fournisseur", type="primary")
    if envoye:
        try:
            db.ajouter_fournisseur(nom, tel, ville, delai)
        except ValueError as erreur:
            st.error(str(erreur))
        else:
            st.toast("Fournisseur ajouté.", icon=":material/check_circle:")
            st.rerun()
