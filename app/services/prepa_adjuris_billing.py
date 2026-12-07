"""
app/services/prepa_adjuris_billing.py
======================================
Calcul de la facturation Prép'AdJuris à partir du calendrier des séances.

Module PUR : aucune base de données, aucun appel Stripe. Tout ce qui touche
au monde extérieur vit dans app/services/prepa_adjuris_facturation.py ; ici
on ne fait que des calculs sur des dates, ce qui les rend testables
(tests/test_prepa_adjuris_billing.py).

Règles (cahier des charges) :
  - une séance est due si elle COMMENCE après l'inscription ;
  - la première séance due est payée d'avance à l'inscription (20 €) ;
  - les suivantes sont prélevées à terme échu, le dernier jour de leur mois
    à PREPA_HEURE_PRELEVEMENT (heure de Paris) ;
  - un mois sans séance donne un prélèvement de 0 € ;
  - rien n'est facturé après la fin de la période du cours (date de fin
    saisie dans la console), ou après PREPA_FIN_PROGRAMME pour une matière
    historique ;
  - résiliation par l'élève : effet à la fin du mois au cours duquel
    expire l'engagement (3 mois de date à date), ou du mois en cours s'il a
    déjà expiré ; les mois suivants ne sont plus prélevés.

Correspondance Stripe : chaque mois M devient une phase d'échéancier qui
s'ouvre à la date de prélèvement de M, avec billing_cycle_anchor="phase_start".
Stripe facture une phase À SON OUVERTURE : la phase ouverte le 31 octobre
porte donc les séances d'octobre. C'est exactement ce qui manquait à
l'ancienne version, où la phase ouverte fin septembre portait octobre.
"""

from __future__ import annotations

import calendar
import json
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.core.prepa_adjuris_config import (
    PREPA_ENGAGEMENT_MOIS,
    PREPA_FIN_PROGRAMME,
    PREPA_HEURE_PRELEVEMENT,
    PREPA_MATIERE_NAMES,
    PREPA_PRIX_SEANCE_CENTS,
    PREPA_TZ,
    fin_matiere,
)

TZ = ZoneInfo(PREPA_TZ)

Mois = tuple[int, int]  # (année, mois)

_MOIS_FR = (
    "janvier", "février", "mars", "avril", "mai", "juin", "juillet",
    "août", "septembre", "octobre", "novembre", "décembre",
)
_JOURS_FR = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


# ============================================================
# Mois et dates de prélèvement
# ============================================================

def cle_mois(m: Mois) -> str:
    return f"{m[0]:04d}-{m[1]:02d}"


def parse_mois(cle: str) -> Mois:
    annee, mois = cle.split("-")
    return int(annee), int(mois)


def mois_suivant(m: Mois) -> Mois:
    return (m[0] + 1, 1) if m[1] == 12 else (m[0], m[1] + 1)


def mois_de(dt: datetime) -> Mois:
    """Mois calendaire d'un instant, en heure de Paris : un cours le 31 à
    23 h 30 reste dans son mois, quelle que soit l'heure UTC."""
    local = _aware(dt).astimezone(TZ)
    return local.year, local.month


def fin_programme() -> Mois:
    return parse_mois(PREPA_FIN_PROGRAMME)


def date_prelevement(m: Mois) -> datetime:
    """Dernier jour du mois m à PREPA_HEURE_PRELEVEMENT (Paris), en UTC.
    zoneinfo gère le passage heure d'été / heure d'hiver."""
    heure, minute = (int(x) for x in PREPA_HEURE_PRELEVEMENT.split(":"))
    dernier_jour = calendar.monthrange(m[0], m[1])[1]
    local = datetime(m[0], m[1], dernier_jour, heure, minute, tzinfo=TZ)
    return local.astimezone(timezone.utc)


def premier_mois_facturable(reference: datetime) -> Mois:
    """Premier mois dont le prélèvement n'est pas encore passé à `reference`."""
    m = mois_de(reference)
    if date_prelevement(m) <= _aware(reference):
        m = mois_suivant(m)
    return m


def _aware(dt: datetime) -> datetime:
    """Les dates sans fuseau (SQLite en dev) sont considérées comme UTC."""
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def seances_hebdomadaires(
    jour_semaine: int, heure: str, depuis: datetime, fin: Mois | None = None
) -> list[datetime]:
    """
    Une séance par semaine (lundi = 0), à l'heure de Paris donnée, du jour de
    `depuis` jusqu'à la fin du programme. Sert de calendrier de secours tant
    que l'agenda d'une matière n'est pas saisi.
    """
    from datetime import timedelta

    fin = fin or fin_programme()
    heures, minutes = (int(x) for x in heure.split(":"))
    jour = _aware(depuis).astimezone(TZ).date()
    jour += timedelta(days=(jour_semaine - jour.weekday()) % 7)
    dates = []
    while (jour.year, jour.month) <= fin:
        dates.append(
            datetime(jour.year, jour.month, jour.day, heures, minutes, tzinfo=TZ)
            .astimezone(timezone.utc)
        )
        jour += timedelta(days=7)
    return dates


# ============================================================
# Échéancier d'une matière
# ============================================================

@dataclass
class Echeancier:
    """
    Facturation d'une matière pour un élève.

    mois    : {"2026-10": 3, ...} séances prélevées à la fin de chaque mois,
              dans l'ordre, y compris les mois à 0.
    depuis  : premier mois facturable (sert de borne aux recalculs).
    credits : {"2026-10": 1, ...} séances déjà remboursées (crédit Stripe)
              sur un mois prélevé, après annulation d'un cours.
    seances_suivies : inscription en cours de route (lien de paiement de la
              console) : cours déjà suivis, réglés au paiement à la place des
              frais d'inscription. Il n'y a alors pas de séance prépayée :
              tous les cours postérieurs à l'inscription sont prélevés en fin
              de mois.
    """
    matiere_key: str
    inscrit_le: datetime
    seance_prepayee: datetime | None
    mois: dict[str, int]
    depuis: str
    credits: dict[str, int] = field(default_factory=dict)
    seances_suivies: list[datetime] = field(default_factory=list)

    @property
    def nb_reglees_inscription(self) -> int:
        """Séances réglées au paiement : les cours déjà suivis, sinon la
        prochaine séance (frais d'inscription)."""
        return len(self.seances_suivies) or 1

    @property
    def total_seances(self) -> int:
        return sum(self.mois.values())

    def montant_cents(self, cle: str) -> int:
        return self.mois.get(cle, 0) * PREPA_PRIX_SEANCE_CENTS

    def to_dict(self) -> dict:
        return {
            "matiere_key": self.matiere_key,
            "inscrit_le": _aware(self.inscrit_le).isoformat(),
            "seance_prepayee": (
                _aware(self.seance_prepayee).isoformat() if self.seance_prepayee else None
            ),
            "mois": dict(self.mois),
            "depuis": self.depuis,
            "credits": dict(self.credits),
            "seances_suivies": [_aware(d).isoformat() for d in self.seances_suivies],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Echeancier":
        return cls(
            matiere_key=d["matiere_key"],
            inscrit_le=_parse_dt(d["inscrit_le"]),
            seance_prepayee=_parse_dt(d["seance_prepayee"]) if d.get("seance_prepayee") else None,
            mois={k: int(v) for k, v in (d.get("mois") or {}).items()},
            depuis=d.get("depuis") or next(iter(d.get("mois") or {}), ""),
            credits={k: int(v) for k, v in (d.get("credits") or {}).items()},
            seances_suivies=[_parse_dt(x) for x in (d.get("seances_suivies") or [])],
        )


def _parse_dt(s: str) -> datetime:
    return _aware(datetime.fromisoformat(s.replace("Z", "+00:00")))


def calculer_echeancier(
    matiere_key: str,
    dates_seances: list[datetime],
    inscrit_le: datetime,
    facturable_apres: datetime | None = None,
    fin: Mois | None = None,
    seances_suivies: list[datetime] | None = None,
) -> Echeancier:
    """
    Échéancier d'une matière pour une inscription à `inscrit_le`.

    seances_suivies : inscription en cours de route ; ces cours passés sont
                       réglés au paiement, et aucune séance future n'est
                       prépayée (toutes sont prélevées en fin de mois).

    dates_seances    : début des séances PRÉVUES de la matière (pas les
                       annulées, pas les séances communes).
    facturable_apres : rien n'est prélevé pour un mois dont la date de
                       prélèvement est déjà passée à cet instant. Égal à
                       inscrit_le pour une inscription normale ; « maintenant »
                       pour une inscription antidatée (lien de paiement admin).
    """
    inscrit_le = _aware(inscrit_le)
    reference = max(inscrit_le, _aware(facturable_apres)) if facturable_apres else inscrit_le

    suivies = sorted(_aware(d) for d in (seances_suivies or []))
    a_venir = sorted(_aware(d) for d in dates_seances if _aware(d) > inscrit_le)
    if suivies:
        prepayee, facturables = None, a_venir
    else:
        prepayee = a_venir[0] if a_venir else None
        facturables = a_venir[1:]

    debut = premier_mois_facturable(reference)
    # Fin de la période du cours (console), ou du programme historique.
    fin = fin or fin_matiere(matiere_key)

    mois: dict[str, int] = {}
    m = debut
    while m <= fin:
        mois[cle_mois(m)] = 0
        m = mois_suivant(m)

    for d in facturables:
        k = cle_mois(mois_de(d))
        if k in mois:
            mois[k] += 1

    return Echeancier(
        matiere_key=matiere_key,
        inscrit_le=inscrit_le,
        seance_prepayee=prepayee,
        mois=mois,
        depuis=cle_mois(debut),
        seances_suivies=suivies,
    )


def recalculer(ancien: Echeancier, dates_seances: list[datetime]) -> Echeancier:
    """Même inscription, calendrier à jour : sert après une modification de
    l'agenda. La borne `depuis` est conservée, les crédits aussi."""
    depuis = parse_mois(ancien.depuis) if ancien.depuis else None
    reference = (
        date_prelevement(_mois_precedent(depuis)) if depuis else ancien.inscrit_le
    )
    nouveau = calculer_echeancier(
        ancien.matiere_key, dates_seances, ancien.inscrit_le,
        facturable_apres=max(reference, ancien.inscrit_le),
        fin=parse_mois(max(ancien.mois)) if ancien.mois else None,
        seances_suivies=ancien.seances_suivies,
    )
    nouveau.credits = dict(ancien.credits)
    return nouveau


def _mois_precedent(m: Mois) -> Mois:
    return (m[0] - 1, 12) if m[1] == 1 else (m[0], m[1] - 1)


# ============================================================
# Engagement et résiliation
# ============================================================

def _ajouter_mois(d: date, n: int) -> date:
    """Même jour n mois plus tard, ramené au dernier jour du mois si besoin
    (31 janvier + 1 mois = 28 ou 29 février)."""
    total = d.month - 1 + n
    annee, mois = d.year + total // 12, total % 12 + 1
    return date(annee, mois, min(d.day, calendar.monthrange(annee, mois)[1]))


def fin_engagement(inscrit_le: datetime, engagement_mois: int | None) -> datetime | None:
    """
    Instant où l'engagement expire : minuit (Paris) le jour anniversaire,
    `engagement_mois` mois après l'inscription. Inscrit le 20 octobre pour
    3 mois : engagé jusqu'au 19 janvier inclus, libre le 20 janvier à 0 h.
    None : pas d'engagement.
    """
    if not engagement_mois or engagement_mois <= 0:
        return None
    jour = _aware(inscrit_le).astimezone(TZ).date()
    fin = _ajouter_mois(jour, engagement_mois)
    return datetime.combine(fin, time(0, 0), TZ).astimezone(timezone.utc)


def dernier_jour_engagement(inscrit_le: datetime, engagement_mois: int | None) -> datetime | None:
    """Dernier instant couvert par l'engagement (pour l'affichage : « engagé
    jusqu'au 19 janvier »)."""
    fin = fin_engagement(inscrit_le, engagement_mois)
    return fin - timedelta(seconds=1) if fin else None


def mois_dernier_prelevement(
    inscrit_le: datetime, engagement_mois: int | None, demande_le: datetime
) -> Mois:
    """
    Dernier mois prélevé après une résiliation demandée à `demande_le` : le
    mois au cours duquel tombe la plus tardive de la demande et de la fin de
    l'engagement.

      inscrit le 20 octobre, résilie le 5 novembre → engagé jusqu'au
      19 janvier : janvier est le dernier mois prélevé (31 janvier) ;
      inscrit le 1er octobre, résilie le 5 décembre → engagé jusqu'au
      31 décembre : décembre est le dernier mois prélevé ;
      résilie le 10 février, engagement expiré → février.
    """
    reference = _aware(demande_le)
    fin = fin_engagement(inscrit_le, engagement_mois)
    if fin and fin - timedelta(seconds=1) > reference:
        reference = fin - timedelta(seconds=1)
    return mois_de(reference)


def tronquer(ech: Echeancier, dernier: Mois) -> Echeancier:
    """Même échéancier, sans les mois postérieurs à `dernier`."""
    garde = cle_mois(dernier)
    return Echeancier(
        matiere_key=ech.matiere_key,
        inscrit_le=ech.inscrit_le,
        seance_prepayee=ech.seance_prepayee,
        mois={k: q for k, q in ech.mois.items() if k <= garde},
        depuis=ech.depuis,
        credits={k: q for k, q in ech.credits.items() if k <= garde},
        seances_suivies=list(ech.seances_suivies),
    )


def prolonger(ech: Echeancier, fin: Mois) -> Echeancier:
    """Même échéancier, complété de mois vides jusqu'à `fin` (annulation
    d'une résiliation : le recalcul sur l'agenda remplit ensuite les
    séances)."""
    mois = dict(ech.mois)
    m = mois_suivant(parse_mois(max(mois))) if mois else parse_mois(ech.depuis)
    while m <= fin:
        mois.setdefault(cle_mois(m), 0)
        m = mois_suivant(m)
    return Echeancier(
        matiere_key=ech.matiere_key,
        inscrit_le=ech.inscrit_le,
        seance_prepayee=ech.seance_prepayee,
        mois=mois,
        depuis=ech.depuis,
        credits=dict(ech.credits),
        seances_suivies=list(ech.seances_suivies),
    )


# ============================================================
# Comparaison avant / après une modification de l'agenda
# ============================================================

@dataclass
class Ecart:
    """Différence sur un mois entre l'échéancier stocké et le recalcul."""
    mois: str
    avant: int
    apres: int
    deja_preleve: bool

    @property
    def type(self) -> str:
        if not self.deja_preleve:
            return "ajustement"           # le prélèvement à venir change
        return "credit" if self.apres < self.avant else "non_facture"

    @property
    def delta_cents(self) -> int:
        return (self.apres - self.avant) * PREPA_PRIX_SEANCE_CENTS


def comparer(ancien: Echeancier, nouveau: Echeancier, maintenant: datetime) -> list[Ecart]:
    """
    Écarts mois par mois. Pour un mois déjà prélevé, `avant` tient compte des
    séances déjà remboursées : une annulation n'est créditée qu'une fois.
    """
    maintenant = _aware(maintenant)
    ecarts = []
    for k in sorted(set(ancien.mois) | set(nouveau.mois)):
        preleve = date_prelevement(parse_mois(k)) <= maintenant
        avant = ancien.mois.get(k, 0) - (ancien.credits.get(k, 0) if preleve else 0)
        apres = nouveau.mois.get(k, 0)
        if avant != apres:
            ecarts.append(Ecart(k, avant, apres, preleve))
    return ecarts


def fusionner(ancien: Echeancier, nouveau: Echeancier, maintenant: datetime) -> Echeancier:
    """
    Échéancier à stocker après recalcul : les mois futurs prennent les
    nouvelles quantités ; un mois déjà prélevé garde ce qui a été facturé et
    cumule les séances créditées.
    """
    maintenant = _aware(maintenant)
    resultat = Echeancier(
        matiere_key=ancien.matiere_key,
        inscrit_le=ancien.inscrit_le,
        seance_prepayee=nouveau.seance_prepayee,
        mois=dict(nouveau.mois),
        depuis=ancien.depuis,
        credits=dict(ancien.credits),
        seances_suivies=list(ancien.seances_suivies),
    )
    for ecart in comparer(ancien, nouveau, maintenant):
        if not ecart.deja_preleve:
            continue
        resultat.mois[ecart.mois] = ancien.mois.get(ecart.mois, 0)
        if ecart.type == "credit":
            resultat.credits[ecart.mois] = (
                ancien.credits.get(ecart.mois, 0) + (ecart.avant - ecart.apres)
            )
    # Les mois prélevés sans écart gardent aussi la quantité facturée.
    for k, q in ancien.mois.items():
        if date_prelevement(parse_mois(k)) <= maintenant:
            resultat.mois[k] = q
    return resultat


# ============================================================
# Phases Stripe
# ============================================================

def phases_mensuelles(
    echeanciers: list[Echeancier], prices_recurring: dict[str, str]
) -> list[dict]:
    """
    Une phase par mois facturé, toutes matières de l'abonnement confondues
    (un item par matière, chacun avec sa quantité).

    La phase du mois M s'ouvre à la date de prélèvement de M et se ferme à
    celle de M+1. La dernière couvre donc un mois entier après le dernier
    prélèvement : l'abonnement reste actif (grade conservé) jusqu'à la fin
    du mois suivant, puis s'arrête sans nouvelle facture. Une fin immédiate
    risquerait d'annuler l'abonnement avant que la facture de décembre soit
    encaissée.
    """
    cles = sorted(set().union(*(e.mois.keys() for e in echeanciers))) if echeanciers else []
    phases = []
    for k in cles:
        m = parse_mois(k)
        phases.append({
            "start_date": int(date_prelevement(m).timestamp()),
            "end_date": int(date_prelevement(mois_suivant(m)).timestamp()),
            "items": [
                {"price": prices_recurring[e.matiere_key], "quantity": e.mois.get(k, 0)}
                for e in echeanciers
            ],
            "billing_cycle_anchor": "phase_start",
            "proration_behavior": "none",
        })
    return phases


def fin_abonnement(echeanciers: list[Echeancier]) -> datetime | None:
    """Fin de la dernière phase : date à laquelle l'abonnement s'arrête."""
    cles = sorted(set().union(*(e.mois.keys() for e in echeanciers))) if echeanciers else []
    if not cles:
        return None
    return date_prelevement(mois_suivant(parse_mois(cles[-1])))


# ============================================================
# Devis : plusieurs matières, une inscription
# ============================================================

def prelevements(echeanciers: list[Echeancier]) -> list[dict]:
    """Prélèvements à venir, toutes matières confondues, dans l'ordre."""
    cles = sorted(set().union(*(e.mois.keys() for e in echeanciers))) if echeanciers else []
    lignes = []
    for k in cles:
        m = parse_mois(k)
        detail = {e.matiere_key: e.mois.get(k, 0) for e in echeanciers}
        lignes.append({
            "mois": k,
            "date": date_prelevement(m).isoformat(),
            "seances": sum(detail.values()),
            "montant_cents": sum(detail.values()) * PREPA_PRIX_SEANCE_CENTS,
            "detail": detail,
        })
    return lignes


def devis_vers_metadata(echeanciers: list[Echeancier]) -> str:
    """
    Devis figé dans la metadata de la Checkout Session, pour que le webhook
    applique exactement ce que l'élève a vu. Format compact : une valeur de
    metadata Stripe est limitée à 500 caractères.
      {"d":"2026-10","m":{"L1_x":{"p":"2026-10-08T19:00:00+00:00","q":[3,4,4]}}}
    """
    if not echeanciers:
        return ""
    depuis = echeanciers[0].depuis
    contenu = {
        "d": depuis,
        "m": {
            e.matiere_key: {
                "p": _aware(e.seance_prepayee).isoformat() if e.seance_prepayee else None,
                "q": list(e.mois.values()),
                **({"s": [int(_aware(d).timestamp()) for d in e.seances_suivies]}
                   if e.seances_suivies else {}),
            }
            for e in echeanciers
        },
    }
    return json.dumps(contenu, separators=(",", ":"))


def devis_depuis_metadata(brut: str, inscrit_le: datetime) -> list[Echeancier] | None:
    """Inverse de devis_vers_metadata. None si absent ou illisible."""
    if not brut:
        return None
    try:
        contenu = json.loads(brut)
        depuis = contenu["d"]
        echeanciers = []
        for key, v in contenu["m"].items():
            m = parse_mois(depuis)
            mois = {}
            for q in v["q"]:
                mois[cle_mois(m)] = int(q)
                m = mois_suivant(m)
            echeanciers.append(Echeancier(
                matiere_key=key,
                inscrit_le=_aware(inscrit_le),
                seance_prepayee=_parse_dt(v["p"]) if v.get("p") else None,
                mois=mois,
                depuis=depuis,
                seances_suivies=[
                    datetime.fromtimestamp(int(x), timezone.utc) for x in (v.get("s") or [])
                ],
            ))
        return echeanciers
    except (KeyError, ValueError, TypeError, AttributeError):
        return None


# ============================================================
# Textes (page Stripe, site, console)
# ============================================================

def date_fr(dt: datetime, avec_jour: bool = False, avec_heure: bool = False) -> str:
    local = _aware(dt).astimezone(TZ)
    jour = "1er" if local.day == 1 else str(local.day)
    texte = f"{jour} {_MOIS_FR[local.month - 1]}"
    if avec_jour:
        texte = f"{_JOURS_FR[local.weekday()]} {texte}"
    if avec_heure:
        texte += f" à {local.hour} h {local.minute:02d}" if local.minute else f" à {local.hour} h"
    return texte


def euros(cents: int) -> str:
    return f"{cents // 100} €" if cents % 100 == 0 else f"{cents / 100:.2f} €".replace(".", ",")


def _enumerer(mots: list[str]) -> str:
    return mots[0] if len(mots) == 1 else ", ".join(mots[:-1]) + " et " + mots[-1]


def _seances_facturees(e: Echeancier, dates: list[datetime], mois: str) -> list[datetime] | None:
    """Dates des séances de `e` prélevées pour `mois`, ou None si elles ne
    correspondent pas au nombre de l'échéancier (on n'affiche alors que le
    nombre, jamais une liste fausse)."""
    apres = e.seance_prepayee or e.inscrit_le
    liste = sorted(
        d for d in (_aware(x) for x in dates)
        if d > _aware(apres) and cle_mois(mois_de(d)) == mois
    )
    return liste if len(liste) == e.mois.get(mois, 0) else None


def _texte_compact(echeanciers: list[Echeancier], debut: str) -> str:
    lignes = [
        f"{euros(p['montant_cents'])} le {date_fr(datetime.fromisoformat(p['date']))}"
        for p in prelevements(echeanciers)
    ]
    if not lignes:
        return debut
    return (
        f"{debut} Ensuite, les séances suivantes sont prélevées à la fin de chaque "
        f"mois (20 € la séance) : {_enumerer(lignes)}. Aucun prélèvement après."
    )


STRIPE_TEXTE_MAX = 1200


def _nom(matiere_key: str) -> str:
    return PREPA_MATIERE_NAMES.get(matiere_key, matiere_key)


def _jour_seance(d: datetime) -> str:
    """« Mardi 20 octobre à 21 h »."""
    texte = date_fr(d, avec_jour=True, avec_heure=True)
    return texte[0].upper() + texte[1:]


def total_du_jour_cents(echeanciers: list[Echeancier], inscription_cents: int | None) -> int:
    """Encaissé au paiement : une séance par matière (la prochaine), ou les
    cours déjà suivis pour une inscription en cours de route."""
    if not inscription_cents:
        return 0
    return inscription_cents * sum(e.nb_reglees_inscription for e in echeanciers)


def _seances_txt(dates: list[datetime]) -> str:
    return _enumerer([f"le {date_fr(d, avec_jour=True, avec_heure=True)}" for d in sorted(dates)])


def _reglement_du_jour(
    echeanciers: list[Echeancier], inscription_cents: int | None, gras: bool = False
) -> str:
    """Première phrase du récapitulatif : ce qui est débité ce jour et ce
    que ce montant règle (prochaine séance, ou cours déjà suivis)."""
    b = (lambda s: f"**{s}**") if gras else (lambda s: s)
    plusieurs = len(echeanciers) > 1
    suivis = [e for e in echeanciers if e.seances_suivies]
    normaux = [e for e in echeanciers if not e.seances_suivies]

    def _groupes(liste: list[Echeancier], attr) -> str:
        valeurs = [attr(e) for e in liste]
        if len(liste) == 1 or all(v == valeurs[0] for v in valeurs):
            return (" de chaque matière" if len(liste) > 1 else "") + ", " + valeurs[0]
        return " : " + " ; ".join(f"{_nom(e.matiere_key)}, {v}" for e, v in zip(liste, valeurs))

    morceaux = []
    if suivis:
        morceaux.append("des séances déjà suivies" + _groupes(suivis, lambda e: _seances_txt(e.seances_suivies)))
    prochaines = [e for e in normaux if e.seance_prepayee]
    if prochaines:
        morceaux.append("de la prochaine séance" + _groupes(
            prochaines, lambda e: f"le {date_fr(e.seance_prepayee, avec_jour=True, avec_heure=True)}"))

    if inscription_cents is None:
        texte = b("Aucun montant n'est débité ce jour")
        if suivis:
            texte += " : le règlement " + " et ".join(morceaux) + " a déjà été effectué."
        else:
            texte += " : les frais d'inscription ont déjà été réglés."
        return texte + " Le moyen de paiement est enregistré pour les prélèvements ci-dessous."

    total = total_du_jour_cents(echeanciers, inscription_cents)
    texte = b(f"Montant débité ce jour : {euros(total)}")
    nb = sum(e.nb_reglees_inscription for e in echeanciers)
    if nb > 1:
        detail = f"{euros(inscription_cents)} × {nb} séance{'s' if nb > 1 else ''}"
        if plusieurs and not suivis:
            detail = f"{euros(inscription_cents)} × {len(echeanciers)} matières"
        texte += f" ({detail})"
    if morceaux:
        texte += ", en règlement " + " et ".join(
            ("anticipé " + m) if m.startswith("de la prochaine") else m for m in morceaux
        ) + "."
    else:
        texte += "."
    return texte


def _bloc_inscription(echeanciers: list[Echeancier], inscription_cents: int | None) -> str:
    return _reglement_du_jour(echeanciers, inscription_cents)


def phrase_engagement(engagement_mois: int | None = PREPA_ENGAGEMENT_MOIS) -> str:
    """Conditions de résiliation, telles qu'annoncées avant le paiement."""
    if not engagement_mois or engagement_mois <= 0:
        return (
            "Résiliable à tout moment depuis l'espace personnel, avec effet à la "
            "fin du mois en cours."
        )
    return (
        f"Engagement de {engagement_mois} mois à compter de l'inscription. "
        "Résiliable à tout moment depuis l'espace personnel : la résiliation "
        "prend effet à la fin du mois au cours duquel l'engagement expire, ou "
        "du mois en cours s'il a déjà expiré."
    )


def _bloc_regle(plusieurs: bool) -> str:
    prix = euros(PREPA_PRIX_SEANCE_CENTS)
    return (
        f"Modalités de facturation : chaque séance est facturée {prix}, à raison "
        "d'une séance par semaine" + (" et par matière" if plusieurs else "") + ". "
        "Le montant mensuel varie donc selon le nombre de semaines de cours dans "
        "le mois. Il est prélevé automatiquement sur le moyen de paiement "
        "enregistré, le dernier jour de chaque mois, au titre des séances de ce mois. "
        + phrase_engagement()
    )


def _bloc_mois(echeanciers: list[Echeancier], p: dict, dates: dict[str, list[datetime]]) -> str:
    mois = p["mois"]
    nom = _MOIS_FR[parse_mois(mois)[1] - 1].upper()
    prelev = date_fr(datetime.fromisoformat(p["date"]))
    n = p["seances"]
    if n == 0:
        return f"{nom} : aucune séance, aucun prélèvement."

    plusieurs = len(echeanciers) > 1
    prix = euros(PREPA_PRIX_SEANCE_CENTS)
    listes = [_seances_facturees(e, dates.get(e.matiere_key, []), mois) for e in echeanciers]
    memes = all(x is not None for x in listes) and all(x == listes[0] for x in listes)

    if memes:
        n1 = len(listes[0])
        lignes = [f"{nom} : {n1} séance{'s' if n1 > 1 else ''}"]
        lignes += [f"▪ {_jour_seance(d)}" for d in listes[0]]
        calcul = f"{n1} × {prix}"
        if plusieurs:
            calcul = f"{n1} séance{'s' if n1 > 1 else ''} × {len(echeanciers)} matières × {prix}"
    else:
        lignes = [f"{nom} : {n} séance{'s' if n > 1 else ''}"]
        if all(x is not None for x in listes):
            lignes += [
                f"▪ {_jour_seance(d)} ({_nom(e.matiere_key)})"
                for d, e in sorted(
                    ((d, e) for e, x in zip(echeanciers, listes) for d in x),
                    key=lambda c: c[0],
                )
            ]
        calcul = f"{n} × {prix}"
    lignes.append(f"Total : {calcul} = {euros(p['montant_cents'])}, prélevé le {prelev}.")
    return "\n".join(lignes)


def _bloc_fin(echeanciers: list[Echeancier], inscription_cents: int | None) -> str:
    lignes = prelevements(echeanciers)
    total = sum(p["montant_cents"] for p in lignes)
    texte = f"Montant total des prélèvements à venir : {euros(total)}"
    if inscription_cents:
        texte += f", en sus des {euros(total_du_jour_cents(echeanciers, inscription_cents))} réglés ce jour"
    texte += "."
    if lignes:
        dernier = _MOIS_FR[parse_mois(lignes[-1]["mois"])[1] - 1]
        texte += f" Aucun prélèvement n'interviendra après {dernier}."
    return texte


def blocs_recap(
    echeanciers: list[Echeancier],
    inscription_cents: int | None,
    dates: dict[str, list[datetime]],
) -> list[str]:
    """Paragraphes du récapitulatif détaillé : inscription, règle de calcul,
    un bloc par mois (chaque séance listée, puis le total), total."""
    return (
        [_bloc_inscription(echeanciers, inscription_cents), _bloc_regle(len(echeanciers) > 1)]
        + [_bloc_mois(echeanciers, p, dates) for p in prelevements(echeanciers)]
        + [_bloc_fin(echeanciers, inscription_cents)]
    )


def _debut_compact(echeanciers: list[Echeancier], inscription_cents: int | None) -> str:
    return _reglement_du_jour(echeanciers, inscription_cents)


def texte_recap(
    echeanciers: list[Echeancier],
    inscription_cents: int | None = PREPA_PRIX_SEANCE_CENTS,
    dates: dict[str, list[datetime]] | None = None,
) -> str:
    """
    Explication du paiement (site, console). inscription_cents=None :
    inscription déjà réglée (lien admin).

    dates : séances prévues de chaque matière (agenda). Si elles sont
    fournies, le texte est détaillé : chaque mois liste ses séances une par
    une, puis son total, pour que l'élève comprenne pourquoi un mois coûte
    40 € et un autre 100 €. Sinon, version courte (montant et date de chaque
    prélèvement), limitée à 1 200 caractères.
    """
    if not echeanciers:
        return ""
    if dates is None:
        return _texte_compact(echeanciers, _debut_compact(echeanciers, inscription_cents))[:STRIPE_TEXTE_MAX]
    return "\n\n".join(blocs_recap(echeanciers, inscription_cents, dates))


# ── Version Stripe ──────────────────────────────────────────
# Le texte personnalisé de Checkout ignore les retours à la ligne mais
# accepte le gras Markdown (**…**). Chaque zone est donc un seul paragraphe,
# structuré par des intitulés en gras et des « ▪ » entre les mois.

def _dates_compactes(dates: list[datetime]) -> str:
    """« les mardis 20 et 27 à 21 h », ou « le lundi 5 à 21 h et le mardi
    13 à 20 h » si les jours ou les heures diffèrent (cours déplacé)."""
    locales = [_aware(d).astimezone(TZ) for d in dates]

    def heure(d: datetime) -> str:
        return f"{d.hour} h {d.minute:02d}" if d.minute else f"{d.hour} h"

    def jour(d: datetime) -> str:
        return "1er" if d.day == 1 else str(d.day)

    if len({(d.weekday(), d.hour, d.minute) for d in locales}) == 1:
        nom = _JOURS_FR[locales[0].weekday()]
        if len(locales) == 1:
            return f"le {nom} {jour(locales[0])} à {heure(locales[0])}"
        return f"les {nom}s " + _enumerer([jour(d) for d in locales]) + f" à {heure(locales[0])}"
    return _enumerer([f"le {_JOURS_FR[d.weekday()]} {jour(d)} à {heure(d)}" for d in locales])


def _mois_stripe(echeanciers: list[Echeancier], p: dict, dates: dict[str, list[datetime]]) -> str:
    mois = p["mois"]
    nom = _MOIS_FR[parse_mois(mois)[1] - 1].capitalize()
    n = p["seances"]
    if n == 0:
        return f"▪ **{nom} : 0 €**, aucune séance."
    prelev = date_fr(datetime.fromisoformat(p["date"]))
    prix = euros(PREPA_PRIX_SEANCE_CENTS)
    plusieurs = len(echeanciers) > 1
    listes = [_seances_facturees(e, dates.get(e.matiere_key, []), mois) for e in echeanciers]
    texte = f"▪ **{nom} : {euros(p['montant_cents'])}**, prélevé le {prelev}"
    if all(x is not None for x in listes) and all(x == listes[0] for x in listes):
        n1 = len(listes[0])
        calcul = f"{n1} séance{'s' if n1 > 1 else ''}"
        calcul += f" × {len(echeanciers)} matières" if plusieurs else ""
        return f"{texte} ({calcul} × {prix}) : {_dates_compactes(listes[0])}."
    texte += f" ({n} séance{'s' if n > 1 else ''} × {prix})"
    if all(x is not None for x in listes):
        texte += " : " + " ; ".join(
            f"{_nom(e.matiere_key)} {_dates_compactes(x)}" for e, x in zip(echeanciers, listes) if x
        )
    return texte + "."


def _inscription_stripe(echeanciers: list[Echeancier], inscription_cents: int | None) -> str:
    return _reglement_du_jour(echeanciers, inscription_cents, gras=True)


def textes_stripe(
    echeanciers: list[Echeancier],
    inscription_cents: int | None,
    dates: dict[str, list[datetime]],
) -> dict:
    """
    custom_text de la Checkout Session, 1 200 caractères maximum par zone.

    Au-dessus du bouton (submit) : ce qui est débité ce jour, puis
    l'échéancier, mois par mois, avec les jours de séance et le calcul.
    En dessous (after_submit) : les modalités de facturation et le total.
    Si l'échéancier ne tient pas au-dessus, la fin passe en dessous ; s'il
    ne tient nulle part, version courte.
    """
    plusieurs = len(echeanciers) > 1
    lignes = prelevements(echeanciers)
    mois = [_mois_stripe(echeanciers, p, dates) for p in lignes]
    if mois:
        mois[0] = "**Échéancier des prélèvements :** " + mois[0]

    total = sum(p["montant_cents"] for p in lignes)
    fin = f"**Total des prélèvements à venir : {euros(total)}**"
    if inscription_cents:
        fin += f", en sus des {euros(total_du_jour_cents(echeanciers, inscription_cents))} réglés ce jour"
    fin += "."
    if lignes:
        fin += f" Aucun prélèvement n'interviendra après {_MOIS_FR[parse_mois(lignes[-1]['mois'])[1] - 1]}."
    modalites = (
        f"**Modalités de facturation :** chaque séance est facturée "
        f"{euros(PREPA_PRIX_SEANCE_CENTS)}, à raison d'une séance par semaine"
        + (" et par matière" if plusieurs else "")
        + ". Le montant mensuel varie donc selon le nombre de semaines de cours "
        "dans le mois. Il est prélevé automatiquement sur le moyen de paiement "
        "enregistré, le dernier jour de chaque mois, au titre des séances de ce mois. "
        + phrase_engagement()
    )

    haut = [_inscription_stripe(echeanciers, inscription_cents)]
    bas = [modalites, fin]
    reste = list(mois)
    while reste and len(" ".join(haut + [reste[0]])) <= STRIPE_TEXTE_MAX:
        haut.append(reste.pop(0))
    bas = reste + bas

    submit, after = " ".join(haut), " ".join(bas)
    if len(submit) > STRIPE_TEXTE_MAX or len(after) > STRIPE_TEXTE_MAX:
        # Sans les modalités, puis version courte.
        after = " ".join(reste + [fin])
        if len(after) > STRIPE_TEXTE_MAX:
            compact = _texte_compact(echeanciers, _debut_compact(echeanciers, inscription_cents))
            return {"submit": {"message": compact[:STRIPE_TEXTE_MAX]}}
    return {"submit": {"message": submit}, "after_submit": {"message": after}}
