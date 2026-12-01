from datetime import date, timedelta

import streamlit as st

import auth
import db
import exports

st.title("Mouvements de stock")

stock = db.stock_produits()
if stock.empty:
    st.info("Ajoutez d'abord des produits dans la page Produits.")
    st.stop()

par_id = stock.set_index("id")


def libelle(i):
    return f"{par_id.loc[i, 'reference']} | {par_id.loc[i, 'nom']} (stock : {int(par_id.loc[i, 'stock'])})"


# ------------------------------------------------------------------ saisie
if auth.peut_ecrire():
    st.subheader("Nouveau mouvement")
    with st.form("mouvement", clear_on_submit=True):
        a, b, c = st.columns([3, 1.5, 1])
        produit_id = a.selectbox("Produit", stock["id"].tolist(), format_func=libelle)
        type_mvt = b.selectbox("Type", db.TYPES_MOUVEMENT)
        quantite = c.number_input("Quantité", min_value=1, step=1, value=1)
        commentaire = st.text_input("Commentaire (optionnel)", placeholder="Numéro de bon, client, motif…")
        envoye = st.form_submit_button("Enregistrer le mouvement", type="primary")
    if envoye:
        try:
            nouveau = db.enregistrer_mouvement(produit_id, type_mvt, quantite, commentaire, auth.utilisateur()["id"])
        except ValueError as erreur:
            st.error(str(erreur))
        else:
            st.toast(f"{type_mvt} enregistrée : {par_id.loc[produit_id, 'nom']}, nouveau stock {nouveau}.", icon=":material/check_circle:")
            st.rerun()
    st.divider()
else:
    auth.exiger_ecriture()

# ------------------------------------------------------------------ historique
st.subheader("Historique")
f1, f2, f3 = st.columns([1.4, 1.4, 1])
periode = f1.date_input("Période", value=(date.today() - timedelta(days=30), date.today()), format="DD/MM/YYYY")
types = f2.multiselect("Types", list(db.TYPES_MOUVEMENT) + ["Ajustement"])
produit_filtre = f3.selectbox("Produit", [None] + stock["id"].tolist(), format_func=lambda i: "Tous" if i is None else par_id.loc[i, "reference"])

if len(periode) != 2:
    st.caption("Choisissez une date de début et une date de fin.")
    st.stop()

hist = db.historique_mouvements(periode[0], periode[1], types or None, produit_filtre)
st.caption(f"{len(hist)} mouvement(s)")
st.dataframe(
    hist.drop(columns=["id"]), hide_index=True, width="stretch",
    column_config={"date": "Date", "reference": "Réf.", "produit": "Produit", "type": "Type",
                   "quantite": st.column_config.NumberColumn("Quantité", format="%+d"),
                   "commentaire": "Commentaire", "utilisateur": "Saisi par"},
)
if not hist.empty:
    st.download_button("Télécharger en Excel", exports.excel({"Mouvements": hist.drop(columns=["id"])}),
                       file_name="mouvements.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
