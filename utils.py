"""Petits outils partagés par toutes les pages."""

BLEU = "#1F4E9C"
ORANGE = "#E07B39"
ROUGE = "#C0392B"
GRIS = "#6B7280"


def fcfa(valeur) -> str:
    """Formate un montant en FCFA avec des espaces entre les milliers."""
    return f"{float(valeur):,.0f}".replace(",", " ") + " FCFA"


def nombre(valeur) -> str:
    return f"{float(valeur):,.0f}".replace(",", " ")
