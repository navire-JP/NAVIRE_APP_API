"""
app/services/mailing_contacts.py
================================
Destinataires « hors catégories » des mails de la console : adresses tapées à
la main, collées depuis un tableur, ou importées d'un fichier (Excel .xlsx,
CSV / TSV, export Google Forms) ou d'un lien Google Sheets partagé.

Tout aboutit à une liste de contacts {email, prenom, nom}, sans doublon.

Détection des colonnes (ligne d'en-tête cherchée dans les 15 premières lignes) :
  - email  : « Adresse e-mail », « Email », « Courriel », « Mail »… ; à défaut,
             la colonne qui contient le plus d'adresses valides ;
  - prénom : « Prénom », « First name »… ;
  - nom    : « Nom », « Nom de famille », « Last name »… ;
  - nom complet : « Nom et prénom », « Nom complet », « Full name »… (découpé :
             le premier mot est le prénom si l'en-tête dit « Prénom Nom », le
             dernier s'il dit « Nom Prénom »).
Sans en-tête reconnu : chaque ligne donne son adresse, et les autres cellules
(ou les mots autour de l'adresse) le prénom puis le nom.
"""

from __future__ import annotations

import base64
import csv
import io
import re
import unicodedata

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+'\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_EMAIL_FULL = re.compile(r"^[A-Za-z0-9._%+'\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_CONTACTS = 5000
FILE_EXTENSIONS = {"xlsx", "xlsm", "csv", "tsv", "txt"}


def _norm(s: str) -> str:
    """Minuscules, sans accents ni ponctuation : « Adresse e-mail » → « adresse e mail »."""
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def valid_email(e: str) -> bool:
    return bool(_EMAIL_FULL.match(e or "")) and len(e) <= 320


def _beau(nom: str) -> str:
    """« JEAN-pierre » tel quel s'il est mixte ; « jean » → « Jean », « DUPONT » → « Dupont »."""
    nom = re.sub(r"\s+", " ", str(nom or "")).strip().strip("\"'<>()[],;")
    if not nom:
        return ""
    if nom.islower() or nom.isupper():
        return "-".join(" ".join(w[:1].upper() + w[1:].lower() for w in p.split(" ")) for p in nom.split("-"))
    return nom


def clean_contacts(items: list[dict]) -> list[dict]:
    """Normalise une liste {email, prenom, nom} : adresse valide, minuscules,
    sans doublon (la première occurrence garde ses noms, complétés au besoin)."""
    out: dict[str, dict] = {}
    for it in items or []:
        e = str((it or {}).get("email") or "").strip().strip("<>\"'").lower()
        if not valid_email(e):
            continue
        p = _beau((it or {}).get("prenom") or "")[:100]
        n = _beau((it or {}).get("nom") or "")[:100]
        if e in out:
            out[e]["prenom"] = out[e]["prenom"] or p
            out[e]["nom"] = out[e]["nom"] or n
        else:
            out[e] = {"email": e, "prenom": p, "nom": n}
    return list(out.values())[:MAX_CONTACTS]


# ------------------------------------------------------------
# Lecture des tableaux
# ------------------------------------------------------------

def _cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def _rows_xlsx(raw: bytes) -> list[list[str]]:
    from openpyxl import load_workbook

    try:
        wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    except Exception:
        raise ValueError("Fichier Excel illisible (enregistrez-le en .xlsx ou en .csv).")
    best: list[list[str]] = []
    best_n = -1
    # Toutes les feuilles : on garde celle qui contient le plus d'adresses.
    for ws in wb.worksheets:
        rows = [[_cell(v) for v in row] for row in ws.iter_rows(values_only=True)]
        n = sum(1 for r in rows for c in r if "@" in c)
        if n > best_n:
            best, best_n = rows, n
    wb.close()
    return best


def _decode(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def _rows_text(text: str) -> list[list[str]]:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    if not text.strip():
        return []
    lignes = [l for l in text.split("\n") if l.strip()]
    echantillon = "\n".join(lignes[:20])
    delim = None
    for d in ("\t", ";", ","):
        # Séparateur présent sur la plupart des lignes de l'échantillon.
        n = sum(1 for l in lignes[:20] if d in l)
        if n and n >= max(1, len(lignes[:20]) * 0.6):
            delim = d
            break
    if delim is None:
        return [[l.strip()] for l in lignes]
    try:
        return [[c.strip() for c in row] for row in csv.reader(io.StringIO("\n".join(lignes)), delimiter=delim)]
    except csv.Error:
        return [[c.strip() for c in l.split(delim)] for l in echantillon.split("\n")]


# ------------------------------------------------------------
# Colonnes
# ------------------------------------------------------------

def _kind(header: str) -> str | None:
    h = _norm(header)
    if not h:
        return None
    mots = set(h.split())
    a_prenom = "prenom" in mots or "prenoms" in mots or "first name" in h or "firstname" in mots or "given name" in h
    # « First name » ne doit pas compter comme un nom : on retire d'abord le prénom.
    h2 = re.sub(r"\b(first ?name|given name|prenoms?)\b", " ", h)
    mots2 = set(h2.split())
    a_nom = (
        bool(mots2 & {"nom", "noms", "surname", "lastname", "name"})
        or "last name" in h2 or "family name" in h2
    )
    if "mail" in h or "courriel" in mots or "e mail" in h:
        # « Adresse e-mail », « Email », « Mail » ; pas « Nom (comme sur le mail) ».
        if not (a_prenom or a_nom) or h.startswith(("adresse", "email", "e mail", "mail", "courriel")):
            return "email"
    if "pseudo" in mots or "utilisateur" in mots or "username" in mots:
        return None
    if a_prenom and a_nom:
        # « Nom et prénom » / « Prénom Nom » : l'ordre de l'en-tête dit comment découper.
        ip = min(h.find(x) for x in ("prenom", "first", "given") if x in h)
        inom = min((m.start() for x in ("nom", "name", "last", "family", "surname")
                    for m in [re.search(rf"\b{x}\b", h2)] if m), default=99)
        if inom < ip:
            return "nom_prenom"
        return "prenom_nom"
    if a_prenom:
        return "prenom"
    if "full name" in h or "nom complet" in h or h in ("name", "noms", "identite", "nom et prenom"):
        return "prenom_nom"
    if a_nom:
        return "nom"
    return None


def _split(full: str, prenom_first: bool) -> tuple[str, str]:
    mots = (full or "").split()
    if not mots:
        return "", ""
    if len(mots) == 1:
        return mots[0], ""
    if prenom_first:
        return mots[0], " ".join(mots[1:])
    return mots[-1], " ".join(mots[:-1])


def _email_in(cell: str) -> str:
    m = EMAIL_RE.search(cell or "")
    return m.group(0) if m else ""


def _from_rows(rows: list[list[str]]) -> tuple[list[dict], dict]:
    rows = [r for r in rows if any(c for c in r)]
    if not rows:
        return [], {"header": False, "ignored": 0}

    # 1. Ligne d'en-tête : celle qui nomme une colonne email (ou prénom / nom)
    # sans contenir elle-même d'adresse.
    header_idx, kinds = None, {}
    for i, row in enumerate(rows[:15]):
        if any(_email_in(c) for c in row):
            continue
        k = {j: _kind(c) for j, c in enumerate(row)}
        k = {j: v for j, v in k.items() if v}
        if "email" in k.values() or (len(set(k.values())) >= 2):
            header_idx, kinds = i, k
            break

    data = rows[header_idx + 1:] if header_idx is not None else rows
    ncols = max(len(r) for r in data) if data else 0

    # 2. Colonne email : celle qui contient le plus d'adresses ; à égalité,
    # celle que l'en-tête nomme (Google Forms : « Adresse e-mail »).
    def score(j: int) -> tuple[int, int]:
        n = sum(1 for r in data if j < len(r) and _email_in(r[j]))
        return (n, 1 if kinds.get(j) == "email" else 0)

    email_col = max(range(ncols), key=score) if ncols else None
    if email_col is None or score(email_col)[0] == 0:
        return [], {"header": header_idx is not None, "ignored": len(data)}

    cols = {v: j for j, v in sorted(kinds.items(), reverse=True) if v != "email"}
    items, ignored = [], 0
    for r in data:
        cell = r[email_col] if email_col < len(r) else ""
        email = _email_in(cell)
        if not email:
            # Ligne sans adresse dans la colonne : une adresse ailleurs ?
            email = next((_email_in(c) for c in r if _email_in(c)), "")
        if not email:
            ignored += 1
            continue
        get = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else ""  # noqa: E731
        prenom, nom = get("prenom"), get("nom")
        if not prenom and not nom:
            if "prenom_nom" in cols:
                prenom, nom = _split(get("prenom_nom"), True)
            elif "nom_prenom" in cols:
                prenom, nom = _split(get("nom_prenom"), False)
        if header_idx is None and not prenom and not nom:
            # Sans en-tête : autres cellules (prénom, nom) ou mots autour de l'adresse.
            autres = [c for j, c in enumerate(r) if j != email_col and c and not _email_in(c)]
            if len(autres) >= 2:
                prenom, nom = autres[0], autres[1]
            elif len(autres) == 1:
                prenom, nom = _split(autres[0], True)
            else:
                reste = re.sub(r"[<>()\[\]\"',;:]", " ", cell.replace(email, " "))
                reste = re.sub(r"\s+", " ", reste).strip()
                prenom, nom = _split(reste, True)
        items.append({"email": email, "prenom": prenom, "nom": nom})
    return items, {"header": header_idx is not None, "ignored": ignored}


# ------------------------------------------------------------
# Entrées
# ------------------------------------------------------------

def parse_file(name: str, content_b64: str) -> tuple[list[dict], dict]:
    ext = (name or "").rsplit(".", 1)[-1].lower() if "." in (name or "") else ""
    if ext == "xls":
        raise ValueError("Ancien format Excel (.xls) : enregistrez le fichier en .xlsx ou en .csv.")
    if ext == "ods":
        raise ValueError("Fichier LibreOffice (.ods) : enregistrez-le en .xlsx ou en .csv.")
    if ext not in FILE_EXTENSIONS:
        raise ValueError("Formats acceptés : .xlsx, .csv, .tsv, .txt (export Google Forms compris).")
    raw_b64 = content_b64 or ""
    if raw_b64.startswith("data:") and "," in raw_b64:
        raw_b64 = raw_b64.split(",", 1)[1]
    try:
        raw = base64.b64decode(raw_b64, validate=True)
    except Exception:
        raise ValueError("Fichier illisible.")
    if not raw:
        raise ValueError("Le fichier est vide.")
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError(f"Fichier trop lourd (maximum {MAX_FILE_BYTES // 1048576} Mo).")
    rows = _rows_xlsx(raw) if ext in ("xlsx", "xlsm") else _rows_text(_decode(raw))
    return _from_rows(rows)


def parse_text(text: str) -> tuple[list[dict], dict]:
    if len(text or "") > 2_000_000:
        raise ValueError("Texte trop long.")
    return _from_rows(_rows_text(text or ""))


_GSHEET = re.compile(r"docs\.google\.com/spreadsheets/d/(?:e/)?([A-Za-z0-9_\-]+)")


def google_sheet_csv_url(url: str) -> str:
    """Lien d'export CSV d'un Google Sheets (onglet du lien s'il est précisé)."""
    m = _GSHEET.search(url or "")
    if not m:
        raise ValueError("Lien Google Sheets non reconnu (docs.google.com/spreadsheets/d/…).")
    gid = re.search(r"[#&?]gid=(\d+)", url)
    if "/spreadsheets/d/e/" in url:
        base = f"https://docs.google.com/spreadsheets/d/e/{m.group(1)}/pub?output=csv"
        return base + (f"&gid={gid.group(1)}" if gid else "")
    return f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export?format=csv" + (
        f"&gid={gid.group(1)}" if gid else ""
    )


def parse_google_sheet(url: str) -> tuple[list[dict], dict]:
    import httpx

    csv_url = google_sheet_csv_url(url)
    try:
        r = httpx.get(csv_url, follow_redirects=True, timeout=20.0)
    except Exception as exc:
        raise ValueError(f"Google Sheets injoignable : {exc}")
    ctype = r.headers.get("content-type", "")
    if r.status_code != 200 or "text/html" in ctype:
        raise ValueError(
            "Feuille non accessible : dans Google Sheets, Partager → Accès général → "
            "« Tous les utilisateurs disposant du lien » (lecteur), ou téléchargez-la "
            "en .xlsx / .csv et importez le fichier."
        )
    if len(r.content) > MAX_FILE_BYTES:
        raise ValueError(f"Feuille trop lourde (maximum {MAX_FILE_BYTES // 1048576} Mo).")
    return _from_rows(_rows_text(_decode(r.content)))
