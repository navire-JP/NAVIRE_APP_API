"""
Configuration Proche & Pro — uniquement des variables préfixées PEP_.
Aucun repli sur la configuration NAVIRE ou Kitly.
"""

from __future__ import annotations

import os

# Adresse du site Framer Proche & Pro (liens renvoyés par l'API).
PEP_FRONTEND_URL = os.getenv("PEP_FRONTEND_URL", "https://proche-et-pro.framer.website").rstrip("/")

# Adresse de contact affichée sur le site.
PEP_CONTACT_EMAIL = os.getenv("PEP_CONTACT_EMAIL", "")
