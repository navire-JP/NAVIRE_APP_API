from base import *
from s_demos import DEMOS

# ---------------- Études de cas ----------------
# Page liste /nos-etudes-de-cas (une carte par projet) et une page par projet /nos-etudes-de-cas/<slug>.
# Une page projet = deux embeds Framer : « … hero [sombre] » (bandeau couleur du client) puis « … contenu [clair] ».
# Ajouter un projet : une entrée dans CASES + ses deux embeds dans build.py + une page Framer.
# Les images sont hébergées par Framer (framerusercontent.com) ; leurs sources sont dans embeds/pep/img/<slug>/.

FFD = {
    "slug": "ffdebat",
    "name": "Fédération Francophone de Débat",
    "short": "FFD",
    "site": "ffdebat.org",
    "url": "https://ffdebat.org",
    "color": "#7a1626",       # bordeaux de la FFD
    "color_dark": "#3b0a11",
    "logo": "https://framerusercontent.com/images/bWAaAiEuL9K0m90DTAxeZLVGKU.png",
    "photo": "https://framerusercontent.com/images/PYdeMmvxVdyiHwloTdBmbdMZdU.jpg",
    "title": "Fédération Francophone de Débat : une vitrine à la hauteur de l’art oratoire",
    "card_title": "FFD : donner à la première fédération d’éloquence de France un site à la hauteur de sa parole",
    "card_stat": ("+90", "associations réunies sur un même site"),
    "sector": "Association · éloquence et débat",
    "scope": "Refonte du site, identité éditoriale, parcours d’inscription",
    "img": {
        "actus": ("https://framerusercontent.com/images/qxXeNOmNEokitd9CMgAfB7Xdw.jpg", 1200, 908),
        "president": ("https://framerusercontent.com/images/VIm7PO8e46dThCe2C66rEExdYTs.jpg", 1200, 767),
        "parcours": ("https://framerusercontent.com/images/y5hdcUaahb2jwQ6pNRDfpqFlu6c.jpg", 1200, 700),
        "evenements": ("https://framerusercontent.com/images/YqJZn9chYWdSivsB37HAkOd3wM.jpg", 1200, 500),
        "regions": ("https://framerusercontent.com/images/hHZc6SeRsxFiN6u8EFYMAOhV6uw.jpg", 1200, 817),
        "champs": ("https://framerusercontent.com/images/HvAoKvS4Rv7SozeN8ycOiCVtXM.jpg", 1200, 475),
        "mobile": ("https://framerusercontent.com/images/OVW9EZAWKAX2yuvjYpkmEms9nw.jpg", 390, 844),
    },
    "stats": [("+90", "associations adhérentes"), ("7", "antennes régionales"), ("+7 000", "adhérents étudiants et jeunes actifs"), ("20", "pays où la FFD est présente")],
}

CASES = [FFD]


def mock(img, url, alt, cls=""):
    src, w, h = img
    return ('<figure class="mock %s"><div class="mock-bar"><i></i><i></i><i></i><span>%s</span></div>'
            '<img src="%s" width="%d" height="%d" alt="%s" loading="lazy"></figure>') % (cls, url, src, w, h, alt)


def phone(img, alt):
    src, w, h = img
    return '<figure class="phone"><img src="%s" width="%d" height="%d" alt="%s" loading="lazy"></figure>' % (src, w, h, alt)


CASES_CSS = r"""
  #pp .mock { margin: 0; background: #fff; border-radius: 14px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,.08), 0 12px 32px rgba(0,0,0,.12); border: 1px solid rgba(10,10,10,.08); }
  #pp .mock-bar { display: flex; align-items: center; gap: 6px; height: 34px; padding: 0 12px; background: #f5f5f4; border-bottom: 1px solid #ececec; }
  #pp .mock-bar i { width: 9px; height: 9px; border-radius: 50%; background: #d6d6d3; }
  #pp .mock-bar span { margin-left: 10px; padding: 3px 12px; border-radius: 99px; background: #fff; color: var(--mut); font-size: 11.5px; }
  #pp .mock img { display: block; width: 100%; height: auto; }
  #pp .phone { margin: 0; border-radius: 34px; padding: 10px; background: #0a0a0a; box-shadow: 0 20px 50px rgba(0,0,0,.22); }
  #pp .phone img { display: block; width: 100%; height: auto; border-radius: 25px; }
  #pp .arrow { position: absolute; top: 22px; right: 22px; width: 38px; height: 38px; border-radius: 50%; background: rgba(255,255,255,.14); display: flex; align-items: center; justify-content: center; color: #fff; transition: background .2s, transform .2s; }
  #pp .arrow svg { width: 15px; height: 15px; }
  #pp .chip { display: inline-flex; align-items: center; justify-content: center; width: 56px; height: 56px; border-radius: 14px; background: #fff; box-shadow: 0 6px 16px rgba(0,0,0,.14); }
  #pp .chip img { display: block; height: 40px; width: auto; }
  #pp .chip.full { overflow: hidden; }
  #pp .chip.full img { width: 100%; height: 100%; }
  #pp .chip.clear { background: transparent; box-shadow: none; }
"""

ARROW_UR = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 11 11 5M6 5h5v5"/></svg>'

# ---------------- Page liste ----------------
INDEX_CSS = CASES_CSS + r"""
  #pp .ix { background: var(--paper); padding: 150px 0 112px; }
  #pp .ix h1 { font-size: clamp(32px, 3.6vw, 48px); font-weight: 600; letter-spacing: -.03em; line-height: 1.1; margin: 12px 0 0; max-width: 820px; }
  #pp .ix-head { display: grid; grid-template-columns: 1.15fr .85fr; gap: 56px; align-items: end; }
  #pp .ix-head .intro { margin: 0; }
  #pp .cards { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 56px; }
  #pp .card { position: relative; display: block; min-height: 400px; border-radius: 20px; overflow: hidden; color: #fff; text-decoration: none; background: var(--c); isolation: isolate; }
  #pp .card.big { grid-column: 1 / -1; min-height: 460px; }
  #pp .card::before { content: ""; position: absolute; inset: 0; z-index: -1; background: radial-gradient(90% 120% at 0% 0%, rgba(255,255,255,.12), transparent 60%), linear-gradient(160deg, transparent 40%, var(--cd) 100%); }
  #pp .card-in { position: relative; z-index: 2; display: flex; flex-direction: column; height: 100%; min-height: inherit; padding: 28px; max-width: 470px; }
  #pp .card h2 { font-size: 20px; font-weight: 500; letter-spacing: -.015em; line-height: 1.35; margin: 22px 0 0; max-width: 440px; color: #fff; }
  #pp .card .st { margin-top: auto; padding-top: 40px; }
  #pp .card .st b { display: block; font-size: clamp(44px, 5vw, 64px); font-weight: 600; letter-spacing: -.04em; line-height: 1; font-variant-numeric: tabular-nums; }
  #pp .card .st span { display: block; margin-top: 8px; font-size: 14px; color: rgba(255,255,255,.75); }
  #pp .card .shot { position: absolute; z-index: 1; right: -40px; bottom: -60px; width: 58%; transform: rotate(-2deg); transition: transform .5s cubic-bezier(.2,.8,.2,1); }
  #pp .card.big .shot { width: 52%; right: 4%; bottom: -90px; }
  #pp .card:hover .shot { transform: rotate(-2deg) translateY(-8px); }
  #pp .card:hover .arrow { background: #fff; color: var(--c); }
  #pp .card.cta { background: #f5f5f4; color: var(--ink); }
  #pp .card.cta::before { content: none; }
  #pp .card.cta h2 { color: var(--ink); font-size: 26px; font-weight: 600; letter-spacing: -.025em; }
  #pp .card.cta p { color: var(--mut); font-size: 15.5px; line-height: 1.6; margin: 14px 0 0; }
  #pp .card.cta .actions { margin-top: auto; padding-top: 32px; }
  #pp .card.cta .card-in { max-width: none; }
  #pp .card.cta.full { grid-column: 1 / -1; min-height: 0; }
  #pp .card.cta.full .card-in { display: grid; grid-template-columns: minmax(0, 1fr) auto; column-gap: 48px; align-items: center; }
  #pp .card.cta.full .card-in > * { grid-column: 1; }
  #pp .card.cta.full .actions { grid-column: 2; grid-row: 1 / span 3; padding-top: 0; margin-top: 0; }
  #pp .card.soon { background: #fff; border: 1px dashed #d6d6d3; color: var(--mut); }
  #pp .card.soon::before { content: none; }
  #pp .card.soon .card-in { justify-content: center; align-items: center; text-align: center; max-width: none; }
  #pp .card.soon b { color: var(--ink); font-size: 17px; font-weight: 600; }
  #pp .card.soon p { margin: 8px 0 0; font-size: 14.5px; max-width: 300px; }
  #pp .demos { margin-top: 112px; padding-top: 56px; border-top: 1px solid var(--line); }
  #pp .demos-h { display: grid; grid-template-columns: 1.15fr .85fr; gap: 56px; align-items: end; }
  #pp .demos-h h2 { margin-top: 12px; }
  #pp .demos-h .intro { margin: 0; }
  #pp .dg { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-top: 40px; }
  #pp .dc { position: relative; display: flex; flex-direction: column; border-radius: 20px; overflow: hidden; background: #f5f5f4; color: var(--ink); text-decoration: none; }
  #pp .dc .shot { margin: 18px 18px 0; border-radius: 12px 12px 0 0; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 10px 26px rgba(0,0,0,.1); aspect-ratio: 16 / 10; }
  #pp .dc .shot img { display: block; width: 100%; height: 100%; object-fit: cover; object-position: top left; transition: transform .6s cubic-bezier(.2,.8,.2,1); }
  #pp .dc:hover .shot img { transform: scale(1.03); }
  #pp .dc .bd { padding: 22px 22px 24px; background: #fff; border-top: 1px solid var(--line); flex: 1; display: flex; flex-direction: column; }
  #pp .dc .ex { display: inline-flex; align-self: flex-start; padding: 4px 10px; border-radius: 99px; background: #f5f5f4; font-size: 12px; font-weight: 500; color: var(--mut); }
  #pp .dc h3 { font-size: 20px; font-weight: 600; letter-spacing: -.02em; margin: 14px 0 0; }
  #pp .dc .k { font-size: 14px; color: var(--mut); margin-top: 2px; }
  #pp .dc p { color: var(--mut); font-size: 14.5px; line-height: 1.6; margin: 12px 0 0; }
  #pp .dc .go { margin-top: auto; padding-top: 18px; font-size: 14.5px; font-weight: 500; display: inline-flex; gap: 8px; align-items: center; }
  #pp .dc .go svg { width: 14px; height: 14px; transition: transform .2s; }
  #pp .dc:hover .go svg { transform: translate(2px, -2px); }
  #pp .demos-note { margin: 18px 0 0; font-size: 13px; color: var(--mut); }
  @media (max-width: 900px) {
    #pp .demos { margin-top: 80px; padding-top: 44px; }
    #pp .demos-h { grid-template-columns: 1fr; gap: 16px; }
    #pp .dg { grid-template-columns: 1fr; }
    #pp .ix { padding: 120px 0 80px; }
    #pp .ix-head { grid-template-columns: 1fr; gap: 20px; }
    #pp .cards { grid-template-columns: 1fr; }
    #pp .card.cta.full .card-in { display: flex; }
    #pp .card.cta.full .actions { padding-top: 32px; }
    #pp .card, #pp .card.big { min-height: 0; }
    #pp .card-in { height: auto; min-height: 0; padding: 24px 24px 0; }
    #pp .card .st { padding-top: 28px; }
    #pp .card .shot, #pp .card.big .shot { position: relative; right: auto; bottom: auto; display: block; width: auto; margin: 28px 24px -24px 48px; transform: rotate(-2deg); }
    #pp .card.cta .card-in, #pp .card.soon .card-in { padding-bottom: 28px; }
  }
  @media (max-width: 560px) { #pp .ix { padding: 104px 0 72px; } #pp .card .shot, #pp .card.big .shot { margin: 24px -12px -20px 24px; } }
"""


def _chipcls(c):
    return (" full" if c.get("logo_full") else "") + (" clear" if c.get("logo_clear") else "")


def case_card(c, big=False):
    return """<a class="card%s rv" href="/nos-etudes-de-cas/%s" style="--c:%s;--cd:%s" aria-label="Étude de cas : %s">
  <span class="arrow" aria-hidden="true">%s</span>
  <div class="card-in"><span class="chip%s"><img src="%s" alt="%s"></span><h2>%s</h2><div class="st"><b>%s</b><span>%s</span></div></div>
  %s
</a>""" % (" big" if big else "", c["slug"], c["color"], c["color_dark"], c["name"], ARROW_UR, _chipcls(c), c["logo"], c["short"], c["card_title"], c["card_stat"][0], c["card_stat"][1], mock(c["img"][c.get("card_img", "actus")], c["site"], "Le site " + c["site"], "shot"))


def demos_section():
    cards = "".join("""<a class="dc rv" href="/exemples/%s"><div class="shot"><img src="%s" alt="Aperçu du site %s" width="1280" height="800" loading="lazy"></div>
  <div class="bd"><span class="ex">Exemple · commerce fictif</span><h3>%s</h3><span class="k">%s</span><p>%s</p><span class="go">Ouvrir le site %s</span></div></a>""" % (d["slug"], d["img"], d["name"], d["name"], d["kind"], d["pitch"], ARROW_UR) for d in DEMOS)
    return """<div class="demos">
    <div class="demos-h rv"><div><span class="tag">Sites vitrines</span><h2>Ce que nous pouvons faire pour votre commerce.</h2></div><p class="intro">Trois sites d’exemple, conçus par notre équipe pour montrer ce qu’un site Proche &amp; Pro sait faire. Ouvrez-les : ils fonctionnent vraiment.</p></div>
    <div class="dg">%s</div>
    <p class="demos-note">Ces commerces sont fictifs : noms, adresses, prix et coordonnées sont inventés, et aucune commande n’est envoyée.</p>
  </div>""" % cards


def build_index(contact):
    cards = case_card(CASES[0], big=True) + "".join(case_card(c) for c in CASES[1:])
    # Nombre impair de petites cartes : la carte « Votre projet » occupe toute la ligne.
    full = " full" if len(CASES) % 2 == 1 else ""
    cards += """<div class="card cta%s rv"><div class="card-in"><span class="tag">Votre projet</span><h2>Et si la prochaine histoire était la vôtre ?</h2><p>Racontez-nous votre commerce : nous vous répondons avec une direction claire et la formule adaptée.</p><div class="actions"><a class="btn" href="mailto:%s?subject=Mon%%20projet%%20de%%20site">Parler de mon projet</a><a class="btn ghost" href="/#formules">Voir les formules</a></div></div></div>""" % (full, contact)
    html = """<section class="ix" data-framer-name="Études de cas [clair]"><div class="wrap">
  <div class="ix-head rv">
    <div><span class="tag">Études de cas</span><h1>Ce que nous avons construit, et ce que ça a changé.</h1></div>
    <p class="intro">Pour chaque projet : d’où partait le client, ce que nous avons mis en ligne, et comment le site sert aujourd’hui son activité.</p>
  </div>
  <div class="cards">%s</div>
  %s
</div></section>""" % (cards, demos_section())
    return page("Études de cas [clair]", "page « Nos études de cas » (16)", "  Liste des études de cas : une carte par projet. Page Framer /nos-etudes-de-cas.", INDEX_CSS, html)


# ---------------- Page projet : hero ----------------
HERO_CSS = CASES_CSS + r"""
  #pp .ch { position: relative; color: #fff; background: radial-gradient(110% 80% at 30% -10%, color-mix(in srgb, var(--c) 70%, #fff 12%) 0%, transparent 60%), linear-gradient(180deg, var(--c) 0%, var(--cd) 100%); padding: 136px 0 0; overflow: hidden; }
  #pp .crumbs { display: flex; flex-wrap: wrap; gap: 8px; font-size: 13px; color: rgba(255,255,255,.62); }
  #pp .crumbs a { color: rgba(255,255,255,.62); text-decoration: none; }
  #pp .crumbs a:hover { color: #fff; }
  #pp .crumbs span[aria-current] { color: #fff; }
  #pp .ch-grid { display: grid; grid-template-columns: 1.1fr .9fr; gap: 64px; align-items: center; margin-top: 36px; }
  #pp .ch h1 { font-size: clamp(32px, 3.8vw, 52px); font-weight: 600; letter-spacing: -.03em; line-height: 1.08; margin: 26px 0 0; }
  #pp .ch .lead { color: rgba(255,255,255,.78); font-size: 17px; line-height: 1.65; margin: 22px 0 0; max-width: 560px; }
  #pp .ch .actions { margin-top: 30px; }
  #pp .ch .btn { background: #fff; border-color: #fff; color: var(--ink); }
  #pp .ch .btn.ghost { background: transparent; color: #fff; border-color: rgba(255,255,255,.4); }
  #pp .ch .btn.ghost:hover { background: rgba(255,255,255,.1); }
  #pp .ch-visual { position: relative; justify-self: end; width: 100%; max-width: 440px; }
  #pp .ch-visual > img { display: block; width: 100%; height: auto; aspect-ratio: 4 / 5; object-fit: cover; border-radius: 22px; box-shadow: 0 30px 60px rgba(0,0,0,.3); }
  #pp .ch-visual .phone { max-width: 300px; margin: 0 auto; }
  #pp .float { position: absolute; background: rgba(255,255,255,.96); color: var(--ink); border-radius: 16px; padding: 14px 18px; box-shadow: 0 16px 40px rgba(0,0,0,.22); min-width: 150px; }
  #pp .float b { display: block; font-size: 28px; font-weight: 600; letter-spacing: -.03em; line-height: 1; font-variant-numeric: tabular-nums; }
  #pp .float span { display: block; margin-top: 6px; font-size: 12.5px; color: var(--mut); line-height: 1.35; }
  #pp .float.f1 { top: 36px; left: -56px; }
  #pp .float.f2 { bottom: 120px; right: -32px; }
  #pp .float.f3 { bottom: 24px; left: -36px; }
  #pp .band { margin-top: 88px; background: rgba(0,0,0,.22); border-top: 1px solid rgba(255,255,255,.1); padding: 64px 0 96px; }
  #pp .band-grid { display: grid; grid-template-columns: 300px 1fr; gap: 64px; }
  #pp .band dl { margin: 0; display: grid; gap: 22px; align-content: start; }
  #pp .band dt { font-size: 12.5px; color: rgba(255,255,255,.55); }
  #pp .band dd { margin: 4px 0 0; font-size: 15.5px; font-weight: 500; }
  #pp .band dd a { color: #fff; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: rgba(255,255,255,.4); }
  #pp .band p { margin: 0 0 16px; color: rgba(255,255,255,.82); font-size: 16.5px; line-height: 1.7; max-width: 720px; }
  #pp .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; margin-top: 40px; padding-top: 32px; border-top: 1px solid rgba(255,255,255,.12); }
  #pp .kpis b { display: block; font-size: clamp(30px, 3vw, 42px); font-weight: 600; letter-spacing: -.035em; line-height: 1; font-variant-numeric: tabular-nums; }
  #pp .kpis span { display: block; margin-top: 8px; font-size: 13.5px; color: rgba(255,255,255,.62); line-height: 1.4; }
  #pp .band .kpis-note { margin: 16px 0 0; font-size: 12.5px; color: rgba(255,255,255,.45); }
  @media (max-width: 1000px) {
    #pp .ch-grid { grid-template-columns: 1fr; gap: 56px; }
    #pp .ch-visual { justify-self: center; max-width: 380px; }
    #pp .float.f1 { left: -24px; } #pp .float.f2 { right: -20px; } #pp .float.f3 { left: -20px; }
    #pp .band-grid { grid-template-columns: 1fr; gap: 36px; }
    #pp .band dl { grid-template-columns: 1fr 1fr; }
    #pp .kpis { grid-template-columns: 1fr 1fr; gap: 28px 24px; }
  }
  @media (max-width: 560px) {
    #pp .ch { padding-top: 104px; }
    #pp .ch-visual { max-width: 300px; }
    #pp .float { padding: 10px 14px; min-width: 0; }
    #pp .float b { font-size: 22px; }
    #pp .float.f1 { left: -14px; top: 20px; } #pp .float.f2 { right: -14px; bottom: 96px; } #pp .float.f3 { left: -14px; bottom: 16px; }
    #pp .band { margin-top: 64px; padding: 48px 0 72px; }
    #pp .band dl { grid-template-columns: 1fr; gap: 16px; }
  }
"""


def build_case_hero(c):
    """1er embed d'une page projet : bandeau couleur du client, visuel, fiche et chiffres clés."""
    fl = "".join('<div class="float f%d"><b>%s</b><span>%s</span></div>' % (i + 1, b, t) for i, (b, t) in enumerate(c["floats"]))
    about = "".join("<p>%s</p>" % p for p in c["about"])
    kpis = "".join("<div><b>%s</b><span>%s</span></div>" % k for k in c["stats"])
    v = dict(c, chipcls=_chipcls(c), fl=fl, about=about, kpis=kpis, frame="Étude %s hero [sombre]" % c["short"])
    html = """<section class="ch" style="--c:%(color)s;--cd:%(color_dark)s" data-framer-name="%(frame)s"><div class="wrap">
  <nav class="crumbs" aria-label="Fil d’Ariane"><a href="/">Accueil</a><span>›</span><a href="/nos-etudes-de-cas">Études de cas</a><span>›</span><span aria-current="page">%(short)s</span></nav>
  <div class="ch-grid">
    <div class="rv">
      <span class="chip%(chipcls)s"><img src="%(logo)s" alt="%(name)s"></span>
      <h1>%(title)s</h1>
      <p class="lead">%(lead)s</p>
      <div class="actions"><a class="btn" href="%(url)s" target="_blank" rel="noopener">Voir le site en ligne</a><a class="btn ghost" href="/nos-etudes-de-cas">Toutes les études de cas</a></div>
    </div>
    <div class="ch-visual rv">%(visual)s%(fl)s</div>
  </div>
</div>
<div class="band"><div class="wrap band-grid">
  <dl class="rv"><div><dt>Client</dt><dd>%(name)s</dd></div><div><dt>Secteur</dt><dd>%(sector)s</dd></div><div><dt>Site</dt><dd><a href="%(url)s" target="_blank" rel="noopener">%(site)s</a></dd></div><div><dt>Périmètre</dt><dd>%(scope)s</dd></div></dl>
  <div class="rv">%(about)s<div class="kpis">%(kpis)s</div><p class="kpis-note">%(kpis_note)s</p></div>
</div></div>
</section>""" % v
    return page(v["frame"], "étude de cas %s : en-tête (%s)" % (c["short"], c["files"][0]), "  Bandeau couleur du client, chiffres clés. Page Framer /nos-etudes-de-cas/%s, 1er embed." % c["slug"], HERO_CSS, html)


# ---------------- Page projet : contenu ----------------
BODY_CSS = CASES_CSS + r"""
  #pp .cb { background: var(--paper); padding: 96px 0 112px; }
  #pp .gal { display: grid; grid-template-columns: 1fr; gap: 20px; max-width: 1080px; margin: 0 auto; }
  #pp .gal-row { display: grid; grid-template-columns: 280px 1fr; gap: 28px; align-items: center; }
  #pp .gal-row .phone { max-width: 280px; }
  #pp .cap { margin: 10px 0 0; font-size: 13px; color: var(--mut); text-align: center; }
  #pp .doc { max-width: 760px; margin: 96px auto 0; }
  #pp .art { padding: 36px 0; border-top: 1px solid var(--line); }
  #pp .art:first-child { border-top: 0; padding-top: 0; }
  #pp .art h2 { font-size: clamp(24px, 2.4vw, 30px); font-weight: 600; letter-spacing: -.025em; line-height: 1.2; margin: 0; max-width: none; }
  #pp .art p { color: #3a3a3a; font-size: 16px; line-height: 1.75; margin: 16px 0 0; }
  #pp .art strong { color: var(--ink); font-weight: 600; }
  #pp .art ul.li { margin-top: 20px; }
  #pp .art ul.li li { color: #3a3a3a; font-size: 15.5px; line-height: 1.6; }
  #pp .bricks { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; max-width: 1080px; margin: 24px auto 0; }
  #pp .brick { background: #f5f5f4; border-radius: 20px; padding: 22px 22px 26px; display: flex; flex-direction: column; }
  #pp .brick .mock { box-shadow: 0 1px 2px rgba(0,0,0,.06), 0 8px 20px rgba(0,0,0,.08); }
  #pp .brick .mock img { aspect-ratio: 16 / 10; object-fit: cover; object-position: top center; }
  #pp .brick .mock.wide img { object-fit: contain; background: var(--sb, #fff); }
  #pp .brick small { display: block; margin-top: 22px; }
  #pp .brick h3 { font-size: 18px; letter-spacing: -.015em; line-height: 1.3; margin: 6px 0 0; }
  #pp .brick p { color: var(--mut); font-size: 14.5px; line-height: 1.6; margin: 8px 0 0; }
  #pp .bricks-head { max-width: 760px; margin: 0 auto; }
  #pp .bricks-wrap { margin-top: 24px; padding-top: 36px; border-top: 1px solid var(--line); }
  #pp .quote { max-width: 760px; margin: 72px auto 0; padding: 36px 40px; border-radius: 20px; background: var(--c); color: #fff; }
  #pp .quote p { margin: 0; font-size: clamp(20px, 2vw, 24px); font-weight: 500; letter-spacing: -.015em; line-height: 1.45; }
  #pp .quote span { display: block; margin-top: 16px; font-size: 13.5px; color: rgba(255,255,255,.7); }
  #pp .cta { max-width: 1080px; margin: 96px auto 0; display: grid; grid-template-columns: 1.1fr .9fr; gap: 40px; align-items: center; background: var(--ink); color: #fff; border-radius: 20px; padding: 52px 56px; }
  #pp .cta h2 { margin: 0; color: #fff; max-width: 560px; }
  #pp .cta h2 em { color: rgba(255,255,255,.55); }
  #pp .cta p { margin: 14px 0 0; color: rgba(255,255,255,.72); font-size: 16px; line-height: 1.6; }
  #pp .cta .actions { justify-content: flex-end; }
  #pp .cta .btn { background: #fff; color: var(--ink); border-color: #fff; }
  #pp .cta .btn.ghost { background: transparent; color: #fff; border-color: rgba(255,255,255,.4); }
  #pp .cta .btn.ghost:hover { background: rgba(255,255,255,.1); }
  @media (max-width: 900px) {
    #pp .cb { padding: 72px 0 80px; }
    #pp .gal-row { grid-template-columns: 1fr; }
    #pp .gal-row .phone { max-width: 240px; margin: 0 auto; }
    #pp .doc { margin-top: 72px; }
    #pp .bricks { grid-template-columns: 1fr; }
    #pp .cta { grid-template-columns: 1fr; padding: 36px 26px; }
    #pp .cta .actions { justify-content: flex-start; }
    #pp .quote { padding: 28px 24px; }
  }
"""

def _art(tag, h2, body):
    return '<article class="art rv"><span class="tag">%s</span><h2>%s</h2>%s</article>' % (tag, h2, body)


def build_case_body(c, contact):
    """2e embed d'une page projet : captures, récit, briques livrées, résultats, appel à l'action."""
    im = c["img"]
    bricks = "".join('<div class="brick rv">%s<small class="tag">%s</small><h3>%s</h3><p>%s</p></div>' % (mock(im[k], c["site"], t, "wide" if im[k][1] / im[k][2] > 1.8 else ""), kicker, t, p) for k, kicker, t, p in c["bricks"])
    quote = ('<figure class="quote rv"><p>« %s »</p><span>%s</span></figure>' % c["quote"]) if c.get("quote") else ""
    frame = "Étude %s contenu [clair]" % c["short"]
    html = ('<section class="cb" style="--c:%s;--cd:%s;--sb:%s" data-framer-name="%s"><div class="wrap">' % (c["color"], c["color_dark"], c.get("shot_bg", "#fff"), frame)
            + '<div class="gal rv">' + c["gallery"] + '<p class="cap">%s</p></div>' % c.get("caption", c["site"] + " sur ordinateur et sur téléphone.")
            + '<div class="doc">' + "".join(_art(*a) for a in c["story"]) + '</div>'
            + '<div class="bricks-head bricks-wrap rv"><span class="tag">Ce que nous avons livré</span><h2 style="font-size:clamp(24px,2.4vw,30px);margin-top:12px">%s</h2></div>' % c.get("bricks_title", "Les briques du site")
            + '<div class="bricks">' + bricks + '</div>' + quote
            + '<div class="doc">' + _art("Ce que ça change", c["results"][0], li(c["results"][1], "ok")) + _art("En conclusion", c["conclusion"][0], "<p>%s</p>" % c["conclusion"][1]) + '</div>'
            + """<div class="cta rv">
    <div><h2>Votre commerce mérite lui aussi <em>un site à sa hauteur.</em></h2><p>Racontez-nous votre activité : nous vous répondons avec une direction claire et la formule la plus adaptée.</p></div>
    <div class="actions"><a class="btn" href="mailto:""" + contact + """?subject=Mon%20projet%20de%20site">Parler de mon projet</a><a class="btn ghost" href="/nos-etudes-de-cas">Toutes les études de cas</a></div>
  </div>
</div></section>""")
    return page(frame, "étude de cas %s : contenu (%s)" % (c["short"], c["files"][1]), "  Captures, contexte, défi, approche, briques livrées, résultats, appel à l’action. Page Framer /nos-etudes-de-cas/%s, 2e embed." % c["slug"], BODY_CSS, html)


# ---------------- Récit de chaque projet ----------------
FFD.update({
    "files": ("17", "18"),
    "lead": "Première fédération de clubs d’éloquence de France, la FFD fait débattre étudiants, lycéens, ministres et journalistes. Son site devait porter la même exigence que ses tribunes.",
    "visual": '<img src="%s" alt="Une oratrice à la tribune lors d’une finale de la FFD" width="709" height="1067">' % FFD["photo"],
    "floats": [FFD["stats"][0], FFD["stats"][1], ("2012", "au service du débat")],
    "about": ["Fondée en 2012, la FFD fédère plus de 40 clubs de débat universitaires et plus de 30 clubs lycéens. Elle organise la Coupe de France de débat, des prix d’éloquence (Cicéron, Périclès, Joute Talleyrand), des concerts d’éloquence, des formations ouvertes à tous et des rencontres internationales avec le monde francophone.",
              "Une activité aussi riche se perd vite sur un site mal organisé. L’enjeu était de la rendre lisible en quelques secondes, de rassurer partenaires et presse, et de transformer la curiosité d’un visiteur en adhésion, en inscription ou en don."],
    "kpis_note": "Chiffres de la fédération, tels que présentés sur son site.",
    "gallery": mock(FFD["img"]["actus"], FFD["site"], "Page d’accueil de ffdebat.org : actualités et revue de presse")
               + '<div class="gal-row">' + phone(FFD["img"]["mobile"], "ffdebat.org sur téléphone") + mock(FFD["img"]["parcours"], FFD["site"], "Le Parcours Oratoire sur ffdebat.org") + '</div>',
    "story": [
        ("Le contexte", "Une fédération qui fait parler la France entière",
         "<p>La Fédération Francophone de Débat est un centre de débat, une école d’art oratoire et un réservoir de talents. Ses équipes s’affrontent lors de la Coupe de France, ses lauréats montent sur les tribunes de l’Assemblée nationale, du Sénat ou du Grand Rex, et ses formations gratuites sont ouvertes à tous, chaque mois.</p>"
         "<p>Elle est aussi <strong>association reconnue d’intérêt général</strong> et agréée Jeunesse et Éducation populaire : son site s’adresse autant aux étudiants qu’aux institutions, aux journalistes et aux donateurs.</p>"),
        ("Le défi", "Tout dire, sans rien noyer",
         "<p>Championnats, prix d’éloquence, formations, antennes régionales, rencontres internationales : l’activité de la FFD tient sur des dizaines de pages. Le site devait répondre à quatre publics en même temps.</p>"
         + li(["<strong>Le lycéen ou l’étudiant</strong> qui veut rejoindre un club ou participer à une compétition.",
               "<strong>Le particulier ou le professionnel</strong> qui veut apprendre à prendre la parole.",
               "<strong>Le partenaire, l’élu ou le journaliste</strong> qui doit comprendre en quelques secondes à qui il a affaire.",
               "<strong>Le donateur</strong> qui cherche une raison, et un moyen simple, de soutenir l’association."], "ok")),
        ("Notre approche", "Un site qui a la voix d’un orateur",
         "<p>Nous avons construit une identité éditoriale qui ressemble à la FFD : des titres puissants, une italique qui apporte la nuance de la parole, les photographies des vraies finales en plein écran, et la couleur bordeaux de la fédération comme seul accent.</p>"
         "<p>Chaque section répond à une question simple, dans l’ordre où le visiteur se la pose : <strong>qui êtes-vous, que faites-vous, pourquoi est-ce que cela me concerne, comment vous rejoindre ?</strong> Les appels à l’action (adhérer, réserver, faire un don) restent visibles à chaque étape, y compris sur téléphone.</p>"),
    ],
    "bricks": [
        ("actus", "Page d’accueil", "L’actualité et la presse au premier plan", "Les dernières actualités et les passages dans les médias (France 3, BFMTV, Figaro Live, Conseil constitutionnel) apparaissent dès l’accueil : la fédération est vivante, et cela se voit."),
        ("president", "Éditorial", "Le mot du Président", "Une page de manifeste, composée comme une tribune : une citation forte, un texte aéré, une signature. La voix de la fédération, avant ses chiffres."),
        ("parcours", "Formation", "Le Parcours Oratoire, pensé par profil", "« Je n’ose pas parler » ou « Je dois performer » : le visiteur choisit sa situation et lit un discours qui lui parle. Format, lieu et tarif sont affichés avant la réservation."),
        ("regions", "Réseau", "Sept antennes sur une carte", "Les antennes régionales et la nouvelle antenne au Royaume-Uni sont placées sur une carte, avec les chiffres clés du réseau. Chaque étudiant trouve le club le plus proche."),
        ("champs", "Activités", "Cinq champs d’activité en un coup d’œil", "Débat parlementaire, modèles des Nations unies, procès fictif, formation, éloquence : une liste courte, illustrée par les photos des événements eux-mêmes."),
        ("evenements", "Crédibilité", "Ils ont participé aux événements", "Ministres, journalistes, avocats : les personnalités passées par les tribunes de la FFD rassurent partenaires et futurs adhérents mieux qu’un long discours."),
    ],
    "quote": ("On ne naît pas orateur, on ne naît pas oratrice : on le devient.", "Hugo Rousselle, président de la FFD, sur ffdebat.org"),
    "results": ("Une fédération qui se comprend du premier coup d’œil", [
        "Une image à la hauteur des institutions partenaires et des médias qui relaient la FFD.",
        "Une actualité visible dès l’accueil : la fédération montre qu’elle est active, toute l’année.",
        "Un Parcours Oratoire présenté selon le profil du visiteur, avec toutes les informations avant de réserver.",
        "Un réseau lisible : chacun trouve son antenne régionale et comprend l’étendue de la fédération.",
        "Adhérer, nous écrire ou faire un don : chaque action est à portée de clic, sur ordinateur comme sur téléphone."]),
    "conclusion": ("La même exigence, pour votre commerce", "La FFD n’avait pas besoin de plus de pages : elle avait besoin qu’on organise sa parole. C’est exactement ce que nous faisons pour les commerces de proximité : partir de ce qui fait votre singularité, le dire clairement, et guider vos clients jusqu’à l’action qui compte pour vous : venir, réserver, commander."),
})

_NV = "https://framerusercontent.com/images/"
NAVIRE = {
    "slug": "navire",
    "name": "NAVIRE",
    "short": "NAVIRE",
    "site": "navire-ai.com",
    "url": "https://navire-ai.com",
    "color": "#1b2350",       # bleu nuit de NAVIRE
    "color_dark": "#05060d",
    "logo": _NV + "pYXnVF8SystWxT7QHY7cERd7yDI.png",   # logo blanc, l’étoile laisse voir le fond
    "logo_full": True,
    "logo_clear": True,
    "shot_bg": "#0b0c18",    # fond des captures larges (interface sombre)
    "files": ("19", "20"),
    "title": "NAVIRE : la plateforme qui accompagne les étudiants en droit toute l’année",
    "card_title": "NAVIRE : une plateforme de révision complète pour les étudiants en droit, de la vitrine au paiement",
    "card_stat": ("6", "outils réunis dans un seul espace"),
    "card_img": "dashboard",
    "sector": "Éducation · études de droit",
    "scope": "Conception et développement de la plateforme, paiement en ligne, espaces élèves, professeurs et équipe",
    "img": {
        "hero": (_NV + "cYySiW61NGlXtc9QpmKbMC2mzs.jpg", 1600, 911),
        "dashboard": (_NV + "QuWCI9RD580KxoG2DgHH6WalZo.jpg", 1600, 968),
        "perso": (_NV + "plz84NKqdEek12zoAmBfkiaFnoQ.jpg", 1200, 588),
        "mobile": (_NV + "QWAZXO6si52aDR9XOWGeUGo0D1k.jpg", 390, 844),
        "actus": (_NV + "cZKBQDAs8xVPmo8SuD9PIkaCeXk.jpg", 1200, 909),
        "lib": (_NV + "s1Pxx4SUGsEIo6uWE8CKaUFjr4I.jpg", 1200, 909),
        "adjuris": (_NV + "c8LBe0x0p7ruC9JOrk8vtryUAMw.jpg", 1200, 920),
        "lecture": (_NV + "qxKPCUZ8yNgXU0hgACFpy0cCsYo.jpg", 1200, 574),
        "prepa": (_NV + "px74JUuasHG3lvYxlEZCMqoocw.jpg", 1200, 584),
        "copie": (_NV + "s1PC2vg7wNguFYgyfctq94Wfs.jpg", 1200, 676),
    },
    "stats": [("6", "outils dans un même espace"), ("19", "matières en Prép’AdJuris"), ("3", "niveaux de réponse pour NAVIRE AI"), ("20 €", "la séance en petit groupe")],
}
NAVIRE.update({
    "lead": "Cours, veille juridique, intelligence artificielle et cours particuliers en petit groupe : NAVIRE réunit tout ce qu’un étudiant en droit utilise pour réviser, dans un seul espace ouvert aux visiteurs.",
    "visual": phone(NAVIRE["img"]["mobile"], "navire-ai.com sur téléphone"),
    "floats": [("19", "matières en Prép’AdJuris"), ("10", "places par groupe"), ("L1 → M1", "niveaux couverts")],
    "about": ["NAVIRE est une plateforme de révision pour les étudiants en droit, de la L1 au M1. On y trouve une bibliothèque de cours rédigés et structurés, une veille juridique, des articles de doctorants, des QCM et des flashcards générés depuis ses propres PDF, et NAVIRE AI, un assistant qui répond en s’appuyant sur ces contenus.",
              "S’y ajoute la Prép’AdJuris : des cours en petit groupe, une fois par semaine et par matière, avec des chargés de TD et des professionnels du droit. L’enjeu était de tout réunir dans un outil simple, et de mener un étudiant de la découverte à l’inscription payante sans le perdre en route."],
    "kpis_note": "Chiffres tirés du site et du catalogue Prép’AdJuris, décembre 2026.",
    "gallery": mock(NAVIRE["img"]["dashboard"], NAVIRE["site"], "Le tableau de bord personnalisable d’un étudiant sur navire-ai.com")
               + '<div class="gal-row">' + phone(NAVIRE["img"]["mobile"], "navire-ai.com sur téléphone") + mock(NAVIRE["img"]["hero"], NAVIRE["site"], "Page d’accueil de navire-ai.com") + '</div>',
    "caption": "Le tableau de bord d’un étudiant (compte de démonstration), puis le site sur téléphone et sur ordinateur.",
    "story": [
        ("Le contexte", "Réviser le droit, sans jongler entre dix outils",
         "<p>Un étudiant en droit révise avec ses cours, ses fiches, des annales, l’actualité juridique, un groupe de travail et, souvent, des cours particuliers. Tout cela vit d’habitude à des endroits différents.</p>"
         "<p>NAVIRE voulait <strong>une seule adresse</strong> pour tout cela : lire un cours, s’entraîner, suivre l’actualité, poser une question, rejoindre un groupe de Prép’AdJuris et rendre ses copies.</p>"),
        ("Le défi", "Un site vitrine ne suffisait pas",
         "<p>Il fallait une vraie application, ouverte aux visiteurs pour donner envie, et capable de servir chaque jour cinq publics différents.</p>"
         + li(["<strong>Le visiteur</strong> qui découvre NAVIRE et doit en voir assez pour créer son compte.",
               "<strong>L’étudiant inscrit</strong> qui révise au quotidien : cours, QCM, flashcards, veille.",
               "<strong>L’élève de la Prép’AdJuris</strong>, avec son calendrier, ses copies corrigées et son groupe.",
               "<strong>Le professeur</strong>, qui suit ses groupes, corrige les copies et relève les présences.",
               "<strong>L’équipe</strong>, qui gère le catalogue, les professeurs, les mails et les avis."], "ok")),
        ("Notre approche", "Un outil de travail, pas une brochure",
         "<p>Une interface sombre, bleue et blanche, sobre comme un bureau bien rangé : rien ne détourne de ce qu’on est venu faire. Chaque page s’ouvre <strong>sans compte</strong> et montre une partie du contenu avant d’inviter à créer un compte gratuit.</p>"
         "<p>Une fois connecté, l’étudiant arrive sur <strong>un tableau de bord qu’il compose lui-même</strong> : il choisit ses encarts, les range, les fusionne. Chaque cours et chaque actu a sa propre adresse, lisible par Google. Et l’inscription à la Prép’AdJuris tient dans un seul formulaire : niveau, matières, compte, code promo et paiement sécurisé par Stripe.</p>"),
    ],
    "bricks_title": "Les briques de la plateforme",
    "bricks": [
        ("perso", "Tableau de bord", "Un accueil que chaque étudiant compose", "Six cases à remplir parmi une vingtaine d’encarts : agenda, classement, fichiers, actus, cours favoris, notes, Discord… On les range en les glissant, on en fusionne deux en carrousel, et le choix est retenu d’une visite à l’autre."),
        ("lib", "Bibliothèque", "NAVIRE Lib, une librairie complète de cours", "Des cours classés par matière et par niveau, avec leur durée de lecture. Le début de chaque cours se lit sans compte, et chaque cours a sa propre adresse pour être partagé et trouvé sur Google."),
        ("lecture", "Lecture", "Un lecteur pensé pour réviser", "Un plan détaillé, des étapes avec leur objectif, une mise en page de manuel. En Lib+, une question à chaque point de passage pour vérifier que l’essentiel est acquis."),
        ("prepa", "Espace Prépa", "Le calendrier des séances et des copies", "Les élèves de la Prép’AdJuris retrouvent leurs séances à la semaine ou au mois, leurs épreuves, leurs copies corrigées et les liens vers leur groupe."),
        ("copie", "Entraînement", "Écrire une copie en conditions réelles", "Un écran blanc, un chronomètre et la mise en forme d’une vraie copie. Le correcteur la reçoit, l’annote en marge, et l’élève retrouve ses commentaires."),
        ("adjuris", "Inscription", "De la découverte au paiement, en un seul formulaire", "Niveau, matières, compte, code promo vérifié en direct et paiement Stripe : l’inscription à la Prép’AdJuris se fait au même endroit, sans changer de page."),
    ],
    "quote": ("Les cours sont clairs et m’ont beaucoup aidé, le site est super.", "Un étudiant de L3, Université Paris-Saclay, avis publié sur navire-ai.com"),
    "results": ("Tout le parcours d’un étudiant, au même endroit", [
        "Le visiteur voit tout de suite la valeur : cours, actus et classement s’ouvrent sans compte, puis l’invitent à s’inscrire gratuitement.",
        "Chaque étudiant a un accueil à son image : ce qui lui sert est devant lui dès la connexion.",
        "Cours et actus se trouvent sur Google, chacun à sa propre adresse.",
        "S’inscrire à la Prép’AdJuris et payer se fait en un seul formulaire, sur ordinateur comme sur téléphone.",
        "Élèves, professeurs et équipe travaillent dans le même outil, chacun dans son espace.",
        "L’équipe gère seule le catalogue, les professeurs, les mails et les avis depuis sa console, sans toucher au code."]),
    "conclusion": ("Le même soin, à l’échelle de votre commerce", "NAVIRE montre ce qu’un site peut faire quand il est pensé pour ceux qui l’utilisent : présenter, convaincre, encaisser et accompagner, au même endroit. Pour un commerce de proximité, c’est la même logique à une autre échelle : une vitrine claire, la réservation ou la commande en quelques clics, et un espace pour garder le lien avec vos clients."),
})

MEOLES = {
    "slug": "meoles",
    "name": "MEOLES",
    "short": "MEOLES",
    "site": "meoles.com",
    "url": "https://meoles.com",
    "color": "#1c1c1b",       # noir d’atelier de MEOLES
    "color_dark": "#050505",
    "logo": _NV + "Ox444gt6Xvv1o7XPZdzXWzQs4Jg.png",   # logo blanc sur carré noir
    "logo_full": True,
    "files": ("24", "25"),
    "title": "MEOLES : un site à l’image d’une bijouterie d’atelier",
    "card_title": "MEOLES : la vitrine d’une marque de bijoux faits main, de la collection au rendez-vous sur-mesure",
    "card_stat": ("48 h", "pour confirmer un rendez-vous"),
    "card_img": "hero",
    "sector": "Bijouterie artisanale · argent 925",
    "scope": "Design et blocs sur-mesure du site, galerie, prise de rendez-vous, paiement Stripe et e-mails de commande",
    "img": {
        "hero": (_NV + "aWi72J1RKIGVpe4cvbMwkLArQ.jpg", 1440, 900),
        "mobile": (_NV + "whorMOBLGnsgGIq6nLSVRShjC54.jpg", 390, 844),
        "mobile_rdv": (_NV + "WG7MAqVwIqxDRLMySSo0uYlb7c4.jpg", 390, 844),
        "rdv": (_NV + "kRwxaZwMxy3QF4lJAiZ4Hrdvq0.jpg", 1280, 885),
        "avis": (_NV + "nulTIMz6du3wSr6Q4Lc9O8mCeQ0.jpg", 1280, 530),
        "footer": (_NV + "Kbqhzilv10HAttpKfoIKUgitgc.jpg", 1440, 598),
        "photo": (_NV + "RRnKUiQ0gsAEBQu0fs5rh8pg2A.jpg", 674, 1200),
        "atelier": (_NV + "qLkJodH7rF3VHwpBmuIX9ze2EMA.jpg", 900, 1600),
    },
    "stats": [("925", "argent massif, fondu en France"), ("3", "étapes de fabrication : cire, fonte, finitions"), ("3", "formats de rendez-vous : atelier, visio, téléphone"), ("48 h", "pour confirmer un rendez-vous")],
}
MEOLES.update({
    "lead": "Bagues, colliers et pièces uniques en argent 925, fondus et finis à la main en France : MEOLES avait besoin d’un site aussi soigné que ses bijoux, qui présente la collection et transforme une envie de sur-mesure en rendez-vous.",
    "visual": '<img src="%s" alt="Un collier et des bagues MEOLES en argent 925, portés à la main" width="674" height="1200">' % MEOLES["img"]["photo"][0],
    "floats": [("925", "argent massif"), ("48 h", "réponse aux demandes de rendez-vous"), ("3", "formats : atelier, visio, téléphone")],
    "about": ["MEOLES est une marque de bijouterie artisanale fondée par JVLIEN. Ses pièces sont sculptées en cire, fondues en argent 925 en France par la technique de la fonte à la cire perdue, puis finies à la main, en séries limitées. La marque propose aussi un t-shirt, et des créations sur-mesure en places limitées.",
              "Une partie de la collection se vend en précommande : la pièce est réglée avant d’être fabriquée. Le sur-mesure, lui, commence toujours par une conversation. Le site devait donc à la fois montrer, vendre et ouvrir cette conversation."],
    "kpis_note": "Chiffres tirés de meoles.com, décembre 2026.",
    "gallery": mock(MEOLES["img"]["rdv"], MEOLES["site"], "Le formulaire de prise de rendez-vous de meoles.com")
               + '<div class="gal-row">' + phone(MEOLES["img"]["mobile"], "La section sur-mesure de meoles.com sur téléphone") + mock(MEOLES["img"]["hero"], MEOLES["site"], "La section sur-mesure de meoles.com sur ordinateur") + '</div>',
    "caption": "La prise de rendez-vous, puis la section sur-mesure sur téléphone et sur ordinateur.",
    "story": [
        ("Le contexte", "Des bijoux faits main, et une marque qui a son caractère",
         "<p>Chaque bijou MEOLES passe par trois étapes à l’atelier : <strong>la cire</strong>, sculptée à la main, <strong>la fonte</strong> en argent 925, et <strong>les finitions</strong>, pièce par pièce.</p>"
         "<p>La marque voulait un site qui raconte ce travail sans en faire trop, et qui ressemble à ses pièces : brut, précis, sans fioritures.</p>"),
        ("Le défi", "Montrer, vendre et ouvrir la conversation",
         "<p>Un même site devait servir des personnes qui ne cherchent pas la même chose.</p>"
         + li(["<strong>Le curieux</strong> qui découvre la marque et parcourt la collection.",
               "<strong>L’acheteur</strong> d’une bague, d’un collier ou d’un t-shirt, qui paie en ligne, parfois en précommande.",
               "<strong>Le client sur-mesure</strong>, qui a une idée, un dessin ou une référence, et veut en parler.",
               "<strong>Le fondateur</strong>, qui reçoit les commandes et les demandes de rendez-vous, et répond lui-même."], "ok")),
        ("Notre approche", "L’esthétique d’un atelier, la simplicité d’une boutique",
         "<p>Noir et blanc, une typographie très grasse, des repères numérotés en police machine, et une seule couleur d’accent, orange, comme une étincelle de fonte. Les photos de l’atelier montrent le travail tel qu’il est.</p>"
         "<p>Le site tourne sur Carrd, que la marque sait faire vivre seule. Nous y avons ajouté <strong>des blocs développés sur-mesure</strong> : le header, la galerie filtrable, la bannière cookies, le formulaire de rendez-vous et le pied de page. Leurs réglages (liens, photos, motifs de rendez-vous) se changent en tête de bloc, sans développeur. Les demandes et les paiements passent par notre serveur, qui envoie les e-mails à la marque et à ses clients.</p>"),
    ],
    "bricks_title": "Les briques du site",
    "bricks": [
        ("hero", "Sur-mesure", "Du dessin à la pièce unique", "Cire, fonte, finitions : la fabrication tient en trois étapes, illustrées par les photos de l’atelier, et mène tout droit à la prise de rendez-vous."),
        ("rdv", "Rendez-vous", "Une demande complète en une minute", "Motif, format (atelier, visio ou téléphone), date et créneau : la demande arrive dans la boîte mail de la marque, et le client reçoit aussitôt un accusé de réception. Un piège à robots et une limite de demandes écartent le spam."),
        ("avis", "La maison", "Le fondateur, puis ceux qui portent MEOLES", "Le texte de la maison, signé par son fondateur, et les avis de clients, marqués « achat vérifié »."),
        ("footer", "Pied de page", "La signature de la marque, jusqu’en bas", "Boutique, aide et pages légales, gestion des cookies, et le nom MEOLES en grand, tracé en contour."),
    ],
    "results": ("Une marque d’atelier, ouverte à ses clients", [
        "La collection se parcourt par catégorie : colliers, bagues, textile, sur-mesure. Chaque photo s’ouvre en grand.",
        "Les demandes de sur-mesure arrivent complètes : motif, format, date, créneau et message.",
        "Le client reçoit tout de suite un accusé de réception, et la marque confirme sous 48 h.",
        "Le paiement passe par Stripe, avec un e-mail de confirmation au client et un récapitulatif de commande pour la marque.",
        "Bannière cookies, mentions légales, CGV et confidentialité sont intégrées au site.",
        "Sur téléphone, tout reste lisible, avec un menu compact et le bouton de rendez-vous toujours à portée."]),
    "conclusion": ("Le même soin, pour votre savoir-faire", "MEOLES montre qu’un site d’artisan peut vendre et prendre des rendez-vous sans perdre son caractère. Bijoutier, céramiste, couturière ou fleuriste : vos pièces méritent une vitrine à votre image, et vos clients un moyen simple de vous rencontrer."),
})

CASES = [FFD, NAVIRE, MEOLES]


def build_ffd_hero():
    return build_case_hero(FFD)


def build_ffd_body(contact):
    return build_case_body(FFD, contact)


def build_navire_hero():
    return build_case_hero(NAVIRE)


def build_navire_body(contact):
    return build_case_body(NAVIRE, contact)


def build_meoles_hero():
    return build_case_hero(MEOLES)


def build_meoles_body(contact):
    return build_case_body(MEOLES, contact)
