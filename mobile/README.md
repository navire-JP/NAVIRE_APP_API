# NAVIRE — application smartphone (V0.1)

Application **native** iOS / Android (React Native + Expo SDK 58, TypeScript,
Expo Router), branchée sur l'API de ce dépôt (`https://navire-app-api.onrender.com`).
Ce n'est pas une PWA ni une WebView du site : chaque écran est dessiné en
composants natifs, le jeton est rangé dans le trousseau iOS / Keystore Android
(`expo-secure-store`), la navigation, les retours haptiques et le clavier sont
ceux du téléphone.

## Ce que fait l'app (V0.1)

| Écran | Fichier | Routes de l'API |
|---|---|---|
| Bienvenue (hero du site, sans compte) | `src/app/bienvenue.tsx` | `GET /landing/hero` |
| Connexion email + mot de passe | `src/app/connexion.tsx` | `POST /auth/login`, `GET /auth/me` |
| Mot de passe oublié (code à 6 chiffres) | `src/app/mot-de-passe.tsx` | `POST /auth/password/forgot`, `POST /auth/password/reset` |
| **Accueil** : le tableau de bord de `home_minimal.html` : annonce verticale qui défile + encarts modifiables (Personnaliser : ajouter, retirer, ordonner, fusionner deux encarts en carrousel, rétablir ; six cases, un encart haut en compte deux ; gardé sur le téléphone). 23 encarts : Profil, Classement, Agenda (mois, points, aperçu du jour), Prép'AdJuris, actu (orange), article (violet), cours, favoris, fichiers, séries, QCM, Flashcards, NAVIRE AI (question directe), posts, Discord, notes, parrainage, ambassadeur, LinkedIn, et les grands Fichiers / Fil / Classement. Puis le fil Pour toi / Posts / Veille / Articles / Cours | `src/app/(tabs)/accueil.tsx`, `src/components/home/` | `GET /home/dashboard`, `GET /home/feed`, `GET /leaderboard/classement`, `GET /veille/state`, `GET /parrainage/me`, `GET /ambassadors/me` |
| **QCM** : choix du PDF, difficulté, pages ; génération par l'IA, réponse, correction ligne par ligne, elo gagné, score | `src/app/qcm.tsx` | `POST /qcm/start`, `GET /qcm/{id}/current`, `POST …/answer`, `POST …/next`, `POST …/close` |
| **Flashcards** : decks, cartes (créer, modifier, supprimer), génération depuis un PDF (abonnés), révision carte retournée « Je savais / À revoir » | `src/app/flashcards/`, `src/components/flash/Forms.tsx` | `/flash/decks…`, `POST /flash/decks/{id}/generate-from-pdf`, `POST …/study/start`, `POST /flash/study/{id}/grade` |
| **Mes fichiers** : PDF déposés depuis le téléphone, lancer un QCM ou des flashcards dessus | `src/app/fichiers.tsx` | `GET /files`, `POST /files/upload`, `DELETE /files/{id}` |
| **Lib** : bibliothèque, recherche, formats, niveaux, favoris, Mes fichiers | `src/app/(tabs)/lib.tsx` | `GET /lib/catalogue` |
| Lecteur Lib : fond papier ou sombre, taille du texte, plan, partage, favori, bascule Lib / Lib+, **points de passage** (QCM / réponse courte, 3 essais, passer) | `src/app/lib/[id].tsx`, `src/components/LibReader.tsx` | `GET /lib/documents/{id}?mode=lib\|plus`, `PUT\|DELETE /lib/documents/{id}/favori`, `GET /lib/checkpoints/{id}/question`, `POST …/submit`, `POST …/passer` |
| **NAVIRE AI** : chat, modes Question / Cas pratique / Note de synthèse, modèles Rapide / Avancé / Expert avec quota et crédits, historique, sources cliquables (ouvrent le cours ou l'actu dans l'app) | `src/app/(tabs)/navire-ai.tsx` | `POST /navire/chat`, `GET /navire/quota`, `GET /navire/conversations[/{id}]` |
| **Actus** : veille, rubriques, recherche, Actus / Articles / Non lues / À relire | `src/app/(tabs)/actus.tsx` | `GET /veille/actus`, `GET /veille/rubriques` |
| Fiche actu / article : l'essentiel, impact, source, article complet, À relire, partage, « À lire aussi », +2 elo après 30 s de lecture | `src/app/actus/[id].tsx` | `GET /veille/actus/{id}`, `PUT\|DELETE /veille/actus/{id}/save`, `POST /veille/actus/{id}/lecture` |
| Classement : Général / 30 jours / 7 jours, Tous / Ma fac, podium, ta place | `src/app/classement.tsx` | `GET /leaderboard/classement` |
| **Profil** : bannière, rôles, stats, liens, déconnexion | `src/app/(tabs)/profil.tsx` | `GET /home/dashboard`, `GET /auth/me` |

**Vue visiteur** (bouton « Découvrir sans compte »), mêmes règles que les embeds :
Lib parcourable (aperçu des cours « compte », puis encart de création de
compte), 8 actus puis l'encart, l'essentiel seul sur une actu, podium + 10 au
classement, NAVIRE AI présenté mais fermé.

Le dock du bas est en verre transparent : flou natif sur iOS, et sur Android
le flou de l'onglet affiché (`BlurTargetView` autour de chaque onglet, voir
`src/app/(tabs)/_layout.tsx`).

Encore sur le site (ouverts dans le navigateur intégré) : inscription, offres
et paiement, espace Prépa, parrainage, paramètres du compte.

## Charte

Reprise des embeds (`embeds/lib.html`, `navire_ai.html`, `home.html`) dans
`src/theme.ts` : fond `#0A0A12`, panneaux blancs translucides, accent
`#7AA7FF`, bouton principal blanc, Inter + IBM Plex Mono, Source Serif 4 pour
la lecture ; lecteur Lib sur fond papier `#F6F5F1` comme le site. Les icônes de
l'app sont tirées de `assets/logoNAVIRE.png`.

## Lancer en développement

```bash
cd mobile
npm install
npx expo start
```

Scanner le QR code avec **Expo Go** (SDK 58) sur iPhone ou Android : tous les
modules utilisés sont inclus dans Expo Go. Autre API (locale, préproduction) :

```bash
EXPO_PUBLIC_API_URL=http://192.168.1.20:8000 npx expo start
```

Vérifier les types : `npm run typecheck`.

## Construire les applications (EAS)

Identifiants : `com.navire.app` (iOS et Android), schéma de lien `navire://`.

```bash
npx eas-cli@latest login
npx eas-cli@latest build --profile preview --platform android   # APK à installer directement
npx eas-cli@latest build --profile preview --platform ios       # iPhone enregistrés (compte Apple Developer)
npx eas-cli@latest build --profile production --platform all    # App Store / Play Store
npx eas-cli@latest submit --platform ios
```

## Prochaines étapes (V0.2)

- **Connexion Google / Facebook** : l'API rend le ticket OAuth par
  `postMessage` à une popup web (`_popup_close_page`), ce qu'une app ne reçoit
  pas. Il faut une variante qui redirige vers `navire://oauth?ticket=…`, puis
  `POST /auth/oauth` dans l'app (`expo-web-browser` `openAuthSessionAsync`).
- Inscription dans l'app (le parcours en 6 étapes d'`inscription.html`).
- Notifications push (séance Prép'AdJuris qui commence, copie corrigée, actu du jour).
- Écrire un post, espace Prépa, glisser-déposer des encarts sur l'accueil.
- Liens universels `navire-ai.com/lib/<slug>` et `/actus/<slug>` ouverts dans l'app.
