# Beta Art (ex-ArtFa) : sous-dossier de l'API NAVIRE

Le site s'appelle désormais **Beta Art**. Les identifiants techniques gardent
l'ancien nom `artfa` (routes, tables, variables, en-tête, fichiers Framer).

Back-end du site Beta Art (vitrine d'une artiste peintre « énergies », puis
e-commerce). Le site lui-même est dans le projet Framer **Beta Art**
(composants code `ArtFa_*.tsx`).

```
app/artfa/
├── __init__.py   exporte artfa_router, artfa_cors, artfa_startup
├── cors.py       CORS propre aux routes /artfa (site Framer + éditeur Framer)
├── media.py      dépôt des images importées sur Cloudinary (dossier artfa/)
├── tables.py     4 tables préfixées artfa_ (SQLAlchemy Core, MetaData propre)
├── content.py    réglages par défaut du site
└── router.py     routes /artfa (publiques + console /artfa/admin)
```

Le dossier ne touche ni `Base`, ni `app/db/models.py`, ni les routes
existantes. Il est branché dans `app/main.py` comme Pressing Maria : import,
`artfa_startup()` dans `lifespan`, `artfa_cors()` dans `SplitCORSMiddleware`,
`app.include_router(artfa_router)`.

## Variables d'environnement (Render)

| Variable | Défaut | Rôle |
|---|---|---|
| `ARTFA_ADMIN_CODE` | *(aucun, obligatoire)* | code de la console `/admin` (insensible à la casse) ; absent : console fermée (503) |
| `ARTFA_NOTIFY_EMAIL` | *(vide)* | reçoit un email (Brevo, `send_mail`) à chaque demande ; sinon l'email saisi dans la console |
| `ARTFA_CORS_ORIGINS` | `https://main-football-812037.framer.app` | domaines du site (virgules) ; ajouter le domaine définitif |
| `ARTFA_CORS_REGEX` | sous-domaines Framer | origines acceptées en plus (site publié, aperçu, éditeur) |
| `ARTFA_CLOUDINARY_URL` | `CLOUDINARY_URL` | compte Cloudinary pour les images importées |
| `ARTFA_SEED_DEMO` | `0` | `1` pour insérer des œuvres d'exemple si les tables sont vides (tests seulement) |

## Routes

Publiques : `GET /artfa/site`, `GET /artfa/artworks?energy=&status=&limit=`,
`GET /artfa/artworks/{slug}`, `GET /artfa/posts?limit=`, `GET /artfa/posts/{slug}`,
`POST /artfa/requests`.

Console (en-tête `X-ArtFa-Code`) : `POST /artfa/admin/login`, `GET /artfa/admin/stats`,
`GET|PATCH|DELETE /artfa/admin/requests[/{id}]`, `GET|POST|PUT|DELETE /artfa/admin/artworks[/{id}]`,
`GET|POST|PUT|DELETE /artfa/admin/posts[/{id}]`, `PUT /artfa/admin/site`.

## Données

- **Œuvres** : titre, description, énergies (`lapis`, `turquoise`, `cornaline`, `soleil`),
  technique, dimensions, année, prix (centimes, vide = « prix sur demande »),
  statut (`disponible`, `precommande`, `reserve`, `vendu`, `sur_demande`), note de
  précommande, images, mise en avant, publiée / brouillon.
- **Articles** : titre, chapô, texte, couverture, énergies, publié.
- **Demandes** : type (`oeuvre`, `sur_mesure`, `precommande`, `seance`, `autre`),
  réponses du formulaire en étapes, œuvre liée, nom, email / téléphone, préférence de
  contact, statut (`nouvelle`, `en_cours`, `traitee`, `archivee`), note interne.
- **Réglages** (`artfa_settings`, clé `site`) : ordre et visibilité des sections de
  l'accueil, textes, images (héros, démarche, pierres), email et Instagram.

Les images importées depuis la console sont compressées dans le navigateur
(1600 px, JPEG), puis déposées sur Cloudinary à l'enregistrement : la base ne
garde que l'URL. Sans Cloudinary configuré, elles restent en data URL.

## Sécurité

- Le code est vérifié côté serveur (`hmac.compare_digest`), 10 essais ratés par
  IP et par 10 min, puis 429.
- Formulaire public : champ piège anti-robots, 6 envois par IP et par 10 min,
  email ou téléphone obligatoire, réponses bornées en taille.
- Images : seules les URL `https://` et `data:image/` sont acceptées.

## Tests

`pytest tests/test_artfa.py` : lecture publique, brouillons masqués, slugs,
CRUD œuvres / articles, réglages, formulaire (validation, anti-robots, débit),
console (code, blocage), notification email, CORS séparé.
