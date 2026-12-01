"""Données fictives de démonstration, créées au premier lancement si la base est vide."""
import random
from contextlib import closing
from datetime import datetime, timedelta

import db

FOURNISSEURS = [
    ("TechImport Lomé", "+228 90 00 00 01", "Lomé", 5),
    ("Golfe Informatique", "+233 20 000 0002", "Accra", 12),
    ("Bureau Plus Cotonou", "+229 01 00 00 03", "Cotonou", 8),
    ("Papeterie du Golfe", "+228 90 00 00 04", "Lomé", 3),
    ("Afrik Meubles", "+228 90 00 00 05", "Lomé", 10),
    ("Savane Électro", "+225 07 00 00 06", "Abidjan", 18),
    ("Ouest Équipements", "+234 80 0000 0007", "Lagos", 21),
]

# nom, catégorie, fournisseur (rang), prix d'achat, prix de vente, seuil, sortie max, poids de vente
PRODUITS = [
    ("Ordinateur portable 15 pouces", "Informatique", 0, 350000, 430000, 4, 3, 3),
    ("Souris sans fil", "Informatique", 1, 3500, 6500, 15, 10, 6),
    ("Clavier USB AZERTY", "Informatique", 1, 4500, 8500, 12, 8, 5),
    ("Disque dur externe 1 To", "Informatique", 0, 28000, 39000, 8, 5, 4),
    ("Clé USB 64 Go", "Informatique", 1, 3000, 5500, 20, 15, 5),
    ("Écran 24 pouces", "Informatique", 0, 65000, 88000, 6, 4, 4),
    ("Imprimante laser", "Informatique", 0, 95000, 128000, 5, 3, 3),
    ("Routeur Wi-Fi", "Informatique", 1, 18000, 28000, 8, 5, 4),
    ("Ramette papier A4", "Fournitures de bureau", 3, 2800, 3900, 40, 30, 7),
    ("Cartouche d'encre noire", "Fournitures de bureau", 2, 12000, 17500, 12, 8, 5),
    ("Classeur à levier", "Fournitures de bureau", 3, 1200, 2200, 30, 20, 4),
    ("Stylos (boîte de 50)", "Fournitures de bureau", 2, 3500, 5800, 15, 10, 5),
    ("Agrafeuse", "Fournitures de bureau", 2, 2500, 4200, 10, 8, 3),
    ("Cahier 200 pages", "Fournitures de bureau", 3, 700, 1300, 50, 40, 4),
    ("Marqueurs (boîte de 12)", "Fournitures de bureau", 2, 3000, 5000, 12, 10, 3),
    ("Chaise de bureau ergonomique", "Mobilier", 4, 28000, 43000, 6, 4, 4),
    ("Bureau 140 cm", "Mobilier", 4, 75000, 108000, 4, 3, 3),
    ("Armoire métallique 2 portes", "Mobilier", 4, 110000, 152000, 3, 2, 2),
    ("Lampe de bureau LED", "Mobilier", 4, 6000, 9800, 10, 6, 3),
    ("Ventilateur sur pied", "Électroménager", 5, 14000, 21000, 8, 5, 4),
    ("Réfrigérateur 120 L", "Électroménager", 5, 130000, 175000, 4, 2, 3),
    ("Bouilloire électrique", "Électroménager", 5, 6500, 10500, 10, 6, 3),
    ("Climatiseur 1,5 CV", "Électroménager", 5, 185000, 252000, 3, 2, 3),
    ("Onduleur 650 VA", "Équipement", 6, 32000, 46000, 8, 5, 4),
    ("Multiprise parafoudre", "Équipement", 6, 4000, 6800, 15, 10, 4),
    ("Caméra de surveillance IP", "Équipement", 6, 22000, 34000, 8, 5, 3),
    ("Câble réseau 50 m", "Équipement", 6, 7000, 11500, 10, 6, 3),
    ("Coffre-fort", "Équipement", 6, 60000, 88000, 3, 2, 2),
]

UTILISATEURS = [
    ("admin", "Administrateur", "administrateur", "admin123"),
    ("magasinier", "Responsable du stock", "magasinier", "stock123"),
    ("lecture", "Consultation", "lecture", "lecture123"),
]


def seed_si_vide() -> None:
    if not db.query("SELECT 1 FROM produits LIMIT 1").empty:
        return
    random.seed(42)
    ids_user = {}
    for identifiant, nom, role, mdp in UTILISATEURS:
        ids_user[identifiant] = db.creer_utilisateur(identifiant, nom, role, mdp)
    magasinier = ids_user["magasinier"]
    fournisseurs = [db.ajouter_fournisseur(*f) for f in FOURNISSEURS]
    produits = []
    for i, (nom, cat, f, achat, vente, seuil, qmax, poids) in enumerate(PRODUITS, 1):
        pid = db.ajouter_produit(f"P{i:03d}", nom, cat, fournisseurs[f], achat, vente, seuil)
        produits.append(dict(id=pid, seuil=seuil, qmax=qmax, poids=poids, stock=0))

    # quelques produits qui finiront sous le seuil pour que le tableau de bord ait des alertes
    faibles = set(random.sample(range(len(produits)), 6))
    debut = datetime.now() - timedelta(days=90)
    lignes = []

    def ajouter(quand, p, type_, delta, commentaire):
        p["stock"] += delta
        lignes.append((quand, p["id"], type_, delta, commentaire, magasinier))

    for p in produits:
        ajouter(debut.replace(hour=8, minute=0, second=0), p, "Entrée", p["seuil"] * random.randint(6, 10), "Stock de départ")

    for jour in range(1, 91):
        d = debut + timedelta(days=jour)
        if d.weekday() >= 5:
            continue
        for _ in range(random.randint(3, 7)):
            p = random.choices(range(len(produits)), weights=[x["poids"] for x in produits])[0]
            prod = produits[p]
            quand = d.replace(hour=random.randint(8, 17), minute=random.randint(0, 59), second=random.randint(0, 59))
            r = random.random()
            if r < 0.88:
                q = min(random.randint(1, prod["qmax"]), prod["stock"])
                if q > 0:
                    ajouter(quand, prod, "Sortie", -q, "Vente")
            elif r < 0.95 and prod["stock"] > 0:
                ajouter(quand, prod, "Perte", -1, "Produit abîmé")
            else:
                ajouter(quand, prod, "Retour client", 1, "Retour d'un client")
        for p, prod in enumerate(produits):
            if prod["stock"] <= prod["seuil"] * 1.5 and random.random() < 0.5:
                if p in faibles and jour > 55:
                    continue
                quand = d.replace(hour=9, minute=random.randint(0, 59), second=0)
                ajouter(quand, prod, "Entrée", prod["seuil"] * random.randint(4, 8), "Réception fournisseur")

    # on amène les produits "faibles" sous leur seuil (deux en rupture) avec de grosses ventes récentes
    for k, idx in enumerate(sorted(faibles)):
        prod = produits[idx]
        cible = 0 if k < 2 else random.randint(1, max(prod["seuil"] - 1, 1))
        if prod["stock"] > cible:
            quand = datetime.now() - timedelta(days=1 + k, hours=1)
            ajouter(quand, prod, "Sortie", -(prod["stock"] - cible), "Vente en gros")

    lignes.sort(key=lambda x: x[0])
    with closing(db.connexion()) as c, c, c.cursor() as cur:
        cur.executemany(
            """INSERT INTO mouvements (date_heure, produit_id, type, quantite, commentaire, utilisateur_id)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            lignes,
        )

    # un inventaire passé avec quelques écarts
    echantillon = random.sample(produits, 10)
    comptages = {}
    for k, prod in enumerate(echantillon):
        courant = db.query("SELECT COALESCE(SUM(quantite),0) AS s FROM mouvements WHERE produit_id = %s", (prod["id"],)).iloc[0]["s"]
        comptages[prod["id"]] = max(0, int(courant) + (random.choice([-2, -1, 1]) if k < 4 else 0))
    db.valider_inventaire(magasinier, comptages, "Inventaire de contrôle (exemple)",
                          (datetime.now() - timedelta(days=2)).replace(hour=16, minute=30, second=0, microsecond=0))
