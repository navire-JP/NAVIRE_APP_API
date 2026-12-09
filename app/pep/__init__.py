"""
PEP — « Proche & Pro », studio web des commerces de proximité, hébergé dans l'API NAVIRE.

Paquet isolé, distinct de NAVIRE et de Kitly :
  - routes sous le préfixe /pep (aucune route NAVIRE ni /kitly ici) ;
  - configuration lue uniquement dans des variables préfixées PEP_ ;
  - fichiers statiques propres (app/pep/static), servis par /pep/static/<nom>.

Point d'entrée : app.pep.router.router (inclus par app/main.py).
Documentation : app/pep/README.md.
"""
