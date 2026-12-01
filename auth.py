"""Connexion et droits d'accès (administrateur, magasinier, lecture seule)."""
import streamlit as st

import db


def utilisateur():
    return st.session_state.get("utilisateur")


def connecte() -> bool:
    return utilisateur() is not None


def est_admin() -> bool:
    u = utilisateur()
    return bool(u) and u["role"] == "administrateur"


def peut_ecrire() -> bool:
    u = utilisateur()
    return bool(u) and u["role"] in ("administrateur", "magasinier")


def exiger_ecriture() -> bool:
    """Affiche un message et renvoie False si l'utilisateur est en lecture seule."""
    if not peut_ecrire():
        st.info("Votre profil est en lecture seule. Demandez à un administrateur pour modifier les données.")
        return False
    return True


def formulaire_connexion() -> None:
    _, centre, _ = st.columns([1, 1.2, 1])
    with centre:
        st.title("Gestion de stock")
        st.caption("Connectez-vous pour accéder à l'application.")
        with st.form("connexion"):
            identifiant = st.text_input("Identifiant")
            mot_de_passe = st.text_input("Mot de passe", type="password")
            envoye = st.form_submit_button("Se connecter", type="primary", width="stretch")
        if envoye:
            u = db.verifier_connexion(identifiant, mot_de_passe)
            if u is None:
                st.error("Identifiant ou mot de passe incorrect.")
            else:
                st.session_state["utilisateur"] = u
                st.rerun()


def deconnexion() -> None:
    st.session_state.pop("utilisateur", None)
    st.rerun()
