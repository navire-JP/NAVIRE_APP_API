from base import *

HERO_CSS = r"""
  #pp .sh { position: relative; width: 100%; min-height: var(--sh-h, 720px); display: flex; align-items: center; overflow: hidden; color: #fff; background: #1a1714; isolation: isolate; }
  #pp .sh-img { position: absolute; inset: 0; background: center 30% / cover no-repeat; z-index: -2; transform: scale(1.06); animation: pp-zoom 14s ease-out forwards; }
  @keyframes pp-zoom { to { transform: scale(1); } }
  #pp .sh::before { content: ""; position: absolute; inset: 0; z-index: -1;
    background: linear-gradient(90deg, rgba(14,11,9,.88) 0%, rgba(14,11,9,.7) 36%, rgba(14,11,9,.3) 64%, rgba(14,11,9,.2) 100%),
                linear-gradient(0deg, rgba(14,11,9,.6) 0%, rgba(14,11,9,0) 32%); }
  #pp .sh-in { width: 100%; max-width: 1240px; margin: 0 auto; padding: 112px 40px 132px; display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 56px; align-items: center; }
  #pp .sh-txt { max-width: 640px; }
  #pp .fr { display: inline-flex; align-items: center; gap: 10px; padding: 7px 14px 7px 8px; border-radius: 99px; background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.22); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); font-size: 12px; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; }
  #pp .flag { width: 24px; height: 16px; border-radius: 3px; overflow: hidden; display: flex; flex-shrink: 0; box-shadow: 0 0 0 1px rgba(255,255,255,.35); }
  #pp .flag i { flex: 1; display: block; } #pp .flag i:nth-child(1) { background: #1f3f9a; } #pp .flag i:nth-child(2) { background: #fff; } #pp .flag i:nth-child(3) { background: #e1262d; }
  #pp .sh h1 { color: #fff; margin: 22px 0 0; font-size: clamp(40px, min(5.6vw, calc(var(--sh-h, 720px) * .08)), 78px); font-weight: 900; line-height: .99; letter-spacing: -.05em; text-shadow: 0 2px 30px rgba(0,0,0,.25); }
  #pp .sh h1 em { color: #ffb59f; }
  #pp .sh .lead { color: rgba(255,255,255,.86); font-size: 18px; line-height: 1.6; margin: 22px 0 30px; max-width: 560px; }
  #pp .sh .btn.ghost { color: #fff; border-color: rgba(255,255,255,.55); background: rgba(255,255,255,.08); -webkit-backdrop-filter: blur(8px); backdrop-filter: blur(8px); }
  #pp .sh .btn.ghost:hover { background: rgba(255,255,255,.18); }
  #pp .checks { display: flex; gap: 22px; flex-wrap: wrap; margin-top: 26px; }
  #pp .checks span { display: inline-flex; align-items: center; gap: 9px; font-size: 14px; font-weight: 600; color: rgba(255,255,255,.88); }
  #pp .checks .ic { width: 20px; height: 20px; }
  #pp .card-zone { position: relative; }
  #pp .offer { position: relative; background: rgba(12,10,9,.82); border: 1px solid rgba(255,255,255,.14); border-radius: 26px; padding: 28px; -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); box-shadow: 0 30px 80px rgba(0,0,0,.35); }
  #pp .badge { display: inline-block; padding: 6px 12px; border-radius: 99px; background: var(--red); color: #fff; font-size: 11.5px; font-weight: 800; letter-spacing: .06em; text-transform: uppercase; }
  #pp .offer h3 { margin: 18px 0 0; font-size: 15px; font-weight: 600; color: rgba(255,255,255,.7); }
  #pp .price { display: flex; align-items: baseline; gap: 10px; margin-top: 6px; }
  #pp .price b { font-size: 56px; font-weight: 900; letter-spacing: -.05em; line-height: 1; font-variant-numeric: tabular-nums; }
  #pp .price span { font-family: var(--serif); font-style: italic; font-size: 19px; color: rgba(255,255,255,.7); }
  #pp .monthly { margin-top: 10px; padding: 10px 14px; border-radius: 14px; background: rgba(255,255,255,.07); font-size: 14px; color: rgba(255,255,255,.86); }
  #pp .monthly b { color: #fff; }
  #pp .offer ul.li { margin: 20px 0 22px; gap: 10px; }
  #pp .offer ul.li li { font-size: 14px; color: rgba(255,255,255,.9); }
  #pp .offer ul.li .ic { width: 20px; height: 20px; }
  #pp .offer a.more { display: inline-flex; gap: 8px; align-items: center; font-weight: 700; font-size: 14.5px; color: #fff; text-decoration: none; border-bottom: 1px solid rgba(255,255,255,.5); padding-bottom: 2px; }
  #pp .chip { position: absolute; z-index: 2; display: inline-flex; align-items: center; gap: 8px; padding: 9px 14px; border-radius: 99px; background: #fff; color: var(--ink); font-size: 13px; font-weight: 700; box-shadow: 0 12px 30px rgba(0,0,0,.25); white-space: nowrap; animation: pp-float 6s ease-in-out infinite; }
  #pp .chip i { width: 8px; height: 8px; border-radius: 50%; background: var(--red); }
  #pp .chip.c1 { top: -20px; left: -38px; }
  #pp .chip.c2 { bottom: -18px; right: -26px; animation-delay: -3s; }
  @keyframes pp-float { 50% { transform: translateY(-8px); } }
  #pp .sh-trust { position: absolute; left: 0; right: 0; bottom: 0; border-top: 1px solid rgba(255,255,255,.16); background: rgba(14,11,9,.36); -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); }
  #pp .sh-trust > div { max-width: 1240px; margin: 0 auto; padding: 18px 40px; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; }
  #pp .sh-trust span { display: flex; align-items: center; gap: 12px; font-size: 14px; font-weight: 600; color: rgba(255,255,255,.92); line-height: 1.35; }
  #pp .sh-trust svg { width: 22px; height: 22px; flex-shrink: 0; opacity: .95; }
  #pp .sh-txt > * { opacity: 0; transform: translateY(16px); animation: pp-up .9s cubic-bezier(.2,.8,.2,1) forwards; }
  #pp .sh-txt > *:nth-child(2) { animation-delay: .1s; } #pp .sh-txt > *:nth-child(3) { animation-delay: .2s; } #pp .sh-txt > *:nth-child(4) { animation-delay: .3s; } #pp .sh-txt > *:nth-child(5) { animation-delay: .4s; }
  #pp .card-zone { opacity: 0; transform: translateY(20px); animation: pp-up 1s .35s cubic-bezier(.2,.8,.2,1) forwards; }
  @keyframes pp-up { to { opacity: 1; transform: none; } }
  @media (prefers-reduced-motion: reduce) { #pp .sh-img, #pp .sh-txt > *, #pp .card-zone, #pp .chip { animation: none; opacity: 1; transform: none; } }
  @media (max-width: 1040px) { #pp .sh-in { grid-template-columns: 1fr; } #pp .card-zone { max-width: 420px; } #pp .chip.c1 { left: auto; right: 16px; } }
  @media (max-width: 760px) {
    #pp .sh { flex-direction: column; align-items: stretch; min-height: 0; }
    #pp .sh-img { background-position: 72% 30%; }
    #pp .sh::before { background: linear-gradient(0deg, rgba(14,11,9,.95) 0%, rgba(14,11,9,.8) 50%, rgba(14,11,9,.35) 80%, rgba(14,11,9,.15) 100%); }
    #pp .sh-in { padding: 104px 20px 32px; gap: 40px; }
    #pp .sh h1 { font-size: clamp(36px, 10.5vw, 50px); }
    #pp .sh .lead { font-size: 16px; }
    #pp .chip { display: none; }
    #pp .sh-trust { position: static; background: rgba(14,11,9,.95); -webkit-backdrop-filter: none; backdrop-filter: none; }
    #pp .sh-trust > div { grid-template-columns: 1fr; gap: 12px; padding: 18px 20px 22px; }
  }
  /* minimaliste */
  #pp .eyebrow { display: block; font-size: 14px; font-weight: 500; color: rgba(255,255,255,.72); }
  #pp .sh h1 { margin-top: 16px; font-size: clamp(34px, min(4.3vw, calc(var(--sh-h, 720px) * .066)), 58px); font-weight: 600; line-height: 1.08; letter-spacing: -.03em; text-shadow: none; }
  #pp .sh h1 em { color: rgba(255,255,255,.7); }
  #pp .sh .lead { font-size: 17px; color: rgba(255,255,255,.8); }
  #pp .offer { border-radius: 18px; padding: 26px; background: rgba(12,10,9,.72); box-shadow: none; }
  #pp .offer h3 { margin: 0; font-size: 14px; font-weight: 500 !important; color: rgba(255,255,255,.65); }
  #pp .price b { font-size: 44px; font-weight: 600; letter-spacing: -.03em; }
  #pp .monthly { margin-top: 4px; padding: 0; background: none; font-size: 14px; color: rgba(255,255,255,.65); }
  #pp .offer ul.li { margin: 22px 0; padding-top: 20px; border-top: 1px solid rgba(255,255,255,.12); }
  #pp .offer a.more { font-weight: 500; font-size: 14px; border-bottom-color: rgba(255,255,255,.35); }
  #pp .sh-trust span { font-weight: 500; font-size: 13.5px; color: rgba(255,255,255,.8); }
  #pp .sh-trust svg { width: 18px; height: 18px; opacity: .7; }
  @media (max-width: 760px) { #pp .sh h1 { font-size: clamp(30px, 8.6vw, 40px); } #pp .sh .lead { font-size: 15.5px; } }
"""

TRUST_ICO = {
  "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  "route": '<circle cx="6" cy="19" r="2"/><circle cx="18" cy="5" r="2"/><path d="M8 19h7a3.5 3.5 0 0 0 0-7H9a3.5 3.5 0 0 1 0-7h7"/>',
  "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
}
def tico(k): return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + TRUST_ICO[k] + "</svg>"
FLAG = '<span class="flag" aria-hidden="true"><i></i><i></i><i></i></span>'

HERO_HTML = """<section class="sh" aria-label="Proche &amp; Pro" data-framer-name="Hero [sombre]">
  <div class="sh-img" id="pp-hero-img" data-framer-name="Photo [sombre]" role="img" aria-label="Deux clients descendent un escalator, sacs de courses à la main"></div>
  <div class="sh-in">
    <div class="sh-txt">
      <span class="eyebrow">Studio web pour les commerces de proximité</span>
      <h1>Votre commerce est unique. Votre site devrait <em>l’être aussi.</em></h1>
      <p class="lead">Nous créons la version en ligne de ce qui vous distingue : votre univers, vos offres et votre façon de recevoir. Vous choisissez la formule ; nous assemblons le site et en assurons le suivi.</p>
      <div class="actions"><a class="btn red" href="#formules">Découvrir les formules """ + ARROW + """</a><a class="btn ghost" href="#comparatif">Voir le comparatif</a></div>
    </div>
    <div class="card-zone">
      <div class="offer">
        <h3>Création sur mesure, à partir de</h3>
        <div class="price"><b>450 €</b></div>
        <div class="monthly">puis 69 € / mois</div>
        """ + li(["Votre adresse en ligne, à votre nom", "Hébergement et copies de sécurité", "Suivi technique et protection"], "ok") + """
        <a class="more" href="#formules">Explorer les formules """ + ARROW + """</a>
      </div>
    </div>
  </div>
  <div class="sh-trust"><div>
    <span>""" + tico("grid") + """Création et gestion réunies au même endroit</span>
    <span>""" + tico("route") + """Des parcours adaptés à votre façon de vendre</span>
    <span>""" + tico("shield") + """Domaine, hébergement et sécurité pris en charge</span>
  </div></div>
</section>"""

HERO_JS = r"""
window.PP_INIT = function (PP) {
  // Image du hero : la même que Kitly. Servie par le module PEP de l'API (/pep/static/hero-home.webp) ;
  // tant que cette route n'est pas déployée, on retombe sur celle de Kitly.
  var API_BASE = "https://navire-app-api.onrender.com";
  var SOURCES = [API_BASE + "/pep/static/hero-home.webp", API_BASE + "/kitly/static/hero-home.webp"];
  var box = document.getElementById("pp-hero-img");
  (function tryNext(i) {
    if (i >= SOURCES.length) return;
    var im = new Image();
    im.onload = function () { box.style.backgroundImage = "url('" + SOURCES[i] + "')"; };
    im.onerror = function () { tryNext(i + 1); };
    im.src = SOURCES[i];
  })(0);

  // Le hero prend tout l'écran visible sous le header du site (même logique que l'accueil Kitly).
  var HOST = PP.HOST, frameEl = PP.frameEl, heroW = 0;
  function fitHero(force) {
    var sh = PP.root.querySelector(".sh");
    if (!sh) return;
    var vw, vh, above = 0;
    try { vw = HOST.innerWidth; vh = HOST.innerHeight; if (frameEl) above = Math.max(0, Math.min(frameEl.getBoundingClientRect().top + HOST.scrollY, 160)); } catch (e) { return; }
    if (!vh || (!force && vw === heroW)) return;
    heroW = vw;
    sh.style.setProperty("--sh-h", Math.max(vw <= 760 ? 560 : 640, Math.round(vh - above)) + "px");
  }
  fitHero(true);
  setTimeout(function () { fitHero(true); }, 400);
  try { HOST.addEventListener("resize", function () { fitHero(false); }); } catch (e) {}
  try { HOST.addEventListener("orientationchange", function () { setTimeout(function () { fitHero(true); }, 300); }); } catch (e) {}
};
"""

def build():
    return page("Hero [sombre]", "hero (01)",
        "  Même hero que l'accueil Kitly (même photo plein écran, mêmes voiles, même barre de confiance),\n  avec le texte et la carte « 450 € » de Proche & Pro. Le header du site passe par-dessus.",
        HERO_CSS, HERO_HTML, HERO_JS)
