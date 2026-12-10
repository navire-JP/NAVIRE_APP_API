# Pressing Maria — API

Module isolé du reste de NAVIRE (même principe que `app/kitly`) :

- routes sous `/pressing-maria/*`, tables `pressing_maria_*` créées au démarrage ;
- jeton admin propre (audience `pressing-maria`) : un jeton NAVIRE est refusé ;
- CORS propre (sites Framer autorisés par défaut).

Le site (Framer) est dans `embeds/pressing_maria/`.

## Variables d'environnement (Render)

| Variable | Rôle |
| --- | --- |
| `PRESSING_MARIA_ADMIN_PASSWORD` | **Obligatoire** pour la console `/admin`. Sans elle, la connexion répond 503. |
| `PRESSING_MARIA_SENDER_EMAIL` | Expéditeur des emails (adresse validée dans Brevo). |
| `PRESSING_MARIA_NOTIFY_EMAILS` | Emails de la boutique prévenus à chaque nouvelle demande (séparés par des virgules). |
| `PRESSING_MARIA_BREVO_API_KEY` | Facultatif : sinon `BREVO_API_KEY` est réutilisée. |
| `PRESSING_MARIA_FRONTEND_URL` | URL du site (liens de suivi dans les emails). Défaut : `https://pressing-maria.framer.website`. |
| `PRESSING_MARIA_CORS_ORIGINS` | Domaines en plus (ex. nom de domaine personnalisé), séparés par des virgules. |
| `PRESSING_MARIA_JWT_SECRET` | Facultatif : sinon dérivé de `JWT_SECRET`. |
| `PRESSING_MARIA_SENDER_NAME` | Facultatif, défaut « Pressing Maria ». |

`GET /pressing-maria/health` liste les variables manquantes.

## Routes

Public :

- `GET /info` — boutique, horaires, collecte, supplément express
- `GET /catalogue` — prix par catégorie
- `GET /creneaux?kind=depot|collecte&from=AAAA-MM-JJ&days=14`
- `POST /rendez-vous` — crée une demande (statut `en_attente`, ou `confirme` si confirmation auto)
- `GET /rendez-vous/{ref}?t=…` — suivi client ; `POST /rendez-vous/{ref}/annuler?t=…`
- `POST /devis` — demande de prix « sur devis »

Admin (Bearer, obtenu par `POST /admin/login`) :

- `GET /admin/stats`, `GET /admin/rendez-vous`, `PATCH /admin/rendez-vous/{id}`
- `GET /admin/devis`, `PATCH /admin/devis/{id}` (`send: true` envoie la réponse par email)
- `GET|POST /admin/catalogue`, `PATCH|DELETE /admin/catalogue/{id}`
- `GET /admin/reglages`, `PUT /admin/reglages/{boutique|horaires|agenda}`

Statuts d'un rendez-vous : `en_attente` → `confirme` → `en_cours` (vêtements déposés)
→ `pret` → `termine` (récupéré) ; ou `refuse` / `annule`. Chaque changement peut
prévenir le client par email.

## À personnaliser

Les prix, l'adresse et le téléphone livrés sont des **exemples** : tout se modifie
dans la console (onglets Catalogue et Réglages), sans redéploiement.

## Tests

```bash
pytest tests/test_pressing_maria.py
```
