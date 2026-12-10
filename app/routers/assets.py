from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.core.default_avatars import DEFAULT_AVATAR_FILES
from app.core.lib_cover import DEFAULT_LIB_IMAGE_FILE


router = APIRouter(prefix="/assets", tags=["assets"])

# Dossier assets/ à la racine du dépôt (app/routers/assets.py → ../../assets).
ASSETS_DIR = Path(__file__).resolve().parents[2] / "assets"

# Liste blanche des images de marque NAVIRE, et rien d'autre.
# Le dossier assets/ contient aussi des documents (assets/DOCS), des photos de
# profil et les visuels MEOLES — rien de tout cela ne doit être joignable par
# cette route. Le nom exposé est stable : les templates d'email pointent
# dessus, ils ne doivent pas casser si le fichier source est renommé.
BRAND_FILES: dict[str, str] = {
    "logo-navire.png": "LOGO SEUL (3).png",   # logo NAVIRE, blanc sur transparent
    "logo-navire-app.png": "logoNAVIRE.png",   # icône d'app (carré arrondi blanc), interface NAVIRE AI
    # Même icône en noir (128 px), pour les boutons blancs (sélecteur de rubrique de la Veille sur téléphone).
    "logo-navire-app-noir.png": "logoNAVIRE-noir.png",
    # Visuels des trois accès de l'accueil (embeds/home.html), recadrés en
    # 256 px depuis « NAVIRE_<Cours|Fichiers|Veille>_embed asset.png ».
    "home-veilles.png": "home-veilles.png",
    "home-cours.png": "home-cours.png",
    "home-fichiers.png": "home-fichiers.png",
    # Visuel de l'agenda de l'accueil (embeds/home.html), recadré en 256 px
    # depuis « NAVIRE_Agenda_embed asset.png ».
    "home-agenda.png": "home-agenda.png",
    # Visuels des éléments de l'onglet Fichiers (embeds/fichiers.html) :
    # PDF et copies (cristal), actus enregistrées (diamant), recadrés en 256 px
    # depuis « NAVIRE_<Cristal|Diamant>_embed asset.png ». Dossiers et cours
    # Lib reprennent home-fichiers / home-cours.
    "files-cristal.png": "files-cristal.png",
    "files-diamant.png": "files-diamant.png",
    # Visuels des statistiques du profil (embeds/profil.html), recadrés en
    # 256 px : rang (trophée), réussite QCM (cible), deep work (orbe).
    # Documents reprend home-fichiers.
    "profil-rang.png": "profil-rang.png",
    "profil-qcm.png": "profil-qcm.png",
    "profil-deepwork.png": "profil-deepwork.png",
    # Icône des articles (format publié par les doctorants et l'équipe), 256 px
    # sur fond transparent, depuis « NAVIRE_Articles_icon (source).png ».
    "NAVIRE_Articles_icon.png": "NAVIRE_Articles_icon.png",
    # Médaille « Encadrement certifié » (Prép'AdJuris, embeds/subscribe.html),
    # 256 px carré sur fond transparent, depuis
    # « NAVIRE_Certification_icon (source).png ».
    "certification.png": "certification.png",
    # Captures de l'embed fonctionnalités de la page d'accueil
    # (embeds/landing_features.html), dans assets/screens/. Fichier absent :
    # 404, l'embed affiche alors un visuel provisoire.
    "screen-lib.png": "screens/screen-lib.png",
    "screen-lib-lecture.png": "screens/screen-lib-lecture.png",
    "screen-fichiers.png": "screens/screen-fichiers.png",
    "screen-actus.png": "screens/screen-actus.png",
    "screen-articles.png": "screens/screen-articles.png",
    "screen-prepa.png": "screens/screen-prepa.png",
    "screen-copie.png": "screens/screen-copie.png",
    "screen-classement.png": "screens/screen-classement.png",
    # Logo typo MEOLES blanc sur transparent, 720 px, pour le header du site
    # Carrd (embeds/meoles/01-header.html), depuis « meolestypoblanc (1).png ».
    "logo-meoles.png": "meoles-logo.png",
    # Image par défaut des documents Lib importés depuis la console
    # (app/core/lib_cover.py) : livre blanc sur fond noir, 499 px carré.
    DEFAULT_LIB_IMAGE_FILE: DEFAULT_LIB_IMAGE_FILE,
    # Avatars prédéfinis attribués au hasard à la création d'un compte
    # (app/core/default_avatars.py), 512 px carré.
    **DEFAULT_AVATAR_FILES,
}

# Une semaine : ces fichiers ne changent qu'à un changement d'identité visuelle,
# et les clients mail rechargent l'image à chaque ouverture sinon.
CACHE_CONTROL = "public, max-age=604800, immutable"


@router.get("/{name}")
def get_brand_asset(name: str):
    """
    Sert une image de marque NAVIRE sous un nom stable et sans authentification.

    Sert notamment le logo affiché en en-tête de tous les emails : un client
    mail télécharge l'image sans jeton, elle doit donc rester publique.
    """
    source = BRAND_FILES.get(name)
    if not source:
        raise HTTPException(status_code=404, detail="Asset introuvable.")

    path = ASSETS_DIR / source
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Fichier absent du serveur.")

    return FileResponse(
        path,
        media_type="image/jpeg" if source.lower().endswith((".jpg", ".jpeg")) else "image/png",
        headers={"Cache-Control": CACHE_CONTROL},
    )
