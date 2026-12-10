# Pressing Maria — site Framer

Projet Framer : « Pressing Maria ». Les pages sont construites dans Framer ; les
parties dynamiques sont des Code Components dont la source est ici, dans `framer/` :

| Fichier | Page | Rôle |
| --- | --- | --- |
| `PM_Repassage.tsx` | `/` | Scène 3D (three.js) : une chemise repassée au fil du défilement. Instance en largeur Fill × hauteur 400vh. |
| `PM_Tarifs.tsx` | `/tarifs` | Catalogue des prix + formulaire « sur devis ». |
| `PM_RendezVous.tsx` | `/rendez-vous` | Prise de rendez-vous en 4 étapes + suivi (`?ref=…&t=…`). Accepte `?date=AAAA-MM-JJ`. |
| `PM_Agenda.tsx` | `/agenda` | Ouvert/fermé, horaires, disponibilités des 14 prochains jours. |
| `PM_Admin.tsx` | `/admin` | Console : tableau de bord, rendez-vous, semaine, devis, catalogue, réglages. |

Chaque composant a une propriété **API** (défaut
`https://navire-app-api.onrender.com/pressing-maria`) et une case **Démo** ; dans
l'éditeur Framer, des données fictives s'affichent toujours.

## Mettre à jour un composant dans Framer

Copier le contenu du fichier dans le Code File du même nom (Assets → Code), ou
le recharger depuis la branche GitHub.

## Direction artistique

Monochrome noir / blanc cassé, dessin au trait (cintres, chemises, fer à repasser).
Encre `#0E0E0E`, papier `#F4F2ED`, gris `#6B6862`. Titres Instrument Serif,
texte Inter. Boutons en pilule, cartes arrondies 24 px.

API : voir `app/pressing_maria/README.md`.
