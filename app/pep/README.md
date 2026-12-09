# PEP — Proche & Pro

Studio web des commerces de proximité (boulangeries, pressings, TPE/PME) : trois formules de création de site.
Module **isolé** dans l'API NAVIRE, distinct de NAVIRE et de Kitly (`app/kitly/`).

| Élément | Valeur |
|---|---|
| Préfixe des routes | `/pep` |
| Configuration | variables `PEP_*` uniquement (`app/pep/config.py`) |
| Statiques | `app/pep/static/`, servis par `GET /pep/static/<nom>` |
| Embeds Framer | `embeds/pep/` (un fichier HTML par section de la landing) |
| Header / footer Framer | `embeds/pep/framer/PEP_Header.tsx` (copie adaptée du header Kitly) |

## Routes

- `GET /pep/health` : santé du module.
- `GET /pep/offers` : les trois formules (Vitrine & Réservation 450 € + 69 €/mois, Click & Collect 750 € + 89 €/mois, E-commerce 1 650 € + 99 €/mois) et ce que comprend l'abonnement.
- `GET /pep/static/hero-home.webp` : image du hero (la même que Kitly).

## Variables d'environnement

- `PEP_FRONTEND_URL` (défaut `https://proche-et-pro.framer.website`)
- `PEP_CONTACT_EMAIL` (facultatif)

## CORS

Les routes `/pep/*` passent par la liste `CORS_ORIGINS` de NAVIRE (branche par défaut de `SplitCORSMiddleware`).
Les embeds actuels ne font que charger l'image du hero (pas d'appel `fetch`), donc rien à configurer pour l'instant.
Si un embed appelle un jour `/pep/offers` depuis le navigateur, ajouter le domaine du site Proche & Pro à `CORS_ORIGINS`.
