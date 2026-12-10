"""Génère les embeds de la landing Proche & Pro (un fichier HTML par section)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import s_hero, s_a, s_b, s_c, s_d, s_legal, s_cases, s_demos

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CONTACT = "contact@procheetpro.fr"   # adresse du bouton « Parler de mon projet » : à remplacer par la vraie

FILES = [
    ("01_hero.html", s_hero.build()),
    ("02_bandeau.html", s_a.build_marquee()),
    ("03_ce_qui_change.html", s_a.build_s1()),
    ("04_avant_apres.html", s_a.build_s2()),
    ("05_methode.html", s_b.build_s3()),
    ("06_quotidien.html", s_b.build_s4()),
    ("07_gestion.html", s_b.build_s5()),
    ("08_formules.html", s_c.build_s6()),
    ("09_suivi.html", s_c.build_s7()),
    ("10_deroule.html", s_d.build_s8()),
    ("11_faq.html", s_d.build_s9()),
    ("12_contact.html", s_d.build_s10(CONTACT)),
    # Pages juridiques : une page Framer chacune (identité de l'entreprise : ENTITY dans src/s_legal.py)
    ("13_mentions_legales.html", s_legal.build_mentions(CONTACT)),
    ("14_cgu.html", s_legal.build_cgu(CONTACT)),
    ("15_cgv.html", s_legal.build_cgv(CONTACT)),
    # Études de cas : /nos-etudes-de-cas (liste) et /nos-etudes-de-cas/ffdebat (2 embeds). Projets : CASES dans src/s_cases.py
    ("16_etudes_de_cas.html", s_cases.build_index(CONTACT)),
    ("17_ffd_hero.html", s_cases.build_ffd_hero()),
    ("18_ffd_contenu.html", s_cases.build_ffd_body(CONTACT)),
    ("19_navire_hero.html", s_cases.build_navire_hero()),
    ("20_navire_contenu.html", s_cases.build_navire_body(CONTACT)),
    ("24_meoles_hero.html", s_cases.build_meoles_hero()),
    ("25_meoles_contenu.html", s_cases.build_meoles_body(CONTACT)),
    # Sites vitrines de démonstration (commerces fictifs) : /exemples/<slug>, une page Framer sans header ni footer
    ("21_demo_boulangerie.html", s_demos.build_boulangerie()),
    ("22_demo_pressing.html", s_demos.build_pressing()),
    ("23_demo_epicerie.html", s_demos.build_epicerie()),
]
for name, html in FILES:
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(html)
    print(name, len(html))
