from base import *

# ---------------- Bandeau défilant ----------------
MQ_CSS = r"""
  #pp .mq { background: #fff; color: var(--ink); overflow: hidden; padding: 18px 0; border-bottom: 1px solid var(--line); }
  #pp .mq-track { display: flex; width: max-content; animation: pp-mq 38s linear infinite; }
  #pp .mq:hover .mq-track { animation-play-state: paused; }
  #pp .mq-row { display: flex; align-items: center; flex-shrink: 0; }
  #pp .mq-row span { font-size: 15px; font-weight: 500; letter-spacing: -.01em; white-space: nowrap; padding: 0 22px; }
  #pp .mq-row span em { color: var(--mut); }
  #pp .mq-row b { font-weight: 400; font-size: 15px; color: #c4c4c4; }
  @keyframes pp-mq { to { transform: translateX(-50%); } }
  @media (prefers-reduced-motion: reduce) { #pp .mq-track { animation: none; } }
"""
_items = ["Votre identité <em>avant les modèles</em>", "Votre site reste <em>facile à faire évoluer</em>", "Une présence claire <em>sur mobile comme sur ordinateur</em>", "Des formules lisibles <em>dès 450 €</em>"]
_row = '<div class="mq-row" aria-hidden="%s">' + "".join("<span>%s</span><b>·</b>" % t for t in _items) + "</div>"
MQ_HTML = '<section class="mq" data-framer-name="Bandeau [clair]" aria-label="Nos engagements"><div class="mq-track">' + (_row % "false") + (_row % "true") + "</div></section>"

def build_marquee():
    return page("Bandeau [clair]", "bandeau défilant (02)", "  Bandeau blanc qui défile sous le hero : les quatre promesses de Proche & Pro.", MQ_CSS, MQ_HTML)

# ---------------- S1 : ce qui change vraiment ----------------
S1_CSS = r"""
  #pp .s1 { background: var(--paper); }
  #pp .cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 64px; }
  #pp .alt { border: 1px solid var(--line); border-radius: 18px; padding: 30px; background: var(--cream); }
  #pp .alt .k { display: flex; align-items: center; gap: 12px; font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--mut); }
  #pp .alt h3 { font-size: 21px; font-weight: 800; letter-spacing: -.03em; line-height: 1.15; margin: 22px 0 0; }
  #pp .alt .small { margin: 8px 0 0; font-size: 15px; color: var(--ink); font-weight: 500; }
  #pp .alt p.d { color: var(--mut); font-size: 15px; line-height: 1.6; margin: 14px 0 22px; }
  #pp .alt ul.li li { color: #48433f; }
  #pp .best { margin-top: 20px; display: grid; grid-template-columns: 260px 1fr; border-radius: 18px; overflow: hidden; background: var(--ink); color: #fff; }
  #pp .best-l { background: transparent; border-right: 1px solid var(--lined); padding: 36px; display: flex; flex-direction: column; justify-content: space-between; gap: 30px; }
  #pp .best-l small { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; opacity: .85; }
  #pp .best-l b { font-size: 44px; font-weight: 600; letter-spacing: -.03em; line-height: 1; }
  #pp .best-l b span { display: block; font-weight: 400; font-size: 14px; letter-spacing: 0; color: var(--mutd); margin-bottom: 8px; }
  #pp .best-r { padding: 40px 44px; display: grid; grid-template-columns: 1fr 1fr; gap: 32px 44px; align-items: start; }
  #pp .best-r .k { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--redl); }
  #pp .best-r h3 { font-size: 24px; font-weight: 800; letter-spacing: -.035em; line-height: 1.1; margin: 12px 0 0; }
  #pp .best-r p { color: var(--mutd); font-size: 15px; line-height: 1.6; margin: 14px 0 0; }
  #pp .best-r ul.li li { color: rgba(255,255,255,.9); }
  #pp .best-r .btn { margin-top: 26px; }
  @media (max-width: 900px) {
    #pp .cmp { grid-template-columns: 1fr; margin-top: 44px; }
    #pp .alt { padding: 26px; }
    #pp .best { grid-template-columns: 1fr; }
    #pp .best-l { padding: 28px; border-right: 0; border-bottom: 1px solid var(--lined); }
    #pp .best-r { grid-template-columns: 1fr; padding: 30px 26px; }
  }
  /* minimaliste */
  #pp .alt .k { gap: 10px; }
"""
S1_HTML = """<section class="sec s1" data-framer-name="Ce qui change [clair]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Ce qui change vraiment</span><h2>Un site ne suffit pas. <em>Il doit vous ressembler et vous être utile.</em></h2></div>
    <p class="intro">Le bon choix ne se mesure pas seulement au prix affiché. Il se lit dans le temps que vous gardez, la clarté du projet et la liberté que vous conservez.</p>
  </div>
  <div class="cmp">
    <article class="alt rv">
      <div class="k"><span class="num">01</span>Le site à construire soi-même</div>
      <h3>Vous partez d’un modèle. Et vous faites le reste.</h3>
      <p class="small">Le temps passé n’apparaît pas sur la facture</p>
      <p class="d">Les outils sont disponibles, mais le choix des messages, des pages et du design vous revient entièrement.</p>
      """ + li(["Une identité limitée par le modèle choisi", "Des réglages et des contenus à gérer seul", "Un résultat qui dépend de votre temps libre"], "ko") + """
    </article>
    <article class="alt rv">
      <div class="k"><span class="num">02</span>Le projet sans cadre</div>
      <h3>Chaque détail devient une ligne de devis</h3>
      <p class="small">Le périmètre bouge, le budget aussi</p>
      <p class="d">Une ambition légitime peut se transformer en projet interminable lorsque les étapes et les coûts ne sont pas clairement définis.</p>
      """ + li(["Des choix techniques difficiles à arbitrer", "Des délais qui s’allongent à chaque aller-retour", "Des coûts additionnels difficiles à anticiper"], "ko") + """
    </article>
  </div>
  <div class="best rv" data-framer-name="Approche [sombre]">
    <div class="best-l"><small>L’approche Proche &amp; Pro</small><b><span>Création dès</span>450 €</b></div>
    <div class="best-r">
      <div><div class="k">L’approche Proche &amp; Pro</div><h3>Une direction claire, un budget lisible</h3><p>Votre identité guide la création. La formule définit le cadre. Vous savez ce qui est réalisé, ce qui est inclus et ce que vous payez.</p></div>
      <div>""" + li(["Un univers et des contenus créés pour votre activité", "Une création à prix fixe, puis un abonnement clair", "Un site suivi, hébergé et simple à mettre à jour"], "ok") + """<a class="btn red" href="#contact">Imaginer mon site """ + ARROW + """</a></div>
    </div>
  </div>
</div></section>"""

def build_s1():
    return page("Ce qui change [clair]", "section « Ce qui change vraiment » (03)", "  Comparatif : site à construire soi-même / projet sans cadre / l'approche Proche & Pro.", S1_CSS, S1_HTML)

# ---------------- S2 : avant / après ----------------
S2_CSS = r"""
  #pp .ba-grid { display: grid; grid-template-columns: 1.25fr .75fr; gap: 48px; margin-top: 64px; align-items: start; }
  #pp .browser { border-radius: 16px; overflow: hidden; background: #1c1a18; border: 1px solid var(--lined); box-shadow: 0 40px 80px rgba(0,0,0,.4); }
  #pp .bar { display: flex; align-items: center; gap: 8px; padding: 12px 16px; background: #24211f; border-bottom: 1px solid var(--lined); }
  #pp .bar i { width: 10px; height: 10px; border-radius: 50%; background: rgba(255,255,255,.18); }
  #pp .bar span { margin-left: 12px; flex: 1; text-align: center; font-size: 12.5px; color: rgba(255,255,255,.6); background: rgba(255,255,255,.06); border-radius: 99px; padding: 5px 12px; max-width: 280px; margin-right: auto; margin-left: auto; }
  #pp .stage { position: relative; aspect-ratio: 16 / 10.5; overflow: hidden; user-select: none; touch-action: pan-y; }
  #pp .v { position: absolute; inset: 0; }
  #pp .old { background: #e8e4d8; color: #333; font-family: 'Times New Roman', Times, serif; padding: 14px; }
  #pp .old .o-h { background: #3b5998; color: #ffef9e; font-size: 24px; font-weight: bold; text-align: center; padding: 10px; border: 3px ridge #c0c0c0; }
  #pp .old .o-nav { display: flex; gap: 6px; margin: 8px 0; flex-wrap: wrap; }
  #pp .old .o-nav span { background: #c0c0c0; border: 2px outset #eee; font-size: 12px; padding: 3px 8px; color: #00e; text-decoration: underline; }
  #pp .old .o-body { display: grid; grid-template-columns: 1fr 1.6fr; gap: 10px; }
  #pp .old .o-box { border: 1px dashed #999; background: #f8f6ee; padding: 8px; font-size: 12px; line-height: 1.35; }
  #pp .old .o-box b { color: #b00; }
  #pp .old .o-img { height: 92px; background: repeating-linear-gradient(45deg, #ccc 0 8px, #ddd 8px 16px); border: 1px solid #999; display: flex; align-items: center; justify-content: center; font-size: 11px; color: #555; }
  #pp .old .o-marq { margin-top: 8px; background: #000; color: #0f0; font-family: monospace; font-size: 12px; padding: 4px 8px; white-space: nowrap; overflow: hidden; }
  #pp .new { background: var(--cream); color: var(--ink); font-family: var(--sans); clip-path: inset(0 0 0 var(--pos, 50%)); }
  #pp .new .n-nav { display: flex; justify-content: space-between; align-items: center; padding: 16px 22px; font-size: 12px; font-weight: 600; color: var(--mut); }
  #pp .new .n-nav b { color: var(--ink); font-size: 16px; font-weight: 900; letter-spacing: -.03em; }
  #pp .new .n-nav b i { font-style: normal; color: var(--red); font-family: var(--serif); }
  #pp .new .n-nav .n-cta { background: var(--red); color: #fff; padding: 7px 12px; border-radius: 99px; }
  #pp .new .n-hero { display: grid; grid-template-columns: 1.1fr .9fr; gap: 18px; padding: 8px 22px 0; align-items: center; }
  #pp .new .n-k { font-size: 10px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--red); }
  #pp .new h4 { font-size: clamp(18px, 2.6vw, 30px); font-weight: 900; letter-spacing: -.045em; line-height: 1.02; margin: 8px 0 0; }
  #pp .new h4 em { color: var(--red); }
  #pp .new p { font-size: 12px; color: var(--mut); margin: 10px 0 14px; line-height: 1.5; }
  #pp .new .n-btns { display: flex; gap: 8px; }
  #pp .new .n-btns span { font-size: 11px; font-weight: 700; padding: 8px 12px; border-radius: 99px; background: var(--ink); color: #fff; }
  #pp .new .n-btns span + span { background: transparent; color: var(--ink); border: 1px solid rgba(10,10,10,.2); }
  #pp .new .n-photo { aspect-ratio: 4 / 4.2; border-radius: 16px; background: url('https://images.unsplash.com/photo-1486887396153-fa416526c108?crop=entropy&cs=srgb&fm=jpg&q=80&w=700') center / cover; position: relative; }
  #pp .new .n-photo span { position: absolute; left: 10px; bottom: 10px; background: #fff; border-radius: 99px; padding: 6px 10px; font-size: 10.5px; font-weight: 700; }
  #pp .new .n-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; padding: 16px 22px; }
  #pp .new .n-row div { background: #fff; border-radius: 12px; padding: 10px; font-size: 10.5px; font-weight: 700; border: 1px solid var(--line); }
  #pp .new .n-row div small { display: block; color: var(--mut); font-weight: 500; margin-top: 2px; }
  #pp .lbl { position: absolute; top: 14px; z-index: 3; font-size: 11.5px; font-weight: 800; letter-spacing: .08em; text-transform: uppercase; padding: 6px 11px; border-radius: 99px; }
  #pp .lbl.l { left: 14px; background: rgba(0,0,0,.65); color: #fff; }
  #pp .lbl.r { right: 14px; background: var(--red); color: #fff; }
  #pp .handle { position: absolute; top: 0; bottom: 0; left: var(--pos, 50%); width: 2px; background: #fff; z-index: 4; transform: translateX(-1px); pointer-events: none; }
  #pp .handle::after { content: "‹ ›"; position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); width: 46px; height: 46px; border-radius: 50%; background: #fff; color: var(--ink); font-weight: 800; font-size: 16px; display: flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgba(0,0,0,.35); letter-spacing: 2px; }
  #pp .stage input { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: ew-resize; z-index: 5; margin: 0; }
  #pp .ba-col { display: grid; gap: 18px; }
  #pp .ba-card { border: 1px solid var(--lined); border-radius: 16px; padding: 26px; background: rgba(255,255,255,.03); }
  #pp .ba-card.after { background: rgba(255,255,255,.05); }
  #pp .ba-card .k { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--mutd); }
  #pp .ba-card.after .k { color: var(--redl); }
  #pp .ba-card h3 { font-size: 19px; font-weight: 800; letter-spacing: -.025em; line-height: 1.2; margin: 10px 0 18px; }
  #pp .ba-card ul.li li { font-size: 14.5px; color: rgba(255,255,255,.86); }
  #pp .ba-act { margin-top: 40px; }
  @media (max-width: 1000px) { #pp .ba-grid { grid-template-columns: 1fr; margin-top: 44px; } }
  @media (max-width: 600px) { #pp .stage { aspect-ratio: 4 / 5; } #pp .new .n-hero { grid-template-columns: 1fr; } #pp .new .n-photo { display: none; } #pp .old .o-body { grid-template-columns: 1fr; } }
"""
S2_HTML = """<section class="sec dark s2" data-framer-name="Avant après [sombre]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Le même commerce, une autre impression</span><h2>Montrez ce qui vous distingue <em>dès le premier écran.</em></h2></div>
    <p class="intro">Un exemple vaut mieux qu’un long discours. Faites glisser le curseur pour voir comment une présence en ligne datée peut devenir un parcours clair, actuel et fidèle à votre activité.</p>
  </div>
  <div class="ba-grid">
    <div class="rv" id="demo">
      <div class="browser">
        <div class="bar"><i></i><i></i><i></i><span>votre-enseigne.fr</span></div>
        <div class="stage" id="pp-stage" style="--pos:50%">
          <span class="lbl l">Ancien site</span><span class="lbl r">Proche &amp; Pro</span>
          <div class="v old" aria-hidden="true">
            <div class="o-h">~ Bienvenue chez Boulangerie Martin ~</div>
            <div class="o-nav"><span>Accueil</span><span>Nos produits</span><span>Horaires</span><span>Livre d’or</span><span>Contact</span></div>
            <div class="o-body">
              <div class="o-box"><b>NOUVEAU !!!</b> Site mis à jour le 12/03/2014. Pour commander appelez le magasin aux heures d’ouverture (voir page horaires).</div>
              <div><div class="o-img">photo_vitrine_2011.jpg</div><div class="o-box" style="margin-top:8px">Boulangerie artisanale depuis 1987. Pain, viennoiseries, pâtisseries. Fermé le lundi. Parking à proximité.</div></div>
            </div>
            <div class="o-marq">*** Vous êtes le visiteur n° 004521 *** Meilleurs vœux 2015 ***</div>
          </div>
          <div class="v new" aria-hidden="true">
            <div class="n-nav"><b>Martin<i>.</i></b><span>La carte · Commander · Nous trouver</span><span class="n-cta">Commander</span></div>
            <div class="n-hero">
              <div><span class="n-k">Boulangerie de quartier · depuis 1987</span><h4>Le pain du matin, <em>prêt quand vous passez.</em></h4><p>Commandez la veille, retirez en boutique dès 7 h. Levain maison, farines locales.</p><div class="n-btns"><span>Commander pour demain</span><span>Voir la carte</span></div></div>
              <div class="n-photo"><span>★ 4,9 · 312 avis</span></div>
            </div>
            <div class="n-row"><div>Ouvert aujourd’hui<small>7 h – 19 h 30</small></div><div>Retrait express<small>en 2 minutes</small></div><div>12 rue des Lilas<small>Itinéraire</small></div></div>
          </div>
          <div class="handle"></div>
          <input type="range" min="0" max="100" value="50" aria-label="Comparer l’ancien site et la version Proche &amp; Pro">
        </div>
      </div>
      <div class="actions ba-act"><a class="btn red" href="#formules">Explorer la démonstration """ + ARROW + """</a><a class="btn ghost" href="#demo" data-compare>Comparer les deux versions</a></div>
    </div>
    <div class="ba-col">
      <article class="ba-card rv"><div class="k">Avant</div><h3>Une présence en ligne qui ne vous ressemble plus</h3>""" + li(["Une information essentielle perdue dans la page", "Aucun parcours évident pour vos visiteurs", "Une image en décalage avec votre commerce", "Une lecture inconfortable sur téléphone"], "ko") + """</article>
      <article class="ba-card after rv"><div class="k">Après</div><h3>Un parcours construit autour de vos clients</h3>""" + li(["Votre activité et votre différence sont immédiatement lisibles", "Réserver, commander ou vous contacter devient naturel", "Votre univers visuel crée une impression cohérente", "Chaque écran est pensé pour une lecture confortable"], "ok") + """</article>
    </div>
  </div>
</div></section>"""
S2_JS = r"""
window.PP_INIT = function (PP) {
  var stage = document.getElementById("pp-stage"), input = stage.querySelector("input");
  function set(v) { stage.style.setProperty("--pos", v + "%"); input.value = v; }
  input.addEventListener("input", function () { set(input.value); });
  // « Comparer les deux versions » : le curseur fait un aller-retour complet
  var cmp = PP.root.querySelector("[data-compare]");
  if (cmp) cmp.addEventListener("click", function (e) {
    e.preventDefault(); e.stopPropagation();
    var t0 = null;
    function step(t) { if (!t0) t0 = t; var p = Math.min(1, (t - t0) / 2400); set(Math.round(50 + 45 * Math.sin(p * Math.PI * 2))); if (p < 1) requestAnimationFrame(step); else set(50); }
    requestAnimationFrame(step);
  }, true);
};
"""

def build_s2():
    return page("Avant après [sombre]", "section « Avant / après » (04)", "  Démonstration avant / après avec curseur glissant (ancien site → version Proche & Pro).", S2_CSS, S2_HTML, S2_JS)
