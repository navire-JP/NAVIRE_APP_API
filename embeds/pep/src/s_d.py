from base import *

# ---------------- S8 : quatre temps ----------------
S8_CSS = r"""
  #pp .tl { position: relative; display: grid; grid-template-columns: repeat(4, 1fr); gap: 28px; margin-top: 72px; }
  #pp .tl::before { content: ""; position: absolute; top: 27px; left: 28px; right: 28px; height: 2px; background: linear-gradient(90deg, var(--red), rgba(194,54,31,.25)); }
  #pp .st { position: relative; }
  #pp .st .dot { width: 56px; height: 56px; border-radius: 50%; background: var(--red); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 900; box-shadow: 0 0 0 8px var(--ink); position: relative; }
  #pp .st small { display: block; margin-top: 26px; font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--redl); }
  #pp .st h3 { font-size: 21px; font-weight: 800; letter-spacing: -.025em; line-height: 1.25; margin: 10px 0 0; }
  #pp .st p { color: var(--mutd); font-size: 15px; line-height: 1.6; margin: 10px 0 0; }
  @media (max-width: 900px) {
    #pp .tl { grid-template-columns: 1fr; gap: 34px; margin-top: 48px; }
    #pp .tl::before { top: 28px; bottom: 28px; left: 27px; right: auto; width: 2px; height: auto; background: linear-gradient(180deg, var(--red), rgba(194,54,31,.25)); }
    #pp .st { display: grid; grid-template-columns: 56px 1fr; gap: 20px; }
    #pp .st small { margin-top: 4px; }
  }
  /* minimaliste */
  #pp .tl::before { height: 1px; background: rgba(255,255,255,.14); top: 18px; left: 18px; right: 18px; }
  #pp .st .dot { width: 36px; height: 36px; background: var(--ink); border: 1px solid rgba(255,255,255,.3); font-size: 14px; font-weight: 500; box-shadow: 0 0 0 8px var(--ink); }
  #pp .st small { margin-top: 22px; color: var(--mutd); }
  #pp .st h3 { font-size: 18px; }
  @media (max-width: 900px) { #pp .tl::before { width: 1px; height: auto; top: 18px; bottom: 18px; left: 18px; background: rgba(255,255,255,.14); } #pp .st { grid-template-columns: 36px 1fr; } #pp .st small { margin-top: 6px; } }
"""
_steps = [("Vous racontez votre façon de travailler", "Vos produits, vos clients, vos contraintes et vos envies : nous partons du fonctionnement réel de votre commerce."),
          ("Nous donnons forme à votre univers", "Nous organisons les pages, écrivons les messages et composons une identité numérique fidèle à votre activité."),
          ("Vous relisez, nous ajustons", "Vous vérifiez les contenus et les parcours. Après vos retours, nous finalisons le site sur votre nom de domaine."),
          ("Vous gardez la main, nous gardons le suivi", "Vous actualisez vos contenus librement ; nous prenons en charge le socle technique et son entretien.")]
S8_HTML = """<section class="sec dark s8" data-framer-name="Déroulé [sombre]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Un projet, quatre temps</span><h2>Vous nous parlez de votre commerce. <em>Nous construisons la suite.</em></h2></div>
    <p class="intro">Pas de jargon ni de cahier des charges interminable : chaque étape a un objectif clair et vous savez où en est votre projet.</p>
  </div>
  <div class="tl">""" + "".join('<div class="st rv"><span class="dot">%d</span><div><small>Étape %02d</small><h3>%s</h3><p>%s</p></div></div>' % (i + 1, i + 1, t, p) for i, (t, p) in enumerate(_steps)) + """</div>
</div></section>"""

def build_s8():
    return page("Déroulé [sombre]", "section « Un projet, quatre temps » (10)", "  Frise des quatre étapes du projet.", S8_CSS, S8_HTML)

# ---------------- S9 : FAQ ----------------
S9_CSS = r"""
  #pp .s9 { background: var(--paper); }
  #pp .q-grid { display: grid; grid-template-columns: .8fr 1.2fr; gap: 64px; align-items: start; }
  #pp .q-side a.ask { display: inline-flex; gap: 8px; align-items: center; margin-top: 28px; font-weight: 700; font-size: 15px; color: var(--ink); text-decoration: none; border-bottom: 1.5px solid var(--red); padding-bottom: 3px; }
  #pp .q-side a.ask:hover { color: var(--red); }
  #pp .faq { border-top: 1px solid var(--line); }
  #pp .qa { border-bottom: 1px solid var(--line); }
  #pp .qa button { width: 100%; display: grid; grid-template-columns: 44px 1fr 40px; gap: 14px; align-items: center; text-align: left; background: none; border: 0; padding: 24px 0; cursor: pointer; color: var(--ink); }
  #pp .qa .num { font-size: 20px; }
  #pp .qa .q { font-size: 19px; font-weight: 700; letter-spacing: -.02em; line-height: 1.3; }
  #pp .qa .pm { width: 38px; height: 38px; border-radius: 50%; background: var(--red); color: #fff; display: flex; align-items: center; justify-content: center; font-size: 22px; font-weight: 400; transition: transform .3s, background .2s; line-height: 1; }
  #pp .qa.open .pm { transform: rotate(45deg); background: var(--ink); }
  #pp .qa .a { display: grid; grid-template-rows: 0fr; transition: grid-template-rows .35s ease; }
  #pp .qa.open .a { grid-template-rows: 1fr; }
  #pp .qa .a > div { overflow: hidden; }
  #pp .qa .a p { margin: 0; padding: 0 54px 26px 58px; color: var(--mut); font-size: 15.5px; line-height: 1.65; }
  @media (max-width: 900px) { #pp .q-grid { grid-template-columns: 1fr; gap: 36px; } #pp .qa button { grid-template-columns: 34px 1fr 38px; } #pp .qa .q { font-size: 17px; } #pp .qa .a p { padding: 0 0 22px 48px; } }
  /* minimaliste */
  #pp .q-side a.ask { font-weight: 500; border-bottom: 1px solid var(--ink); }
  #pp .qa button { grid-template-columns: 36px 1fr 28px; padding: 22px 0; }
  #pp .qa .q { font-size: 17px; font-weight: 500; letter-spacing: -.01em; }
  #pp .qa .pm, #pp .qa.open .pm { width: 28px; height: 28px; background: none; color: var(--ink); font-size: 22px; font-weight: 300; }
  #pp .qa .a p { padding-left: 50px; }
  @media (max-width: 900px) { #pp .qa .a p { padding-left: 0; } }
"""
_faq = [
 ("Pourquoi la création démarre-t-elle à 450 € ?", "Nous avons organisé notre production autour d’un cadre précis et de fondations techniques éprouvées. Le budget reste ainsi concentré sur votre identité, vos contenus et le parcours de vos clients, plutôt que sur des tâches répétitives."),
 ("Que recouvre exactement l’abonnement ?", "Le nom de domaine, l’hébergement, les mises à jour techniques, la protection du site, les copies de sécurité et un interlocuteur pour vous conseiller. Selon la formule, il est de 69 €, 89 € ou 99 € par mois : vous n’avez pas d’autre prestataire à gérer."),
 ("Puis-je commencer petit puis enrichir mon site ?", "Oui. Vous pouvez démarrer avec Vitrine &amp; Réservation, puis passer à Click &amp; Collect ou à l’E-commerce lorsque votre activité le demande. Le site existant est conservé et enrichi : vous ne repartez pas de zéro."),
 ("Le nom de domaine m’appartient-il ?", "Oui. Il est enregistré à votre nom ; nous nous occupons seulement de sa gestion technique. Votre site et votre adresse restent les vôtres."),
 ("Pourrai-je vraiment mettre mon site à jour seul ?", "Oui. Votre accès de gestion présente vos pages sous forme de champs simples : un horaire, un prix, une photo ou une actualité se modifient en quelques clics, sans toucher au code. Pour une évolution plus importante, nous restons disponibles."),
 ("Comment démarre le projet après ma demande ?", "Nous vous recontactons pour un premier échange sur votre commerce, vos clients et vos objectifs. Nous vous proposons ensuite la formule adaptée et un calendrier clair, puis la création commence."),
]
S9_HTML = """<section class="sec s9" data-framer-name="FAQ [clair]"><div class="wrap">
  <div class="q-grid">
    <div class="q-side rv"><span class="tag">Avant de se lancer</span><h2>Les questions qui méritent <em>une réponse claire.</em></h2><a class="ask" href="#contact">Votre question est différente ? Écrivez-nous """ + ARROW + """</a></div>
    <div class="faq rv">""" + "".join('<div class="qa%s"><button type="button" aria-expanded="%s"><span class="num">%02d</span><span class="q">%s</span><span class="pm" aria-hidden="true">+</span></button><div class="a"><div><p>%s</p></div></div></div>' % (" open" if i == 0 else "", "true" if i == 0 else "false", i + 1, q, a) for i, (q, a) in enumerate(_faq)) + """</div>
  </div>
</div></section>"""
S9_JS = r"""
window.PP_INIT = function (PP) {
  Array.prototype.forEach.call(PP.root.querySelectorAll(".qa button"), function (b) {
    b.addEventListener("click", function () {
      var qa = b.parentElement, open = !qa.classList.contains("open");
      qa.classList.toggle("open", open); b.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });
};
"""

def build_s9():
    return page("FAQ [clair]", "section « Avant de se lancer » (11)", "  Questions fréquentes en accordéon.", S9_CSS, S9_HTML, S9_JS)

# ---------------- S10 : appel à l'action ----------------
S10_CSS = r"""
  #pp .s10 { background: var(--paper); padding: 24px 0 112px; }
  #pp .cta { display: grid; grid-template-columns: .8fr 1.2fr; gap: 48px; background: var(--red); color: #fff; border-radius: 32px; padding: 64px; position: relative; overflow: hidden; }
  #pp .cta::after { content: ""; position: absolute; right: -120px; top: -120px; width: 380px; height: 380px; border-radius: 50%; background: radial-gradient(circle, rgba(255,255,255,.16), rgba(255,255,255,0) 70%); }
  #pp .brand { display: flex; flex-direction: column; justify-content: space-between; gap: 32px; }
  #pp .brand .lg { display: inline-flex; align-items: center; gap: 12px; font-size: 30px; font-weight: 900; letter-spacing: -.04em; }
  #pp .brand .lgi { width: 48px; height: 48px; border-radius: 14px; background: #fff; display: inline-flex; align-items: center; justify-content: center; box-shadow: 0 8px 20px rgba(0,0,0,.12); }
  #pp .brand .lgi img { display: block; width: auto; height: 30px; }
  #pp .brand .lg i { font-style: normal; font-family: var(--serif); font-weight: 400; }
  #pp .brand small { font-size: 12.5px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; opacity: .85; }
  #pp .cta h2 { margin: 0; color: #fff; }
  #pp .cta h2 em { color: #ffd7ca; display: inline; }
  #pp .cta p { color: rgba(255,255,255,.88); font-size: 18px; line-height: 1.6; margin: 20px 0 30px; max-width: 560px; }
  #pp .cta .btn.ghost.w:hover { background: rgba(255,255,255,.14); }
  @media (max-width: 900px) { #pp .s10 { padding: 16px 0 80px; } #pp .cta { grid-template-columns: 1fr; padding: 36px 26px; gap: 32px; } #pp .cta p { font-size: 16.5px; } }
  /* minimaliste */
  #pp .cta { background: var(--ink); border-radius: 20px; padding: 56px; }
  #pp .cta::after { content: none; }
  #pp .brand .lg { font-size: 22px; font-weight: 600; letter-spacing: -.02em; }
  #pp .brand .lg i { font-family: inherit; font-weight: 400; color: rgba(255,255,255,.6); }
  #pp .brand .lgi { width: 40px; height: 40px; border-radius: 10px; box-shadow: none; }
  #pp .brand .lgi img { height: 24px; }
  #pp .brand small { opacity: 1; color: var(--mutd); }
  #pp .cta h2 em { color: rgba(255,255,255,.55); }
  #pp .cta p { font-size: 16.5px; color: rgba(255,255,255,.72); }
  #pp .cta .btn:not(.ghost) { background: #fff; color: var(--ink); border-color: #fff; }
  @media (max-width: 900px) { #pp .cta { padding: 36px 24px; } }
"""
S10_HTML = """<section class="sec s10" data-framer-name="Contact [clair]"><div class="wrap">
  <div class="cta rv" data-framer-name="Appel [sombre]">
    <div class="brand"><span class="lg"><span class="lgi"><img src="https://framerusercontent.com/images/XeVZAwVV6fb0960Sf0EDJ61vHZM.png" alt="" width="23" height="30"></span><span>Proche <i>&amp;</i> Pro</span></span><small>Votre commerce. Votre caractère.</small></div>
    <div><h2>Votre prochain client pourrait vous découvrir <em>ici.</em></h2>
      <p>Racontez-nous ce qui fait votre différence et ce que votre site doit vous apporter. Nous vous répondrons avec une direction claire et la formule la plus adaptée.</p>
      <div class="actions"><a class="btn" href="mailto:%%CONTACT%%?subject=Mon%20projet%20de%20site">Parler de mon projet """ + ARROW + """</a><a class="btn ghost w" href="#formules">Comparer les formules</a></div>
    </div>
  </div>
</div></section>"""

def build_s10(contact):
    return page("Contact [clair]", "section « Appel à l'action » (12)", "  Bloc rouge final : parler de son projet. Adresse de contact : constante CONTACT dans build.py.", S10_CSS, S10_HTML.replace("%%CONTACT%%", contact))
