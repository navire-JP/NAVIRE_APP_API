"""
app/artfa/content.py
====================
Contenu par défaut du site Beta Art (ex-ArtFa) : réglages (sections, textes, images) et
quelques œuvres / articles de démonstration.

Les réglages enregistrés depuis la console d'administration sont fusionnés
par-dessus ces valeurs : une clé ajoutée ici plus tard apparaît donc aussi sur
un site déjà configuré.
"""

from __future__ import annotations

import copy
from typing import Any

FRAMER_IMG = "https://framerusercontent.com/images/"

STONE_KEYS = ("lapis", "turquoise", "cornaline", "soleil")

DEFAULT_SITE: dict[str, Any] = {
    "brand": {
        "name": "Beta Art",
        "tagline": "Peintures énergétiques",
        "logo": FRAMER_IMG + "vT2TwzGOKHspNopQXB8nQ7Myrg.webp",
        "email": "",
        "instagram": "",
    },
    # Ordre et visibilité des sections de l'accueil.
    "sections": [
        {"id": "hero", "label": "Héros", "visible": True},
        {"id": "energies", "label": "Les quatre énergies", "visible": True},
        {"id": "latest", "label": "Dernières œuvres", "visible": True},
        {"id": "approach", "label": "La démarche", "visible": True},
        {"id": "contact", "label": "Demande personnalisée", "visible": True},
        {"id": "blog", "label": "Journal", "visible": True},
    ],
    "hero": {
        "eyebrow": "Peintures énergétiques",
        "title": "Des toiles qui portent une *intention*.",
        "text": (
            "Chaque tableau naît d'une pierre et de l'énergie qu'elle porte : sagesse, apaisement, vitalité ou joie. "
            "Des œuvres à vivre, pas seulement à regarder."
        ),
        "image": "",
        "cta": "Découvrir les œuvres",
    },
    "energies": {
        "title": "Quatre pierres, *quatre énergies*",
        "text": "Le bleu apaise et élève, l'orange anime et réchauffe. Chaque œuvre puise dans l'une d'elles.",
    },
    "latest": {
        "title": "Dernières œuvres",
        "text": "Fraîchement sorties de l'atelier.",
        "count": 6,
    },
    "approach": {
        "title": "Peindre *l'invisible*",
        "text": (
            "Avant de peindre, l'artiste choisit une intention et la pierre qui lui répond. "
            "Le geste suit ensuite le rythme de cette énergie : des boucles amples pour l'apaisement, "
            "des touches vives pour l'élan. Le petit triangle, discret dans chaque toile, est sa signature."
        ),
        "image": "",
        "quote": "Une toile n'est jamais finie : elle continue de vibrer chez celui qui l'accueille.",
    },
    "contact": {
        "title": "Une œuvre, une séance, *un projet* ?",
        "text": "Trois questions pour comprendre ce que vous cherchez. On vous répond sous 48 h.",
    },
    "blog": {
        "title": "Journal de l'atelier",
        "text": "Coulisses, pierres et intentions.",
    },
    # Pierres : texte fixe côté site, image modifiable depuis la console.
    "stones": {
        "lapis": {"image": FRAMER_IMG + "fVA3AfpybYpPtNEfOtC0bDoJMZQ.webp"},
        "turquoise": {"image": FRAMER_IMG + "yfbwb58ZllGUCflA50zUZPkDFQ.webp"},
        "cornaline": {"image": FRAMER_IMG + "CpfjeZwYEFKPSkLvztCCVFwV2t8.webp"},
        "soleil": {"image": FRAMER_IMG + "FvNDfvayoX92rvlODYJnnte6sY.webp"},
    },
}


def merge(base: Any, override: Any) -> Any:
    """Fusion récursive : les dicts se combinent, le reste est remplacé."""
    if isinstance(base, dict) and isinstance(override, dict):
        out = copy.deepcopy(base)
        for k, v in override.items():
            out[k] = merge(base.get(k), v) if k in base else copy.deepcopy(v)
        return out
    return copy.deepcopy(override) if override is not None else copy.deepcopy(base)


def site_with_defaults(saved: dict | None) -> dict:
    site = merge(DEFAULT_SITE, saved or {})
    # Une section ajoutée aux défauts après coup doit apparaître (masquée en fin de liste
    # si l'artiste a déjà réordonné les siennes).
    known = {s.get("id") for s in site.get("sections", [])}
    for s in DEFAULT_SITE["sections"]:
        if s["id"] not in known:
            site["sections"].append(dict(s))
    return site


# Visuel par défaut d'une toile (coup de pinceau à l'encre), tant qu'elle n'a pas de photo.
DEFAULT_ART = "https://framerusercontent.com/images/i0agrUWFb54ny24gag0ziLbQlI.jpg"

# Deux œuvres insérées une seule fois, au premier démarrage, pour que le site
# ne soit pas vide. L'artiste les modifie ou les supprime depuis la console.
DEFAULT_ARTWORKS: list[dict[str, Any]] = [
    {
        "title": "Souffle d'encre",
        "description": "Un seul geste, ample et continu, qui traverse la toile de haut en bas. Une œuvre de clarté, pensée pour un lieu de travail ou d'étude.",
        "energies": ["lapis"],
        "technique": "Encre et acrylique sur toile",
        "dimensions": "100 × 80 cm",
        "year": 2026,
        "price_cents": 120000,
        "status": "disponible",
        "featured": True,
        "position": 2,
        "images": [DEFAULT_ART],
    },
    {
        "title": "Élan",
        "description": "Un mouvement qui monte et se libère. Une énergie d'action, pour une entrée, un atelier, un lieu de passage.",
        "energies": ["cornaline", "soleil"],
        "technique": "Encre et pigments sur toile",
        "dimensions": "70 × 50 cm",
        "year": 2026,
        "price_cents": None,
        "status": "precommande",
        "preorder_note": "Toile en cours, livrable au printemps.",
        "featured": False,
        "position": 1,
        "images": [DEFAULT_ART],
    },
]

DEMO_ARTWORKS: list[dict[str, Any]] = [
    {
        "title": "Souffle d'azur",
        "description": "Grandes boucles de bleu profond, éclats dorés : une toile de clarté mentale, pensée pour un bureau ou un lieu d'étude.",
        "energies": ["lapis"],
        "technique": "Acrylique et feuille d'or sur toile",
        "dimensions": "80 × 80 cm",
        "year": 2026,
        "price_cents": 120000,
        "status": "disponible",
        "featured": True,
    },
    {
        "title": "Rivière calme",
        "description": "Un courant bleu-vert qui ralentit le regard. Pour une chambre, un coin lecture, un lieu de soin.",
        "energies": ["turquoise", "lapis"],
        "technique": "Acrylique sur toile de lin",
        "dimensions": "60 × 90 cm",
        "year": 2026,
        "price_cents": 95000,
        "status": "disponible",
    },
    {
        "title": "Feu tranquille",
        "description": "Orange rougeâtre, matière épaisse, geste ancré. Une énergie d'action qui ne brûle pas.",
        "energies": ["cornaline"],
        "technique": "Huile et pigments sur toile",
        "dimensions": "50 × 70 cm",
        "year": 2026,
        "price_cents": 78000,
        "status": "precommande",
        "preorder_note": "Toile en cours de séchage, disponible en février.",
    },
    {
        "title": "Aube intérieure",
        "description": "La chaleur de la pierre de soleil : une lumière dorée qui monte du bas de la toile.",
        "energies": ["soleil", "cornaline"],
        "technique": "Acrylique, poudre de mica",
        "dimensions": "70 × 100 cm",
        "year": 2025,
        "price_cents": None,
        "status": "vendu",
    },
    {
        "title": "Infini bleu-orange",
        "description": "Le symbole de l'atelier : les deux énergies qui se croisent et s'équilibrent.",
        "energies": ["lapis", "soleil"],
        "technique": "Acrylique sur toile",
        "dimensions": "100 × 50 cm",
        "year": 2026,
        "price_cents": 140000,
        "status": "disponible",
        "featured": True,
    },
    {
        "title": "Murmure turquoise",
        "description": "Petit format, grande douceur. Idéal en cadeau ou en première œuvre.",
        "energies": ["turquoise"],
        "technique": "Aquarelle et encre",
        "dimensions": "30 × 40 cm",
        "year": 2026,
        "price_cents": 32000,
        "status": "disponible",
    },
]

DEMO_POSTS: list[dict[str, Any]] = [
    {
        "title": "Pourquoi une pierre avant chaque toile",
        "excerpt": "Le choix de la pierre fixe l'intention. Couleurs, gestes et format en découlent.",
        "body": (
            "Avant d'ouvrir un tube de peinture, je pose une pierre sur la table.\n\n"
            "Le lapis-lazuli quand la toile doit parler de clarté. La turquoise pour l'apaisement. "
            "La cornaline quand il faut de l'élan, la pierre de soleil pour la joie.\n\n"
            "Ce n'est pas un rituel décoratif : la pierre fixe une intention, et l'intention décide du reste."
        ),
        "energies": ["lapis", "turquoise", "cornaline", "soleil"],
    },
    {
        "title": "Le triangle, ma signature",
        "excerpt": "Vous le trouverez dans chaque tableau, parfois bien caché. Voici pourquoi il est là.",
        "body": (
            "Le triangle est la forme la plus stable qui soit : trois points, un équilibre.\n\n"
            "Je le glisse dans chaque toile comme une signature silencieuse. Le trouver fait partie de la rencontre avec l'œuvre."
        ),
        "energies": ["soleil"],
    },
]
