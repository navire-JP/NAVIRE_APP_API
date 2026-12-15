"""
app/core/prepa_adjuris_config.py
=================================
Données statiques de l'offre « Cours particuliers » (droit, économie…,
anciennement Prép'AdJuris ; le code garde le préfixe adjuris) : matières (3 par niveau de
licence + Distribution en M1), 2 Prices Stripe par matière (recurring +
one_time) et réglages de la facturation.

Règles de facturation (cahier des charges) :
  - L'inscription paie 20 € par matière : c'est le paiement d'avance de la
    PROCHAINE séance de la matière, pas un essai gratuit.
  - Seules les séances qui commencent après l'inscription sont dues.
  - Le reste est prélevé à terme échu, le dernier jour de chaque mois à
    PREPA_HEURE_PRELEVEMENT (heure de Paris) : 20 € × séances du mois.
  - Le calendrier des séances (table prepa_adjuris_seances) est la seule
    source du calcul. Voir app/services/prepa_adjuris_billing.py.
"""

from __future__ import annotations

import os
from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

# ── Facturation ───────────────────────────────────────────────
PREPA_TZ = "Europe/Paris"

# Prix d'une séance, en centimes. Doit correspondre aux Prices Stripe
# (recurring et one_time) de chaque matière.
PREPA_PRIX_SEANCE_CENTS = 2000

# Heure du prélèvement mensuel, le dernier jour du mois, heure de Paris.
# Le dernier cours d'une journée se termine au plus tard à 23 h : tout cours
# du dernier jour est donc passé au moment du prélèvement.
PREPA_HEURE_PRELEVEMENT = os.getenv("PREPA_ADJURIS_HEURE_PRELEVEMENT", "23:30")

# Dernier mois facturé (AAAA-MM). Plus aucun prélèvement ensuite.
PREPA_FIN_PROGRAMME = os.getenv("PREPA_ADJURIS_FIN_PROGRAMME", "2026-12")

# Impayé : délai de grâce avant retrait du grade et des rôles Discord, et
# jour de la relance par email (« accès retiré dans 2 jours »).
PREPA_DELAI_IMPAYE_JOURS = 7
PREPA_RELANCE_IMPAYE_JOURS = 5

# Engagement minimal, en mois, à compter de l'inscription (CGV art. 9.4).
# L'élève peut résilier à tout moment depuis ses paramètres : la résiliation
# prend effet à la fin du mois au cours duquel l'engagement expire (ou du
# mois en cours, s'il a déjà expiré). La durée est figée sur l'inscription au
# moment du paiement (metadata du Checkout) : changer cette valeur ne touche
# pas les élèves déjà inscrits, et ceux inscrits avant l'engagement n'en ont
# aucun. 0 = sans engagement pour les nouvelles inscriptions.
PREPA_ENGAGEMENT_MOIS = int(os.getenv("PREPA_ADJURIS_ENGAGEMENT_MOIS", "3"))

# ── Extras (cours prolongé, lancé depuis Discord) ─────────────
# Un cours dure une heure. Au-delà, il entre en extra ; une fois l'extra
# dépassé de PREPA_EXTRA_SEUIL_MINUTES, le professeur peut l'ajouter : le
# cours compte alors PREPA_EXTRA_DUREE_COMPTEE minutes et chaque étudiant
# resté est facturé PREPA_EXTRA_PRIX_CENTS, ajouté au prélèvement du mois.
PREPA_COURS_DUREE_MINUTES = 60
PREPA_EXTRA_SEUIL_MINUTES = 10
PREPA_EXTRA_DUREE_COMPTEE = 90
PREPA_EXTRA_PRIX_CENTS = int(os.getenv("PREPA_ADJURIS_EXTRA_PRIX_CENTS", "1000"))
# Un cours que le professeur n'a pas terminé est clos automatiquement.
PREPA_COURS_CLOTURE_AUTO_HEURES = 4

# ── Présence (salon vocal du groupe, app/services/presences.py) ──
# Présent dès PREPA_PRESENCE_MIN_MINUTES dans le vocal pendant le cours. Le
# professeur corrige pendant PREPA_PRESENCE_CORRECTION_HEURES après la fin du
# cours ; ensuite, seule la console.
PREPA_PRESENCE_MIN_MINUTES = int(os.getenv("PREPA_PRESENCE_MIN_MINUTES", "5"))
PREPA_PRESENCE_CORRECTION_HEURES = int(os.getenv("PREPA_PRESENCE_CORRECTION_HEURES", "48"))

# ── Niveaux et créneaux ───────────────────────────────────────
PREPA_NIVEAUX: tuple[str, ...] = ("L1", "L2", "L3", "M1", "M2")

# Créneau habituel par niveau : (jour de la semaine, heure de Paris, durée en
# minutes). Lundi = 0 … dimanche = 6. Sert à pré-remplir la création de séries
# dans l'agenda de la console ; la facturation, elle, ne lit que les séances
# réellement saisies.
PREPA_CRENEAUX: dict[str, tuple[int, str, int]] = {
    "L1": (3, "21:00", 60),   # jeudi
    "L2": (0, "21:00", 60),   # lundi
    "L3": (1, "21:00", 60),   # mardi
    "M1": (5, "09:00", 60),   # samedi matin
    "M2": (5, "11:00", 60),   # samedi fin de matinée
}

# ── Disciplines (offre « Cours particuliers ») ────────────────
# L'offre s'appelle « Cours particuliers » sur le site (anciennement
# Prép'AdJuris) et couvre plusieurs disciplines. Chaque cours de la console
# appartient à une discipline ; le formulaire du site fait choisir la
# discipline, puis le niveau et les matières de cette discipline. Ajouter une
# discipline = une ligne ici (clé courte, figée : elle est stockée sur les
# cours). Les matières historiques ci-dessous sont en droit.
PREPA_OFFRE_NOM = "Cours particuliers"

PREPA_DISCIPLINES: dict[str, dict[str, str]] = {
    "droit": {
        "nom": "Droit",
        "court": "Droit",
        "de": "de droit",
        "encadrement": "Cours animés par des chargés de TD ou des professionnels du droit en exercice",
        "intervenants": "Chargés de TD et professionnels du droit en exercice",
    },
    "eco": {
        "nom": "Économie",
        "court": "Éco",
        "de": "d'économie",
        "encadrement": "Cours animés par des chargés de TD en économie ou des économistes en exercice",
        "intervenants": "Chargés de TD en économie et économistes en exercice",
    },
}
PREPA_DISCIPLINE_DEFAUT = "droit"

# Matières proposées dans la console à la création d'un cours (suggestions :
# le nom reste libre). Par discipline, puis par niveau.
PREPA_MATIERES_SUGGEREES: dict[str, dict[str, list[str]]] = {
    "droit": {
        "L1": ["Droit constitutionnel", "Droit civil : les personnes et la famille", "Introduction historique au droit"],
        "L2": ["Droit administratif", "Droit des obligations", "Droit pénal"],
        "L3": ["Droit des sociétés", "Droit des contrats spéciaux", "Procédure civile"],
        "M1": ["Droit de la distribution", "Contentieux administratif", "Droit fiscal des affaires"],
        "M2": ["Préparation au grand oral (CRFPA)", "Note de synthèse"],
    },
    "eco": {
        "L1": ["Microéconomie", "Macroéconomie", "Mathématiques pour l'économie"],
        "L2": ["Statistiques et probabilités", "Microéconomie intermédiaire", "Macroéconomie : croissance et cycles"],
        "L3": ["Économétrie", "Économie monétaire et financière", "Économie internationale"],
        "M1": ["Économétrie appliquée", "Théorie des jeux", "Économie industrielle"],
        "M2": ["Économie publique et politiques économiques", "Finance d'entreprise"],
    },
}


def discipline_valide(d: str | None) -> str | None:
    d = (d or "").strip().lower()
    return d if d in PREPA_DISCIPLINES else None


def discipline_nom(d: str | None) -> str:
    return PREPA_DISCIPLINES.get(d or PREPA_DISCIPLINE_DEFAUT, {}).get("nom") or (d or "")


# ── Prices Stripe ─────────────────────────────────────────────
PREPA_PRICES: dict[str, dict[str, str]] = {
    "L1_droit_constit": {
        "recurring": "price_1U0Mp3LeRHpDiZMsi6n48xTM",
        "one_time":  "price_1U0Mp3LeRHpDiZMsCVz5Rj2T",
    },
    "L1_intro_au_droit": {
        "recurring": "price_1U0MyOLeRHpDiZMsJ8967YAZ",
        "one_time":  "price_1U0MyfLeRHpDiZMsAJbHyzV8",
    },
    "L1_droit_ijae": {
        "recurring": "price_1U0Mz5LeRHpDiZMsablXi4pC",
        "one_time":  "price_1U0MzJLeRHpDiZMstogG0SMW",
    },
    "L2_droit_administratif": {
        "recurring": "price_1U0N1lLeRHpDiZMs1V5cJxC8",
        "one_time":  "price_1U0N23LeRHpDiZMssP039IN9",
    },
    "L2_droit_des_obligations": {
        "recurring": "price_1U0N3HLeRHpDiZMsryAnyXex",
        "one_time":  "price_1U0N3ULeRHpDiZMsc6E0xhBZ",
    },
    "L2_droit_penal": {
        "recurring": "price_1U0N4VLeRHpDiZMsg22wZPbD",
        "one_time":  "price_1U0N4mLeRHpDiZMszPw0VeHO",
    },
    "L3_droit_des_societes": {
        "recurring": "price_1U0N79LeRHpDiZMsrQUJ8LDt",
        "one_time":  "price_1U0N7OLeRHpDiZMskqnMLeA0",
    },
    "L3_droit_des_suretes": {
        "recurring": "price_1U0N9TLeRHpDiZMsYEPXS7uj",
        "one_time":  "price_1U0N9hLeRHpDiZMsZMoeTN6S",
    },
    "L3_droit_des_contrats_speciaux": {
        "recurring": "price_1U0NAVLeRHpDiZMssxngPXGN",
        "one_time":  "price_1U0NAnLeRHpDiZMsvoglijia",
    },
    # M1 — Prices à créer dans le dashboard Stripe (produit « Prép'AdJuris -
    # M1 DISTRIBUTION by NAVIRE », 20 € mensuel + 20 € one_time), puis à
    # renseigner ici ou par variable d'environnement. Tant qu'ils sont vides,
    # le paiement de cette matière est refusé avec un message explicite.
    "M1_distribution": {
        "recurring": os.getenv("STRIPE_PRICE_ADJURIS_M1_DISTRIBUTION_RECURRING", ""),
        "one_time":  os.getenv("STRIPE_PRICE_ADJURIS_M1_DISTRIBUTION_ONE_TIME", ""),
    },
}

# Libellés d'affichage (emails, export CSV, formulaire public). Séparé des
# clés techniques : celles-ci sont figées côté Stripe et ne doivent pas bouger.
PREPA_MATIERE_NAMES: dict[str, str] = {
    "L1_droit_constit":               "Droit constitutionnel",
    "L1_intro_au_droit":              "Introduction au droit",
    "L1_droit_ijae":                  "Droit IJAE",
    "L2_droit_administratif":         "Droit administratif",
    "L2_droit_des_obligations":       "Droit des obligations",
    "L2_droit_penal":                 "Droit pénal",
    "L3_droit_des_societes":          "Droit des sociétés",
    "L3_droit_des_suretes":           "Droit des sûretés",
    "L3_droit_des_contrats_speciaux": "Droit des contrats spéciaux",
    "M1_distribution":                "Distribution",
}


def matiere_niveau(matiere_key: str) -> str:
    """Niveau porté par la clé, ex: 'L1_droit_constit' -> 'L1'."""
    return matiere_key.partition("_")[0]


def matiere_label(matiere_key: str) -> str:
    """Libellé lisible, ex: 'L1_droit_constit' -> 'L1 – Droit constitutionnel'."""
    niveau, _, rest = matiere_key.partition("_")
    nom = PREPA_MATIERE_NAMES.get(matiere_key) or rest.replace("_", " ").capitalize()
    return f"{niveau} – {nom}"


def matieres_du_niveau(niveau: str) -> list[str]:
    """Clés des matières d'un niveau, dans l'ordre de la config."""
    return [k for k in PREPA_PRICES if matiere_niveau(k) == niveau]


def prices_configures(matiere_key: str) -> bool:
    """Les deux Prices Stripe de la matière sont-ils renseignés ?"""
    p = PREPA_PRICES.get(matiere_key) or {}
    return bool(p.get("recurring")) and bool(p.get("one_time"))


# ============================================================
# Catalogue des cours (console → table prepa_adjuris_matieres)
# ============================================================
# Les matières ci-dessus sont les matières « historiques » (programme
# 2026, facturé jusqu'à PREPA_FIN_PROGRAMME). Les cours créés depuis la
# console (onglet AdJuris → Cours) vivent dans la table
# prepa_adjuris_matieres et sont fusionnés ici au démarrage, puis à chaque
# modification et toutes les minutes (app/services/prepa_adjuris_catalogue.py).
#
# La fusion se fait EN PLACE dans PREPA_PRICES, PREPA_MATIERE_NAMES et
# PREPA_MATIERES_META : tous les modules qui ont importé ces dictionnaires
# voient donc les nouveaux cours sans rien changer chez eux.
#
# PREPA_MATIERES_META[key] :
#   semestre     "S1" | "S2" | None
#   annee        "2026-2027" | None (année universitaire)
#   date_debut   date | None   (première journée de la période, Paris)
#   date_fin     date | None   (dernière journée ; borne la facturation)
#   ouvert       bool          (proposé dans l'offre, inscriptions acceptées)
#   creneau      (jour, "HH:MM", durée) | None  (créneau habituel du cours)
#   stripe_product_id  str | None
#   origine      "config" | "console"
#   ordre        int
#   discipline   "droit" | "eco" | … (PREPA_DISCIPLINES)

_STATIQUES_PRICES = {k: dict(v) for k, v in PREPA_PRICES.items()}
_STATIQUES_NAMES = dict(PREPA_MATIERE_NAMES)

PREPA_MATIERES_META: dict[str, dict] = {}


def _meta_statique(key: str, ordre: int) -> dict:
    return {
        "semestre": None, "annee": None, "date_debut": None, "date_fin": None,
        "ouvert": True, "creneau": None, "stripe_product_id": None,
        "origine": "config", "ordre": ordre, "description": "",
        "discipline": PREPA_DISCIPLINE_DEFAUT,
    }


for _i, _k in enumerate(_STATIQUES_PRICES):
    PREPA_MATIERES_META[_k] = _meta_statique(_k, _i)


def appliquer_catalogue(lignes: list[dict]) -> None:
    """
    Fusionne les cours de la console dans les dictionnaires du module.
    `lignes` : un dict par ligne de prepa_adjuris_matieres (voir
    PrepaAdjurisMatiere.vers_registre). Une ligne dont la clé est une matière
    historique la surcharge (période, ouverture, nom), sans perdre ses Prices.
    """
    prices = {k: dict(v) for k, v in _STATIQUES_PRICES.items()}
    names = dict(_STATIQUES_NAMES)
    meta = {k: _meta_statique(k, i) for i, k in enumerate(_STATIQUES_PRICES)}

    for i, l in enumerate(lignes):
        key = l["key"]
        base_p = prices.get(key, {"recurring": "", "one_time": ""})
        prices[key] = {
            "recurring": l.get("price_recurring") or base_p.get("recurring", ""),
            "one_time": l.get("price_one_time") or base_p.get("one_time", ""),
        }
        if l.get("nom"):
            names[key] = l["nom"]
        m = meta.get(key) or _meta_statique(key, 0)
        m.update({
            "semestre": l.get("semestre") or None,
            "annee": l.get("annee") or None,
            "date_debut": l.get("date_debut"),
            "date_fin": l.get("date_fin"),
            "ouvert": bool(l.get("ouvert", True)),
            "creneau": l.get("creneau"),
            "stripe_product_id": l.get("stripe_product_id") or None,
            "origine": "config" if key in _STATIQUES_PRICES else "console",
            "ordre": 1000 + int(l.get("ordre") or 0) * 10 + i if key not in _STATIQUES_PRICES else m["ordre"],
            "description": l.get("description") or "",
            "discipline": discipline_valide(l.get("discipline")) or PREPA_DISCIPLINE_DEFAUT,
        })
        meta[key] = m

    # Remplacement en place, dans l'ordre d'affichage.
    ordre = sorted(prices, key=lambda k: (meta[k]["ordre"], k))
    PREPA_PRICES.clear()
    PREPA_PRICES.update({k: prices[k] for k in ordre})
    PREPA_MATIERE_NAMES.clear()
    PREPA_MATIERE_NAMES.update(names)
    PREPA_MATIERES_META.clear()
    PREPA_MATIERES_META.update({k: meta[k] for k in ordre})


def meta_matiere(matiere_key: str) -> dict:
    return PREPA_MATIERES_META.get(matiere_key) or _meta_statique(matiere_key, 0)


def matiere_discipline(matiere_key: str) -> str:
    """Discipline du cours (« droit » pour les matières historiques)."""
    return meta_matiere(matiere_key).get("discipline") or PREPA_DISCIPLINE_DEFAUT


def _fin_programme_mois() -> tuple[int, int]:
    a, m = PREPA_FIN_PROGRAMME.split("-")
    return int(a), int(m)


def fin_matiere(matiere_key: str) -> tuple[int, int]:
    """Dernier mois facturé de la matière : mois de sa date de fin, ou
    PREPA_FIN_PROGRAMME pour une matière historique sans période."""
    fin = meta_matiere(matiere_key).get("date_fin")
    return (fin.year, fin.month) if fin else _fin_programme_mois()


_TZ = ZoneInfo(PREPA_TZ)


def bornes_matiere(matiere_key: str) -> tuple[datetime | None, datetime | None]:
    """Période du cours en instants UTC : du début du premier jour au
    dernier instant du dernier jour (heure de Paris). None = pas de borne."""
    m = meta_matiere(matiere_key)
    debut = (
        datetime.combine(m["date_debut"], time(0, 0), _TZ).astimezone(timezone.utc)
        if m.get("date_debut") else None
    )
    fin = (
        datetime.combine(m["date_fin"], time(23, 59, 59), _TZ).astimezone(timezone.utc)
        if m.get("date_fin") else None
    )
    return debut, fin


def dans_periode(matiere_key: str, dt: datetime) -> bool:
    debut, fin = bornes_matiere(matiere_key)
    dt = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    return (debut is None or dt >= debut) and (fin is None or dt <= fin)


def matiere_terminee(matiere_key: str, maintenant: datetime | None = None) -> bool:
    """Période passée (ou programme historique terminé)."""
    maintenant = maintenant or datetime.now(timezone.utc)
    _debut, fin = bornes_matiere(matiere_key)
    if fin is not None:
        return maintenant > fin
    a, mo = fin_matiere(matiere_key)
    return (maintenant.astimezone(_TZ).year, maintenant.astimezone(_TZ).month) > (a, mo)


def matiere_ouverte(matiere_key: str, maintenant: datetime | None = None) -> bool:
    """Proposée dans l'offre : connue, ouverte dans la console, période pas
    terminée, Prices Stripe prêts."""
    if matiere_key not in PREPA_PRICES:
        return False
    return (
        bool(meta_matiere(matiere_key).get("ouvert", True))
        and not matiere_terminee(matiere_key, maintenant)
        and prices_configures(matiere_key)
    )


def creneau_matiere(matiere_key: str) -> tuple[int, str, int] | None:
    """Créneau habituel du cours, sinon celui de son niveau."""
    c = meta_matiere(matiere_key).get("creneau")
    if c:
        return tuple(c)  # type: ignore[return-value]
    return PREPA_CRENEAUX.get(matiere_niveau(matiere_key))


_MOIS_COURTS = ("janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.",
                "août", "sept.", "oct.", "nov.", "déc.")


def periode_txt(matiere_key: str) -> str:
    """« S2 2026-2027 · du 2 févr. au 30 mai 2027 » (vide si aucune info)."""
    m = meta_matiere(matiere_key)
    morceaux = []
    tete = " ".join(x for x in (m.get("semestre"), m.get("annee")) if x)
    if tete:
        morceaux.append(tete)
    d, f = m.get("date_debut"), m.get("date_fin")

    def _j(x: date, annee: bool) -> str:
        j = "1er" if x.day == 1 else str(x.day)
        return f"{j} {_MOIS_COURTS[x.month - 1]}" + (f" {x.year}" if annee else "")

    if d and f:
        morceaux.append(f"du {_j(d, d.year != f.year)} au {_j(f, True)}")
    elif f:
        morceaux.append(f"jusqu'au {_j(f, True)}")
    elif d:
        morceaux.append(f"à partir du {_j(d, True)}")
    elif m.get("origine") == "config":
        # Matière historique : facturée jusqu'à la fin de PREPA_FIN_PROGRAMME.
        import calendar
        a, mo = _fin_programme_mois()
        morceaux.append(f"jusqu'au {_j(date(a, mo, calendar.monthrange(a, mo)[1]), True)}")
    return " · ".join(morceaux)
