"""
Catalogue et réglages de départ, posés au premier démarrage seulement.

Les prix sont des prix de départ indicatifs : Maria les remplace depuis la
console (onglet Catalogue). Une fois la table remplie, rien ici n'est relu.
"""

from __future__ import annotations

# (catégorie, nom, description, prix en €, à partir de, unité, sur devis, délai)
CATALOGUE: list[tuple[str, str, str, float | None, bool, str, bool, str]] = [
    ("Chemises & hauts", "Chemise sur cintre", "Lavée, repassée, livrée sur cintre", 3.90, False, "pièce", False, "24 h"),
    ("Chemises & hauts", "Chemise pliée", "Lavée, repassée et pliée sous film", 4.50, False, "pièce", False, "24 h"),
    ("Chemises & hauts", "Polo / T-shirt", "", 4.00, False, "pièce", False, "48 h"),
    ("Chemises & hauts", "Pull / gilet", "Nettoyage à sec, mise en forme", 7.50, False, "pièce", False, "48 h"),
    ("Chemises & hauts", "Chemisier soie", "Traitement délicat", 8.50, False, "pièce", False, "48 h"),

    ("Costumes & tailleurs", "Veste", "", 9.90, False, "pièce", False, "48 h"),
    ("Costumes & tailleurs", "Pantalon", "Pli marqué sur demande", 7.50, False, "pièce", False, "48 h"),
    ("Costumes & tailleurs", "Costume 2 pièces", "Veste + pantalon", 16.90, False, "pièce", False, "48 h"),
    ("Costumes & tailleurs", "Costume 3 pièces", "Veste + pantalon + gilet", 21.90, False, "pièce", False, "48 h"),
    ("Costumes & tailleurs", "Jupe", "", 7.00, False, "pièce", False, "48 h"),
    ("Costumes & tailleurs", "Cravate", "", 5.00, False, "pièce", False, "48 h"),

    ("Robes", "Robe simple", "", 12.00, False, "pièce", False, "48 h"),
    ("Robes", "Robe de soirée", "Selon tissu et ornements", 22.00, True, "pièce", False, "3 jours"),
    ("Robes", "Robe de mariée", "Nettoyage et conditionnement en housse", None, False, "pièce", True, "Sur rendez-vous"),

    ("Manteaux", "Manteau", "Laine, cachemire", 16.00, False, "pièce", False, "3 jours"),
    ("Manteaux", "Doudoune", "Plumes ou synthétique", 19.00, False, "pièce", False, "3 jours"),
    ("Manteaux", "Imperméable / trench", "", 17.00, False, "pièce", False, "3 jours"),
    ("Manteaux", "Cuir & daim", "Nettoyage et nourrissage du cuir", None, False, "pièce", True, "10 jours"),

    ("Linge de maison", "Drap / drap-housse", "", 6.00, False, "pièce", False, "48 h"),
    ("Linge de maison", "Housse de couette", "", 9.50, False, "pièce", False, "48 h"),
    ("Linge de maison", "Couette 1 place", "", 18.00, False, "pièce", False, "4 jours"),
    ("Linge de maison", "Couette 2 places", "", 25.00, False, "pièce", False, "4 jours"),
    ("Linge de maison", "Nappe", "Selon dimensions", 8.00, True, "pièce", False, "48 h"),
    ("Linge de maison", "Rideaux & voilages", "Dépose et repose possibles", None, False, "m²", True, "Sur rendez-vous"),

    ("Repassage", "Repassage seul — chemise", "Vêtement déjà lavé", 2.50, False, "pièce", False, "24 h"),
    ("Repassage", "Linge repassé au kilo", "Lavé, séché, repassé, plié", 6.90, False, "kg", False, "48 h"),

    ("Retouches", "Ourlet pantalon", "", 12.00, False, "pièce", False, "4 jours"),
    ("Retouches", "Changement de fermeture", "", 18.00, True, "pièce", False, "4 jours"),
    ("Retouches", "Retouche sur mesure", "Cintrage, reprise, ajustement", None, False, "pièce", True, "Sur devis"),

    ("Spécial", "Tapis", "Nettoyage en profondeur", None, False, "m²", True, "Sur devis"),
    ("Spécial", "Ameublement & coussins", "", None, False, "pièce", True, "Sur devis"),
]


def _creneaux(*plages: tuple[str, str]) -> list[list[str]]:
    return [list(p) for p in plages]


# Jours : 0 = lundi … 6 = dimanche (datetime.weekday()).
SETTINGS: dict[str, dict] = {
    "boutique": {
        "name": "Pressing Maria",
        "tagline": "Le soin de vos vêtements, à la main, depuis le quartier.",
        "description": (
            "Pressing artisanal : nettoyage à sec, blanchisserie, repassage à la main "
            "et retouches. Chaque pièce est contrôlée, détachée et repassée par Maria et son équipe."
        ),
        "address": "12 rue de l'Exemple, 75000 Paris",
        "phone": "01 23 45 67 89",
        "email": "",
        "maps_url": "",
        "instagram": "",
    },
    "horaires": {
        "0": _creneaux(("08:30", "13:00"), ("14:30", "19:30")),
        "1": _creneaux(("08:30", "13:00"), ("14:30", "19:30")),
        "2": _creneaux(("08:30", "13:00"), ("14:30", "19:30")),
        "3": _creneaux(("08:30", "13:00"), ("14:30", "19:30")),
        "4": _creneaux(("08:30", "13:00"), ("14:30", "19:30")),
        "5": _creneaux(("09:00", "13:00")),
        "6": [],
    },
    "agenda": {
        "slot_minutes": 30,
        # Nombre de rendez-vous acceptés sur un même créneau.
        "capacity": {"depot": 3, "collecte": 1},
        "collecte_enabled": True,
        "collecte_fee_cents": 500,
        "collecte_zone": "Paris et petite couronne",
        "min_notice_minutes": 120,
        "max_days_ahead": 30,
        "closed_dates": [],
        "express_fee_percent": 50,
        # Rendez-vous confirmés automatiquement (sinon : « en attente » jusqu'à la console).
        "auto_confirm": False,
    },
}
