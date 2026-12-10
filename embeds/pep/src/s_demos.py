import json
from base import BASE_JS

# ---------------- Sites vitrines de démonstration ----------------
# Trois exemples de ce que Proche & Pro peut construire pour un commerce. Les commerces, adresses,
# numéros et prix sont fictifs : chaque page le dit en haut et en bas.
# Aperçus (img) : haut de chaque page, sources dans embeds/pep/img/demos/.
# Une page Framer par exemple (/exemples/<slug>), sans le header ni le footer Proche & Pro :
# l'embed est le site entier. Pas de photo : illustrations SVG dessinées ici, remplaçables par de vraies photos.

DEMOS = [
    {"slug": "boulangerie", "img": "https://framerusercontent.com/images/pHxEL06girwvpapx3x4yN8PNFHg.jpg", "name": "Maison Ondine", "kind": "Boulangerie · click & collect", "file": "21_demo_boulangerie.html",
     "pitch": "Une boulangerie haut de gamme, sobre et lumineuse : la carte du jour et la commande à retirer en boutique."},
    {"slug": "pressing", "img": "https://framerusercontent.com/images/wRqzGoxomY6E2NnqNFDqhHDUBmk.jpg", "name": "Atelier Lavande", "kind": "Pressing · retouches", "file": "22_demo_pressing.html",
     "pitch": "Un pressing de quartier : tarifs clairs, estimation du prix et de la date de retrait, collecte à domicile."},
    {"slug": "epicerie", "img": "https://framerusercontent.com/images/CBflwcqd2ucp7gwMWNpRDP7EBCk.jpg", "name": "Racines", "kind": "Épicerie locale", "file": "23_demo_epicerie.html",
     "pitch": "Une épicerie de producteurs : ce qui est de saison ce mois-ci, qui le cultive, et le panier de la semaine à réserver."},
]

DEMO_BAR_CSS = r"""
  #pp, #pp * { box-sizing: border-box; }
  #pp { width: 100%; min-width: 0; -webkit-font-smoothing: antialiased; line-height: 1.5; overflow: hidden; }
  #pp img, #pp svg { display: block; max-width: 100%; }
  #pp a { color: inherit; }
  #pp button, #pp input, #pp select { font: inherit; color: inherit; }
  #pp .rv { opacity: 0; transform: translateY(16px); transition: opacity .8s cubic-bezier(.2,.8,.2,1), transform .8s cubic-bezier(.2,.8,.2,1); }
  #pp .rv.in { opacity: 1; transform: none; }
  @media (prefers-reduced-motion: reduce) { #pp .rv { opacity: 1; transform: none; transition: none; } }
  #pp .pp-bar { display: flex; align-items: center; justify-content: center; gap: 10px 18px; flex-wrap: wrap; padding: 9px 20px; background: #0a0a0a; color: rgba(255,255,255,.78); font: 500 12.5px/1.4 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; text-align: center; }
  #pp .pp-bar b { color: #fff; font-weight: 600; }
  #pp .pp-bar b i { font-style: normal; color: #e0563b; }
  #pp .pp-bar a { color: #fff; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: rgba(255,255,255,.35); }
  #pp .pp-foot-note { padding: 14px 20px; text-align: center; font: 12px/1.5 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; opacity: .7; }
  #pp .pp-foot-note a { text-decoration: underline; text-underline-offset: 3px; }
  #pp .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
"""

DEMO_BAR = """<div class="pp-bar"><span>Exemple de site conçu par <b>Proche <i>&amp;</i> Pro</b>. Ce commerce est fictif.</span><a href="/nos-etudes-de-cas">Voir nos réalisations</a><a href="/#formules">Créer le site de mon commerce</a></div>"""
DEMO_NOTE = """<p class="pp-foot-note">Site de démonstration réalisé par Proche &amp; Pro : commerce, adresse, numéros et prix sont fictifs, et aucune commande n’est envoyée. <a href="/nos-etudes-de-cas">Retour aux réalisations</a></p>"""

# Date du jour et créneaux : calculés dans le navigateur du visiteur (la démo reste juste toute l'année)
DATE_JS = r"""
  var JOURS = ["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"];
  var MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
  function addDays(d, n) { var x = new Date(d); x.setDate(x.getDate() + n); return x; }
  function fmtDay(d) { return JOURS[d.getDay()] + " " + d.getDate() + " " + MOIS[d.getMonth()]; }
  function euro(n) { return n.toFixed(2).replace(".", ",").replace(",00", "") + " €"; }
  function euro2(n) { return n.toFixed(2).replace(".", ",") + " €"; }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function ref(prefix) { return prefix + "-" + String(Math.floor(1000 + Math.random() * 9000)); }
"""


def demo_page(title, fonts, css, html, js):
    out = "<!--\n  PROCHE & PRO : %s\n  Site de démonstration (commerce fictif). Composant Framer : Embed HTML, largeur Fill, hauteur auto.\n  Source : embeds/pep/ (généré par embeds/pep/build.py, src/s_demos.py).\n-->\n\n" % title
    out += '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link href="https://fonts.googleapis.com/css2?%s&display=swap" rel="stylesheet">\n\n' % fonts
    out += "<style>" + DEMO_BAR_CSS + css + "</style>\n\n"
    out += '<div id="pp" data-framer-name="%s">\n' % title + DEMO_BAR + html + DEMO_NOTE + "\n</div>\n\n"
    out += "<script>\n(function () {\n  \"use strict\";\n  var root = document.getElementById('pp');\n" + DATE_JS + js + "\n})();\n</script>\n"
    out += "<script>" + BASE_JS + "</script>\n"
    return out


# =====================================================================
# 1. Boulangerie : Maison Ondine (sobre, épuré, luxe ; click & collect)
# =====================================================================
G = 'fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"'
BK_ICONS = {
    "baguette": '<svg viewBox="0 0 120 60" %s><path d="M14 44c8-12 70-36 92-34 6 1 6 7 1 10-20 13-72 32-88 31-6 0-8-3-5-7z"/><path d="M36 32l8 6M52 26l8 6M68 20l8 6M84 15l7 5"/></svg>' % G,
    "campagne": '<svg viewBox="0 0 120 60" %s><path d="M18 46c-6-18 16-34 42-34s48 16 42 34c-2 5-8 6-42 6s-40-1-42-6z"/><path d="M40 26c6 4 10 10 10 18M60 22c4 6 6 13 5 22M80 26c-5 5-8 11-8 18"/></svg>' % G,
    "croissant": '<svg viewBox="0 0 120 60" %s><path d="M16 40c4-12 18-24 44-24s40 12 44 24c1 4-3 6-7 4l-10-6c-6 6-16 9-27 9s-21-3-27-9l-10 6c-4 2-8 0-7-4z"/><path d="M44 22c3 7 4 14 3 21M60 16v29M76 22c-3 7-4 14-3 21"/></svg>' % G,
    "chocolat": '<svg viewBox="0 0 120 60" %s><rect x="22" y="16" width="76" height="30" rx="9"/><path d="M22 27c18 4 58 4 76 0M22 36c18 4 58 4 76 0"/><path d="M44 16v-2M76 16v-2" stroke-width="2.2"/></svg>' % G,
    "brioche": '<svg viewBox="0 0 120 60" %s><path d="M22 48h76l-6-20H28z"/><circle cx="44" cy="22" r="8"/><circle cx="60" cy="18" r="9"/><circle cx="76" cy="22" r="8"/></svg>' % G,
    "tarte": '<svg viewBox="0 0 120 60" %s><ellipse cx="60" cy="34" rx="42" ry="14"/><path d="M18 34v6c0 8 19 14 42 14s42-6 42-14v-6"/><path d="M38 28c4 3 8 3 12 0s8-3 12 0 8 3 12 0 8-3 10 0"/></svg>' % G,
    "flan": '<svg viewBox="0 0 120 60" %s><path d="M30 22h60l-6 28H36z"/><ellipse cx="60" cy="22" rx="30" ry="7"/><path d="M48 36h24"/></svg>' % G,
    "parisbrest": '<svg viewBox="0 0 120 60" %s><ellipse cx="60" cy="32" rx="40" ry="16"/><ellipse cx="60" cy="32" rx="16" ry="6"/><path d="M30 26c6-5 14-7 30-7s24 2 30 7"/><circle cx="40" cy="24" r="1.4"/><circle cx="58" cy="20" r="1.4"/><circle cx="78" cy="23" r="1.4"/></svg>' % G,
    "ble": '<svg viewBox="0 0 40 120" %s><path d="M20 118V20"/><path d="M20 30c-7-3-11-9-11-17 7 2 11 8 11 17zM20 30c7-3 11-9 11-17-7 2-11 8-11 17zM20 50c-7-3-11-9-11-17 7 2 11 8 11 17zM20 50c7-3 11-9 11-17-7 2-11 8-11 17zM20 70c-7-3-11-9-11-17 7 2 11 8 11 17zM20 70c7-3 11-9 11-17-7 2-11 8-11 17zM20 20c-3-5-3-11 0-16 3 5 3 11 0 16z"/></svg>' % G,
}

BK_PRODUCTS = [
    # (id, catégorie, nom, description, prix, icône)
    ("tradi", "pains", "Baguette de tradition", "Farine de meule, 24 h de pousse lente", 1.30, "baguette"),
    ("levain", "pains", "Grand pain au levain", "Levain naturel, croûte épaisse, 800 g", 6.40, "campagne"),
    ("seigle", "pains", "Pain de seigle aux noix", "Seigle bio, noix du Périgord, 500 g", 5.20, "campagne"),
    ("croissant", "viennoiseries", "Croissant pur beurre", "Beurre AOP Charentes-Poitou, feuilletage trois jours", 1.40, "croissant"),
    ("choc", "viennoiseries", "Pain au chocolat", "Deux barres de chocolat noir 64 %", 1.55, "chocolat"),
    ("brioche", "viennoiseries", "Brioche feuilletée", "À partager, pour quatre à six personnes", 9.50, "brioche"),
    ("citron", "patisseries", "Tarte citron, meringue brûlée", "Six parts, citrons de Menton", 26.00, "tarte"),
    ("flan", "patisseries", "Flan à la vanille", "Vanille de Madagascar, la part", 4.20, "flan"),
    ("pb", "patisseries", "Paris-Brest", "Praliné noisette maison, individuel", 6.20, "parisbrest"),
]

BK_CSS = r"""
  #pp { --bg: #f7f3ec; --card: #fbf8f2; --ink: #1f1b16; --mut: #7b7165; --gold: #a3814f; --gold2: #8a6a3d; --line: #e5dccd; background: var(--bg); color: var(--ink); font-family: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; }
  #pp .serif { font-family: 'Cormorant Garamond', 'Times New Roman', Georgia, serif; }
  #pp .wrap { max-width: 1200px; margin: 0 auto; padding: 0 40px; }
  #pp .caps { font-size: 11.5px; letter-spacing: .22em; text-transform: uppercase; color: var(--gold2); font-weight: 500; }
  #pp .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: 50px; padding: 0 28px; border-radius: 0; border: 1px solid var(--ink); background: var(--ink); color: var(--bg); font-size: 13px; letter-spacing: .14em; text-transform: uppercase; text-decoration: none; cursor: pointer; transition: background .2s, color .2s; }
  #pp .btn:hover { background: transparent; color: var(--ink); }
  #pp .btn.line { background: transparent; color: var(--ink); }
  #pp .btn.line:hover { background: var(--ink); color: var(--bg); }
  #pp .lnk { font-size: 13px; letter-spacing: .14em; text-transform: uppercase; text-decoration: none; border-bottom: 1px solid var(--gold); padding-bottom: 4px; }
  /* en-tête */
  #pp .hd { border-bottom: 1px solid var(--line); }
  #pp .hd .wrap { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; height: 84px; }
  #pp .hd nav { display: flex; gap: 28px; font-size: 13px; letter-spacing: .08em; }
  #pp .hd nav a { text-decoration: none; color: var(--mut); }
  #pp .hd nav a:hover { color: var(--ink); }
  #pp .logo { text-align: center; text-decoration: none; }
  #pp .logo b { display: block; font-family: 'Cormorant Garamond', Georgia, serif; font-size: 30px; font-weight: 500; letter-spacing: .04em; line-height: 1; }
  #pp .logo span { display: block; margin-top: 5px; font-size: 9.5px; letter-spacing: .32em; text-transform: uppercase; color: var(--gold2); }
  #pp .hd-r { display: flex; justify-content: flex-end; gap: 14px; align-items: center; }
  #pp .cartpill { display: inline-flex; align-items: center; gap: 8px; height: 40px; padding: 0 16px; border: 1px solid var(--line); background: var(--card); font-size: 12.5px; letter-spacing: .06em; text-decoration: none; }
  #pp .cartpill b { display: inline-flex; min-width: 22px; height: 22px; padding: 0 6px; border-radius: 11px; align-items: center; justify-content: center; background: var(--ink); color: var(--bg); font-size: 11px; font-weight: 600; }
  /* hero */
  #pp .hero { padding: 72px 0 88px; }
  #pp .hero .wrap { display: grid; grid-template-columns: 1.05fr .95fr; gap: 64px; align-items: center; }
  #pp .hero h1 { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 500; font-size: clamp(48px, 6.2vw, 92px); line-height: .98; letter-spacing: -.01em; margin: 22px 0 0; }
  #pp .hero h1 i { color: var(--gold2); font-weight: 400; }
  #pp .hero p { color: var(--mut); font-size: 17px; line-height: 1.7; max-width: 470px; margin: 26px 0 0; }
  #pp .hero .acts { display: flex; gap: 26px; align-items: center; flex-wrap: wrap; margin-top: 36px; }
  #pp .facts { display: flex; gap: 0; margin-top: 52px; border-top: 1px solid var(--line); }
  #pp .facts div { flex: 1; padding: 18px 18px 0 0; font-size: 13px; color: var(--mut); line-height: 1.5; }
  #pp .facts b { display: block; font-family: 'Cormorant Garamond', Georgia, serif; font-size: 22px; font-weight: 500; color: var(--ink); }
  #pp .arch { position: relative; aspect-ratio: 4 / 5; border-radius: 999px 999px 0 0; background: radial-gradient(70% 55% at 50% 38%, #fffaf0 0%, rgba(255,250,240,0) 70%), linear-gradient(180deg, #eee2cd 0%, #e2d0b1 100%); overflow: hidden; color: var(--gold2); }
  #pp .arch .big { position: absolute; left: 12%; right: 12%; top: 34%; }
  #pp .arch .ble { position: absolute; width: 13%; top: 12%; }
  #pp .arch .ble.l { left: 16%; transform: rotate(-14deg); }
  #pp .arch .ble.r { right: 16%; transform: rotate(14deg) scaleX(-1); }
  #pp .arch .tag { position: absolute; left: 50%; bottom: 26px; transform: translateX(-50%); white-space: nowrap; background: rgba(251,248,242,.92); padding: 10px 18px; font-size: 12px; letter-spacing: .1em; color: var(--ink); }
  /* bandeau */
  #pp .band { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); background: var(--card); }
  #pp .band .wrap { display: flex; justify-content: center; gap: 12px 40px; flex-wrap: wrap; padding: 18px 40px; font-size: 13px; letter-spacing: .06em; color: var(--mut); }
  #pp .band b { color: var(--ink); font-weight: 500; }
  /* maison */
  #pp .sec { padding: 112px 0; }
  #pp .sec-h { display: grid; grid-template-columns: 1fr 1fr; gap: 48px; align-items: end; margin-bottom: 56px; }
  #pp .sec-h h2 { font-family: 'Cormorant Garamond', Georgia, serif; font-weight: 500; font-size: clamp(36px, 4.2vw, 58px); line-height: 1.02; margin: 16px 0 0; }
  #pp .sec-h h2 i { color: var(--gold2); font-weight: 400; }
  #pp .sec-h p { color: var(--mut); font-size: 16px; line-height: 1.7; margin: 0; max-width: 480px; }
  #pp .vals { display: grid; grid-template-columns: repeat(3, 1fr); border-top: 1px solid var(--line); }
  #pp .vals div { padding: 36px 36px 0 0; }
  #pp .vals div + div { padding-left: 36px; border-left: 1px solid var(--line); }
  #pp .vals .n { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 20px; color: var(--gold2); font-style: italic; }
  #pp .vals h3 { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 30px; font-weight: 500; margin: 10px 0 0; }
  #pp .vals p { color: var(--mut); font-size: 15px; line-height: 1.7; margin: 12px 0 0; }
  /* commande */
  #pp .order { background: var(--card); border-top: 1px solid var(--line); }
  #pp .tabs { display: flex; gap: 32px; border-bottom: 1px solid var(--line); margin-bottom: 32px; }
  #pp .tabs button { border: 0; background: none; padding: 0 0 14px; margin-bottom: -1px; font-size: 13px; letter-spacing: .14em; text-transform: uppercase; color: var(--mut); cursor: pointer; border-bottom: 1px solid transparent; }
  #pp .tabs button.on { color: var(--ink); border-color: var(--ink); }
  #pp .og { display: grid; grid-template-columns: 1fr 380px; gap: 48px; align-items: start; }
  #pp .prods { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
  #pp .prod { background: var(--bg); border: 1px solid var(--line); display: flex; flex-direction: column; }
  #pp .prod .ill { aspect-ratio: 4 / 3; display: flex; align-items: center; justify-content: center; color: var(--gold2); background: radial-gradient(70% 70% at 50% 45%, #fffaf1 0%, #f0e6d4 100%); }
  #pp .prod .ill svg { width: 62%; }
  #pp .prod .in { padding: 18px 18px 20px; display: flex; flex-direction: column; flex: 1; }
  #pp .prod h3 { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 23px; font-weight: 500; line-height: 1.15; margin: 0; }
  #pp .prod p { color: var(--mut); font-size: 13px; line-height: 1.55; margin: 6px 0 0; }
  #pp .prod .row { display: flex; justify-content: space-between; align-items: center; margin-top: auto; padding-top: 16px; }
  #pp .prod .pr { font-size: 15px; font-variant-numeric: tabular-nums; }
  #pp .qty { display: inline-flex; align-items: center; border: 1px solid var(--line); background: var(--card); }
  #pp .qty button { width: 34px; height: 34px; border: 0; background: none; cursor: pointer; font-size: 17px; color: var(--ink); }
  #pp .qty button:hover { background: #efe7da; }
  #pp .qty span { min-width: 26px; text-align: center; font-size: 14px; font-variant-numeric: tabular-nums; }
  #pp .basket { border: 1px solid var(--line); background: var(--bg); padding: 28px; }
  #pp .basket h3 { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 30px; font-weight: 500; margin: 0; }
  #pp .basket .empty { color: var(--mut); font-size: 14px; line-height: 1.6; margin: 12px 0 0; }
  #pp .lines { list-style: none; margin: 18px 0 0; padding: 0; }
  #pp .lines li { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--line); font-size: 14px; }
  #pp .lines li span:last-child { font-variant-numeric: tabular-nums; white-space: nowrap; }
  #pp .tot { display: flex; justify-content: space-between; align-items: baseline; margin-top: 16px; font-size: 14px; letter-spacing: .1em; text-transform: uppercase; }
  #pp .tot b { font-family: 'Cormorant Garamond', Georgia, serif; font-size: 30px; font-weight: 500; letter-spacing: 0; text-transform: none; }
  #pp .f { margin-top: 20px; }
  #pp .f label { display: block; font-size: 11.5px; letter-spacing: .18em; text-transform: uppercase; color: var(--mut); margin-bottom: 8px; }
  #pp .chips { display: flex; gap: 8px; flex-wrap: wrap; }
  #pp .chips button { border: 1px solid var(--line); background: var(--card); padding: 9px 12px; font-size: 13px; cursor: pointer; }
  #pp .chips button.on { border-color: var(--ink); background: var(--ink); color: var(--bg); }
  #pp .f input, #pp .f select { width: 100%; height: 46px; border: 1px solid var(--line); background: var(--card); padding: 0 14px; font-size: 14px; border-radius: 0; outline: none; }
  #pp .f input:focus, #pp .f select:focus { border-color: var(--gold); }
  #pp .basket .btn { width: 100%; margin-top: 24px; }
  #pp .basket .btn[disabled] { opacity: .35; cursor: not-allowed; }
  #pp .basket .hint { color: var(--mut); font-size: 12.5px; line-height: 1.5; margin: 12px 0 0; text-align: center; }
  #pp .done { text-align: center; padding: 12px 0; }
  #pp .done .seal { width: 64px; height: 64px; margin: 0 auto; border: 1px solid var(--gold); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: var(--gold2); }
  #pp .done h3 { margin-top: 18px; }
  #pp .done p { color: var(--mut); font-size: 14.5px; line-height: 1.7; margin: 12px 0 0; }
  #pp .done .no { display: inline-block; margin-top: 16px; padding: 8px 14px; border: 1px dashed var(--gold); font-size: 13px; letter-spacing: .14em; }
  /* infos */
  #pp .info { display: grid; grid-template-columns: 1fr 1fr; gap: 64px; align-items: center; }
  #pp .hours { width: 100%; border-collapse: collapse; margin-top: 28px; font-size: 15px; }
  #pp .hours td { padding: 13px 0; border-bottom: 1px solid var(--line); }
  #pp .hours td:last-child { text-align: right; color: var(--mut); font-variant-numeric: tabular-nums; }
  #pp .hours tr.today td { color: var(--ink); font-weight: 500; }
  #pp .addr { margin-top: 28px; font-size: 15px; line-height: 1.8; color: var(--mut); }
  #pp .addr b { color: var(--ink); font-weight: 500; }
  #pp .map { aspect-ratio: 1 / 1; background: #efe6d6; border: 1px solid var(--line); position: relative; overflow: hidden; color: #d9c9ad; }
  #pp .map svg { width: 100%; height: 100%; }
  #pp .pin { position: absolute; left: 50%; top: 46%; transform: translate(-50%, -100%); text-align: center; }
  #pp .pin i { display: block; width: 18px; height: 18px; margin: 0 auto; border-radius: 50%; background: var(--ink); box-shadow: 0 0 0 8px rgba(31,27,22,.12); }
  #pp .pin span { display: block; margin-top: 14px; background: var(--card); padding: 8px 14px; font-family: 'Cormorant Garamond', Georgia, serif; font-size: 18px; color: var(--ink); white-space: nowrap; }
  #pp .ft { border-top: 1px solid var(--line); padding: 48px 0 28px; }
  #pp .ft .wrap { display: flex; justify-content: space-between; gap: 24px; flex-wrap: wrap; align-items: center; color: var(--mut); font-size: 13px; }
  #pp .ft .logo { text-align: left; }
  @media (max-width: 1000px) {
    #pp .og { grid-template-columns: 1fr; }
    #pp .prods { grid-template-columns: repeat(2, 1fr); }
  }
  @media (max-width: 860px) {
    #pp .wrap { padding: 0 22px; }
    #pp .hd .wrap { grid-template-columns: 1fr auto; height: 72px; }
    #pp .hd nav { display: none; }
    #pp .logo { text-align: left; }
    #pp .logo b { font-size: 25px; }
    #pp .hd-r .btn { display: none; }
    #pp .hero { padding: 44px 0 64px; }
    #pp .hero .wrap { grid-template-columns: 1fr; gap: 44px; }
    #pp .arch { max-width: 420px; width: 100%; margin: 0 auto; }
    #pp .sec { padding: 80px 0; }
    #pp .sec-h { grid-template-columns: 1fr; gap: 18px; margin-bottom: 40px; }
    #pp .vals { grid-template-columns: 1fr; }
    #pp .vals div, #pp .vals div + div { padding: 28px 0; border-left: 0; border-bottom: 1px solid var(--line); }
    #pp .info { grid-template-columns: 1fr; gap: 40px; }
    #pp .band .wrap { padding: 16px 22px; gap: 8px 20px; }
  }
  @media (max-width: 560px) {
    #pp .prods { grid-template-columns: 1fr 1fr; gap: 12px; }
    #pp .prod .in { padding: 14px; }
    #pp .prod h3 { font-size: 19px; }
    #pp .prod p { display: none; }
    #pp .prod .row { flex-direction: column; align-items: flex-start; gap: 10px; }
    #pp .facts { flex-direction: column; }
    #pp .facts div { padding: 14px 0; border-bottom: 1px solid var(--line); }
    #pp .basket { padding: 22px; }
    #pp .hero .acts .btn { width: 100%; }
    #pp .tabs { gap: 20px; overflow-x: auto; }
  }
"""


def _map_svg():
    return ('<svg viewBox="0 0 400 400" preserveAspectRatio="xMidYMid slice" fill="none" stroke="currentColor" stroke-width="10" stroke-linecap="round">'
            '<path d="M-20 120C80 110 180 150 420 90"/><path d="M-20 260C120 250 240 290 420 240"/><path d="M110 -20C120 120 90 260 130 420"/><path d="M290 -20C280 140 320 260 300 420"/>'
            '<path d="M200 -20V420" stroke-width="5"/><path d="M-20 190H420" stroke-width="5"/><path d="M40 330l90-60M250 60l80 50" stroke-width="5"/>'
            '<circle cx="200" cy="190" r="46" fill="#e6dac4" stroke-width="5"/></svg>')


def build_boulangerie():
    I = BK_ICONS
    prods = "".join(
        '<article class="prod" data-cat="%s"><div class="ill">%s</div><div class="in"><h3>%s</h3><p>%s</p><div class="row"><span class="pr">%s</span>'
        '<span class="qty" data-id="%s"><button type="button" data-q="-1" aria-label="Retirer">−</button><span>0</span><button type="button" data-q="1" aria-label="Ajouter">+</button></span></div></div></article>'
        % (cat, I[ic], name, desc, ("%.2f" % pr).replace(".", ",") + " €", pid) for pid, cat, name, desc, pr, ic in BK_PRODUCTS)
    html = """
<header class="hd"><div class="wrap">
  <nav aria-label="Navigation"><a href="#maison">La maison</a><a href="#commander">La carte</a><a href="#boutique">Nous trouver</a></nav>
  <a class="logo" href="#commander"><b>Maison Ondine</b><span>Boulangerie · Pâtisserie</span></a>
  <div class="hd-r"><a class="cartpill" href="#commander">Panier <b data-el="count">0</b></a><a class="btn line" href="#commander">Commander</a></div>
</div></header>

<section class="hero"><div class="wrap">
  <div class="rv">
    <span class="caps">Au fournil chaque matin dès 5 h</span>
    <h1>Le pain,<br><i>à la lumière du matin.</i></h1>
    <p>Des farines de meuniers, un levain que l’on nourrit depuis douze ans et le temps qu’il faut. Commandez la veille, votre pain vous attend, encore tiède, à l’heure qui vous arrange.</p>
    <div class="acts"><a class="btn" href="#commander">Commander en ligne</a><a class="lnk" href="#maison">Découvrir la maison</a></div>
    <div class="facts"><div><b>48 h</b>de fermentation pour nos pains</div><div><b>Levain</b>naturel, entretenu chaque jour</div><div><b>Sole</b>cuisson sur pierre, à l’ancienne</div></div>
  </div>
  <div class="arch rv" aria-hidden="true">
    <div class="ble l">""" + I["ble"] + """</div><div class="ble r">""" + I["ble"] + """</div>
    <div class="big">""" + I["croissant"] + """</div>
    <span class="tag">Croissant pur beurre · 1,40 €</span>
  </div>
</div></section>

<div class="band"><div class="wrap"><span><b>Click &amp; collect</b> : commandez avant 22 h</span><span>Retrait dès 7 h, sans attendre</span><span>Paiement sur place</span></div></div>

<section class="sec" id="maison"><div class="wrap">
  <div class="sec-h rv"><div><span class="caps">La maison</span><h2>Trois choses, <i>faites lentement.</i></h2></div><p>Maison Ondine, c’est un fournil, une vitrine et une conviction : un bon pain ne se presse pas. Tout est façonné à la main, ici, chaque nuit.</p></div>
  <div class="vals rv">
    <div><span class="n">I.</span><h3>Le temps</h3><p>Nos pâtes reposent jusqu’à quarante-huit heures. C’est ce qui donne la mie alvéolée, la croûte qui chante et le goût qui reste.</p></div>
    <div><span class="n">II.</span><h3>La farine</h3><p>Des blés anciens, moulus sur meule de pierre par deux meuniers que nous connaissons par leur prénom.</p></div>
    <div><span class="n">III.</span><h3>Le geste</h3><p>Pas de machine pour façonner : chaque pain, chaque croissant passe entre les mains de nos boulangers.</p></div>
  </div>
</div></section>

<section class="sec order" id="commander"><div class="wrap">
  <div class="sec-h rv"><div><span class="caps">Click &amp; collect</span><h2>La carte <i>de demain matin.</i></h2></div><p>Choisissez, indiquez votre créneau, réglez en boutique. Votre commande est prête à l’heure dite, emballée et à votre nom.</p></div>
  <div class="og">
    <div class="rv">
      <div class="tabs" role="tablist"><button type="button" class="on" data-tab="pains">Pains</button><button type="button" data-tab="viennoiseries">Viennoiseries</button><button type="button" data-tab="patisseries">Pâtisseries</button></div>
      <div class="prods" data-el="prods">""" + prods + """</div>
    </div>
    <aside class="basket rv" data-el="basket" aria-live="polite"></aside>
  </div>
</div></section>

<section class="sec" id="boutique"><div class="wrap info">
  <div class="rv">
    <span class="caps">La boutique</span>
    <div class="sec-h" style="display:block;margin:0"><h2>Nous trouver</h2></div>
    <p class="addr"><b>Maison Ondine</b><br>8 place du Marché<br>01 23 45 67 89 · bonjour@maison-ondine.fr</p>
    <table class="hours" data-el="hours"></table>
  </div>
  <div class="map rv" aria-hidden="true">""" + _map_svg() + """<div class="pin"><i></i><span>Maison Ondine</span></div></div>
</div></section>

<footer class="ft"><div class="wrap"><a class="logo" href="#commander"><b>Maison Ondine</b><span>Boulangerie · Pâtisserie</span></a><span>Du mardi au dimanche · Pain cuit sur place chaque matin</span></div></footer>
"""
    js = r"""
  var P = %s;
  var byId = {}; P.forEach(function (p) { byId[p[0]] = p; });
  var cart = {}, slot = { day: 1, time: "" }, done = null;
  var HOURS = [["lundi", "Fermé"], ["mardi", "6 h 30 – 19 h 30"], ["mercredi", "6 h 30 – 19 h 30"], ["jeudi", "6 h 30 – 19 h 30"], ["vendredi", "6 h 30 – 19 h 30"], ["samedi", "7 h – 19 h 30"], ["dimanche", "7 h – 13 h"]];
  var SLOTS = ["7 h – 8 h", "8 h – 9 h", "9 h – 10 h", "10 h – 11 h", "11 h – 12 h", "16 h – 17 h", "17 h – 18 h", "18 h – 19 h"];
  function $(n) { return root.querySelector('[data-el="' + n + '"]'); }
  var today = new Date();
  // jours de retrait : les trois prochains jours d'ouverture (fermé le lundi)
  var days = []; for (var i = 1; days.length < 3 && i < 8; i++) { var d = addDays(today, i); if (d.getDay() !== 1) days.push(d); }
  $("hours").innerHTML = HOURS.map(function (h) { return '<tr class="' + (JOURS[today.getDay()] === h[0] ? "today" : "") + '"><td>' + h[0].charAt(0).toUpperCase() + h[0].slice(1) + '</td><td>' + h[1] + '</td></tr>'; }).join("");
  function count() { var n = 0; for (var k in cart) n += cart[k]; return n; }
  function total() { var t = 0; for (var k in cart) t += cart[k] * byId[k][4]; return t; }
  function syncQty() {
    Array.prototype.forEach.call(root.querySelectorAll(".qty"), function (q) { q.querySelector("span").textContent = cart[q.getAttribute("data-id")] || 0; });
    $("count").textContent = count();
  }
  function paint() {
    var b = $("basket");
    if (done) {
      b.innerHTML = '<div class="done"><div class="seal"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div>' +
        '<h3>Merci, ' + esc(done.name) + '.</h3><p>Votre commande sera prête <b>' + done.day + '</b>, entre <b>' + done.time + '</b>. Réglez-la en boutique, en donnant votre nom.</p>' +
        '<span class="no">' + done.no + '</span><p class="hint">Démonstration : aucune commande n’a été envoyée.</p><button type="button" class="btn line" data-act="again" style="margin-top:18px">Nouvelle commande</button></div>';
      return;
    }
    var n = count(), lines = Object.keys(cart).filter(function (k) { return cart[k] > 0; });
    var h = '<h3>Votre commande</h3>';
    if (!n) h += '<p class="empty">Votre panier est vide. Ajoutez vos pains et vos gourmandises avec le bouton +.</p>';
    else h += '<ul class="lines">' + lines.map(function (k) { return '<li><span>' + cart[k] + ' × ' + byId[k][2] + '</span><span>' + euro2(cart[k] * byId[k][4]) + '</span></li>'; }).join("") + '</ul><div class="tot"><span>Total</span><b>' + euro2(total()) + '</b></div>';
    h += '<div class="f"><label>Jour de retrait</label><div class="chips">' + days.map(function (d, i) { return '<button type="button" data-day="' + i + '" class="' + (slot.day === i ? "on" : "") + '">' + (d.toDateString() === addDays(today, 1).toDateString() ? "Demain" : JOURS[d.getDay()].charAt(0).toUpperCase() + JOURS[d.getDay()].slice(1) + " " + d.getDate()) + '</button>'; }).join("") + '</div></div>';
    var isSun = days[slot.day] && days[slot.day].getDay() === 0;
    var sl = isSun ? SLOTS.slice(0, 5) : SLOTS;
    if (sl.indexOf(slot.time) < 0) slot.time = "";
    h += '<div class="f"><label for="bk-slot">Créneau</label><select id="bk-slot" data-el="slot"><option value="">Choisir un créneau</option>' + sl.map(function (s) { return '<option' + (slot.time === s ? " selected" : "") + '>' + s + '</option>'; }).join("") + '</select></div>';
    h += '<div class="f"><label for="bk-name">Votre nom</label><input id="bk-name" data-el="name" autocomplete="name" placeholder="Camille Martin"></div>';
    h += '<div class="f"><label for="bk-tel">Téléphone</label><input id="bk-tel" data-el="tel" type="tel" autocomplete="tel" placeholder="06 12 34 56 78"></div>';
    h += '<button type="button" class="btn" data-act="send"' + (n ? "" : " disabled") + '>Valider ma commande</button><p class="hint">Paiement en boutique au retrait. Commande modifiable jusqu’à 22 h la veille.</p>';
    var keep = { name: $("name") ? $("name").value : "", tel: $("tel") ? $("tel").value : "" };
    b.innerHTML = h;
    $("name").value = keep.name; $("tel").value = keep.tel;
  }
  root.addEventListener("click", function (e) {
    var t = e.target.closest("button"); if (!t) return;
    if (t.hasAttribute("data-tab")) {
      Array.prototype.forEach.call(root.querySelectorAll(".tabs button"), function (b) { b.classList.toggle("on", b === t); });
      Array.prototype.forEach.call(root.querySelectorAll(".prod"), function (p) { p.style.display = p.getAttribute("data-cat") === t.getAttribute("data-tab") ? "" : "none"; });
    } else if (t.hasAttribute("data-q")) {
      var id = t.parentNode.getAttribute("data-id"); cart[id] = Math.max(0, Math.min(30, (cart[id] || 0) + +t.getAttribute("data-q")));
      if (done) done = null; syncQty(); paint();
    } else if (t.hasAttribute("data-day")) { slot.day = +t.getAttribute("data-day"); paint(); }
    else if (t.getAttribute("data-act") === "send") {
      var name = $("name").value.trim(), tel = $("tel").value.trim(); slot.time = $("slot").value;
      if (!slot.time) { $("slot").focus(); return; }
      if (!name) { $("name").focus(); return; }
      if (tel.replace(/\D/g, "").length < 10) { $("tel").focus(); return; }
      done = { name: name.split(" ")[0], day: fmtDay(days[slot.day]), time: slot.time, no: ref("MO") }; paint();
    } else if (t.getAttribute("data-act") === "again") { cart = {}; done = null; slot = { day: 0, time: "" }; syncQty(); paint(); }
  });
  root.addEventListener("change", function (e) { if (e.target.getAttribute("data-el") === "slot") slot.time = e.target.value; });
  Array.prototype.forEach.call(root.querySelectorAll(".prod"), function (p) { if (p.getAttribute("data-cat") !== "pains") p.style.display = "none"; });
  slot.day = 0; paint();
""" % json.dumps([list(p[:5]) for p in BK_PRODUCTS], ensure_ascii=False)
    return demo_page("Démo boulangerie [clair]", "family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Inter:wght@400;500;600", BK_CSS, html, js)


# =====================================================================
# 2. Pressing : Atelier Lavande (frais, net ; estimation et collecte)
# =====================================================================
L = 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
PR_ICONS = {
    "hanger": '<svg viewBox="0 0 64 64" %s><path d="M32 22v-3a5 5 0 1 1 5-5"/><path d="M32 22L6 42c-2 2-1 5 2 5h48c3 0 4-3 2-5z"/></svg>' % L,
    "shirt": '<svg viewBox="0 0 64 64" %s><path d="M22 8l-14 8 5 12 6-3v31h26V25l6 3 5-12-14-8c-2 4-6 6-10 6s-8-2-10-6z"/><path d="M32 14v10M29 30h6"/></svg>' % L,
    "iron": '<svg viewBox="0 0 64 64" %s><path d="M8 46h44c2-12-4-22-16-22H22l2-8h20"/><path d="M8 46c0-8 6-14 14-16"/><circle cx="40" cy="38" r="1.6"/><circle cx="32" cy="38" r="1.6"/></svg>' % L,
    "drop": '<svg viewBox="0 0 64 64" %s><path d="M32 8C24 20 16 28 16 38a16 16 0 0 0 32 0c0-10-8-18-16-30z"/><path d="M25 40a7 7 0 0 0 7 7"/></svg>' % L,
    "needle": '<svg viewBox="0 0 64 64" %s><path d="M50 10L18 42"/><path d="M50 10c3 3 3 6 0 9"/><path d="M18 42l-6 12 12-6"/><path d="M38 20c-10 4-22 10-26 22"/></svg>' % L,
    "truck": '<svg viewBox="0 0 64 64" %s><path d="M4 16h34v28H4zM38 26h12l8 10v8H38"/><circle cx="16" cy="46" r="5"/><circle cx="48" cy="46" r="5"/></svg>' % L,
    "clock": '<svg viewBox="0 0 64 64" %s><circle cx="32" cy="32" r="22"/><path d="M32 18v14l9 6"/></svg>' % L,
    "leaf": '<svg viewBox="0 0 64 64" %s><path d="M12 52C12 26 28 12 54 10c0 26-14 42-40 42z"/><path d="M12 52L36 28"/></svg>' % L,
}

PR_ITEMS = {
    "vetements": [("pant", "Pantalon, jupe", 7.50), ("veste", "Veste, blazer", 9.00), ("costume", "Costume deux pièces", 16.00), ("robe", "Robe", 12.00), ("pull", "Pull, gilet", 6.50), ("manteau", "Manteau, doudoune", 18.00)],
    "chemises": [("chemise", "Chemise sur cintre", 3.90), ("chemisep", "Chemise pliée", 4.50), ("chemiser", "Chemisier en soie", 7.00)],
    "retouches": [("ourlet", "Ourlet de pantalon", 12.00), ("zip", "Changement de fermeture", 16.00), ("taille", "Reprise de taille", 18.00), ("bouton", "Pose de boutons (×4)", 6.00)],
    "maison": [("couette", "Couette", 25.00), ("rideaux", "Rideaux, le mètre", 8.00), ("nappe", "Nappe", 9.00), ("drap", "Housse de couette", 12.00)],
}
PR_TABS = [("vetements", "Vêtements"), ("chemises", "Chemises"), ("retouches", "Retouches"), ("maison", "Linge de maison")]

PR_CSS = r"""
  #pp { --bg: #f4f6fb; --card: #ffffff; --ink: #14203a; --mut: #5d6a82; --blue: #2d55e6; --blue2: #1f3fbf; --lav: #8b7cf6; --lavl: #efedff; --mint: #e3f4ee; --line: #e3e8f2; background: var(--bg); color: var(--ink); font-family: 'Manrope', -apple-system, 'Segoe UI', Arial, sans-serif; }
  #pp .wrap { max-width: 1200px; margin: 0 auto; padding: 0 40px; }
  #pp .pill { display: inline-flex; align-items: center; gap: 8px; padding: 7px 14px; border-radius: 99px; background: var(--lavl); color: #5b4bd6; font-size: 13px; font-weight: 700; }
  #pp .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: 52px; padding: 0 26px; border-radius: 14px; border: 0; background: var(--blue); color: #fff; font-size: 15px; font-weight: 700; text-decoration: none; cursor: pointer; transition: background .2s, transform .2s; }
  #pp .btn:hover { background: var(--blue2); transform: translateY(-1px); }
  #pp .btn.soft { background: var(--card); color: var(--ink); box-shadow: inset 0 0 0 1px var(--line); }
  #pp .btn.soft:hover { background: #eef2fb; }
  #pp .btn[disabled] { opacity: .4; cursor: not-allowed; transform: none; }
  #pp .hd .wrap { display: flex; align-items: center; justify-content: space-between; height: 80px; gap: 24px; }
  #pp .logo { display: flex; align-items: center; gap: 10px; text-decoration: none; font-weight: 800; font-size: 19px; letter-spacing: -.02em; }
  #pp .logo i { width: 38px; height: 38px; border-radius: 12px; background: linear-gradient(135deg, var(--lav), var(--blue)); color: #fff; display: inline-flex; align-items: center; justify-content: center; }
  #pp .logo i svg { width: 22px; }
  #pp .logo small { display: block; font-size: 11.5px; font-weight: 600; color: var(--mut); letter-spacing: 0; }
  #pp .hd nav { display: flex; gap: 28px; font-size: 14.5px; font-weight: 600; }
  #pp .hd nav a { text-decoration: none; color: var(--mut); }
  #pp .hd nav a:hover { color: var(--ink); }
  #pp .hd .btn { height: 44px; padding: 0 18px; font-size: 14px; border-radius: 12px; }
  #pp .open { display: inline-flex; align-items: center; gap: 8px; font-size: 13.5px; font-weight: 600; color: var(--mut); }
  #pp .open i { width: 8px; height: 8px; border-radius: 50%; background: #1fae6b; box-shadow: 0 0 0 4px rgba(31,174,107,.15); }
  #pp .open.off i { background: #c9473a; box-shadow: 0 0 0 4px rgba(201,71,58,.15); }
  #pp .hero { padding: 48px 0 96px; }
  #pp .hero .wrap { display: grid; grid-template-columns: 1.05fr .95fr; gap: 56px; align-items: center; }
  #pp .hero h1 { font-size: clamp(42px, 5.4vw, 72px); font-weight: 800; letter-spacing: -.045em; line-height: 1.02; margin: 22px 0 0; }
  #pp .hero h1 span { background: linear-gradient(90deg, var(--lav), var(--blue)); -webkit-background-clip: text; background-clip: text; color: transparent; }
  #pp .hero p { color: var(--mut); font-size: 18px; line-height: 1.65; margin: 22px 0 0; max-width: 500px; }
  #pp .hero .acts { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 32px; }
  #pp .ticks { display: flex; gap: 10px 22px; flex-wrap: wrap; margin-top: 30px; font-size: 14px; font-weight: 600; }
  #pp .ticks span { display: inline-flex; gap: 8px; align-items: center; }
  #pp .ticks svg { width: 18px; color: #1fae6b; }
  #pp .viz { position: relative; aspect-ratio: 1 / 1; border-radius: 36px; background: radial-gradient(60% 60% at 40% 35%, #ffffff 0%, rgba(255,255,255,0) 70%), linear-gradient(150deg, #e9e6ff 0%, #dce6ff 55%, #d6f0ea 100%); overflow: hidden; }
  #pp .viz .hg { position: absolute; left: 18%; right: 18%; top: 12%; color: var(--ink); }
  #pp .viz .sh { position: absolute; left: 30%; right: 30%; top: 33%; color: var(--blue); }
  #pp .bub { position: absolute; background: var(--card); border-radius: 18px; padding: 14px 18px; box-shadow: 0 18px 40px rgba(20,32,58,.12); font-size: 13px; color: var(--mut); line-height: 1.35; }
  #pp .bub b { display: block; font-size: 20px; color: var(--ink); letter-spacing: -.02em; }
  #pp .bub.b1 { left: 7%; bottom: 14%; }
  #pp .bub.b2 { right: 7%; top: 10%; }
  #pp .bub.b3 { right: 9%; bottom: 30%; display: flex; gap: 10px; align-items: center; }
  #pp .bub.b3 i { width: 36px; height: 36px; border-radius: 10px; background: var(--mint); color: #13865a; display: inline-flex; align-items: center; justify-content: center; }
  #pp .bub.b3 i svg { width: 22px; }
  #pp .sec { padding: 104px 0; }
  #pp .sec.white { background: var(--card); }
  #pp .h2 { text-align: center; max-width: 680px; margin: 0 auto 56px; }
  #pp .h2 h2 { font-size: clamp(32px, 3.8vw, 48px); font-weight: 800; letter-spacing: -.04em; line-height: 1.08; margin: 16px 0 0; }
  #pp .h2 p { color: var(--mut); font-size: 17px; line-height: 1.6; margin: 16px 0 0; }
  #pp .steps { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; counter-reset: s; }
  #pp .step { background: var(--bg); border-radius: 24px; padding: 30px; position: relative; }
  #pp .step .ic { width: 56px; height: 56px; border-radius: 16px; background: var(--card); color: var(--blue); display: flex; align-items: center; justify-content: center; box-shadow: 0 6px 16px rgba(20,32,58,.06); }
  #pp .step .ic svg { width: 30px; }
  #pp .step::after { counter-increment: s; content: "0" counter(s); position: absolute; top: 26px; right: 28px; font-size: 14px; font-weight: 800; color: #b8c2d8; }
  #pp .step h3 { font-size: 21px; letter-spacing: -.02em; margin: 22px 0 0; }
  #pp .step p { color: var(--mut); font-size: 15px; line-height: 1.6; margin: 10px 0 0; }
  #pp .est { display: grid; grid-template-columns: 1fr 400px; gap: 28px; align-items: start; }
  #pp .tabs { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 18px; }
  #pp .tabs button { border: 0; background: var(--card); box-shadow: inset 0 0 0 1px var(--line); padding: 11px 16px; border-radius: 12px; font-size: 14px; font-weight: 700; color: var(--mut); cursor: pointer; }
  #pp .tabs button.on { background: var(--ink); color: #fff; box-shadow: none; }
  #pp .items { background: var(--card); border-radius: 24px; padding: 8px 24px; box-shadow: 0 1px 0 var(--line); }
  #pp .it { display: grid; grid-template-columns: 1fr auto auto; gap: 18px; align-items: center; padding: 16px 0; border-top: 1px solid var(--line); }
  #pp .it.first { border-top: 0; }
  #pp .it b { font-size: 15.5px; font-weight: 700; }
  #pp .it .pr { color: var(--mut); font-size: 14.5px; font-variant-numeric: tabular-nums; font-weight: 600; }
  #pp .qty { display: inline-flex; align-items: center; gap: 4px; background: var(--bg); border-radius: 12px; padding: 4px; }
  #pp .qty button { width: 32px; height: 32px; border: 0; border-radius: 9px; background: var(--card); cursor: pointer; font-size: 17px; font-weight: 700; color: var(--ink); box-shadow: 0 1px 2px rgba(20,32,58,.08); }
  #pp .qty span { min-width: 22px; text-align: center; font-weight: 700; font-variant-numeric: tabular-nums; }
  #pp .sum { background: var(--ink); color: #fff; border-radius: 24px; padding: 28px; }
  #pp .sum h3 { font-size: 21px; letter-spacing: -.02em; margin: 0; }
  #pp .sum .mut { color: rgba(255,255,255,.62); font-size: 14px; line-height: 1.55; margin: 10px 0 0; }
  #pp .sum .lines { list-style: none; padding: 0; margin: 16px 0 0; font-size: 14px; }
  #pp .sum .lines li { display: flex; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px solid rgba(255,255,255,.1); }
  #pp .opt { display: flex; align-items: flex-start; gap: 12px; margin-top: 14px; padding: 14px; border-radius: 14px; background: rgba(255,255,255,.06); cursor: pointer; }
  #pp .opt input { margin: 3px 0 0; width: 18px; height: 18px; accent-color: var(--lav); }
  #pp .opt b { display: block; font-size: 14.5px; }
  #pp .opt span { display: block; font-size: 13px; color: rgba(255,255,255,.6); line-height: 1.45; margin-top: 2px; }
  #pp .tot { display: flex; justify-content: space-between; align-items: baseline; margin-top: 20px; padding-top: 18px; border-top: 1px solid rgba(255,255,255,.14); }
  #pp .tot b { font-size: 34px; letter-spacing: -.03em; font-variant-numeric: tabular-nums; }
  #pp .ready { margin-top: 12px; display: flex; gap: 10px; align-items: center; padding: 12px 14px; border-radius: 14px; background: rgba(139,124,246,.18); font-size: 14px; }
  #pp .ready svg { width: 20px; flex: none; color: #c9c1ff; }
  #pp .sum .f { margin-top: 14px; }
  #pp .sum .f label { display: block; font-size: 12.5px; font-weight: 700; color: rgba(255,255,255,.62); margin-bottom: 6px; }
  #pp .sum .f input, #pp .sum .f select { width: 100%; height: 46px; border-radius: 12px; border: 1px solid rgba(255,255,255,.16); background: rgba(255,255,255,.06); padding: 0 14px; color: #fff; outline: none; }
  #pp .sum .f select option { color: var(--ink); }
  #pp .sum .f input::placeholder { color: rgba(255,255,255,.4); }
  #pp .sum .f input:focus, #pp .sum .f select:focus { border-color: var(--lav); }
  #pp .sum .btn { width: 100%; margin-top: 18px; background: #fff; color: var(--ink); }
  #pp .sum .btn:hover { background: #e9edff; }
  #pp .sum .hint { color: rgba(255,255,255,.5); font-size: 12.5px; text-align: center; margin: 12px 0 0; }
  #pp .done { text-align: center; }
  #pp .done .ok { width: 60px; height: 60px; margin: 6px auto 0; border-radius: 50%; background: rgba(31,174,107,.2); color: #5fe0a3; display: flex; align-items: center; justify-content: center; }
  #pp .done h3 { margin-top: 16px; }
  #pp .done .no { display: inline-block; margin-top: 14px; padding: 8px 14px; border-radius: 10px; background: rgba(255,255,255,.08); font-weight: 800; letter-spacing: .08em; }
  #pp .engage { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }
  #pp .eg { background: var(--card); border-radius: 22px; padding: 26px; }
  #pp .eg i { width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center; justify-content: center; background: var(--lavl); color: #5b4bd6; }
  #pp .eg:nth-child(2) i { background: var(--mint); color: #13865a; }
  #pp .eg:nth-child(3) i { background: #e7eeff; color: var(--blue); }
  #pp .eg:nth-child(4) i { background: #fff1e4; color: #c46a1c; }
  #pp .eg i svg { width: 26px; }
  #pp .eg h3 { font-size: 17px; letter-spacing: -.01em; margin: 18px 0 0; }
  #pp .eg p { color: var(--mut); font-size: 14.5px; line-height: 1.55; margin: 8px 0 0; }
  #pp .contact { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
  #pp .card { background: var(--card); border-radius: 24px; padding: 32px; }
  #pp .card h3 { font-size: 24px; letter-spacing: -.03em; margin: 0; }
  #pp .hours { width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 15px; }
  #pp .hours td { padding: 11px 0; border-bottom: 1px solid var(--line); }
  #pp .hours td:last-child { text-align: right; color: var(--mut); font-variant-numeric: tabular-nums; }
  #pp .hours tr.today td { font-weight: 800; color: var(--ink); }
  #pp .addr { color: var(--mut); font-size: 15.5px; line-height: 1.8; margin: 14px 0 0; }
  #pp .addr b { color: var(--ink); }
  #pp .zone { margin-top: 18px; padding: 16px; border-radius: 16px; background: var(--mint); color: #0f6b47; font-size: 14.5px; line-height: 1.5; font-weight: 600; }
  #pp .ft { padding: 40px 0 24px; }
  #pp .ft .wrap { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 16px; align-items: center; color: var(--mut); font-size: 13.5px; }
  @media (max-width: 1000px) { #pp .est { grid-template-columns: 1fr; } #pp .engage { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 860px) {
    #pp .wrap { padding: 0 20px; }
    #pp .hd nav, #pp .open { display: none; }
    #pp .hero { padding: 28px 0 72px; }
    #pp .hero .wrap { grid-template-columns: 1fr; gap: 40px; }
    #pp .viz { max-width: 440px; width: 100%; margin: 0 auto; }
    #pp .sec { padding: 76px 0; }
    #pp .steps, #pp .contact { grid-template-columns: 1fr; }
    #pp .h2 { margin-bottom: 40px; }
  }
  @media (max-width: 560px) {
    #pp .engage { grid-template-columns: 1fr; }
    #pp .hero .acts .btn { width: 100%; }
    #pp .items { padding: 4px 16px; }
    #pp .it { grid-template-columns: 1fr auto; gap: 6px 12px; }
    #pp .it .pr { grid-column: 1; grid-row: 2; }
    #pp .it .qty { grid-column: 2; grid-row: 1 / span 2; }
    #pp .hd .btn { padding: 0 14px; }
    #pp .hd .lg { display: none; }
    #pp .bub { padding: 10px 13px; }
    #pp .bub b { font-size: 16px; }
    #pp .card, #pp .sum { padding: 22px; }
  }
"""


def build_pressing():
    I = PR_ICONS
    tick = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
    items = "".join(
        '<div class="it" data-cat="%s"><b>%s</b><span class="pr">%s</span><span class="qty" data-id="%s"><button type="button" data-q="-1" aria-label="Retirer">−</button><span>0</span><button type="button" data-q="1" aria-label="Ajouter">+</button></span></div>'
        % (cat, name, ("%.2f" % pr).replace(".", ",") + " €", iid) for cat, _ in PR_TABS for iid, name, pr in PR_ITEMS[cat])
    tabs = "".join('<button type="button" data-tab="%s"%s>%s</button>' % (k, ' class="on"' if i == 0 else "", v) for i, (k, v) in enumerate(PR_TABS))
    html = """
<header class="hd"><div class="wrap">
  <a class="logo" href="#tarifs"><i>""" + I["hanger"] + """</i><span>Atelier Lavande<small>Pressing · retouches</small></span></a>
  <nav aria-label="Navigation"><a href="#services">Comment ça marche</a><a href="#tarifs">Tarifs</a><a href="#engagements">Nos engagements</a><a href="#infos">Horaires</a></nav>
  <span class="open" data-el="open"><i></i><span>Ouvert</span></span>
  <a class="btn" href="#tarifs">Estimer<span class="lg">&nbsp;ma commande</span></a>
</div></header>

<section class="hero"><div class="wrap">
  <div class="rv">
    <span class="pill">Prêt en 48 h · express en 24 h</span>
    <h1>Vos vêtements, <span>comme neufs</span>, sans y penser.</h1>
    <p>Nettoyage, repassage et retouches dans notre atelier du quartier. Déposez en boutique ou laissez-nous passer chez vous : vous savez tout de suite combien et pour quand.</p>
    <div class="acts"><a class="btn" href="#tarifs">Estimer ma commande</a><a class="btn soft" href="#infos">Horaires et adresse</a></div>
    <div class="ticks"><span>""" + tick + """Aquanettoyage, sans perchloréthylène</span><span>""" + tick + """Retouches sur place</span><span>""" + tick + """Collecte à domicile</span></div>
  </div>
  <div class="viz rv" aria-hidden="true">
    <div class="hg">""" + I["hanger"] + """</div><div class="sh">""" + I["shirt"] + """</div>
    <div class="bub b2"><b>3,90 €</b>la chemise sur cintre</div>
    <div class="bub b3"><i>""" + I["clock"] + """</i><span><b data-el="vizday">Prêt jeudi</b>à partir de 17 h</span></div>
    <div class="bub b1"><b>Offerte</b>la collecte dès 40 €</div>
  </div>
</div></section>

<section class="sec white" id="services"><div class="wrap">
  <div class="h2 rv"><span class="pill">Comment ça marche</span><h2>Trois étapes, et c’est réglé.</h2><p>Pas de ticket perdu ni de mauvaise surprise : le prix et la date de retrait sont annoncés avant le dépôt.</p></div>
  <div class="steps rv">
    <div class="step"><div class="ic">""" + I["hanger"] + """</div><h3>Vous déposez</h3><p>En boutique, ou nous passons chez vous sur le créneau de votre choix, dans tout le quartier.</p></div>
    <div class="step"><div class="ic">""" + I["iron"] + """</div><h3>Nous nous en occupons</h3><p>Détachage à la main, nettoyage adapté à chaque fibre, repassage et retouches dans l’atelier.</p></div>
    <div class="step"><div class="ic">""" + I["truck"] + """</div><h3>Vous récupérez</h3><p>Sous 48 heures, sur cintre et sous housse. Un SMS vous prévient dès que c’est prêt.</p></div>
  </div>
</div></section>

<section class="sec" id="tarifs"><div class="wrap">
  <div class="h2 rv"><span class="pill">Tarifs et estimation</span><h2>Combien, et pour quand ?</h2><p>Ajoutez vos pièces : le total et la date de retrait se calculent tout seuls.</p></div>
  <div class="est">
    <div class="rv"><div class="tabs">""" + tabs + """</div><div class="items">""" + items + """</div></div>
    <aside class="sum rv" data-el="sum" aria-live="polite"></aside>
  </div>
</div></section>

<section class="sec white" id="engagements"><div class="wrap">
  <div class="h2 rv"><span class="pill">Nos engagements</span><h2>Un pressing propre, dans tous les sens du terme.</h2></div>
  <div class="engage rv">
    <div class="eg"><i>""" + I["drop"] + """</i><h3>Aquanettoyage</h3><p>Un nettoyage à l’eau, doux pour les fibres, sans solvant chloré.</p></div>
    <div class="eg"><i>""" + I["leaf"] + """</i><h3>Cintres consignés</h3><p>Rapportez vos cintres : nous les réutilisons, et la housse est compostable.</p></div>
    <div class="eg"><i>""" + I["needle"] + """</i><h3>Retouches sur place</h3><p>Une couturière dans l’atelier, pour un ourlet comme pour une robe de cérémonie.</p></div>
    <div class="eg"><i>""" + I["clock"] + """</i><h3>Délai tenu</h3><p>Si votre commande n’est pas prête à l’heure annoncée, la suivante est offerte.</p></div>
  </div>
</div></section>

<section class="sec" id="infos"><div class="wrap contact">
  <div class="card rv"><h3>Horaires</h3><table class="hours" data-el="hours"></table></div>
  <div class="card rv"><h3>Nous trouver</h3><p class="addr"><b>Atelier Lavande</b><br>24 avenue des Tilleuls<br>01 98 76 54 32 · bonjour@atelier-lavande.fr</p><div class="zone">Collecte et livraison à domicile du lundi au samedi, dans un rayon de 3 km. Gratuite dès 40 € de commande.</div></div>
</div></section>

<footer class="ft"><div class="wrap"><a class="logo" href="#tarifs"><i>""" + I["hanger"] + """</i><span>Atelier Lavande<small>Pressing · retouches</small></span></a><span>Nettoyage · Repassage · Retouches · Linge de maison</span></div></footer>
"""
    data = {k: [[a, b, c] for a, b, c in v] for k, v in PR_ITEMS.items()}
    js = r"""
  var ITEMS = %s, byId = {};
  Object.keys(ITEMS).forEach(function (k) { ITEMS[k].forEach(function (it) { byId[it[0]] = it; }); });
  var cart = {}, opts = { express: false, home: false }, done = null;
  var HOURS = [["lundi", "8 h – 19 h 30"], ["mardi", "8 h – 19 h 30"], ["mercredi", "8 h – 19 h 30"], ["jeudi", "8 h – 19 h 30"], ["vendredi", "8 h – 19 h 30"], ["samedi", "9 h – 18 h"], ["dimanche", "Fermé"]];
  function $(n) { return root.querySelector('[data-el="' + n + '"]'); }
  var now = new Date();
  $("hours").innerHTML = HOURS.map(function (h) { return '<tr class="' + (JOURS[now.getDay()] === h[0] ? "today" : "") + '"><td>' + h[0].charAt(0).toUpperCase() + h[0].slice(1) + '</td><td>' + h[1] + '</td></tr>'; }).join("");
  var hh = now.getHours() + now.getMinutes() / 60, dw = now.getDay();
  var isOpen = dw !== 0 && hh >= (dw === 6 ? 9 : 8) && hh < (dw === 6 ? 18 : 19.5);
  $("open").classList.toggle("off", !isOpen); $("open").querySelector("span").textContent = isOpen ? "Ouvert en ce moment" : "Fermé en ce moment";
  // jours ouvrés (fermé le dimanche)
  function plusOuvres(d, n) { var x = new Date(d); while (n > 0) { x = addDays(x, 1); if (x.getDay() !== 0) n--; } return x; }
  function readyDate() { return plusOuvres(now, opts.express ? 1 : 2); }
  $("vizday").textContent = "Prêt " + JOURS[plusOuvres(now, 2).getDay()];
  function count() { var n = 0; for (var k in cart) n += cart[k]; return n; }
  function sub() { var t = 0; for (var k in cart) t += cart[k] * byId[k][2]; return t; }
  function total() { var s = sub(), t = s * (opts.express ? 1.3 : 1); if (opts.home && s < 40) t += 4.9; return t; }
  function sync() { Array.prototype.forEach.call(root.querySelectorAll(".qty"), function (q) { q.querySelector("span").textContent = cart[q.getAttribute("data-id")] || 0; }); }
  function slots() { var out = []; for (var i = 1; out.length < 4; i++) { var d = addDays(now, i); if (d.getDay() !== 0) out.push(d); } return out; }
  function paint() {
    var b = $("sum");
    if (done) {
      b.innerHTML = '<div class="done"><div class="ok"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><h3>C’est noté, ' + esc(done.name) + ' !</h3>' +
        '<p class="mut">' + done.msg + '</p><span class="no">' + done.no + '</span><p class="hint">Démonstration : aucune demande n’a été envoyée.</p><button type="button" class="btn" data-act="again">Nouvelle estimation</button></div>';
      return;
    }
    var n = count(), ks = Object.keys(cart).filter(function (k) { return cart[k] > 0; });
    var h = '<h3>Votre estimation</h3>';
    h += n ? '<ul class="lines">' + ks.map(function (k) { return '<li><span>' + cart[k] + ' × ' + byId[k][1] + '</span><span>' + euro2(cart[k] * byId[k][2]) + '</span></li>'; }).join("") + '</ul>' : '<p class="mut">Ajoutez vos pièces avec le bouton + : le prix et la date de retrait s’affichent ici.</p>';
    h += '<label class="opt"><input type="checkbox" data-opt="express"' + (opts.express ? " checked" : "") + '><span><b>Express 24 h</b><span>+30 %%, prêt le jour ouvré suivant</span></span></label>';
    h += '<label class="opt"><input type="checkbox" data-opt="home"' + (opts.home ? " checked" : "") + '><span><b>Collecte à domicile</b><span>4,90 €, offerte dès 40 € de commande</span></span></label>';
    h += '<div class="tot"><span>Total estimé</span><b>' + euro2(total()) + '</b></div>';
    h += '<div class="ready"><svg viewBox="0 0 64 64" fill="none" stroke="currentColor" stroke-width="4" stroke-linecap="round"><circle cx="32" cy="32" r="22"/><path d="M32 18v14l9 6"/></svg><span>' + (n ? "Prêt <b>" + fmtDay(readyDate()) + "</b>, à partir de 17 h" : "Prêt en 48 h, ou 24 h en express") + '</span></div>';
    if (n) {
      var sl = slots();
      h += '<div class="f"><label for="pr-day">' + (opts.home ? "Passage chez vous" : "Dépôt en boutique") + '</label><select id="pr-day" data-el="day">' + sl.map(function (d, i) { return '<option value="' + i + '">' + fmtDay(d) + (opts.home ? ", 18 h – 20 h" : "") + '</option>'; }).join("") + '</select></div>';
      if (opts.home) h += '<div class="f"><label for="pr-addr">Adresse</label><input id="pr-addr" data-el="addr" autocomplete="street-address" placeholder="12 rue des Lilas"></div>';
      h += '<div class="f"><label for="pr-name">Votre prénom</label><input id="pr-name" data-el="name" autocomplete="given-name" placeholder="Camille"></div>';
      h += '<button type="button" class="btn" data-act="send">' + (opts.home ? "Réserver la collecte" : "Préparer mon dépôt") + '</button><p class="hint">Prix indicatifs, confirmés à l’atelier après examen des pièces.</p>';
    }
    var keep = { name: $("name") ? $("name").value : "", addr: $("addr") ? $("addr").value : "" };
    b.innerHTML = h;
    if ($("name")) $("name").value = keep.name; if ($("addr")) $("addr").value = keep.addr;
  }
  root.addEventListener("click", function (e) {
    var t = e.target.closest("button"); if (!t) return;
    if (t.hasAttribute("data-tab")) {
      Array.prototype.forEach.call(root.querySelectorAll(".tabs button"), function (b) { b.classList.toggle("on", b === t); });
      showCat(t.getAttribute("data-tab"));
    } else if (t.hasAttribute("data-q")) {
      var id = t.parentNode.getAttribute("data-id"); cart[id] = Math.max(0, Math.min(40, (cart[id] || 0) + +t.getAttribute("data-q"))); done = null; sync(); paint();
    } else if (t.getAttribute("data-act") === "send") {
      var name = $("name").value.trim(); if (!name) { $("name").focus(); return; }
      if (opts.home && !$("addr").value.trim()) { $("addr").focus(); return; }
      var d = slots()[+$("day").value];
      done = { name: name.split(" ")[0], no: ref("AL"), msg: opts.home ? "Nous passons chez vous <b>" + fmtDay(d) + "</b> entre 18 h et 20 h. Total estimé : " + euro2(total()) + "." : "Votre dépôt est préparé pour <b>" + fmtDay(d) + "</b>. Donnez ce numéro au comptoir. Total estimé : " + euro2(total()) + "." };
      paint();
    } else if (t.getAttribute("data-act") === "again") { cart = {}; done = null; opts = { express: false, home: false }; sync(); paint(); }
  });
  root.addEventListener("change", function (e) { var o = e.target.getAttribute("data-opt"); if (o) { opts[o] = e.target.checked; paint(); } });
  function showCat(c) { var first = true; Array.prototype.forEach.call(root.querySelectorAll(".it"), function (r) { var on = r.getAttribute("data-cat") === c; r.style.display = on ? "" : "none"; r.classList.toggle("first", on && first); if (on) first = false; }); }
  showCat("vetements");
  paint();
""" % json.dumps(data, ensure_ascii=False)
    return demo_page("Démo pressing [clair]", "family=Manrope:wght@400;500;600;700;800", PR_CSS, html, js)


# =====================================================================
# 3. Épicerie locale : Racines (chaleureux ; saison, producteurs, panier)
# =====================================================================
E = 'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
EP_ICONS = {
    "carotte": '<svg viewBox="0 0 64 64" %s><path d="M40 24L14 54c-2 2 0 4 2 2l30-26z"/><path d="M40 24c2-6 8-10 14-10M42 22c0-6 2-12 8-16M44 26c6-2 12 0 16 4"/><path d="M26 42l4 4M32 36l4 4"/></svg>' % E,
    "pomme": '<svg viewBox="0 0 64 64" %s><path d="M32 20c-6-4-20-4-20 12 0 12 8 24 14 24 3 0 4-2 6-2s3 2 6 2c6 0 14-12 14-24 0-16-14-16-20-12z"/><path d="M32 20c0-6 2-10 6-12M34 14c4-4 10-4 12-2-2 4-8 5-12 2"/></svg>' % E,
    "epi": '<svg viewBox="0 0 64 64" %s><path d="M32 58V18"/><path d="M32 26c-6-2-9-7-9-13 6 1 9 6 9 13zM32 26c6-2 9-7 9-13-6 1-9 6-9 13zM32 40c-6-2-9-7-9-13 6 1 9 6 9 13zM32 40c6-2 9-7 9-13-6 1-9 6-9 13zM32 18c-2-4-2-9 0-13 2 4 2 9 0 13z"/></svg>' % E,
    "fromage": '<svg viewBox="0 0 64 64" %s><path d="M8 42l30-24 18 10v16H8z"/><path d="M8 42h48M8 42v8h48v-6"/><circle cx="24" cy="48" r="0.5"/><circle cx="30" cy="34" r="2.5"/><circle cx="44" cy="36" r="2"/></svg>' % E,
    "miel": '<svg viewBox="0 0 64 64" %s><path d="M20 22h24v4c4 2 6 6 6 12v10c0 6-4 10-10 10H24c-6 0-10-4-10-10V38c0-6 2-10 6-12z"/><path d="M18 16h28v6H18zM22 40c4 0 6-3 10-3s6 3 10 3"/></svg>' % E,
    "salade": '<svg viewBox="0 0 64 64" %s><path d="M32 54c-12 0-20-8-20-18 0-6 4-10 8-12 0-6 6-12 12-12s12 6 12 12c4 2 8 6 8 12 0 10-8 18-20 18z"/><path d="M32 54V30M32 40l-8-8M32 36l8-8"/></svg>' % E,
    "panier": '<svg viewBox="0 0 64 64" %s><path d="M8 26h48l-6 26H14z"/><path d="M20 26l8-14M44 26l-8-14M22 34v10M32 34v10M42 34v10"/></svg>' % E,
    "bocal": '<svg viewBox="0 0 64 64" %s><path d="M22 10h20v8H22z"/><path d="M20 18h24c2 0 4 2 4 4v28c0 4-3 6-6 6H22c-3 0-6-2-6-6V22c0-2 2-4 4-4z"/><path d="M16 34h32"/></svg>' % E,
}

EP_SAISON = [
    (["carotte", "poireau", "chou", "céleri-rave", "endive", "panais", "topinambour", "mâche", "betterave", "courge"], ["pomme", "poire", "kiwi"]),
    (["carotte", "poireau", "chou", "endive", "panais", "salsifis", "mâche", "betterave", "céleri-rave"], ["pomme", "poire", "kiwi"]),
    (["carotte", "poireau", "chou", "endive", "épinard", "radis", "panais", "betterave"], ["pomme", "poire", "kiwi"]),
    (["asperge", "radis", "épinard", "oignon nouveau", "salade", "poireau", "blette"], ["pomme", "rhubarbe"]),
    (["asperge", "petits pois", "radis", "artichaut", "fèves", "salade", "épinard", "blette"], ["fraise", "rhubarbe"]),
    (["courgette", "haricot vert", "petits pois", "concombre", "tomate", "artichaut", "fèves", "salade"], ["fraise", "cerise", "framboise", "abricot"]),
    (["tomate", "courgette", "aubergine", "poivron", "haricot vert", "concombre", "maïs", "salade"], ["abricot", "pêche", "melon", "framboise", "myrtille", "cerise"]),
    (["tomate", "aubergine", "poivron", "courgette", "haricot vert", "maïs", "concombre"], ["pêche", "nectarine", "melon", "prune", "mûre", "figue"]),
    (["tomate", "poivron", "courge", "haricot vert", "brocoli", "champignon", "poireau", "aubergine"], ["raisin", "prune", "figue", "pomme", "poire"]),
    (["courge", "potimarron", "champignon", "brocoli", "chou", "céleri-rave", "poireau", "betterave"], ["pomme", "poire", "raisin", "coing", "châtaigne"]),
    (["courge", "chou", "poireau", "endive", "céleri-rave", "panais", "topinambour", "mâche"], ["pomme", "poire", "kiwi", "châtaigne", "coing"]),
    (["courge", "chou", "poireau", "endive", "carotte", "panais", "topinambour", "mâche", "céleri-rave"], ["pomme", "poire", "kiwi"]),
]
EP_PROD = [
    ("FT", "Ferme des Trois Chênes", "Légumes bio de plein champ", 12, "#3f6b3a"),
    ("VC", "Les Vergers du Coteau", "Pommes, poires, jus pressés", 9, "#c8623d"),
    ("RV", "Le Rucher du Vallon", "Miels de fleurs et de châtaignier", 18, "#d39a2a"),
    ("FP", "Fromagerie de la Prairie", "Fromages de chèvre fermiers", 24, "#7a6a4f"),
    ("MP", "Moulin des Prés", "Farines sur meule, lentilles", 31, "#5b7c8a"),
    ("PO", "Poulailler d’Odile", "Œufs plein air, volailles", 7, "#a65151"),
]
EP_PANIERS = [("petit", "Le petit", 15, "1 à 2 personnes", 5, ""), ("famille", "Le familial", 25, "3 à 4 personnes", 8, ""), ("gourmand", "Le gourmand", 35, "3 à 4 personnes", 8, " + œufs, fromage de chèvre et pain au levain")]

EP_CSS = r"""
  #pp { --bg: #f6f0e4; --card: #fffaf1; --ink: #233021; --mut: #66705f; --green: #3f6b3a; --green2: #2f5530; --terra: #c8623d; --sun: #e8b74a; --line: #e6dccb; background: var(--bg); color: var(--ink); font-family: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; }
  #pp .disp { font-family: 'Fraunces', Georgia, serif; }
  #pp .wrap { max-width: 1200px; margin: 0 auto; padding: 0 40px; }
  #pp .kick { display: inline-block; font-family: 'Fraunces', Georgia, serif; font-style: italic; font-size: 18px; color: var(--terra); }
  #pp .btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: 52px; padding: 0 26px; border-radius: 99px; border: 0; background: var(--green); color: #fff; font-size: 15px; font-weight: 600; text-decoration: none; cursor: pointer; transition: background .2s, transform .2s; }
  #pp .btn:hover { background: var(--green2); transform: translateY(-1px); }
  #pp .btn.ghost { background: transparent; color: var(--ink); box-shadow: inset 0 0 0 1.5px var(--ink); }
  #pp .btn.ghost:hover { background: rgba(35,48,33,.06); }
  #pp .btn[disabled] { opacity: .4; cursor: not-allowed; transform: none; }
  #pp .hd .wrap { display: flex; align-items: center; justify-content: space-between; height: 84px; gap: 20px; }
  #pp .logo { display: flex; align-items: center; gap: 10px; text-decoration: none; }
  #pp .logo i { width: 42px; height: 42px; border-radius: 50%; background: var(--green); color: #f6f0e4; display: inline-flex; align-items: center; justify-content: center; }
  #pp .logo i svg { width: 24px; }
  #pp .logo b { font-family: 'Fraunces', Georgia, serif; font-size: 26px; font-weight: 600; letter-spacing: -.02em; line-height: 1; }
  #pp .logo small { display: block; font-size: 11px; letter-spacing: .14em; text-transform: uppercase; color: var(--mut); margin-top: 3px; }
  #pp .hd nav { display: flex; gap: 28px; font-size: 15px; font-weight: 500; }
  #pp .hd nav a { text-decoration: none; color: var(--mut); }
  #pp .hd nav a:hover { color: var(--ink); }
  #pp .hd .btn { height: 46px; padding: 0 20px; font-size: 14.5px; }
  #pp .hero { padding: 40px 0 88px; }
  #pp .hero .wrap { display: grid; grid-template-columns: 1fr 1fr; gap: 56px; align-items: center; }
  #pp .hero h1 { font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: clamp(44px, 5.6vw, 78px); line-height: 1.02; letter-spacing: -.03em; margin: 14px 0 0; }
  #pp .hero h1 i { font-weight: 400; color: var(--green); }
  #pp .hero p { color: var(--mut); font-size: 18px; line-height: 1.65; max-width: 500px; margin: 22px 0 0; }
  #pp .hero .acts { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 32px; }
  #pp .stats { display: flex; gap: 28px; flex-wrap: wrap; margin-top: 40px; }
  #pp .stats div { font-size: 14px; color: var(--mut); line-height: 1.4; max-width: 150px; }
  #pp .stats b { display: block; font-family: 'Fraunces', Georgia, serif; font-size: 34px; font-weight: 600; color: var(--ink); letter-spacing: -.02em; }
  #pp .tiles { position: relative; display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
  #pp .tile { aspect-ratio: 1 / 1; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: var(--ink); }
  #pp .tile svg { width: 46%; }
  #pp .tile:nth-child(1) { background: #f2c6a5; } #pp .tile:nth-child(2) { background: #cfe0b8; border-radius: 28px; } #pp .tile:nth-child(3) { background: #f5d68a; }
  #pp .tile:nth-child(4) { background: #e9dcc4; border-radius: 28px; } #pp .tile:nth-child(5) { background: #e6a98f; } #pp .tile:nth-child(6) { background: #b9d3c4; border-radius: 28px; }
  #pp .stamp { position: absolute; right: -14px; bottom: -22px; width: 132px; height: 132px; color: var(--terra); animation: pp-spin 26s linear infinite; }
  @keyframes pp-spin { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { #pp .stamp { animation: none; } }
  #pp .ribbon { background: var(--green); color: #f6f0e4; }
  #pp .ribbon .wrap { display: flex; justify-content: center; flex-wrap: wrap; gap: 8px 30px; padding: 16px 40px; font-family: 'Fraunces', Georgia, serif; font-size: 19px; font-style: italic; }
  #pp .ribbon span::before { content: "✻"; font-style: normal; margin-right: 30px; color: var(--sun); }
  #pp .ribbon span:first-child::before { content: none; }
  #pp .sec { padding: 104px 0; }
  #pp .sec.card { background: var(--card); }
  #pp .sh { max-width: 720px; margin-bottom: 44px; }
  #pp .sh h2 { font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: clamp(34px, 4vw, 52px); line-height: 1.05; letter-spacing: -.025em; margin: 8px 0 0; }
  #pp .sh h2 i { font-weight: 400; color: var(--green); }
  #pp .sh p { color: var(--mut); font-size: 17px; line-height: 1.65; margin: 16px 0 0; }
  #pp .months { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 28px; }
  #pp .months button { border: 0; background: var(--card); box-shadow: inset 0 0 0 1px var(--line); border-radius: 99px; padding: 9px 14px; font-size: 14px; font-weight: 500; color: var(--mut); cursor: pointer; }
  #pp .months button.on { background: var(--ink); color: var(--bg); box-shadow: none; }
  #pp .seas { display: grid; grid-template-columns: 1.5fr 1fr; gap: 20px; }
  #pp .sbox { background: var(--card); border-radius: 28px; padding: 30px; }
  #pp .sbox h3 { display: flex; align-items: center; gap: 12px; font-family: 'Fraunces', Georgia, serif; font-size: 26px; font-weight: 600; margin: 0; }
  #pp .sbox h3 i { width: 44px; height: 44px; border-radius: 50%; background: #cfe0b8; display: inline-flex; align-items: center; justify-content: center; }
  #pp .sbox:nth-child(2) h3 i { background: #f2c6a5; }
  #pp .sbox h3 i svg { width: 26px; }
  #pp .sbox h3 small { margin-left: auto; font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 500; color: var(--mut); }
  #pp .tags { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 22px; }
  #pp .tags span { padding: 9px 15px; border-radius: 99px; background: var(--bg); font-size: 15px; }
  #pp .tags span:first-letter { text-transform: uppercase; }
  #pp .prods { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; }
  #pp .pc { background: var(--bg); border-radius: 26px; padding: 26px; display: flex; gap: 16px; align-items: flex-start; }
  #pp .pc .av { flex: none; width: 56px; height: 56px; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: #fff; font-family: 'Fraunces', Georgia, serif; font-weight: 600; font-size: 19px; }
  #pp .pc h3 { font-family: 'Fraunces', Georgia, serif; font-size: 21px; font-weight: 600; line-height: 1.2; margin: 2px 0 0; }
  #pp .pc p { color: var(--mut); font-size: 14.5px; margin: 6px 0 0; line-height: 1.5; }
  #pp .pc .km { display: inline-flex; align-items: center; gap: 6px; margin-top: 12px; padding: 5px 11px; border-radius: 99px; background: var(--card); font-size: 13px; font-weight: 600; color: var(--green); }
  #pp .basket { display: grid; grid-template-columns: 1fr 380px; gap: 28px; align-items: start; }
  #pp .sizes { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
  #pp .size { text-align: left; border: 0; background: var(--card); box-shadow: inset 0 0 0 1.5px var(--line); border-radius: 26px; padding: 24px; cursor: pointer; display: flex; flex-direction: column; transition: box-shadow .2s, transform .2s; }
  #pp .size:hover { transform: translateY(-2px); }
  #pp .size.on { box-shadow: inset 0 0 0 2.5px var(--green); background: #fbfdf5; }
  #pp .size .ic { width: 52px; height: 52px; border-radius: 50%; background: #cfe0b8; display: flex; align-items: center; justify-content: center; }
  #pp .size .ic svg { width: 30px; }
  #pp .size h3 { font-family: 'Fraunces', Georgia, serif; font-size: 24px; font-weight: 600; margin: 18px 0 0; }
  #pp .size .who { color: var(--mut); font-size: 14px; margin-top: 4px; }
  #pp .size .pr { margin-top: 16px; font-family: 'Fraunces', Georgia, serif; font-size: 34px; font-weight: 600; letter-spacing: -.02em; }
  #pp .size .pr small { font-family: 'Inter', sans-serif; font-size: 14px; font-weight: 500; color: var(--mut); }
  #pp .inside { margin-top: 18px; background: var(--card); border-radius: 26px; padding: 24px; }
  #pp .inside h4 { margin: 0; font-size: 15px; font-weight: 600; }
  #pp .inside p { color: var(--mut); font-size: 15px; line-height: 1.7; margin: 8px 0 0; }
  #pp .inside p::first-letter { text-transform: uppercase; }
  #pp .form { background: var(--ink); color: #f6f0e4; border-radius: 28px; padding: 28px; }
  #pp .form h3 { font-family: 'Fraunces', Georgia, serif; font-size: 26px; font-weight: 600; margin: 0; }
  #pp .form .mut { color: rgba(246,240,228,.66); font-size: 14.5px; line-height: 1.55; margin: 8px 0 0; }
  #pp .form .f { margin-top: 16px; }
  #pp .form label.l { display: block; font-size: 13px; font-weight: 600; color: rgba(246,240,228,.66); margin-bottom: 8px; }
  #pp .seg { display: flex; gap: 6px; flex-wrap: wrap; }
  #pp .seg button { flex: 1; min-width: 120px; border: 0; border-radius: 14px; padding: 11px 12px; background: rgba(246,240,228,.08); color: #f6f0e4; font-size: 14px; cursor: pointer; line-height: 1.3; }
  #pp .seg button small { display: block; font-size: 12px; opacity: .7; }
  #pp .seg button.on { background: #f6f0e4; color: var(--ink); }
  #pp .form input { width: 100%; height: 48px; border-radius: 14px; border: 1px solid rgba(246,240,228,.18); background: rgba(246,240,228,.06); padding: 0 14px; color: #f6f0e4; outline: none; }
  #pp .form input::placeholder { color: rgba(246,240,228,.4); }
  #pp .form input:focus { border-color: var(--sun); }
  #pp .form .tot { display: flex; justify-content: space-between; align-items: baseline; margin-top: 20px; padding-top: 16px; border-top: 1px solid rgba(246,240,228,.14); }
  #pp .form .tot b { font-family: 'Fraunces', Georgia, serif; font-size: 34px; font-weight: 600; }
  #pp .form .btn { width: 100%; margin-top: 18px; background: var(--sun); color: var(--ink); }
  #pp .form .btn:hover { background: #f0c45f; }
  #pp .form .hint { color: rgba(246,240,228,.5); font-size: 12.5px; text-align: center; margin: 12px 0 0; }
  #pp .done { text-align: center; }
  #pp .done .ok { width: 62px; height: 62px; margin: 4px auto 0; border-radius: 50%; background: var(--sun); color: var(--ink); display: flex; align-items: center; justify-content: center; }
  #pp .done h3 { margin-top: 16px; }
  #pp .done .no { display: inline-block; margin-top: 14px; padding: 8px 14px; border-radius: 12px; background: rgba(246,240,228,.1); font-weight: 600; letter-spacing: .08em; }
  #pp .infos { display: grid; grid-template-columns: 1.1fr .9fr; gap: 20px; }
  #pp .vrac { background: var(--green); color: #f6f0e4; border-radius: 30px; padding: 40px; position: relative; overflow: hidden; }
  #pp .vrac h2 { font-family: 'Fraunces', Georgia, serif; font-size: clamp(30px, 3.4vw, 44px); font-weight: 600; line-height: 1.08; margin: 0; max-width: 420px; }
  #pp .vrac h2 i { font-weight: 400; color: var(--sun); }
  #pp .vrac p { color: rgba(246,240,228,.78); font-size: 16px; line-height: 1.65; margin: 16px 0 0; max-width: 440px; }
  #pp .vrac .jar { position: absolute; right: 28px; bottom: 24px; width: 120px; color: rgba(246,240,228,.25); }
  #pp .vrac ul { list-style: none; padding: 0; margin: 22px 0 0; display: grid; gap: 10px; font-size: 15px; }
  #pp .vrac li::before { content: "✻"; color: var(--sun); margin-right: 10px; }
  #pp .ibox { background: var(--card); border-radius: 30px; padding: 34px; }
  #pp .ibox h3 { font-family: 'Fraunces', Georgia, serif; font-size: 26px; font-weight: 600; margin: 0; }
  #pp .hours { width: 100%; border-collapse: collapse; margin-top: 14px; font-size: 15px; }
  #pp .hours td { padding: 10px 0; border-bottom: 1px solid var(--line); }
  #pp .hours td:last-child { text-align: right; color: var(--mut); font-variant-numeric: tabular-nums; }
  #pp .hours tr.today td { font-weight: 600; color: var(--ink); }
  #pp .addr { color: var(--mut); font-size: 15px; line-height: 1.75; margin: 18px 0 0; }
  #pp .addr b { color: var(--ink); }
  #pp .ft { padding: 40px 0 24px; }
  #pp .ft .wrap { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; color: var(--mut); font-size: 14px; }
  @media (max-width: 1000px) { #pp .basket { grid-template-columns: 1fr; } #pp .prods { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 860px) {
    #pp .wrap { padding: 0 20px; }
    #pp .hd nav { display: none; }
    #pp .hero { padding: 24px 0 72px; }
    #pp .hero .wrap { grid-template-columns: 1fr; gap: 48px; }
    #pp .tiles { max-width: 420px; width: 100%; margin: 0 auto; }
    #pp .sec { padding: 76px 0; }
    #pp .seas, #pp .infos { grid-template-columns: 1fr; }
    #pp .ribbon .wrap { padding: 14px 20px; font-size: 16px; gap: 6px 18px; }
    #pp .ribbon span::before { margin-right: 18px; }
  }
  @media (max-width: 600px) {
    #pp .prods, #pp .sizes { grid-template-columns: 1fr; }
    #pp .hero .acts .btn { width: 100%; }
    #pp .hd .btn { padding: 0 16px; }
    #pp .hd .lg { display: none; }
    #pp .stamp { width: 100px; height: 100px; right: -6px; bottom: -16px; }
    #pp .sbox, #pp .form, #pp .vrac, #pp .ibox { padding: 24px; }
    #pp .vrac .jar { display: none; }
  }
"""


def build_epicerie():
    I = EP_ICONS
    stamp = ('<svg class="stamp" viewBox="0 0 120 120" aria-hidden="true"><defs><path id="pp-c" d="M60 60m-44 0a44 44 0 1 1 88 0a44 44 0 1 1-88 0"/></defs>'
             '<circle cx="60" cy="60" r="58" fill="#fffaf1"/><text font-family="Fraunces, Georgia, serif" font-size="11.5" font-weight="600" letter-spacing="1" fill="currentColor">'
             '<textPath href="#pp-c" textLength="272" lengthAdjust="spacingAndGlyphs">PRODUCTEURS LOCAUX · DE SAISON · </textPath></text><g transform="translate(44 44) scale(.5)" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M12 52C12 26 28 12 54 10c0 26-14 42-40 42z"/><path d="M12 52L36 28"/></g></svg>')
    prods = "".join('<article class="pc"><span class="av" style="background:%s">%s</span><div><h3>%s</h3><p>%s</p><span class="km">à %d km</span></div></article>' % (col, ini, name, what, km) for ini, name, what, km, col in EP_PROD)
    sizes = "".join('<button type="button" class="size%s" data-size="%s"><span class="ic">%s</span><h3>%s</h3><span class="who">%s</span><span class="pr">%d € <small>le panier</small></span></button>'
                    % (" on" if k == "famille" else "", k, I["panier"], name, who, pr) for k, name, pr, who, n, extra in EP_PANIERS)
    html = """
<header class="hd"><div class="wrap">
  <a class="logo" href="#panier"><i>""" + I["salade"] + """</i><span><b>Racines</b><small>Épicerie locale</small></span></a>
  <nav aria-label="Navigation"><a href="#saison">De saison</a><a href="#producteurs">Nos producteurs</a><a href="#panier">Le panier</a><a href="#infos">Infos pratiques</a></nav>
  <a class="btn" href="#panier">Réserver<span class="lg">&nbsp;mon panier</span></a>
</div></header>

<section class="hero"><div class="wrap">
  <div class="rv">
    <span class="kick">L’épicerie du quartier</span>
    <h1>Le meilleur du coin, <i>à deux pas de chez vous.</i></h1>
    <p>Fruits et légumes du moment, fromages, miel, farines et vrac : tout vient de producteurs que nous connaissons, à moins d’une heure d’ici. Et chaque semaine, un panier composé pour vous.</p>
    <div class="acts"><a class="btn" href="#panier">Réserver mon panier</a><a class="btn ghost" href="#saison">Voir ce qui est de saison</a></div>
    <div class="stats"><div><b>6</b>producteurs partenaires</div><div><b>&lt; 35 km</b>entre la ferme et nos étals</div><div><b>Vrac</b>venez avec vos contenants</div></div>
  </div>
  <div class="tiles rv" aria-hidden="true">""" + "".join('<span class="tile">%s</span>' % I[k] for k in ["carotte", "salade", "miel", "epi", "pomme", "fromage"]) + stamp + """</div>
</div></section>

<div class="ribbon"><div class="wrap"><span>Légumes</span><span>Fruits</span><span>Fromages</span><span>Miel</span><span>Farines</span><span>Œufs</span><span>Vrac</span></div></div>

<section class="sec" id="saison"><div class="wrap">
  <div class="sh rv"><span class="kick">Le calendrier</span><h2>Ce qui pousse <i data-el="mname">ce mois-ci</i>.</h2><p>Nous ne vendons que ce que la saison donne. Choisissez un mois pour voir ce que vous trouverez sur nos étals.</p></div>
  <div class="months rv" data-el="months"></div>
  <div class="seas rv">
    <div class="sbox"><h3><i>""" + I["carotte"] + """</i>Légumes<small data-el="nleg"></small></h3><div class="tags" data-el="leg"></div></div>
    <div class="sbox"><h3><i>""" + I["pomme"] + """</i>Fruits<small data-el="nfru"></small></h3><div class="tags" data-el="fru"></div></div>
  </div>
</div></section>

<section class="sec card" id="producteurs"><div class="wrap">
  <div class="sh rv"><span class="kick">Ils nous font confiance</span><h2>Nos producteurs, <i>par leur nom.</i></h2><p>Nous allons les voir, nous goûtons, nous payons le juste prix. Leur ferme est à côté, leurs produits sont chez nous le lendemain de la récolte.</p></div>
  <div class="prods rv">""" + prods + """</div>
</div></section>

<section class="sec" id="panier"><div class="wrap">
  <div class="sh rv"><span class="kick">Le panier de la semaine</span><h2>Composé pour vous, <i>prêt à emporter.</i></h2><p>Chaque semaine, nous préparons un panier avec le meilleur de la saison. Réservez-le, passez le chercher.</p></div>
  <div class="basket">
    <div class="rv"><div class="sizes">""" + sizes + """</div><div class="inside"><h4 data-el="inside-t"></h4><p data-el="inside"></p></div></div>
    <aside class="form rv" data-el="form" aria-live="polite"></aside>
  </div>
</div></section>

<section class="sec card" id="infos"><div class="wrap infos">
  <div class="vrac rv"><h2>Le vrac, <i>avec vos bocaux.</i></h2><p>Pâtes, lentilles, farines, fruits secs, huiles et lessive : servez-vous à la quantité, sans emballage.</p><ul><li>Pesez votre bocal vide à l’entrée</li><li>Remplissez, étiquetez, c’est tout</li><li>Bocaux consignés disponibles sur place</li></ul><div class="jar">""" + I["bocal"] + """</div></div>
  <div class="ibox rv"><h3>Horaires et adresse</h3><table class="hours" data-el="hours"></table><p class="addr"><b>Racines</b> · 3 rue du Four<br>01 11 22 33 44 · bonjour@racines-epicerie.fr</p></div>
</div></section>

<footer class="ft"><div class="wrap"><a class="logo" href="#panier"><i>""" + I["salade"] + """</i><span><b>Racines</b><small>Épicerie locale</small></span></a><span>Fruits et légumes de saison · Producteurs locaux · Vrac</span></div></footer>
"""
    js = r"""
  var SAISON = %s, PANIERS = %s;
  var MCOURT = ["Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin", "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."];
  var HOURS = [["lundi", "Fermé"], ["mardi", "9 h – 13 h · 15 h 30 – 19 h 30"], ["mercredi", "9 h – 13 h · 15 h 30 – 19 h 30"], ["jeudi", "9 h – 13 h · 15 h 30 – 19 h 30"], ["vendredi", "9 h – 19 h 30"], ["samedi", "8 h 30 – 19 h"], ["dimanche", "9 h – 12 h 30"]];
  function $(n) { return root.querySelector('[data-el="' + n + '"]'); }
  var now = new Date(), month = now.getMonth(), size = "famille", freq = "once", pick = 0, done = null;
  $("hours").innerHTML = HOURS.map(function (h) { return '<tr class="' + (JOURS[now.getDay()] === h[0] ? "today" : "") + '"><td>' + h[0].charAt(0).toUpperCase() + h[0].slice(1) + '</td><td>' + h[1] + '</td></tr>'; }).join("");
  function paintSaison() {
    $("months").innerHTML = MOIS.map(function (m, i) { return '<button type="button" data-m="' + i + '" class="' + (i === month ? "on" : "") + '">' + MCOURT[i] + '</button>'; }).join("");
    var s = SAISON[month];
    $("mname").textContent = "en " + MOIS[month];
    $("leg").innerHTML = s[0].map(function (x) { return "<span>" + x + "</span>"; }).join(""); $("nleg").textContent = s[0].length + " variétés";
    $("fru").innerHTML = s[1].map(function (x) { return "<span>" + x + "</span>"; }).join(""); $("nfru").textContent = s[1].length + " variétés";
  }
  function pickDays() {
    var out = []; for (var i = 1; out.length < 2 && i < 9; i++) { var d = addDays(now, i); if (d.getDay() === 5) out.push([d, "16 h – 19 h 30"]); if (d.getDay() === 6) out.push([d, "9 h – 13 h"]); }
    return out;
  }
  function panier() { for (var i = 0; i < PANIERS.length; i++) if (PANIERS[i][0] === size) return PANIERS[i]; }
  function paintInside() {
    var p = panier(), s = SAISON[now.getMonth()], all = s[0].concat(s[1]);
    var pickN = Math.min(p[4], all.length), items = s[0].slice(0, Math.max(pickN - 2, 3)).concat(s[1].slice(0, 2)).slice(0, pickN + 1);
    $("inside-t").textContent = "Cette semaine dans « " + p[1].toLowerCase() + " »";
    $("inside").textContent = items.join(", ") + p[5] + ".";
    Array.prototype.forEach.call(root.querySelectorAll(".size"), function (b) { b.classList.toggle("on", b.getAttribute("data-size") === size); });
  }
  function paintForm() {
    var f = $("form"), p = panier(), days = pickDays();
    if (done) {
      f.innerHTML = '<div class="done"><div class="ok"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div><h3>À bientôt, ' + esc(done.name) + ' !</h3>' +
        '<p class="mut">' + done.msg + '</p><span class="no">' + done.no + '</span><p class="hint">Démonstration : aucune réservation n’a été envoyée.</p><button type="button" class="btn" data-act="again">Nouvelle réservation</button></div>';
      return;
    }
    var keep = { name: $("name") ? $("name").value : "", mail: $("mail") ? $("mail").value : "" };
    var price = p[2] * (freq === "week" ? 0.95 : 1);
    f.innerHTML = '<h3>Réserver « ' + p[1].toLowerCase() + ' »</h3><p class="mut">' + p[3] + ', ' + p[4] + ' variétés de saison' + p[5] + '.</p>' +
      '<div class="f"><label class="l">Fréquence</label><div class="seg"><button type="button" data-freq="once" class="' + (freq === "once" ? "on" : "") + '">Cette semaine<small>sans engagement</small></button><button type="button" data-freq="week" class="' + (freq === "week" ? "on" : "") + '">Chaque semaine<small>−5 %%, annulable</small></button></div></div>' +
      '<div class="f"><label class="l">Retrait en boutique</label><div class="seg">' + days.map(function (d, i) { return '<button type="button" data-pick="' + i + '" class="' + (pick === i ? "on" : "") + '">' + JOURS[d[0].getDay()].charAt(0).toUpperCase() + JOURS[d[0].getDay()].slice(1) + ' ' + d[0].getDate() + '<small>' + d[1] + '</small></button>'; }).join("") + '</div></div>' +
      '<div class="f"><label class="l" for="ep-name">Prénom</label><input id="ep-name" data-el="name" autocomplete="given-name" placeholder="Camille"></div>' +
      '<div class="f"><label class="l" for="ep-mail">E-mail</label><input id="ep-mail" data-el="mail" type="email" autocomplete="email" placeholder="camille@exemple.fr"></div>' +
      '<div class="tot"><span>' + (freq === "week" ? "Par semaine" : "Total") + '</span><b>' + euro2(price) + '</b></div>' +
      '<button type="button" class="btn" data-act="send">Réserver mon panier</button><p class="hint">Paiement au retrait, en boutique.</p>';
    $("name").value = keep.name; $("mail").value = keep.mail;
  }
  root.addEventListener("click", function (e) {
    var t = e.target.closest("button"); if (!t) return;
    if (t.hasAttribute("data-m")) { month = +t.getAttribute("data-m"); paintSaison(); }
    else if (t.hasAttribute("data-size")) { size = t.getAttribute("data-size"); done = null; paintInside(); paintForm(); }
    else if (t.hasAttribute("data-freq")) { freq = t.getAttribute("data-freq"); paintForm(); }
    else if (t.hasAttribute("data-pick")) { pick = +t.getAttribute("data-pick"); paintForm(); }
    else if (t.getAttribute("data-act") === "send") {
      var name = $("name").value.trim(), mail = $("mail").value.trim();
      if (!name) { $("name").focus(); return; }
      if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(mail)) { $("mail").focus(); return; }
      var d = pickDays()[pick], p = panier();
      done = { name: name.split(" ")[0], no: ref("RA"), msg: "Votre panier « " + p[1].toLowerCase() + " » vous attend <b>" + fmtDay(d[0]) + "</b>, " + d[1] + "." + (freq === "week" ? " Il sera prêt chaque semaine, le même jour." : "") };
      paintForm();
    } else if (t.getAttribute("data-act") === "again") { done = null; paintForm(); }
  });
  paintSaison(); paintInside(); paintForm();
""" % (json.dumps(EP_SAISON, ensure_ascii=False), json.dumps(EP_PANIERS, ensure_ascii=False))
    return demo_page("Démo épicerie [clair]", "family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,600;1,9..144,400&family=Inter:wght@400;500;600", EP_CSS, html, js)
