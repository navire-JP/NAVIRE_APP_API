# Embeds — Proche & Pro (landing)

Un fichier HTML autonome par section de la page d'accueil Proche & Pro, à coller chacun dans un composant **Embed** Framer (type HTML).

| Fichier | Section | Ancre (elementId du cadre Framer) |
|---|---|---|
| 01_hero.html | Hero (même image et même mise en page que Kitly) | — |
| 02_bandeau.html | Bandeau défilant | — |
| 03_ce_qui_change.html | Ce qui change vraiment | — |
| 04_avant_apres.html | Avant / après (curseur) | `comparatif` |
| 05_methode.html | Méthode | — |
| 06_quotidien.html | Au quotidien | — |
| 07_gestion.html | Gestion autonome | `espace` |
| 08_formules.html | Les 3 formules | `formules` |
| 09_suivi.html | Abonnement / suivi | — |
| 10_deroule.html | Un projet, quatre temps | `deroule` |
| 11_faq.html | FAQ | `faq` |
| 12_contact.html | Appel à l'action final | `contact` |

## Pages juridiques

Une page Framer par document, chacune avec le header, un seul Embed et le footer (mêmes réglages que l'accueil).

| Fichier | Page Framer |
|---|---|
| 13_mentions_legales.html | `/mentions-legales` |
| 14_cgu.html | `/cgu` |
| 15_cgv.html | `/cgv` |

L'identité de l'entreprise (dénomination, siège, SIREN, TVA, directeur de la publication, médiateur…) se renseigne une seule fois dans `ENTITY` (`src/s_legal.py`). Tant qu'une valeur est entre crochets, elle apparaît surlignée en jaune sur le site.

CGV : création sur devis, 3 tours de modifications inclus, validation tacite sans demande de modification sous 14 jours après une livraison (article 5).

## Études de cas

| Fichier | Page Framer | Nom du cadre |
|---|---|---|
| `16_etudes_de_cas.html` | `/nos-etudes-de-cas` | Études de cas [clair] |
| `17_ffd_hero.html` | `/nos-etudes-de-cas/ffdebat` (1er embed) | Étude FFD hero [sombre] |
| `18_ffd_contenu.html` | `/nos-etudes-de-cas/ffdebat` (2e embed) | Étude FFD contenu [clair] |
| `19_navire_hero.html` | `/nos-etudes-de-cas/navire` (1er embed) | Étude NAVIRE hero [sombre] |
| `20_navire_contenu.html` | `/nos-etudes-de-cas/navire` (2e embed) | Étude NAVIRE contenu [clair] |
| `24_meoles_hero.html` | `/nos-etudes-de-cas/meoles` (1er embed) | Étude MEOLES hero [sombre] |
| `25_meoles_contenu.html` | `/nos-etudes-de-cas/meoles` (2e embed) | Étude MEOLES contenu [clair] |

Contenu dans `src/s_cases.py` : un dictionnaire par projet (`FFD`, `NAVIRE`, `MEOLES`), rendu par le même gabarit (`build_case_hero`, `build_case_body`). Les images sont hébergées par Framer ; leurs sources sont dans `img/ffd/`, `img/navire/` et `img/meoles/`. Avec un nombre impair de petites cartes, la carte « Votre projet » prend toute la largeur.
Ajouter un projet : un dictionnaire sur le modèle de `NAVIRE`, ajouté à `CASES` (sa carte s'ajoute à la liste), deux lignes dans `build.py`, puis une page Framer obtenue en dupliquant celle de la FFD.

## Sites vitrines (exemples)

Trois sites de démonstration, présentés sous les études de cas (section « Sites vitrines » de `16_etudes_de_cas.html`). Les commerces sont fictifs, ce qui est affiché en haut et en bas de chaque page ; aucune commande n'est envoyée.

| Fichier | Page Framer | Commerce |
|---|---|---|
| `21_demo_boulangerie.html` | `/exemples/boulangerie` | Maison Ondine : boulangerie, click & collect (jour, créneau, panier) |
| `22_demo_pressing.html` | `/exemples/pressing` | Atelier Lavande : pressing, tarifs, estimation du prix et de la date, collecte |
| `23_demo_epicerie.html` | `/exemples/epicerie` | Racines : épicerie locale, calendrier de saison, producteurs, panier à réserver |

Contenu dans `src/s_demos.py` (liste `DEMOS` pour les cartes, une fonction par site). Chaque page Framer contient un seul embed pleine largeur, sans header ni footer PEP (le site a sa propre navigation), avec le composant Cookies. Les visuels sont des illustrations SVG ; les aperçus des cartes sont dans `img/demos/`.

## Regénérer

```bash
python3 embeds/pep/build.py embeds/pep
```

Le contenu se modifie dans `embeds/pep/src/` (`base.py` : styles et script communs ; `s_*.py` : une fonction par section). L'adresse e-mail du bouton « Parler de mon projet » est la constante `CONTACT` de `build.py`.

## Fonctionnement

- Chaque embed ajuste sa hauteur tout seul (même mécanisme que les embeds Kitly).
- Les liens `#ancre` font défiler la page Framer jusqu'au cadre portant cet elementId.
- L'image du hero est servie par l'API (`/pep/static/hero-home.webp`), avec repli sur `/kitly/static/hero-home.webp` tant que l'API n'est pas redéployée.
- Header et footer : composant code `framer/PEP_Header.tsx` (propriété `bloc` = header / footer).
- Cookies : composant code `framer/PEP_Cookies.tsx`, une instance par page (Fixed, 1 × 1 px, en bas à gauche). Panneau de consentement (Nécessaires / Statistiques / Marketing), Google Consent Mode, chargement de Google Analytics et du Meta Pixel seulement après accord. Tout lien `#cookies` rouvre le panneau.
