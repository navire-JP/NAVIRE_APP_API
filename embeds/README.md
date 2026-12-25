# Embeds — programme ambassadeur, parrainage, NAVIRE Lib et professeurs

| Fichier | Où | Rôle |
|---|---|---|
| `home.html` | page d'accueil (`/home`) | Accueil **mi réseau social, mi veille, mi tableau de bord** (`GET /home/dashboard` + `GET /home/feed`). Sur ordinateur (≥ 1100 px), tout tient dans l'écran sous le header et **seul le fil défile** ; l'accueil est dessiné pour un écran de référence (`CONFIG.REF_W` × `CONFIG.REF_H`) et mis à l'échelle de l'écran réel (`CONFIG.Z_MIN` à `Z_MAX`), avec des versions serrées pour les écrans bas (la suite se charge en arrivant en bas). **Gauche** (étroite) : petits encarts empilés : Prép'AdJuris ou prochain devoir / cours, puis une annonce par encart (`CONFIG.ANNONCES_MAX`, 2 par défaut), image en fond avec un fondu ; aucune annonce : QCM et Flashcards. **Milieu**, comme X : écrire un post (image, PDF/Word), bouton Article / Actu selon les droits, onglets Pour toi / Posts / Veille / Articles / Cours soulignés, fil sans fond séparé par un filet : posts (photo, nom, fac, texte, image, document), actus et articles (auteur, rôle, rubrique, source), cours Lib ; Enregistrer. Repli sur `GET /veille/actus` si `/home/feed` manque. **Droite** : 3 encarts au choix parmi profil (bannière en fond avec fondu, pastille Discord), agenda, mes fichiers, classement (`/leaderboard/classement`), séries (Discord et veille, `/veille/state`), dernière actu, dernier cours Lib ; « Personnaliser » ouvre le choix, on range par glisser-déposer (dans la fenêtre ou sur l'accueil), retenu dans le navigateur (`nv_home_widgets`). Tablette : le fil à gauche ; téléphone : tout s'empile, sans le profil. `CONFIG.DISCORD_REQUIRED = true` rend la liaison obligatoire. Aussi servi par `GET /home/embed` |
| `home_minimal.html` | page d'accueil, version minimaliste | Six cases carrées de même taille en deux lignes de trois, une **annonce verticale** à gauche (plusieurs : elles défilent ; aucune : Prép'AdJuris ou NAVIRE AI), beaucoup de vide autour ; la taille suit l'écran, tout tient dans l'écran. Téléphone : deux colonnes, grandes marges. Encarts au choix : Prép'AdJuris / prochain devoir, profil, **agenda** (le vrai : mois, aperçus en verre) et agenda résumé, **dernière actu** (orange, pierre orange), **dernier article** (violet, pierre violette), dernier cours, **cours favoris** (jusqu'à 3 cours de la Lib épinglés, avec la progression, `GET /lib/catalogue`), **parrainage** (lien à copier, `GET /parrainage/me`), **ambassadeur** (lien ou candidature, `GET /ambassadors/me`), **LinkedIn** (page NAVIRE, `CONFIG.LINKEDIN_URL`), **notes** (pense-bête gardé dans le navigateur), et trois **encarts doubles** (une colonne sur les deux lignes) : mes fichiers, le fil, classement, mes fichiers, classement, séries, QCM, Flashcards, Discord, NAVIRE AI, derniers posts. **Glisser un encart sur un autre** (poignée en haut) : « Échanger » ou « Fusionner en carrousel » (deux encarts dans une case, qui défilent ; « Séparer » au survol). « Personnaliser » : choix, ordre, séparer. Retenu dans le navigateur (`nv_home_min_widgets`, `nv_home_min_favs`). Fenêtre « Personnaliser » en verre, en largeur, sans défilement ; un encart double compte pour deux cases. Routes : `/home/dashboard`, `/lib/catalogue`, `/parrainage/me`, `/ambassadors/me`, `/leaderboard/classement`, `/veille/state`, `/home/feed` |
| `navire_ai.html` | page NAVIRE AI (`/navire-ai`) | L'ancien accueil : barre de recherche au centre qui démarre NAVIRE AI sur place, historique, sources, PDF. `/navire-ai?q=…` pose directement une question (lien de la barre de l'accueil) |
| _NAVIRE AI : sources_ | `navire_ai.html` | NAVIRE AI cherche dans les cours NAVIRE Lib publiés (découpés par titres ; les cours Lib+ seulement pour les comptes Lib+), les articles, les actus et les PDF de l'élève, par le sens et par références exactes (article 1240, n° de pourvoi). Indexation automatique à la publication / modification / suppression, rattrapage au démarrage. Sources cliquables sous la réponse. Console : `GET /navire/admin/index-status`, `POST /navire/admin/ingest/missing`, `POST /navire/admin/ingest/lib` (compte admin) |
| _NAVIRE AI : modèles_ | `navire_ai.html` | Sélecteur dans la barre de saisie : ⚡ Rapide (gratuit, quota du jour), 🧠 Avancé (1 crédit), 🎓 Expert (4 crédits). Crédits mensuels selon l'offre (10 / 100 / 300, Prépa 300), rechargés le 1er du mois, débités seulement après une réponse. Modèles réglés sur Render : `OPENAI_MODEL_NAVIRE` (défaut `gpt-4o-mini`), `OPENAI_MODEL_NAVIRE_AVANCE` (défaut `gpt-5-mini`), `OPENAI_MODEL_NAVIRE_EXPERT` (défaut `gpt-5`) ; si un modèle est retiré par OpenAI, NAVIRE passe tout seul au suivant de la liste du niveau (`app/core/navire_models.py`, journal Render « modèle … indisponible »). Crédits offerts depuis la console (panneau de l'élève) |
| `veille.html` | pages `/actus` et `/actus/<slug>` | Veille juridique : même DA que Lib et l'accueil (bleu et blanc, sans traits, menu à gauche replié par défaut). À la une, rubriques, recherche, non lues, à relire, sources officielles, références cliquables, « Réviser dans la Lib ». Chaque actu affiche qui l'a postée (`author` de l'API : photo, pseudo, rôle) ; lien direct `?actu=ID` |
| `connexion.html` | page de connexion | Connexion simple, une colonne dans la charte de l'inscription : Google / Facebook, email et mot de passe, mention d'acceptation des CGU, lien vers l'inscription, « Mot de passe oublié ? » (code à 6 chiffres par email puis nouveau mot de passe, connecté dans la foulée : `POST /auth/password/forgot`, `POST /auth/password/reset`). Réglages : bloc CONFIG (`CGU_URL`, `REGISTER_URL`, `REDIRECT_AFTER_LOGIN`) |
| `inscription.html` | page d'inscription | Inscription en 6 étapes (pseudo, email ou Google/Facebook, code, fac et niveau, premier PDF, récap), puis accueil en 4 étapes : tour des fonctionnalités, photo et bio, liaison Discord, Prép'AdJuris. Un niveau « à vérifier » (Doctorant) demande un justificatif. Réglages : bloc CONFIG |
| `landing_hero.html` | page d'accueil (`/`), section sombre | Hero : pastille « Une communauté de + 250 membres » avec les photos des 4 premiers du classement (`GET /landing/hero`), titre avec dégradé bleu, trois atouts (icônes `/assets`), boutons « Se connecter » et « Commencer » ; connecté : « Accéder à mon espace ». Fond transparent, hauteur du contenu. Réglages : bloc CONFIG |
| `landing_avis.html` | page d'accueil (`/`), section sombre | Avis saisis dans la console (onglet « Avis »), reliés à de vrais comptes (pseudo et photo du compte) : pile de 3 cartes côte à côte, sur ordinateur comme sur téléphone, qui tourne au-delà de 3 avis (`GET /landing/avis`). Aucun avis : rien ne s'affiche |
| `landing_features.html` | page d'accueil (`/`), section claire | Fonctionnalités : sélecteur en gemmes sur un anneau (une gemme au premier plan, les autres derrière ; vertical entre le texte et la capture sur ordinateur, horizontal au-dessus du texte sur téléphone), choisir une gemme fait tourner l'anneau et glisser la capture. Six fonctionnalités : Lib, NAVIRE AI et fichiers, Veille, Articles, Prépa, QCM et classement. Une ou plusieurs captures par fonctionnalité (`/assets/screen-*.png`, fichiers dans `assets/screens/`) ; capture absente : visuel provisoire. Réglages : bloc CONFIG |
| `landing_suite.html` | page d'accueil (`/`), après Fonctionnalités, fond clair | Deux colonnes sobres (charte des Fonctionnalités, filets fins, un seul accent) : la veille (dernière actu + 3 suivantes, `GET /veille/actus`) et les prochaines séances Prép'AdJuris tirées de l'agenda de la console (`GET /landing/agenda` : 4 semaines, onglets L1–M1, « En direct », jamais de lien de visio), puis une ligne « Créer mon compte » / « Découvrir Prép'AdJuris ». Connecté : boutons vers l'espace. Réglages : bloc CONFIG |
| `landing_professeurs.html` | page d'accueil (`/`), section blanche | Professeurs actifs de la console (`GET /landing/professeurs` : prénom + initiale, photo et bio du compte, grade, matières des groupes actifs ; avec une fiche publique en ligne, les données de la fiche et un lien « Voir la fiche » vers `/professeurs#slug`) en rangée de cartes qui défile ; puis « Comment on recrute nos professeurs » en 4 étapes (2 × 2 sur téléphone). Aucun professeur : seule la partie recrutement. Thème clair par défaut (`THEME`), lien de candidature facultatif. Réglages : bloc CONFIG |
| `adjuris.html` | page d'accueil (`/`) | Formulaire Prép'AdJuris en thème clair : même parcours que le bloc AdJuris de `subscribe.html` (niveau L1–M2 et matières lus dans le catalogue de la console, regroupés par semestre avec leur période, compte, code promo vérifié en direct, échéancier, paiement Stripe), médaille `/assets/certification.png`. Sur ordinateur (≥ 960 px) : présentation, prix et accès donnés par l'inscription à gauche (cours hebdo, copies corrigées, espace Prépa, Lib+, Discord), formulaire à droite dans une carte, colonnes centrées l'une par rapport à l'autre ; sur téléphone, une colonne, accès en tuiles. « Encadrement certifié » toujours juste au-dessus de l'encart d'inscription. Connecté : compte reconnu, matières déjà suivies grisées. Reprend `?ref=CODE`, et `?prof=<slug>&matiere=<clé>` depuis une fiche professeur (matière cochée, groupe du professeur retenu au paiement) |
| `subscribe.html` | page `/subscribe` | Page d'offres tout-en-un : Prép'AdJuris en premier avec le formulaire intégré (niveaux et matières du catalogue de la console, `GET /prepa/adjuris/catalogue`, par semestre avec la période et le 1er cours ; `?matiere=<clé>` coche un cours, compte, code promo, échéancier `GET /prepa/adjuris/echeancier`, paiement Stripe), puis Free / Membre / Membre+ (mensuel / annuel) avec compte et code promo ouverts sur place. Connecté : compte reconnu, matières déjà suivies grisées, offre en cours marquée. Reprend `?ref=CODE`, et `?prof=<slug>&matiere=<clé>` depuis une fiche professeur. Contenu des offres aligné sur `app/core/limits.py` |
| `rejoindre.html` | page `/rejoindre?ref=CODE` | « Julie t'invite » → compte NAVIRE → matières → paiement Stripe |
| `ambassadeur.html` | page `/ambassadeur` | Présentation + connexion, candidature, attente, tableau de bord (lien, stats, filleuls, gains, simulateur) |
| `parrainage.html` | page `/parrainage` | Parrainage étudiant, même DA que `/ambassadeur` : présentation + connexion, simulateur ; élève Prép'AdJuris → activation du lien en un clic (pas de candidature) ; tableau de bord (lien `/rejoindre?ref=CODE`, stats, filleuls, récompenses, réglages). La récompense est créditée automatiquement sur Stripe (voir « `/parrainage` » plus bas) |
| `profil.html` | page profil | Profil, classement, Discord, et paramètres du compte : abonnement (carte, prochain prélèvement, résiliation), factures, mot de passe. Réseau entre élèves : abonnés / abonnements (liste cliquable), bouton « Suivre » sur le profil d'un autre ; onglets Posts (100 caractères, une image et un document PDF / Word pour partager un devoir, zone « Quoi de neuf ? » sur son profil), Veille et articles, Enregistrés (le sien). Routes `/social/*` (`app/routers/social.py`) ; le fil `/feed` viendra ensuite |
| `lib.html` | pages `/lib` et `/lib/<slug>` | NAVIRE Lib : bibliothèque, lecture des cours avec plan, Lib (consultation) et Lib+ (une question par point de passage, chat NAVIRE AI). Pour les inscrits Prép'AdJuris : documents à pastille « Prépa », bouton « Suivre dans Prépa », bandeau vers l'onglet Prépa. **Chaque cours a son adresse** : ouvrir un cours écrit `navire-ai.com/lib/<slug>` dans la barre (ex. `/lib/droit-des-societes`), le titre du cours passe dans l'onglet, le bouton « Partager » (icône lien, barre du lecteur) copie l'adresse. Voir « Pages indexables » plus bas |
| `prepa.html` | page `/prepa` | Onglet Prépa des inscrits Prép'AdJuris : calendrier (semaine / mois) tel que prévu ou déplacé dans la console, copies mises en forme avec révisions et commentaires du correcteur (photo de profil, marge), téléchargement .docx / .pdf, dépôt de copie (.docx ou .pdf), cours suivis, facturation, Discord |
| `professeurs.html` | page `/professeurs` | Non connecté ou compte étudiant : **Nos professeurs**, cartes et fiches publiques (`#slug` dans l'adresse), bouton « S'inscrire à la Prép'AdJuris » (`CONFIG.INSCRIPTION_URL`, `/subscribe` par défaut). Professeur : espace des chargés de TD, DA de Lib : groupes (Discord, liens), étudiants, dépôt de PDF, **À corriger** avec le mode correction plein écran (fond blanc, révisions et commentaires), **Présences** (relevé du salon vocal, correction 48 h), rémunération prévisionnelle, **Profil public** (sa fiche, validée par la console) |
| `profil_badge.html` | header du site | Badge profil : photo, pseudo, pastilles (Elo, offre, rôles admin / chargé de TD / ambassadeur), rang, petit « v » « Aller au profil » ; tout le badge mène au profil. Le texte tient dans la hauteur du rond de la photo ; plus grand sur téléphone ; une pastille qui ne tient pas est masquée, jamais coupée |
| `profil_badge_compact.html` | header (sans photo) | Même badge sans photo ni pseudo : pastilles Elo et offre, rôles, rang, « v » ; plus grand sur téléphone |
| `classement.html` | page `/classement` | Classement en cartes profil : bannière, photo qui la chevauche, place, nom, fac, Elo et gain sur 7 jours ; top 3 en grandes cartes, puis 5 cartes par ligne sur PC (4 puis 3 sur téléphone) ; Général / 30 jours / 7 jours, Tous / Ma fac ; ta place rappelée en haut ; « Voir plus ». Un clic ouvre le profil (`PROFIL_URL?u=<id>`). Données : `GET /leaderboard/classement` (bannière comprise) |
| `fichiers.html` | onglet Fichiers | Tous les fichiers de l'élève dans un seul embed : panneau latéral rabattable, vue Lecture (arborescence + lecteur à onglets) ou vue Classeur (dossiers en grille). Ajout / suppression de PDF uniquement |
| `framer/Navire_AdjurisBanner.tsx` | au-dessus du header (tout le site) | Bannière fine Prép'AdJuris : prochaine séance et Espace Prépa pour les inscrits, « Rejoindre la séance » juste avant le début, paiement en échec en rouge, « S'abonner » pour les autres. Code File `Navire_AdjurisBanner`, largeur Fill, hauteur Fit content |
| `framer/NavireEmbed.tsx` | (repli) | Composant Framer qui affiche les pages servies par l'API |
| `framer/Navire_AdminConsole.tsx` | `/console` | Console admin complète, avec l'onglet « Amb. » |
| `framer/Navire_Ambassadeurs.tsx` | `/console` | Section « Ambassadeurs » importée par la console |
| `framer/Navire_Parrainage.tsx` | `/console` | Section « Parrainage » importée par la console (onglet « Parr. ») : parrains, récompenses, « Créditer maintenant » |
| `framer/Navire_Lib.tsx` | `/console` | Section « Lib » importée par la console (import des cours). Fiche d'un document → **Infos → Image de l'encart** : aperçu, choisir / changer / retirer une image (JPG, PNG ou WebP, 8 Mo), pour les nouveaux comme pour les documents déjà publiés ; dans `lib.html`, l'image est posée à gauche de l'encart avec un fondu, le texte passe à droite. Routes `POST|DELETE /lib/admin/documents/{id}/image` (Cloudinary, dossier `navire/lib`) ; `image_url` dans `/lib/catalogue` |
| `framer/Navire_Professeurs.tsx` | `/console` | Section « Prof. » importée par la console (professeurs, groupes avec salon vocal, cours et présences, fiches publiques, rémunération) |
| `framer/Navire_Mails.tsx` | `/console` | Section « Mails » importée par la console : rédaction, destinataires par catégorie et **autres destinataires** (saisie à la main, texte collé, import Excel / CSV / Google Forms, lien Google Sheets partagé ; prénom et nom détectés), invitation « Créer mon compte gratuit » pour ceux qui n'ont pas de compte, PJ, aperçu signé (avec / sans compte), test, envoi Brevo |
| `framer/Navire_Categories.tsx` | `/console` | Section « Catég. » importée par la console : universités et niveaux d'études de l'inscription, niveaux « à vérifier » (badge Doctorant), file des demandes de statut |
| `framer/Navire_Avis.tsx` | `/console` | Section « Avis » importée par la console : avis de la page d'accueil, chacun relié à un compte (recherche pseudo / email), note, sous-titre, ordre, masquer, supprimer. Routes `/admin/avis` |
| `framer/Navire_Gestion.tsx` | `/console` | Groupe **Gestion** du tableau de bord (`Navire_ConsoleDashboard`), même style clair à cartes. **Hub de gestion** : chiffres clés (visiteurs, encaissé du mois, MRR, emails délivrés, prochaine déclaration, sites en ligne), visites sur 30 jours et pages les plus vues, **À surveiller** (litiges, impayés, paiements échoués, rebonds / spam / domaine Brevo, déploiement échoué, site hors ligne, certificat SSL bientôt expiré, déclaration URSSAF à faire ou en retard, variables manquantes, crédits Cloudinary), cartes **Stripe** (solde, MRR par offre, encaissé 30 j, frais, virements, derniers paiements), **Brevo** (délivrabilité 30 j, crédits, domaines, campagnes), **URSSAF**, **Render** (services, dernier déploiement, bouton « Déployer »), **Sites & Framer** (réponse, temps, SSL), **Console & API** (version, base, tâches planifiées, configuration, Cloudinary), liens rapides. **Visites** : pixel interne, période (jour → 12 mois), visiteurs, vues, sessions, durée, rebond, part de comptes connectés, tableau des pages (clic : détail de la page), sources, campagnes (`utm_source` / `?ref=`), appareils, en ce moment, installation du script. **Déclarations** : CA encaissé (Stripe, remboursements déduits) par mois et par période, ajustement hors Stripe, cotisations estimées, échéances (mensuelle / trimestrielle), « Déclarée » / « Payée », seuils TVA et plafond micro avec projection, réglages (activité, taux, versement libératoire, suivi depuis). **Livre de recettes** : encaissements Stripe et hors Stripe, notes, récap par mois, export Excel, synchro Google Sheet. Routes `/admin/gestion/*` (`app/routers/gestion.py`) |
| `framer/redirection_articles.html` | Site Settings → Custom Code | Renvoie les liens d'articles `/actus/NA<id>` vers `/actus?actu=NA<id>` ; sur la page 404 seulement, `/actus/<slug>` et `/lib/<slug>` pas encore synchronisés vers `/actus?actu=<slug>` et `/lib?doc=<slug>` |
| `framer/FlashcardsApp.tsx` | page Flashcards | Decks, cartes, révision, génération depuis un PDF ; charte bleu et blanc. Code File `FlashcardsApp`, le composant remplit son cadre |

## Pages indexables : une adresse par actu et par cours

Les embeds sont rendus dans le navigateur (dans une iframe) : Google y voit
peu de chose. Chaque actu et chaque document Lib public a donc aussi une
page CMS Framer, rendue côté serveur, avec son titre dans l'adresse :

| Adresse | Collection Framer | Contenu de la page |
|---|---|---|
| `navire-ai.com/actus/<slug>` | « Actus » | Copie de la page `/actus` : l'embed Actus ouvre l'actu (même veille) ; dessous, en texte rendu par Framer, catégorie, titre et texte de l'actu ; titre d'onglet et description tirés du CMS. Ouvrir une actu dans l'embed écrit `/actus/<slug>` dans la barre, revenir à la liste redonne `/actus`. L'ancienne page article est gardée en brouillon (`/actus-fiche/:slug`) |
| `navire-ai.com/lib/<slug>` | « Lib » | Copie de la page `/lib` : l'embed Lib ouvre le cours (même lecteur) ; dessous, en texte rendu par Framer, type, titre, présentation et plan (« Au programme ») ; titre d'onglet, description et image de partage tirés du CMS |

- **Slug** : posé par l'API (`app/services/seo.py`) à partir du titre — sans
  accents, minuscules, tirets, 75 caractères au plus, sans mot vide final,
  `-<id>` s'il est pris. Figé une fois publié (une adresse indexée ne bouge
  plus) ; un brouillon Lib suit son titre. Modifiable dans la console
  (`PATCH /lib/admin/documents/{id}` avec `slug`). `slug` et `page_url` sont
  renvoyés par `/veille/actus`, `/home/feed` et `/lib/catalogue`.
- **Synchronisation** : l'automatisation Framer « Synchro Actus et Lib
  NAVIRE » (7 h 17 et 19 h 17, heure de Paris) lit `GET /seo/actus` et
  `GET /seo/lib` (valeurs prêtes à recopier : slug, texte riche, liens),
  crée et met à jour les items, puis publie.
- **Avant la synchro** : une actu ou un cours tout neuf n'a pas encore sa
  page ; la page 404 renvoie vers `/actus?actu=<slug>` / `/lib?doc=<slug>`,
  que les embeds ouvrent (`GET /veille/actus/par-slug/{slug}`, catalogue Lib).
- **Partage** : « Copier le lien » d'une actu donne `/actus/<slug>` ; le
  bouton « Partager » du lecteur Lib donne `/lib/<slug>`.

## Vue visiteur (sans compte)

Chaque page s'ouvre sans compte et montre une partie du contenu, puis un
encart « Créer mon compte gratuit » / « Se connecter » pour voir la suite
(liens : `SIGNUP_URL` = `/register`, `LOGIN_URL` = `/login`, bloc CONFIG de
chaque embed). Limite côté affichage uniquement : l'API reste inchangée.

| Page | Ce que voit le visiteur |
|---|---|
| Actus (`veille.html`) | Les 8 premières actus (`GUEST_SIZE`), puis « Encore N actus à découvrir ». Une actu : « L'essentiel » seul (pas l'impact, les textes cités, la source, les cours Lib). Un article : le début, en fondu |
| Lib (`lib.html`) | Bibliothèque parcourable. Selon l'**accès** du document (console, onglet Lib) : « Gratuit sans compte » → lu en entier ; « Gratuit avec compte » → le début, puis au bout de quelques secondes (`CONFIG.GUEST_DELAY`, 6 s ; 1,5 s s'il l'a déjà vue) ou dès qu'il descend, la page se floute et une petite fenêtre en verre, au centre de l'écran, propose « Créer mon compte gratuit » / « Se connecter » ; « Prép'AdJuris / membres » → page Lib+ |
| Classement | Podium + 2 rangées (13 élèves, `GUEST`), pas de « Voir plus » ni « Ma fac » |
| Profil | Sans `?u=` : présentation du profil NAVIRE. Profil d'un élève : visible, « Suivre » mène à l'inscription, pas de « Voir plus » sur les posts |
| Prépa | Aperçu des quatre rubriques de l'espace, puis connexion / compte / Prép'AdJuris |
| Ambassadeur | Présentation, simulateur de gains, aperçu du tableau de bord, conditions, puis connexion |
| Professeurs, Abonnements, Rejoindre | Inchangés (présentation + connexion, ou pages publiques) |
| Fichiers, Flashcards | Compte obligatoire : écran « Créer mon compte gratuit » / « Se connecter », sans aperçu |
| QCM | Compte obligatoire (page hors de ce dépôt) |
| NAVIRE AI (`navire_ai.html`) | Non concerné |

Charte : celle de NAVIRE AI (Inter + IBM Plex Mono, fond transparent,
panneaux blancs translucides, bouton principal blanc, états vert / jaune /
rouge `#5BE3A3` / `#FFD166` / `#FF6B6B`), y compris dans la console, sauf
NAVIRE Lib et l'accueil (`home.html`) : bleu et blanc.

## `/rejoindre` et `/ambassadeur`

**Embed HTML, comme NAVIRE AI.** Coller `rejoindre.html` dans un Embed HTML
de la page `/rejoindre`, et `ambassadeur.html` dans celui de `/ambassadeur`.
L'embed lit le `?ref=CODE` de la page, reprend la connexion du site
(`navire_token`) et agrandit lui-même son iframe à la hauteur du contenu.

Si un jour l'embed ne voit plus le `?ref=` (iframe cloisonnée), le composant
`framer/NavireEmbed.tsx` sert de solution de repli : il affiche les mêmes
pages servies par l'API (`GET /ambassadors/embed/{rejoindre|ambassadeur|parrainage}`).

## `/parrainage`

**Embed HTML, comme `/ambassadeur`.** Coller `parrainage.html` dans un Embed
HTML de la page `/parrainage` (ou le composant `NavireEmbed`, page
« Espace parrainage »).

- **Qui** : tout élève Prép'AdJuris dont l'abonnement court (actif, impayé en
  cours ou suspendu). Pas de candidature : il accepte les conditions, son lien
  est actif tout de suite (`POST /parrainage/join`).
- **Lien** : `navire-ai.com/rejoindre?ref=CODE`, la même page que les
  ambassadeurs (`rejoindre.html` reconnaît les deux sortes de codes). Lien de
  partage avec photo : `/ambassadors/invite/CODE`.
- **Récompenses** (variables Render) : le parrain gagne
  `PARRAINAGE_CREDIT_PARRAIN_PAR_MATIERE_CENTS` (5 € par défaut) par matière
  dont l'ami paie l'inscription, y compris une matière ajoutée plus tard ;
  l'ami économise `PARRAINAGE_CREDIT_FILLEUL_CENTS` (5 €) une fois, à sa
  première inscription. Rien sur les mensualités.
- **Calcul automatique sur Stripe** : les deux réductions sont des crédits sur
  le **solde client Stripe** (`Customer balance`, montant négatif) que Stripe
  déduit tout seul des prochains prélèvements ; elles apparaissent sur les
  factures. Rien à verser à la main.
  - L'ami : crédité dès son paiement (webhook), sur le client Stripe de son
    abonnement. `/rejoindre?ref=CODE` lui annonce « 5,00 € offerts ».
  - Le parrain : récompense « en attente » au paiement de l'ami, créditée par
    le job horaire 14 jours après (délai de rétractation). Un remboursement
    pendant ce délai l'annule.
- **Un seul lien par filleul** : un ami reste rattaché au premier lien utilisé,
  ambassadeur ou parrain.
- **Console** : onglet « Parr. » — parrains (suspendre / réactiver),
  récompenses (« À créditer » qui reste = crédit en échec, avec l'erreur ;
  « Créditer maintenant » ; annuler).
- Routes : `GET /parrainage/terms`, `GET|PATCH /parrainage/me`,
  `POST /parrainage/join`, `GET /parrainage/me/dashboard`,
  `GET /parrainage/admin/{summary|list|rewards|<id>}`,
  `POST /parrainage/admin/<id>/{suspend|reactivate}`,
  `POST /parrainage/admin/rewards/<id>/{credit|cancel}`.

## Cours particuliers (droit, économie) : catalogue des cours (console → site)

L'offre **Cours particuliers** (anciennement Prép'AdJuris ; le code, les
routes `/prepa/adjuris/…` et les tables `prepa_adjuris_*` gardent leur nom)
se gère dans la console, **onglet Cours part. → Cours**
(`framer/Navire_AdminConsole.tsx`, `CoursPanel`).

**Disciplines** : chaque cours est en **droit** ou en **économie** (colonne
`discipline` de `prepa_adjuris_matieres`, `droit` par défaut ; matières
historiques en droit). La liste est `PREPA_DISCIPLINES` dans
`app/core/prepa_adjuris_config.py` : ajouter une discipline = une entrée
(clé courte figée, nom, textes « de droit », encadrement, intervenants).
Le bandeau de l'onglet filtre Droit / Éco ; le formulaire de création a un
choix de discipline et propose des **matières suggérées** par discipline et
niveau (`PREPA_MATIERES_SUGGEREES`, un clic remplit le nom, qui reste libre).
Sur le site (`adjuris.html`, `subscribe.html`), le visiteur choisit d'abord
**Droit / Éco** ; titre, encadrement, niveaux et matières suivent ce choix
(une discipline sans cours ouvert est marquée « bientôt »). Liens :
`?discipline=eco`, ou `?matiere=<clé>` (ouvre la discipline du cours). Clé
d'un cours d'éco : `L1_eco_microeconomie_s2_2027` ; produit Stripe
« Cours particuliers Économie - L1 Microéconomie (S2 2026-2027) by NAVIRE ».

1. **Créer un cours** : discipline (Droit / Éco), matière (ex. « Droit de l'environnement »), niveau
   L1 à M2, semestre S1 / S2, année universitaire (2026-2027…), période du
   … au … (le dernier jour borne la facturation), créneau (jour, heure de
   Paris, durée), jours sans cours (vacances), description, rôle Discord
   facultatif. Aperçu : nombre de séances et coût par élève.
2. **À la création**, l'API (`POST /prepa/adjuris/admin/catalogue`) :
   - crée le **produit Stripe** « Cours particuliers Droit - L3 Droit de
     l'environnement (S2 2026-2027) by NAVIRE » et ses **deux prix** : 20 € à l'inscription
     (one_time) et 20 € par séance, mensuel à quantité variable (recurring) ;
   - crée les **séances** de la période dans l'agenda (une par semaine au
     créneau, sauf les jours exclus) et le **groupe professeur** ;
   - ajoute le cours au registre (`PREPA_PRICES`) : le checkout, le webhook,
     l'échéancier Stripe mois par mois, le parrainage, les ambassadeurs et
     l'espace Prépa le prennent en charge sans autre réglage.
   Stripe en échec : le cours est enregistré mais fermé au paiement,
   « Gérer → Créer sur Stripe » relance.
3. **Sur le site** : un cours ouvert dont la période n'est pas terminée
   apparaît dans `subscribe.html`, `adjuris.html` (page d'accueil),
   `rejoindre.html`, `ambassadeur.html`, `parrainage.html` et
   `landing_suite.html`, avec semestre, période et date du 1er cours
   (`GET /prepa/adjuris/catalogue`). Lien direct d'un cours :
   `navire-ai.com/subscribe?matiere=<clé>` (« Gérer → Lien d'inscription »).
4. **Gérer** : ouvrir / fermer les inscriptions, modifier nom, semestre,
   période, créneau ; créer les séances manquantes ; lien Stripe ;
   supprimer un cours sans inscrit. Raccourcir la période d'un cours qui a
   des élèves recalcule leurs échéanciers (séances hors période retirées des
   mois pas encore prélevés). Les matières historiques (programme 2026)
   apparaissent aussi (« historique ») : facturées jusqu'à
   `PREPA_ADJURIS_FIN_PROGRAMME`, on peut les fermer ou leur donner une
   période.

Facturation inchangée : 20 € à l'inscription (prochaine séance), puis
20 € × séances du mois prélevés le dernier jour du mois ; rien après le
dernier jour de la période du cours. Table : `prepa_adjuris_matieres`
(créée au démarrage). Routes console (jeton d'un compte `is_admin`) :
`GET|POST /prepa/adjuris/admin/catalogue`,
`PATCH|DELETE /prepa/adjuris/admin/catalogue/{clé}`,
`POST /prepa/adjuris/admin/catalogue/{clé}/stripe|seances`.

## Articles (Actus, Lib, profil)

Format rédigé sur NAVIRE, réservé aux **doctorants vérifiés** (badge validé
dans la console, onglet Catég. → Vérifs) et aux **admins**. Icône :
`/assets/NAVIRE_Articles_icon.png`.

- **Actus (`veille.html`)** : menu et onglet « Articles », carte « Écrire un
  article » pour les comptes autorisés (`GET /auth/me` →
  `can_publish_articles`). Éditeur : gras, italique, souligné, intertitre,
  listes, citation, emojis ; l'auteur ou un admin peut modifier ou supprimer.
  Chaque article montre qui l'a publié (photo, pseudo, rôle : Doctorant,
  Équipe NAVIRE…), avec un lien vers son profil.
- **Adresse** : `navire-ai.com/actus/NA<id>`. Framer ne connaît pas ces
  adresses : coller `framer/redirection_articles.html` dans Site Settings →
  Custom Code → « End of <body> tag ». Sur la page 404, il renvoie
  `/actus/NA12` vers `/actus?actu=NA12`, que l'embed Actus ouvre.
- **Écrire** : bouton violet « Écrire » dans la barre du haut d'Actus et
  carte « Écrire un article » sur « À la une » et « Articles », visibles de
  tous. Doctorant vérifié ou admin : l'éditeur s'ouvre. Sinon : demande du
  statut Doctorant sur place (texte + attestation facultative), validée dans
  la console ; l'élève voit ensuite « demande en cours ».
- **Lib (`lib.html`)** : format « Articles » dans la bibliothèque (auteur,
  rubrique, durée de lecture) ; un clic ouvre l'article dans Actus.
- **Profil (`profil.html`)** : les articles arrivent dans « Posts et
  articles » (avec « Voir plus ») et s'enregistrent depuis le post. Sous les 4
  statistiques, sans les changer : « N articles publiés · Doctorant ».
- **Enregistrer** : un article enregistré rejoint « À relire » (Actus) et
  « Enregistrées » (Fichiers, avec l'icône des articles).

Routes : `POST /veille/articles`, `PATCH|DELETE /veille/articles/{id}`,
`GET /veille/actus?kind=article`. Le HTML est nettoyé côté serveur (liste
blanche de balises, aucun attribut).

## `/console`

**Tableau de bord (fond blanc, plein écran)** : `framer/Navire_ConsoleDashboard.tsx`
→ Code File nommé `Navire_ConsoleDashboard`, composant par défaut. Une seule
instance sous le header du site, largeur Fill, hauteur = écran moins le
header (ou réglage « Plein écran » = 100vh). Remplace le cadre
`withAdminConsoleFrame` et le panneau `withAdminUserPanel`.

- Barre latérale sans logo ni séparateurs : Vue d'ensemble · Clients
  (Utilisateurs, Prép'AdJuris, Prépa, Parrainage, Ambassadeurs) · Contenu
  (Accueil, Actus, Lib, Avis) · Équipe (Professeurs) · Outils (Mails, Promos,
  Catégories, Terminal). Repliable, tiroir sur téléphone, pastilles (alertes
  de facturation, vérifications, candidatures).
- Vue d'ensemble : comptes (+7 jours), abonnés payants, élèves Prép'AdJuris,
  paiements à surveiller, parrainage, ambassadeurs, inscriptions sur 30 jours,
  offres, élèves par niveau, prochaines séances, alertes de facturation,
  « À traiter », derniers inscrits (clic → fiche élève).
- Utilisateurs : liste et fiche élève côte à côte.
- Les sections existantes s'affichent en clair : leurs couleurs passent par
  des variables `--nv-*` (repli = couleurs sombres d'origine, donc l'ancienne
  console ne change pas). Coller aussi les versions à jour de
  `Navire_AdminConsole`, `Navire_Accueil`, `Navire_Ambassadeurs`,
  `Navire_Parrainage`, `Navire_Lib`, `Navire_Professeurs`, `Navire_Mails`,
  `Navire_Categories`, `Navire_Avis`.

Ancienne console (fond sombre), deux Code Files Framer, à coller tels quels :

1. `framer/Navire_Ambassadeurs.tsx` → Code File nommé `Navire_Ambassadeurs`
   (section « Ambassadeurs »), et `framer/Navire_Parrainage.tsx` → Code File
   nommé `Navire_Parrainage` (section « Parrainage », onglet « Parr. »).
2. `framer/Navire_AdminConsole.tsx` → remplace le Code File existant
   `Navire_AdminConsole`. Il importe la section ci-dessus et la section
   Lib ci-dessous, et ajoute les onglets « Amb. » et « Lib ». Charte NAVIRE AI
   (Inter, pastilles, couleurs d'état) ; l'onglet Carts (paniers MEOLES) est
   retiré.
3. `framer/Navire_Lib.tsx` → Code File nommé `Navire_Lib` (section « Lib »).
   Déjà branchée dans `Navire_AdminConsole.tsx` ; dans une copie plus
   ancienne de la console, quatre lignes l'activent :
   ```ts
   import { LibSection } from "./Navire_Lib.tsx"          // en tête
   | "lib"                                                // type Section
   { id: "lib", label: "Lib" },                           // SECTIONS
   {section === "lib" && <LibSection />}                  // rendu de ConsoleUI
   ```

4. `framer/Navire_Professeurs.tsx` → Code File nommé `Navire_Professeurs`
   (section « Prof. »), déjà importé par `Navire_AdminConsole`.

5. `framer/Navire_Mails.tsx` → Code File nommé `Navire_Mails` (section
   « Mails »), déjà importé par `Navire_AdminConsole`. Rédiger un mail,
   cocher une ou plusieurs catégories (tous les comptes, newsletter,
   abonnés, ambassadeurs, professeurs, Prép'AdJuris par niveau, matière ou
   groupe), joindre des fichiers (8 Mo au total), vérifier l'aperçu, s'envoyer
   un test, puis envoyer. Le mail part de l'expéditeur Brevo de NAVIRE, dans le
   gabarit des mails automatiques, signé avec la photo de profil et le pseudo
   de l'admin qui envoie. Mise en forme : ligne vide = paragraphe, `## Titre`,
   `- liste`, `**gras**`, `*italique*`, `[texte](https://…)`,
   `[bouton: Texte](https://…)`, `{prenom}`. Routes : `/admin/mailing/*`.
   **Autres destinataires** (hors comptes NAVIRE, ex. inscrits d'un Google
   Forms) : « Importer un fichier » (.xlsx, .csv, .tsv, .txt — export des
   réponses Google Forms compris), « Coller / saisir » (une personne par
   ligne, ou colonnes copiées d'un tableur), « Lien Google Sheets » (feuille
   partagée « Tous les utilisateurs disposant du lien »), « + Une personne ».
   La colonne email (« Adresse e-mail », « Email »…) et les colonnes Prénom /
   Nom (ou « Nom et prénom ») sont détectées ; doublons retirés ; badge
   COMPTE / SANS COMPTE. Option cochée par défaut : les destinataires sans
   compte reçoivent sous le message un encart « Créer mon compte gratuit »
   (`/register`) ; le test et l'aperçu « Sans compte » montrent cette version.
   Routes : `POST /admin/mailing/contacts/parse`, champs `extra_recipients`
   et `invite_signup` des brouillons.

6. `framer/Navire_Categories.tsx` → Code File nommé `Navire_Categories`
   (section « Catég. »), déjà importé par `Navire_AdminConsole`.
   - **Niveaux / Universités** : les listes déroulantes de l'inscription et du
     profil (`GET /meta/options`). Ajouter, renommer (les comptes qui portaient
     l'ancien libellé suivent), réordonner, masquer, supprimer. La table est
     remplie au premier démarrage avec les anciens préréglages, plus
     « Doctorant ».
   - Un niveau marqué **à vérifier** n'est jamais appliqué d'office : le
     choisir (inscription ou profil) ouvre une demande. On règle le badge
     affiché et la consigne montrée à l'élève.
   - **Vérifs** : demandes en attente (pastille jaune = nombre), message et
     justificatif de l'élève. « Valider » pose le niveau et le badge sur le
     compte et prévient l'élève par mail ; « Refuser » envoie le motif ;
     « Retirer le statut » l'enlève après coup.
   Routes : `/admin/options`, `/admin/verifications`. Côté élève :
   `POST /users/me/verifications` (label, message, proof), et `GET /auth/me`
   renvoie `badges`, `is_doctorant`, `pending_verifications`.

7. `framer/Navire_Avis.tsx` → Code File nommé `Navire_Avis` (section
   « Avis »), déjà importé par `Navire_AdminConsole`. Chaque avis est relié à
   un vrai compte NAVIRE : le pseudo et la photo affichés sur la page
   d'accueil sont ceux du compte. Sous-titre vide : niveau · fac du compte.
   Routes : `GET/POST /admin/avis`, `PATCH/DELETE /admin/avis/{id}`. Côté
   page : `GET /landing/avis`.

## Inscription et accueil (`inscription.html`)

Embed HTML de la page d'inscription, dessiné pour 440 × 577. Après la
création du compte, l'embed enchaîne l'accueil au lieu de rediriger :

1. tour rapide (NAVIRE AI, Lib, QCM et flashcards, veille et classement) ;
2. photo de profil (`POST /users/me/avatar`) et bio (`PATCH /users/me`) ;
3. liaison Discord : code de liaison (`POST /users/me/discord-code`), l'étape
   passe toute seule en « lié » quand le bot a fait la liaison ;
4. Prép'AdJuris : « Découvrir » mène à `PREPA_ADJURIS_URL`, « Mon espace » à
   `REDIRECT_AFTER_REGISTER`.

Chaque étape se passe. La fin (ou « Passer ») appelle
`POST /users/me/onboarding` ; `GET /auth/me` renvoie `onboarding_done`, et un
compte existant qui se reconnecte via Google/Facebook ne revoit pas
l'accueil. Les comptes créés avant cette version sont marqués « accueil
terminé ».

## `/professeurs` : espace des chargés de TD

**Embed HTML, comme l'ambassadeur.** Coller `professeurs.html` dans un Embed
HTML de la page `/professeurs` (servi aussi par l'API :
`GET /professeurs/embed`). Même charte que `ambassadeur.html`.
Réglage `CONFIG.INSCRIPTION_URL` : page du formulaire Prép'AdJuris
(`/subscribe`, `subscribe.html` ; `adjuris.html` comprend aussi ces paramètres), à laquelle une fiche ajoute `?prof=<slug>&matiere=<clé>`.

Page publique **Nos professeurs** (visiteur non connecté, ou compte étudiant) :
cartes filtrables par niveau, fiche complète à `/professeurs#slug` (statut,
formation, présentation, et par matière le créneau, les prochaines séances,
« S'inscrire à la Prép'AdJuris »). Lien de partage avec aperçu :
`<API>/p/<slug>`. La connexion professeur passe par le lien « Espace
professeur » sous les cartes.

Côté professeur, deux rubriques de plus :

- **Présences** : ses cours des 60 derniers jours, qui était là. Le bot relève
  chaque minute le salon vocal du groupe pendant un cours lancé depuis
  `#cours-start` ; présent dès 5 minutes (`PREPA_PRESENCE_MIN_MINUTES`).
  Correction pendant 48 h (`PREPA_PRESENCE_CORRECTION_HEURES`), jamais sur un
  mois versé.
- **Profil public** : sa fiche (photo, statut, poste, expérience, formation,
  présentation, LinkedIn, nom complet ou prénom + initiale). Il la soumet,
  la console la publie.

Côté console, onglet « Prof. » :

- **Groupes** : un groupe par matière est créé au premier démarrage, avec son
  salon Discord. Champ **Salon vocal** : identifiant (ou lien) du salon où le
  bot relève la présence. On peut en ajouter d'autres (plusieurs groupes pour une même
  matière), renommer, changer le salon Discord, ajouter des liens (Drive,
  visio…), désactiver ou supprimer (refusé si le groupe a des documents). Un
  étudiant est dans le premier groupe actif de sa matière, sauf si on le
  change de groupe depuis la liste des étudiants du groupe.
- **Professeurs** : attacher un compte NAVIRE existant par son email, avec le
  grade « ChargéTD » (repris sur le compte), et un ou plusieurs groupes.
  Taux du prévisionnel par groupe : € par séance + € par étudiant et par
  séance (0 € par défaut, `PROF_REMU_SEANCE_CENTS`, `PROF_REMU_ETUDIANT_CENTS`).
  Suspendre coupe l'accès à l'espace ; détacher rend au compte le grade
  « Primo » (refusé dès qu'un mois a été versé : suspendre à la place).
- **Cours** : les cours du mois, la présence de chacun, corrigeable sans
  limite de temps (sauf mois versé) ; « + Cours oublié » crée un cours passé.
- **Fiches** : fiches publiques des professeurs. Version en ligne et nouvelle
  version côte à côte ; publier ou refuser avec un motif (email au
  professeur), badge « Vérifié », masquer, ordre du catalogue.
- **Rémunérations** : tableau de pilotage de tous les professeurs, mois par
  mois et groupe par groupe : montant calculé, montant fixé (saisi à la main,
  il remplace le calcul ; vide = retour au calcul), montant retenu, note.
  **Rien ne passe par Stripe** : on fait le virement, puis on coche les lignes
  et « Marquer versé » (avec la référence du virement) fige le montant.
  « VERSÉ » annule un versement. Un mois sans séance peut aussi recevoir un
  montant (prime, rattrapage). Export CSV. Le professeur voit les montants
  retenus, et les mois « versé » ou « ajusté ».
  Trois montants : **Prévu** (tout le mois), **Acquis** (séances faites) et
  **À verser** (acquis d'un mois clos, c'est-à-dire dont le prélèvement des
  élèves est passé, pas encore versé). Les mois en cours ou futurs portent
  l'étiquette « PRÉVU » et ne sont jamais dans « À verser ».
  « Détail » sur une ligne : séance par séance, élèves comptés, cours
  Discord et extras, et l'encaissement de chaque élève lu dans son
  échéancier et les impayés signalés par Stripe : encaissé, à venir, impayé,
  historique (inscription sans échéancier, gérée directement dans Stripe :
  à vérifier), offert. Part professeur, part NAVIRE attendue (hors impayés)
  et marge, ajustement compris. Export CSV du détail.

Côté professeur : vue d'ensemble, groupes (bouton Discord, liens),
étudiants (recherche, filtre par groupe), documents et rémunération. Le
prévisionnel suit le calendrier des séances de la facturation (agenda de la
matière) : par séance, le montant fixe plus le montant par étudiant inscrit
avant la séance, mois par mois jusqu'à la fin du programme.
En haut, le solde prévisionnel du mois en cours ; un clic sur un mois ouvre
le détail de ses séances (élèves comptés, extras, calcul de la part au
centime, ajustement). Le professeur ne voit ni l'encaissé ni la part NAVIRE.

**Aperçu admin** : un compte admin qui ouvre `/professeurs` choisit un
professeur (liste de tous les professeurs, actifs ou suspendus) et voit son
espace tel qu'il le voit : vue d'ensemble, groupes, étudiants, documents,
devoirs, rémunération. Un bandeau bleu rappelle l'aperçu et permet de
changer de professeur ou de le quitter. Lecture seule : dépôt, retrait et
correction sont masqués, et l'API refuse toute écriture (seules les routes de
lecture acceptent `voir_comme`). Le choix est retenu dans le navigateur.

Un PDF déposé est publié tout de suite pour les étudiants du groupe : sur
NAVIRE Lib, il devient un document lu comme un cours, avec la pastille
« Prépa » (bibliothèque et vue Prépa). Les autres groupes de la matière ne
le voient pas. Seul le professeur qui l'a déposé peut le retirer.

**Devoirs** : les copies (PDF) rendues par les étudiants depuis la vue Prépa
de NAVIRE Lib arrivent chez les professeurs de leur groupe (et par mail).
Filtres « À corriger / Corrigées / Toutes » ; pour chaque copie : l'ouvrir,
écrire un commentaire, mettre une note (texte libre : « 14/20 »), joindre une
copie corrigée (PDF), puis « Rendre la correction » : l'étudiant reçoit un
mail et retrouve tout dans son onglet Devoirs. « Remettre à corriger » rouvre
la copie. Les admins voient toutes les copies. Routes :
`GET /professeurs/me/devoirs`, `PATCH /professeurs/devoirs/{id}`,
`POST|GET|DELETE /professeurs/devoirs/{id}/correction`,
`GET /professeurs/devoirs/{id}/download`.

## `/prepa` : onglet Prépa

**Embed HTML.** Coller `prepa.html` dans un Embed HTML de la page `/prepa`.
Liens du bloc `CONFIG` : `LIB_URL`, `FACTURES_URL` (profil, `?onglet=factures`),
`ADJURIS_URL`, `LOGIN_URL`. Liens directs : `/prepa?onglet=copies|rendre|cours|factu`,
`/prepa?copie=ID`.

- **Calendrier** : séances de l'agenda de la console (semaine, mois ; liste
  sur téléphone). Annulée : barrée. Déplacée : la date d'origine reste
  affichée (`date_initiale`, posée par tout déplacement dans la console).
  « En cours » quand le professeur a lancé le cours sur Discord.
- **Copies** : l'étudiant dépose un `.docx` ou un PDF texte ; NAVIRE le met en
  forme (un fichier illisible est refusé). Une fois la correction rendue :
  révisions (barré, ajout en vert, surligné) dans le texte, commentaires du
  correcteur dans la marge avec sa photo de profil, note et appréciation en
  tête. Téléchargement `.docx` (révisions et commentaires Word natifs) ou `.pdf`.
- **Cours** : cours suivis depuis Lib (« Suivre dans Prépa ») et cours de la
  classe ; ils s'ouvrent dans Lib.
- **Facturation** : prochain prélèvement par matière, impayés, lien factures.
- **Vue étudiant** (comptes admin) : case à cocher / décocher en bas du menu ;
  cochée, l'onglet s'affiche comme pour un étudiant du niveau choisi (L1, L2,
  L3, M1), inscrit à toutes les matières du niveau, en lecture seule. Le
  choix est retenu dans le navigateur.
- **Épreuves** : planifiées par le professeur (ouverture, disponibilité,
  durée) ou entraînement libre (dissertation 3 h, commentaire d'arrêt 3 h,
  cas pratique 3 h, fiche d'arrêt 1 h 15). Écran épuré : chrono lumineux,
  l'étape en cours en une phrase, la suivante en petit et en grisé, détails
  de l'étape à la demande, sujet en panneau. Les étapes s'ajustent à la durée
  choisie. Le chrono est tenu par le serveur (reprise après rechargement) ;
  « Rendre ma copie » envoie la copie au correcteur (« À corriger »).
  Routes : `/lib/prepa/epreuves*` et `/professeurs/epreuves*`.

Côté professeur, « Corriger » ouvre le **mode correction** : écran blanc,
texte noir ; sélectionner un passage → Commenter (C), Surligner (H), Barrer
(D), Remplacer (R), Ajouter après (A). Chaque geste est enregistré aussitôt ;
l'étudiant ne voit rien avant « Rendre la correction » (note et appréciation
générale, brouillon gardé dans le navigateur). Routes :
`GET /professeurs/devoirs/{id}/copie`, `POST /professeurs/devoirs/{id}/annotations`,
`PATCH|DELETE /professeurs/annotations/{id}`, `GET …/export?format=docx|pdf` ;
côté étudiant `GET /lib/prepa/devoirs/{id}/copie|export`,
`POST|DELETE /lib/prepa/suivis/{doc_id}`.

## `/lib` : NAVIRE Lib et Lib+

**Embed HTML, comme NAVIRE AI.** Coller `lib.html` dans un Embed HTML de la
page `/lib`. Les liens (QCM, NAVIRE AI, Actus, offres) sont dans le bloc
`CONFIG` du script. Un lien vers un cours précis : `/lib?doc=12`, avec
`&mode=lib` pour l'ouvrir dans Lib (si l'Embed ne voit pas l'adresse de la
page, utiliser `NavireEmbed` réglé sur « NAVIRE Lib », qui la lui transmet).

Charte : bleu et blanc uniquement (pas de violet ni de jaune).

Un curseur en haut à droite passe de l'un à l'autre :

- **Lib** (tout compte) : consultation. Le cours entier, sans point de
  passage ni Elo. Les documents réservés à Lib+ n'y figurent pas.
- **Accès d'un document** (console, onglet Lib, fiche du document, et à
  l'import ; filtre « Accès » au-dessus de la liste) :
  - **Gratuit sans compte** : lisible en entier par un visiteur ;
  - **Gratuit avec compte** (par défaut) : le visiteur reçoit le début
    (`LIB_VISITEUR_PCT` %, 15 par défaut, au moins `LIB_VISITEUR_MIN` blocs,
    4) ; après quelques secondes de lecture, la page se floute et une petite
    fenêtre en verre propose de créer son compte gratuitement ou de se
    connecter ;
  - **Prép'AdJuris / membres** : Lib+ (inscrits Prép'AdJuris actifs, abonnés
    NAVIRE AI et NAVIRE AI+).
  API : `acces` (`libre` | `compte` | `membre`) dans `/lib/catalogue`,
  `/lib/admin/documents*` ; `PATCH /lib/admin/documents/{id}` avec
  `{"acces": "libre"}` ; champ `acces` à l'import.
- **Lib+** (abonnés NAVIRE AI, NAVIRE AI+, ou inscrits AdJuris actifs ; les
  comptes gratuits voient la page d'offre) : tous les documents, et les points
  de passage intégrés au cours, sans fenêtre. Chaque point de passage pose
  **une seule question** ; tant qu'elle n'est pas réussie, la suite reste
  floutée. Un nouvel essai tire une autre question de la réserve du point de
  passage. Après **3 échecs** (`LIB_ESSAIS_MAX`), l'élève peut passer à la
  suite, sans gagner d'Elo. Une fois le point de passage franchi, un chat
  NAVIRE AI s'ouvre dessous : il répond à partir de l'extrait lu
  (`POST /lib/chat`, même quota quotidien que NAVIRE AI).
- **Mes fichiers** : les PDF que l'élève a déposés dans « Mes fichiers »
  apparaissent en tête de sa bibliothèque (lui seul les voit), dans Lib comme
  dans Lib+. Le PDF est lu à la première ouverture. En Lib+, des points de
  passage s'y placent tout seuls (parties du document, sinon tous les
  `LIB_PERSO_MOTS` mots, 1 200 par défaut) et l'IA rédige la question quand
  l'élève y arrive. Pas d'Elo sur ses propres fichiers. Fichier supprimé ou
  expiré : le document disparaît de Lib.
- **Pass admin** (comptes admin) : Lib+ ouvert sans abonnement, aucun verrou
  d'Elo, bouton « Passer (admin) » sur chaque point de passage dès la première
  question, et les brouillons s'ouvrent en aperçu (étiquette « Brouillon »).

- **Prépa** (inscrits Prép'AdJuris actifs) : l'espace Prépa a son propre
  onglet (`/prepa`, `prepa.html`). Lib garde les documents de l'espace Prépa
  (pastille « Prépa », lus comme un cours), un bandeau et une entrée de menu
  vers `/prepa`, et le bouton **« Suivre dans Prépa »** sous le titre d'un
  cours. Les anciens liens `/lib?prepa=edt|cours|devoirs` redirigent vers `/prepa`.
  Un cours Lib est « de la classe » si sa matière (ou son titre) reprend le
  nom d'une matière Prép'AdJuris de l'élève (ex. « Introduction au droit »),
  ou si son niveau est celui de l'élève (champ niveau du document : L1…).
- **Voir comme** (comptes admin seulement, en bas du menu) : Admin, L1, L2,
  L3, M1. En L1, la bibliothèque est celle d'un étudiant (brouillons
  masqués) et la vue Prépa celle d'un inscrit à toutes les matières de L1,
  avec tous les documents, y compris ceux d'un seul groupe (étiquetés). Un
  bandeau bleu rappelle l'aperçu ; « Quitter l'aperçu » revient au pass
  admin. Le serveur ignore ce réglage pour tout autre compte.

Côté console, onglet « Lib » : importer un `.docx` (conseillé : gras,
italiques, tableaux et surlignage sont repris) ou un `.pdf`, et cocher
« Réservé à Lib+ » pour les documents en plus (modifiable ensuite avec
« Réserver à Lib+ » / « Ouvrir à Lib »). Le serveur :

- découpe le cours en blocs (étapes, titres, chapitres, paragraphes numérotés
  « 3. Intitulé.- », textes cités, tableaux) et refait le plan ;
- surligne articles, décisions et textes (lois, règlements, directives) ;
- place un point de passage à chaque « POINTS DE PASSAGE » et tire la réserve
  de questions du tableau qui suit (sinon : fin de chaque grande partie) ;
- le k-ième point de passage demande k × palier Elo et en rapporte une
  récompense (réglables à l'import puis point par point).

Tant qu'un point de passage n'est pas franchi, l'API n'envoie pas la suite :
l'embed n'en reçoit que quelques blocs, affichés floutés sous la question. Les
questions s'éditent dans la console, ou se génèrent avec l'IA
(`OPENAI_MODEL_LIB`, sinon `OPENAI_MODEL`). « Nouvelle version » remplace le
fichier en gardant points de passage et progression des élèves.

## `/classement` : classement des joueurs

**Embed HTML, comme NAVIRE AI.** Coller `classement.html` dans un Embed HTML
de la page `/classement` (servi aussi par l'API : `GET /leaderboard/embed`).
Même DA que l'accueil, Lib et le profil : bleu et blanc, aucun fond de page.

- **Cartes profil** : bannière du profil, photo qui la chevauche, place, nom,
  fac, Elo (ou Elo gagné sur 30 / 7 jours) et gain sur 7 jours. Le top 3 en
  grandes cartes, puis 5 cartes par ligne sur PC, 4 puis 3 sur téléphone
  (selon la largeur de l'embed). Ex aequo au même rang.
- **Filtres** : Général / 30 jours / 7 jours ; Tous / Ma fac (connecté).
- **Ta place** rappelée en haut quand ta carte n'est pas affichée.
- **Voir plus** : 25 cartes de plus à chaque clic (200 joueurs chargés).
- Un clic sur une carte ouvre le profil (`PROFIL_URL?u=<id>`).

Données : `GET /leaderboard/classement?periode=general|30j|7j&limit=…[&fac=…]`,
qui renvoie pour chaque joueur la photo et la bannière (`banner_url`, vide
sans bannière). Sans connexion, le classement reste visible, sans « Ma fac ».

## Côté Stripe

Le webhook `/subscriptions/webhook` doit aussi recevoir `charge.refunded` et
`charge.dispute.created` (annulation de la commission d'un paiement remboursé
ou contesté).

## Page profil — paramètres du compte

**Embed HTML.** Coller `profil.html` dans l'Embed HTML de la page profil
(remplace la version précédente). Le lien « Voir les offres » est dans le bloc
`CONFIG` du script.

La roue ouvre trois onglets :

- **Abonnement** : NAVIRE AI et Prép'AdJuris, avec l'état, la carte, le
  prochain prélèvement, et les actions (changer de carte, résilier, réactiver,
  changer de formule). Source : `GET /subscriptions/billing`.
- **Factures** : les 12 dernières, avec le PDF et le lien de règlement.
- **Sécurité** : adresse, méthode de connexion, mot de passe.

« Changer de carte » ouvre une page Stripe (`POST /subscriptions/payment-method`)
où l'élève enregistre sa carte sans payer. Stripe le ramène sur la page profil
avec `?billing=card_updated`, et l'onglet Abonnement se rouvre. L'adresse de
retour est celle de la page (si elle est sur le domaine du site), sinon
`STRIPE_ACCOUNT_RETURN_URL` (par défaut `{FRONTEND_URL}/profil`).

En cas d'impayé, une alerte rouge s'affiche sous l'en-tête du profil et mène
directement à l'onglet Abonnement.



## Onglet Fichiers

**Embed HTML unique.** Coller `fichiers.html` dans un Embed HTML de l'onglet
Fichiers (servi aussi par l'API : `GET /files/embed`). Il remplace les deux
anciens embeds (zone de dépôt + grille « Mes fichiers »). Il reprend la
connexion du site (`navire_token`) et agrandit lui-même son iframe à la
hauteur de l'écran, comme NAVIRE Lib (rien à régler dans Framer).
- **Téléphone** (cadre de moins de 700 px) : gestion simple uniquement, sans
  panneau latéral ni bascule de vue. Une liste par section, les dossiers,
  puis les fichiers ; un fichier s'ouvre en plein écran ; ajout et
  suppression toujours accessibles.

- **Panneau latéral** rabattable (bouton en haut à gauche, état retenu par
  navigateur) : l'arborescence de tout ce que l'élève peut lire.
- **Vue Lecture** : un onglet « Carte » fixe (graphe de tous les documents :
  sections, dossiers, fichiers, liens entre documents d'une même matière ;
  zoom à la molette, déplacement à la souris, survol = voisins), puis un
  onglet par fichier ouvert : PDF dans le lecteur, actu de veille mise en
  page, cours NAVIRE Lib lu directement (mêmes règles que la Lib : Lib+,
  Elo, points de passage, la suite floutée renvoie vers NAVIRE Lib).
- **Mode téléphone** décidé par la largeur de l'écran, pas du cadre : sur PC
  la vue complète reste même dans un cadre étroit.
- **Vue Classeur** : dossiers et fichiers en grille, fil d'Ariane, aperçu en
  surimpression.
- **Écriture** : seulement ajouter (bouton, glisser-déposer n'importe où) ou
  supprimer un PDF de « Mes fichiers » (confirmation dans une petite fenêtre
  en verre). Pas de renommage ni d'édition. Le reste est en lecture seule.

Ce qui est listé (`GET /files/explorer`), uniquement pour l'utilisateur
connecté : ses PDF (+ quota), les documents Prép'AdJuris de ses matières et
de son groupe, ses copies et corrigés (statut, note, commentaire), la Prépa
NAVIRE si son accès est actif (cours, sujets, corrigés publiés, ses copies),
la veille (actus enregistrées + 60 dernières, par rubrique), le catalogue
NAVIRE Lib publié. Chaque PDF est relu par sa route habituelle, qui revérifie l'accès
côté serveur (`/files/{id}/download?inline=1`,
`/prepa/adjuris/ressources/{id}/download`, `/lib/prepa/devoirs/{id}/…`).

Le PDF ajouté prévient les autres embeds (`navire-files-updated`,
`navire_files_refresh`), et l'onglet se recharge quand un autre embed en fait
autant.

## `demo/` : aperçus sans API

`demo/demo-prepa.html` et `demo/demo-professeurs.html` : les embeds Prépa et
professeurs avec une API simulée dans le navigateur (aucun appel réseau),
pour les ouvrir et cliquer sans compte. À ne pas coller dans Framer.

## Défilement des embeds Prépa, professeurs et Lib

C'est la page du site qui défile, pas l'embed : l'embed prend la hauteur de
son contenu, la barre latérale et la barre du haut suivent la partie visible
de l'écran. Si l'embed ne peut pas accéder à la page du site (iframe d'une
autre origine), il garde la hauteur de l'écran et son contenu défile dedans.
La bande « aperçu / vue étudiant » des admins est une bande de verre discrète.

## Hub de gestion : réglages Render

| Variable | Rôle |
|---|---|
| `RENDER_API_KEY` | Carte Render : services, déploiements, bouton « Déployer » (Render → Account Settings → API Keys). Sans elle, seul le commit en ligne s'affiche |
| `GESTION_SITES` | Sites surveillés, `Nom\|URL` séparés par des virgules. Défaut : NAVIRE (navire-ai.com) et son API |
| `RENDER_SERVICES` | Services Render affichés (ids `srv-…` ou noms, séparés par des virgules). Défaut : ceux dont le nom contient « navire » |
| `TRACK_HOSTS` | Domaines mesurés par le pixel (défaut `navire-ai.com,www.navire-ai.com` ; `*` = tous) |
| `TRACK_EXCLUDE` | Chemins jamais mesurés (défaut `/console`) |

Stripe et Brevo reprennent `STRIPE_SECRET_KEY` et `BREVO_API_KEY`. Les
réponses des services extérieurs sont gardées quelques minutes en cache.

**Pixel de visites** : coller une fois dans Framer → Site Settings → Custom
Code → *End of `<body>`* :

```html
<script defer src="https://navire-app-api.onrender.com/t/navire.js"></script>
```

Sans cookie ni IP enregistrée (empreinte de visiteur renouvelée chaque jour,
session dans le `sessionStorage`), robots ignorés, vues purgées après
13 mois. Case « Ne pas compter mes visites sur ce navigateur » dans l'onglet
Visites (`localStorage.navire_no_track`).

**URSSAF** : estimation pour préparer la déclaration, pas la déclaration
elle-même. Taux par défaut (BNC 26,1 % + CFP 0,2 %, BIC services 21,2 %,
vente 12,3 %) et seuils (franchise TVA 37 500 € / 41 250 €, plafond
77 700 €) modifiables dans les réglages : à vérifier chaque année.

**Livre de recettes** (Gestion → Livre de recettes) : tenu tout seul depuis
Stripe (synchro toutes les heures et à l'ouverture de la page), table
`gestion_livre`. Une ligne par encaissement, dans l'ordre des dates : n°,
date, client, email, nature (lignes de la facture), n° de facture, mode de
règlement (carte, SEPA…), montant brut, frais Stripe, net, type (paiement,
remboursement en négatif, litige), origine, note. Les encaissements hors
Stripe (virement, espèces, chèque) et les notes se saisissent dans la
console. **Télécharger Excel** donne exactement le tableau affiché (même
année, même mois), avec un onglet « Récap » par mois.

**Google Sheet** : la carte « Google Sheet » de la page donne un script Apps
Script à coller dans la feuille (Extensions → Apps Script), puis menu
NAVIRE → Activer la synchro auto. La feuille lit
`GET /gestion/livre/sheet?year=` avec un jeton secret (en-tête
`X-Navire-Token`, régénérable) et réécrit les onglets « Recettes AAAA » et
« Récap AAAA » toutes les heures : les mêmes lignes que la console et
l'export Excel.
