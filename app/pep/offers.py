"""
Les trois formules Proche & Pro (source unique, servie par GET /pep/offers).
Montants en euros TTC : création payée une fois, puis abonnement mensuel.
"""

from __future__ import annotations

OFFERS: list[dict] = [
    {
        "key": "vitrine",
        "name": "Vitrine & Réservation",
        "kicker": "Pour présenter et réserver",
        "pitch": "Pour transformer une recherche locale en visite, appel ou réservation, sans complexité.",
        "setup_eur": 450,
        "monthly_eur": 69,
        "features": [
            "Un site vitrine à votre image",
            "Un parcours de réservation intégré",
            "Contact et demandes de devis",
            "Un espace de gestion autonome",
            "Expérience mobile et socle pour le référencement",
            "Hébergement, maintenance et sauvegardes",
        ],
    },
    {
        "key": "click_collect",
        "name": "Click & Collect",
        "kicker": "Pour commander et retirer",
        "pitch": "Vos clients commandent à leur rythme et récupèrent leurs produits directement en boutique.",
        "setup_eur": 750,
        "monthly_eur": 89,
        "features": [
            "Tout le contenu de Vitrine & Réservation",
            "Un catalogue clair et facile à faire évoluer",
            "Commande et règlement en ligne",
            "Un parcours de retrait en boutique",
            "Le suivi des commandes centralisé",
            "Les e-mails clients automatisés",
        ],
    },
    {
        "key": "ecommerce",
        "name": "E-commerce",
        "kicker": "Pour développer vos ventes",
        "pitch": "Une boutique complète pour élargir votre clientèle au-delà de votre quartier.",
        "setup_eur": 1650,
        "monthly_eur": 99,
        "features": [
            "Une boutique en ligne à votre image",
            "Le règlement en ligne sécurisé",
            "Les parcours de livraison et de retrait",
            "La gestion des produits et des stocks",
            "Les espaces clients",
            "Les e-mails de suivi de commande",
        ],
    },
]

INCLUDED_IN_SUBSCRIPTION: list[str] = [
    "Nom de domaine",
    "Hébergement web",
    "Suivi technique et protection",
    "Copies de sécurité",
    "Conseil et accompagnement",
]
