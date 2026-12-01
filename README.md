# Gestion de stock et d'inventaire (Streamlit et PostgreSQL)

Première version fonctionnelle avec des données fictives. Les tables sont créées et remplies au premier lancement si la base est vide.

## 1. Préparer PostgreSQL

Avec Docker :

```bash
docker compose up -d
```

Sans Docker, avec un PostgreSQL déjà installé :

```bash
createdb gestion_stock
```

## 2. Lancer l'application

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # puis adaptez DATABASE_URL si besoin
streamlit run app.py
```

L'application s'ouvre sur http://localhost:8501.

L'adresse de la base se règle avec la variable `DATABASE_URL` (fichier `.env` ou variable d'environnement), au format `postgresql://utilisateur:mot_de_passe@serveur:5432/gestion_stock`.

## Comptes de démonstration

| Identifiant | Mot de passe | Rôle |
|---|---|---|
| admin | admin123 | Administrateur : tout faire, gérer les utilisateurs |
| magasinier | stock123 | Saisir les mouvements, les produits et les inventaires |
| lecture | lecture123 | Consulter uniquement |

Changez ces mots de passe avant toute utilisation réelle. Pour repartir de zéro, videz la base (`DROP SCHEMA public CASCADE; CREATE SCHEMA public;`) puis relancez l'application.

## Pages

- Vue d'ensemble (page d'accueil) : graphiques d'évolution du stock, ventes du mois, ventes et marge sur 6 mois, flux, produits les plus vendus, état des produits
- Tableau de bord : valeur du stock, produits à réapprovisionner, entrées et sorties sur 30 jours
- Produits : liste, recherche, ajout, modification, archivage
- Mouvements de stock : entrées, sorties, retours clients, pertes, avec historique filtrable
- Inventaire : comptage, calcul des écarts, ajustement automatique du stock, historique
- Fournisseurs
- Rapports et exports : état du stock en Excel, CSV et PDF, mouvements par période
- Utilisateurs (administrateur)

## Règles de gestion

- Le stock d'un produit est la somme de ses mouvements. Il n'est jamais modifié directement.
- Une sortie ou une perte est refusée si le stock est insuffisant. Le produit est verrouillé pendant l'enregistrement, donc deux saisies simultanées ne peuvent pas rendre le stock négatif.
- Un produit est « À commander » quand son stock atteint le seuil d'alerte, et « Rupture » à zéro.
- Un inventaire compare le comptage au stock au moment de la validation et crée un mouvement d'ajustement pour chaque écart.
- Les prix sont des montants entiers en FCFA.

## Structure du projet

```
app.py              connexion et navigation
auth.py             connexion et droits d'accès
db.py               accès PostgreSQL, schéma et règles de stock
seed.py             données fictives
stats.py            calculs de la page Vue d'ensemble (lecture seule)
graphiques.py       graphiques de la page Vue d'ensemble
exports.py          exports Excel, CSV et PDF
utils.py            formats de montants et couleurs
vues/               une page par fichier
.streamlit/         thème de l'application
docker-compose.yml  base PostgreSQL locale
```

## Pour passer en production

- Utiliser un PostgreSQL hébergé ou installé sur le serveur du client, avec un mot de passe fort dans `DATABASE_URL`.
- Héberger l'application derrière HTTPS (Streamlit Community Cloud pour un test, un VPS pour le client).
- Planifier une sauvegarde régulière de la base (`pg_dump`).
- Supprimer les comptes de démonstration et créer les vrais utilisateurs depuis la page Utilisateurs.
