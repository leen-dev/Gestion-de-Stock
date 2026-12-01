import streamlit as st

import auth
import db

st.title("Utilisateurs")

if not auth.est_admin():
    st.error("Cette page est réservée aux administrateurs.")
    st.stop()

utilisateurs = db.liste_utilisateurs()
actifs = utilisateurs[utilisateurs["actif"] == 1]
st.dataframe(actifs.drop(columns=["id", "actif"]), hide_index=True, width="stretch",
             column_config={"identifiant": "Identifiant", "nom_complet": "Nom", "role": "Rôle"})

st.divider()
st.subheader("Ajouter un utilisateur")
st.caption("Administrateur : tout faire. Magasinier : saisir et modifier le stock. Lecture : consulter uniquement.")
with st.form("ajout_utilisateur", clear_on_submit=True):
    a, b = st.columns(2)
    identifiant = a.text_input("Identifiant")
    nom = b.text_input("Nom complet")
    c, d = st.columns(2)
    role = c.selectbox("Rôle", db.ROLES)
    mdp = d.text_input("Mot de passe (6 caractères minimum)", type="password")
    envoye = st.form_submit_button("Créer l'utilisateur", type="primary")
if envoye:
    try:
        if not identifiant.strip() or not nom.strip():
            raise ValueError("L'identifiant et le nom sont obligatoires.")
        db.creer_utilisateur(identifiant, nom, role, mdp)
    except ValueError as erreur:
        st.error(str(erreur))
    else:
        st.toast("Utilisateur créé.", icon=":material/check_circle:")
        st.rerun()

st.subheader("Désactiver un utilisateur")
autres = actifs[actifs["id"] != auth.utilisateur()["id"]]
if autres.empty:
    st.caption("Aucun autre utilisateur actif.")
else:
    cible = st.selectbox("Utilisateur", autres["id"].tolist(),
                         format_func=lambda i: f"{autres.set_index('id').loc[i, 'nom_complet']} ({autres.set_index('id').loc[i, 'identifiant']})")
    if st.button("Désactiver"):
        db.desactiver_utilisateur(cible)
        st.toast("Utilisateur désactivé.", icon=":material/check_circle:")
        st.rerun()
