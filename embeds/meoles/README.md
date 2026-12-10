# MEOLES — embeds Carrd

Cinq petits blocs indépendants, chacun bien sous la limite de taille d'un embed Carrd
(entre 5 000 et 11 000 caractères). Style « tech » : noir, typo Inter Tight + JetBrains Mono,
étiquettes numérotées, accent vert acide `#d7ff3a`.

| Fichier | Élément Carrd | Où |
|---|---|---|
| `01-header.html` | Embed › Code, Style **Hidden**, **Body end** | n'importe où (s'affiche en haut, fixe) |
| `02-cookies.html` | Embed › Code, Style **Hidden**, **Body end** | n'importe où |
| `03-galerie.html` | Embed › Code, Style **Inline** | à la place de l'ancienne galerie, dans la section `#collection` |
| `04-rdv.html` | Embed › Code, Style **Inline** | dans une section nommée `rdv` |
| `05-footer.html` | Embed › Code, Style **Hidden**, **Body end** | n'importe où (s'ajoute en bas de page) |

## Installation (Carrd Pro)

1. Supprimer l'ancien header, l'ancien footer et l'ancienne galerie d'images.
2. Pour chaque fichier : **+ Add Element › Embed**, Type **Code**, coller le contenu, régler Style / emplacement comme ci-dessus.
3. Nommer les sections (Section break › ID) : `collection`, `custom`, `maison`, `rdv` ; les liens du header et du footer pointent dessus.
4. Les réglages de chaque bloc sont en haut de son `<script>` (bloc `RÉGLAGES`) : liens, Instagram, textes, photos de la galerie, identifiant Google Analytics.
5. Publier.

## Prise de rendez-vous

Le formulaire envoie à `POST https://navire-app-api.onrender.com/meoles/rdv/submit`
(`app/meoles_site/rdv_routes.py`). L'API envoie via Brevo (clé `BREVO_API_KEY_MEOLES`) :

- la demande à **meoles.shop@gmail.com** (répondre au mail répond directement au client) ;
- un accusé de réception au client.

Variables facultatives sur Render : `MEOLES_RDV_TO` (destinataire), `MEOLES_RDV_SENDER`
(expéditeur, doit être validé chez Brevo ; par défaut `contact.meoles@gmail.com`),
`MEOLES_RDV_CORS_ORIGINS` (par défaut `https://meoles.com,https://www.meoles.com`) et
`MEOLES_RDV_CORS_REGEX` (par défaut tous les `*.carrd.co`).

Si l'API ne répond pas, le formulaire ouvre la messagerie du client avec un mail
prérempli vers meoles.shop@gmail.com : aucune demande n'est perdue.

## Cookies

Bandeau avec **Refuser / Accepter / Personnaliser** au même niveau (règles CNIL), choix
gardé 6 mois dans le navigateur (`meoles_consent`). Google Analytics n'est chargé
qu'après accord, si `GA_ID` est renseigné. Un lien vers `#cookies` rouvre le panneau
(le footer en contient un). Si une mesure d'audience est activée dans les réglages
Carrd, elle ne passe pas par ce bandeau : la désactiver et renseigner `GA_ID` ici.
