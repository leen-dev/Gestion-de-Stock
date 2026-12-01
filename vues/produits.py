import streamlit as st

import auth
import db
from utils import fcfa

st.title("Produits")

stock = db.stock_produits()
fournisseurs = db.liste_fournisseurs()
noms_fournisseurs = dict(zip(fournisseurs["id"], fournisseurs["nom"]))
ids_fournisseurs = [None] + list(noms_fournisseurs)


def nom_fournisseur(i):
    return "Aucun" if i is None else noms_fournisseurs[i]


# ------------------------------------------------------------------ liste
f1, f2, f3 = st.columns([2, 1, 1])
recherche = f1.text_input("Rechercher", placeholder="Nom ou référence")
cat = f2.selectbox("Catégorie", ["Toutes"] + db.categories())
statut = f3.selectbox("Statut", ["Tous", "OK", "À commander", "Rupture"])

vue = stock
if recherche:
    masque = vue["nom"].str.contains(recherche, case=False, na=False) | vue["reference"].str.contains(recherche, case=False, na=False)
    vue = vue[masque]
if cat != "Toutes":
    vue = vue[vue["categorie"] == cat]
if statut != "Tous":
    vue = vue[vue["statut"] == statut]

st.caption(f"{len(vue)} produit(s) affiché(s) | valeur : {fcfa(vue['valeur'].sum())}")
st.dataframe(
    vue[["reference", "nom", "categorie", "fournisseur", "prix_achat", "prix_vente", "stock", "seuil", "valeur", "statut"]],
    hide_index=True,
    width="stretch",
    column_config={
        "reference": "Réf.", "nom": "Produit", "categorie": "Catégorie", "fournisseur": "Fournisseur",
        "prix_achat": st.column_config.NumberColumn("Prix d'achat", format="%d"),
        "prix_vente": st.column_config.NumberColumn("Prix de vente", format="%d"),
        "stock": st.column_config.NumberColumn("Stock", format="%d"),
        "seuil": st.column_config.NumberColumn("Seuil", format="%d"),
        "valeur": st.column_config.NumberColumn("Valeur (FCFA)", format="%d"),
        "statut": "Statut",
    },
)

if not auth.exiger_ecriture():
    st.stop()

# ------------------------------------------------------------------ ajout
st.divider()
ajout, modif = st.tabs(["Ajouter un produit", "Modifier ou archiver un produit"])

with ajout:
    with st.form("ajout_produit", clear_on_submit=True):
        a, b = st.columns(2)
        reference = a.text_input("Référence", placeholder="P031")
        nom = b.text_input("Nom du produit")
        c, d = st.columns(2)
        categorie_existante = c.selectbox("Catégorie", db.categories() or ["Général"])
        nouvelle_cat = d.text_input("Ou nouvelle catégorie", help="Laissez vide pour utiliser la catégorie choisie à gauche.")
        e, f, g, h = st.columns(4)
        fournisseur = e.selectbox("Fournisseur", ids_fournisseurs, format_func=nom_fournisseur)
        prix_achat = f.number_input("Prix d'achat (FCFA)", min_value=0, step=500)
        prix_vente = g.number_input("Prix de vente (FCFA)", min_value=0, step=500)
        seuil = h.number_input("Seuil d'alerte", min_value=0, step=1)
        stock_initial = st.number_input("Stock de départ (optionnel)", min_value=0, step=1)
        valider = st.form_submit_button("Ajouter le produit", type="primary")
    if valider:
        try:
            pid = db.ajouter_produit(reference, nom, nouvelle_cat.strip() or categorie_existante, fournisseur, prix_achat, prix_vente, seuil)
            if stock_initial > 0:
                db.enregistrer_mouvement(pid, "Entrée", stock_initial, "Stock de départ", auth.utilisateur()["id"])
        except ValueError as erreur:
            st.error(str(erreur))
        else:
            st.toast(f"Produit {reference.strip().upper()} ajouté.", icon=":material/check_circle:")
            st.rerun()

with modif:
    if stock.empty:
        st.caption("Aucun produit à modifier.")
    else:
        choix = st.selectbox(
            "Produit", stock["id"].tolist(),
            format_func=lambda i: f"{stock.set_index('id').loc[i, 'reference']} | {stock.set_index('id').loc[i, 'nom']}",
        )
        p = stock.set_index("id").loc[choix]
        with st.form(f"modif_{choix}"):
            nom_m = st.text_input("Nom du produit", value=p["nom"])
            c, d = st.columns(2)
            cats = db.categories()
            cat_m = c.selectbox("Catégorie", cats, index=cats.index(p["categorie"]))
            nouvelle_m = d.text_input("Ou nouvelle catégorie")
            e, f, g, h = st.columns(4)
            idx = ids_fournisseurs.index(int(p["fournisseur_id"])) if p["fournisseur_id"] == p["fournisseur_id"] and p["fournisseur_id"] is not None else 0
            fournisseur_m = e.selectbox("Fournisseur", ids_fournisseurs, index=idx, format_func=nom_fournisseur)
            achat_m = f.number_input("Prix d'achat (FCFA)", min_value=0, step=500, value=int(p["prix_achat"]))
            vente_m = g.number_input("Prix de vente (FCFA)", min_value=0, step=500, value=int(p["prix_vente"]))
            seuil_m = h.number_input("Seuil d'alerte", min_value=0, step=1, value=int(p["seuil"]))
            enregistrer = st.form_submit_button("Enregistrer les modifications", type="primary")
        if enregistrer:
            try:
                db.modifier_produit(choix, nom_m, nouvelle_m.strip() or cat_m, fournisseur_m, achat_m, vente_m, seuil_m)
            except ValueError as erreur:
                st.error(str(erreur))
            else:
                st.toast("Produit mis à jour.", icon=":material/check_circle:")
                st.rerun()
        if auth.est_admin():
            with st.expander("Archiver ce produit"):
                st.caption("Le produit disparaît des listes mais son historique est conservé.")
                if st.button("Archiver", key=f"arch_{choix}"):
                    db.archiver_produit(choix)
                    st.toast("Produit archivé.", icon=":material/check_circle:")
                    st.rerun()
