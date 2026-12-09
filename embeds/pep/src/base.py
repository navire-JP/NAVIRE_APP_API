# Base commune des embeds Proche & Pro (head, styles partagés, script hauteur auto).
FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'

BASE_CSS = r"""
  html, body { margin: 0; padding: 0; background: transparent !important; }
  body { display: block !important; }
  *, *::before, *::after { box-sizing: border-box; }
  #pp {
    --ink: #0a0a0a; --ink2: #161412; --paper: #ffffff; --cream: #fdf6f1; --peach: #fbe6dc; --peach2: #f7d9cb;
    --red: #c2361f; --red2: #a82c17; --redl: #f08b6e; --line: #ebe5df; --lined: rgba(255,255,255,.12); --mut: #6b6662; --mutd: rgba(255,255,255,.64);
    --serif: 'Instrument Serif', Georgia, serif; --sans: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif;
    width: 100%; min-width: 0; font-family: var(--sans); color: var(--ink); -webkit-font-smoothing: antialiased; line-height: 1.5;
  }
  #pp a { color: inherit; }
  #pp button { font-family: inherit; }
  #pp em { font-family: var(--serif); font-style: italic; font-weight: 400; letter-spacing: -.01em; }
  #pp .sec { padding: 112px 0; position: relative; }
  #pp .wrap { max-width: 1240px; margin: 0 auto; padding: 0 40px; }
  #pp .dark { background: var(--ink); color: var(--paper); }
  #pp .tag { display: inline-flex; align-items: center; gap: 8px; padding: 7px 14px; border-radius: 99px; background: var(--peach); color: var(--red); font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; }
  #pp .tag::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
  #pp .dark .tag { background: rgba(194,54,31,.16); color: var(--redl); }
  #pp h2 { font-size: clamp(34px, 4.6vw, 60px); font-weight: 800; letter-spacing: -.045em; line-height: 1.02; margin: 22px 0 0; max-width: 900px; }
  #pp h2 em { display: block; color: var(--red); font-size: 1.04em; letter-spacing: -.02em; }
  #pp .dark h2 em { color: var(--redl); }
  #pp .intro { color: var(--mut); font-size: 18px; line-height: 1.6; max-width: 620px; margin: 22px 0 0; }
  #pp .dark .intro { color: var(--mutd); }
  #pp .head2 { display: grid; grid-template-columns: 1.15fr .85fr; gap: 56px; align-items: end; }
  #pp .head2 .intro { margin: 0; }
  #pp .btn { display: inline-flex; align-items: center; justify-content: center; gap: 10px; font-weight: 700; font-size: 15px; padding: 15px 26px; border-radius: 999px; border: 1px solid var(--ink); background: var(--ink); color: var(--paper); cursor: pointer; text-decoration: none; white-space: nowrap; transition: background .15s, transform .2s, border-color .15s; }
  #pp .btn:hover { transform: translateY(-1px); }
  #pp .btn.red { background: var(--red); border-color: var(--red); color: #fff; }
  #pp .btn.red:hover { background: var(--red2); border-color: var(--red2); }
  #pp .btn.ghost { background: transparent; color: var(--ink); border-color: rgba(10,10,10,.22); }
  #pp .btn.ghost:hover { background: rgba(10,10,10,.05); }
  #pp .dark .btn.ghost, #pp .btn.ghost.w { color: #fff; border-color: rgba(255,255,255,.4); }
  #pp .dark .btn.ghost:hover, #pp .btn.ghost.w:hover { background: rgba(255,255,255,.1); }
  #pp .btn.white { background: #fff; color: var(--ink); border-color: #fff; }
  #pp .btn .ar { transition: transform .2s; }
  #pp .btn:hover .ar { transform: translateX(3px); }
  #pp .actions { display: flex; gap: 12px; flex-wrap: wrap; }
  #pp .num { font-family: var(--serif); font-style: italic; color: var(--red); font-size: 22px; line-height: 1; }
  #pp .dark .num { color: var(--redl); }
  #pp ul.li { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
  #pp ul.li li { display: flex; gap: 12px; align-items: flex-start; font-size: 15px; line-height: 1.45; }
  #pp .ic { flex-shrink: 0; width: 22px; height: 22px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; margin-top: -1px; }
  #pp .ic svg { width: 12px; height: 12px; }
  #pp .ic.ok { background: var(--red); color: #fff; }
  #pp .ic.ko { background: #efebe7; color: #8b847e; }
  #pp .dark .ic.ko { background: rgba(255,255,255,.1); color: rgba(255,255,255,.6); }
  #pp .ic.go { background: transparent; color: var(--red); border: 1.5px solid var(--red); }
  #pp .rv { opacity: 0; transform: translateY(18px); transition: opacity .8s cubic-bezier(.2,.8,.2,1), transform .8s cubic-bezier(.2,.8,.2,1); }
  #pp .rv.in { opacity: 1; transform: none; }
  @media (prefers-reduced-motion: reduce) { #pp .rv { opacity: 1; transform: none; transition: none; } }
  @media (max-width: 900px) {
    #pp .sec { padding: 80px 0; }
    #pp .wrap { padding: 0 20px; }
    #pp .head2 { grid-template-columns: 1fr; gap: 0; }
    #pp .head2 .intro { margin-top: 20px; }
    #pp .intro { font-size: 16.5px; }
  }
  @media (max-width: 560px) {
    #pp .sec { padding: 72px 0; }
    #pp .wrap { padding: 0 18px; }
    #pp .actions { flex-direction: column; align-items: stretch; }
    #pp .btn { width: 100%; white-space: normal; text-align: center; padding: 15px 22px; }
    #pp .tag { font-size: 11.5px; }
  }
"""

ICONS = {
  "ok": '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6.2 5 8.6l4.5-5"/></svg>',
  "ko": '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M3.5 3.5l5 5M8.5 3.5l-5 5"/></svg>',
  "go": '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6h7M6.5 3l3 3-3 3"/></svg>',
}
ARROW = ''   # plus de flèches dans les boutons (version minimaliste)
STAR = '<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><path d="M12 1.5l2.1 7.1 6.6-3.3-3.3 6.6 7.1 2.1-7.1 2.1 3.3 6.6-6.6-3.3L12 22.5l-2.1-7.1-6.6 3.3 3.3-6.6L-.5 12l7.1-2.1L3.3 3.3l6.6 3.3z" transform="scale(.92) translate(1 1)"/></svg>'

# Couche « minimaliste » appliquée après le CSS propre à chaque section :
# pas de capsules, pas de serif italique, typographie plus légère, fonds clairs en blanc, accent rouge réduit.
MIN_CSS = r"""
  #pp { --serif: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; --cream: #ffffff; --peach: #f5f5f4; --line: #ececec; --mut: #6b6b6b; color: #111; }
  #pp em { font-family: inherit; font-style: normal; font-weight: inherit; letter-spacing: inherit; }
  #pp .tag { display: block; padding: 0; border-radius: 0; background: none !important; color: var(--mut) !important; font-size: 13px; font-weight: 500; letter-spacing: 0; text-transform: none; }
  #pp .tag::before { content: none; }
  #pp .dark .tag { color: var(--mutd) !important; }
  #pp h2 { font-size: clamp(28px, 3.1vw, 40px); font-weight: 600; letter-spacing: -.025em; line-height: 1.15; margin-top: 12px; max-width: 760px; }
  #pp h2 em, #pp .dark h2 em { display: inline; color: var(--mut); font-size: 1em; }
  #pp .dark h2 em { color: rgba(255,255,255,.55); }
  #pp .intro { font-size: 16.5px; }
  #pp h3 { font-weight: 600 !important; letter-spacing: -.015em !important; }
  #pp .num, #pp .dark .num { font-family: inherit; font-style: normal; font-size: 13px !important; font-weight: 500; color: var(--mut); font-variant-numeric: tabular-nums; }
  #pp .dark .num { color: var(--mutd); }
  #pp .btn { font-weight: 500; font-size: 14.5px; padding: 13px 22px; gap: 0; }
  #pp .btn:hover { transform: none; }
  #pp .ic, #pp .ic.ok, #pp .ic.ko, #pp .ic.go, #pp .dark .ic.ko { background: none !important; border: 0 !important; width: 18px !important; height: 18px !important; }
  #pp .ic.ok { color: var(--red); }
  #pp .ic.ko, #pp .ic.go { color: #a3a3a3; }
  #pp .ic svg { width: 14px; height: 14px; }
  #pp ul.li li { font-size: 15px; }
  #pp .k, #pp small { letter-spacing: .02em !important; text-transform: none !important; font-weight: 500 !important; font-size: 13px !important; }
  #pp .dark .k, #pp .best-r .k, #pp .ba-card.after .k, #pp .plan.dk .k { color: var(--mutd) !important; }
  @media (max-width: 560px) { #pp .tag { font-size: 13px; } }
"""

def li(items, kind):
    return '<ul class="li">' + "".join('<li><span class="ic %s">%s</span><span>%s</span></li>' % (kind, ICONS[kind], t) for t in items) + "</ul>"

# Script commun : liens (ancres de la page Framer, liens internes), apparition au défilement,
# hauteur de l'iframe = hauteur du contenu (même mécanique que les embeds Kitly).
BASE_JS = r"""
(function () {
  "use strict";
  var root = document.getElementById("pp");
  var HOST = window, frameEl = null;
  try { if (window.frameElement && window.parent.document) { HOST = window.parent; frameEl = window.frameElement; } } catch (e) {}
  var origin = "";
  try { origin = window.top.location.origin; } catch (e) { try { origin = window.location.origin; } catch (e2) {} }
  if (!origin || origin === "null") origin = "";

  // Liens : « #formules » fait défiler la page Framer jusqu'à la section (id posé sur le calque Framer),
  // « /page » est complété avec l'adresse du site qui affiche l'embed.
  root.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest("a[href]") : null;
    if (!a) return;
    var href = a.getAttribute("href") || "";
    if (href.charAt(0) === "#" && href.length > 1) {
      ev.preventDefault();
      var id = href.slice(1), el = null;
      try { el = HOST.document.getElementById(id); } catch (e) {}
      if (!el) { try { el = document.getElementById(id); } catch (e) {} }
      if (el && el.scrollIntoView) el.scrollIntoView({ behavior: "smooth", block: "start" });
      else { try { window.top.location.hash = id; } catch (e) {} }
    }
  });
  Array.prototype.forEach.call(root.querySelectorAll('a[href^="/"]'), function (a) {
    if (origin) a.setAttribute("href", origin + a.getAttribute("href"));
    a.setAttribute("target", "_top");
  });

  window.PP = { root: root, HOST: HOST, frameEl: frameEl };
  if (window.PP_INIT) { try { window.PP_INIT(window.PP); } catch (e) {} }

  // Apparition au défilement (calculée sur la fenêtre du site quand l'embed est en iframe)
  var items = Array.prototype.slice.call(root.querySelectorAll(".rv"));
  function reveal() {
    var vh = 0, offset = 0;
    try { vh = HOST.innerHeight; offset = frameEl ? frameEl.getBoundingClientRect().top : 0; } catch (e) { vh = window.innerHeight; }
    items = items.filter(function (el) {
      var r = el.getBoundingClientRect();
      if (offset + r.top < vh * 0.92) { el.classList.add("in"); return false; }
      return true;
    });
  }
  try { HOST.addEventListener("scroll", reveal, { passive: true }); HOST.addEventListener("resize", reveal); } catch (e) {}
  setTimeout(reveal, 60); setTimeout(reveal, 600);
  setTimeout(function () { items.forEach(function (el) { el.classList.add("in"); }); items = []; }, 4000);

  // Hauteur de l'iframe = hauteur du contenu
  (function () {
    if (!frameEl) {
      if (window.parent !== window) {
        try { new ResizeObserver(function () { window.parent.postMessage({ type: "PEP_EMBED_HEIGHT", height: Math.ceil(root.getBoundingClientRect().height) }, "*"); }).observe(root); } catch (e) {}
      }
      return;
    }
    var wrappers = [];
    try {
      for (var n = frameEl.parentElement, i = 0; n && i < 4 && n !== HOST.document.body; i++, n = n.parentElement) wrappers.push(n);
      var st = document.createElement("style"); st.textContent = "html,body{overflow:hidden}"; document.head.appendChild(st);
    } catch (e) {}
    var last = 0;
    function report() {
      var h = Math.ceil(root.getBoundingClientRect().height);
      if (!h || h === last) return;
      last = h;
      frameEl.style.height = h + "px"; frameEl.style.minHeight = h + "px";
      wrappers.forEach(function (w) { if (w.childElementCount === 1) { w.style.height = "auto"; w.style.minHeight = h + "px"; } });
    }
    try { new ResizeObserver(report).observe(root); } catch (e) { setInterval(report, 500); }
    window.addEventListener("load", report);
    setTimeout(report, 50);
  })();
})();
"""

def page(name, title, doc, css, html, js=""):
    out = "<!--\n  PROCHE & PRO : %s\n  %s\n%s\n  Composant Framer : Embed HTML, largeur Fill, hauteur auto (la hauteur suit le contenu).\n  Source : embeds/pep/ (généré par embeds/pep/build.py).\n-->\n\n" % (title, "=" * (len(title) + 16), doc)
    out += FONTS + "\n\n<style>" + BASE_CSS + css + MIN_CSS + "</style>\n\n"
    out += '<div id="pp" data-framer-name="%s">\n' % name + html + "\n</div>\n\n"
    if js:
        out += "<script>\n" + js.strip() + "\n</script>\n"
    out += "<script>" + BASE_JS + "</script>\n"
    return out
