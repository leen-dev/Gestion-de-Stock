"""Point d'entrée : connexion puis navigation entre les pages."""
import streamlit as st

import auth
import db
import seed

st.set_page_config(page_title="Gestion de stock", layout="wide", initial_sidebar_state="expanded")


@st.cache_resource
def preparer_base() -> bool:
    db.init_db()
    seed.seed_si_vide()
    return True


preparer_base()

if not auth.connecte():
    auth.formulaire_connexion()
    st.stop()

pages = [
    st.Page("vues/vue_ensemble.py", title="Vue d'ensemble", icon=":material/monitoring:", url_path="vue-ensemble", default=True),
    st.Page("vues/tableau_de_bord.py", title="Tableau de bord", icon=":material/dashboard:", url_path="tableau-de-bord"),
    st.Page("vues/produits.py", title="Produits", icon=":material/inventory_2:", url_path="produits"),
    st.Page("vues/mouvements.py", title="Mouvements de stock", icon=":material/swap_vert:", url_path="mouvements"),
    st.Page("vues/inventaire.py", title="Inventaire", icon=":material/fact_check:", url_path="inventaire"),
    st.Page("vues/fournisseurs.py", title="Fournisseurs", icon=":material/local_shipping:", url_path="fournisseurs"),
    st.Page("vues/rapports.py", title="Rapports et exports", icon=":material/download:", url_path="rapports"),
]
if auth.est_admin():
    pages.append(st.Page("vues/utilisateurs.py", title="Utilisateurs", icon=":material/group:", url_path="utilisateurs"))

navigation = st.navigation(pages)

u = auth.utilisateur()
with st.sidebar:
    st.markdown(f"**{u['nom_complet']}**")
    st.caption(u["role"].capitalize())
    if st.button("Se déconnecter", width="stretch"):
        auth.deconnexion()

navigation.run()
