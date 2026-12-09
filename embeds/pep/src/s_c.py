from base import *
IMG = lambda pid, w=1200: "https://images.unsplash.com/%s?crop=entropy&cs=srgb&fm=jpg&q=80&w=%d" % (pid, w)

# ---------------- S6 : formules ----------------
S6_CSS = r"""
  #pp .s6 { background: var(--peach); }
  #pp .s6 .tag { background: #fff; }
  #pp .plans { display: grid; gap: 16px; margin-top: 60px; }
  #pp .plan { display: grid; grid-template-columns: 1fr 260px 1.15fr; gap: 40px; align-items: center; background: #fff; border-radius: 28px; padding: 36px 40px; border: 1px solid rgba(194,54,31,.08); transition: transform .25s, box-shadow .25s; }
  #pp .plan:hover { transform: translateY(-3px); box-shadow: 0 24px 50px rgba(120,40,20,.1); }
  #pp .plan.dk { background: var(--ink); color: #fff; border-color: var(--ink); }
  #pp .plan .k { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--red); }
  #pp .plan.dk .k { color: var(--redl); }
  #pp .plan h3 { font-size: 30px; font-weight: 900; letter-spacing: -.04em; margin: 10px 0 0; line-height: 1.05; }
  #pp .plan p.p { color: var(--mut); font-size: 15px; line-height: 1.6; margin: 12px 0 0; }
  #pp .plan.dk p.p { color: var(--mutd); }
  #pp .pr small { display: block; font-size: 11.5px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--mut); }
  #pp .plan.dk .pr small { color: var(--mutd); }
  #pp .pr b { display: block; font-size: 52px; font-weight: 900; letter-spacing: -.05em; line-height: 1.05; font-variant-numeric: tabular-nums; margin-top: 4px; white-space: nowrap; }
  #pp .pr .m { display: inline-block; margin-top: 10px; padding: 7px 13px; border-radius: 99px; background: var(--red); color: #fff; font-size: 13.5px; font-weight: 700; }
  #pp .pr .btn { margin-top: 22px; width: 100%; white-space: normal; text-align: center; font-size: 14px; padding: 14px 18px; }
  #pp .plan ul.li { gap: 11px; }
  #pp .plan ul.li li { font-size: 14.5px; }
  #pp .plan.dk ul.li li { color: rgba(255,255,255,.9); }
  #pp .notes { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 28px; }
  #pp .note { display: flex; gap: 14px; align-items: flex-start; font-size: 14.5px; line-height: 1.55; color: #5b4c45; background: rgba(255,255,255,.55); border-radius: 18px; padding: 18px 20px; }
  #pp .note b { color: var(--ink); }
  #pp .note svg { width: 22px; height: 22px; flex-shrink: 0; color: var(--red); margin-top: 1px; }
  @media (max-width: 1000px) { #pp .plan { grid-template-columns: 1fr; gap: 24px; padding: 30px 26px; } #pp .notes { grid-template-columns: 1fr; } }
  /* minimaliste */
  #pp .s6 { background: #fff; }
  #pp .plan { border-radius: 18px; border-color: var(--line); padding: 32px 36px; }
  #pp .plan:hover { transform: none; box-shadow: none; }
  #pp .plan .k { color: var(--mut); }
  #pp .plan.dk .k { color: var(--mutd); }
  #pp .plan h3 { font-size: 22px; }
  #pp .pr b { font-size: 40px; font-weight: 600; letter-spacing: -.03em; }
  #pp .pr .m { padding: 0; margin-top: 4px; background: none; color: var(--mut); font-size: 14px; font-weight: 400; border-radius: 0; }
  #pp .plan.dk .pr .m { color: var(--mutd); }
  #pp .note { background: #fff; border: 1px solid var(--line); border-radius: 14px; color: var(--mut); }
  #pp .note svg { color: var(--ink); width: 20px; height: 20px; }
"""
_plans = [
 ("", "Pour présenter et réserver", "Vitrine &amp; Réservation", "Pour transformer une recherche locale en visite, appel ou réservation, sans complexité.", "450 €", "ensuite 69 € / mois",
  ["Un site vitrine à votre image", "Un parcours de réservation intégré", "Contact et demandes de devis", "Un espace de gestion autonome", "Expérience mobile et socle pour le référencement", "Hébergement, maintenance et sauvegardes"], "Démarrer avec Vitrine &amp; Réservation", ""),
 ("", "Pour commander et retirer", "Click &amp; Collect", "Vos clients commandent à leur rythme et récupèrent leurs produits directement en boutique.", "750 €", "ensuite 89 € / mois",
  ["Tout le contenu de Vitrine &amp; Réservation", "Un catalogue clair et facile à faire évoluer", "Commande et règlement en ligne", "Un parcours de retrait en boutique", "Le suivi des commandes centralisé", "Les e-mails clients automatisés"], "Démarrer avec Click &amp; Collect", ""),
 ("dk", "Pour développer vos ventes", "E-commerce", "Une boutique complète pour élargir votre clientèle au-delà de votre quartier.", "1 650 €", "ensuite 99 € / mois",
  ["Une boutique en ligne à votre image", "Le règlement en ligne sécurisé", "Les parcours de livraison et de retrait", "La gestion des produits et des stocks", "Les espaces clients", "Les e-mails de suivi de commande"], "Démarrer avec E-commerce", "red"),
]
_ph = ""
for cls, k, n, p, price, m, feats, cta, btn in _plans:
    _ph += '<article class="plan %s rv"><div><div class="k">%s</div><h3>%s</h3><p class="p">%s</p></div><div class="pr"><small>Création</small><b>%s</b><span class="m">%s</span><a class="btn %s" href="#contact">%s</a></div>%s</article>' % (cls, k, n, p, price, m, btn, cta, li(feats, "ok"))
SHIELD = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/></svg>'
CHECKC = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8 12.3l2.6 2.6L16 9.5"/></svg>'
S6_HTML = """<section class="sec s6" data-framer-name="Formules [clair]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Des formules lisibles</span><h2>Choisissez ce dont votre commerce a besoin <em>aujourd’hui.</em></h2></div>
    <p class="intro">Chaque formule distingue clairement la création du suivi mensuel. Vous choisissez le niveau de service utile à votre activité, avec la possibilité de faire évoluer votre site plus tard.</p>
  </div>
  <div class="plans">""" + _ph + """</div>
  <div class="notes rv">
    <div class="note">""" + SHIELD + """<span><b>Votre adresse en ligne vous appartient.</b> Le nom de domaine reste enregistré à votre nom ; nous en assurons la gestion technique.</span></div>
    <div class="note">""" + CHECKC + """<span><b>Le cadre est connu avant de commencer.</b> Le coût de création, la mensualité et les services inclus sont présentés distinctement.</span></div>
  </div>
</div></section>"""

def build_s6():
    return page("Formules [clair]", "section « Des formules lisibles » (08)", "  Les trois formules : Vitrine & Réservation (450 € + 69 €/mois), Click & Collect (750 € + 89 €/mois),\n  E-commerce (1 650 € + 99 €/mois). Mêmes données que GET /pep/offers.", S6_CSS, S6_HTML)

# ---------------- S7 : suivi compris ----------------
S7_CSS = r"""
  #pp .s7 { background: var(--paper); }
  #pp .f-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 60px; }
  #pp .f-ph { border-radius: 26px; background: center / cover no-repeat; min-height: 440px; position: relative; overflow: hidden; display: flex; align-items: flex-end; }
  #pp .f-ph::before { content: ""; position: absolute; inset: 0; background: linear-gradient(0deg, rgba(10,10,10,.78) 0%, rgba(10,10,10,0) 50%); }
  #pp .f-ph p { position: relative; color: #fff; margin: 0; padding: 28px; font-size: 19px; line-height: 1.4; letter-spacing: -.015em; }
  #pp .sub { border-radius: 26px; border: 1px solid var(--line); background: var(--cream); padding: 34px; display: flex; flex-direction: column; }
  #pp .sub small { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--red); }
  #pp .rows { margin: 18px 0 0; }
  #pp .row { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 15px 0; border-bottom: 1px solid var(--line); font-size: 15.5px; font-weight: 600; }
  #pp .row span:last-child { display: inline-flex; align-items: center; gap: 8px; font-size: 13.5px; color: var(--red); font-weight: 700; }
  #pp .row .ic { width: 20px; height: 20px; }
  #pp .tot { margin-top: 22px; display: flex; justify-content: space-between; align-items: center; gap: 12px; background: var(--ink); color: #fff; border-radius: 18px; padding: 18px 22px; font-weight: 700; }
  #pp .tot b { font-size: 24px; font-weight: 900; letter-spacing: -.03em; color: var(--redl); white-space: nowrap; }
  #pp .sub p { color: var(--mut); font-size: 14px; line-height: 1.6; margin: 16px 0 0; }
  #pp .cols4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-top: 20px; }
  #pp .cols4 .c { border: 1px solid var(--line); border-radius: 22px; padding: 26px; }
  #pp .cols4 .top { display: flex; justify-content: space-between; align-items: center; }
  #pp .cols4 .ico { width: 44px; height: 44px; border-radius: 14px; background: var(--peach); color: var(--red); display: flex; align-items: center; justify-content: center; }
  #pp .cols4 .ico svg { width: 22px; height: 22px; }
  #pp .cols4 h3 { font-size: 18px; font-weight: 800; letter-spacing: -.02em; margin: 20px 0 0; line-height: 1.25; }
  #pp .cols4 p { color: var(--mut); font-size: 14.5px; line-height: 1.6; margin: 8px 0 0; }
  @media (max-width: 1000px) { #pp .f-grid { grid-template-columns: 1fr; } #pp .f-ph { min-height: 300px; } #pp .cols4 { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 600px) { #pp .cols4 { grid-template-columns: 1fr; } #pp .sub { padding: 26px; } }
  /* minimaliste */
  #pp .f-ph, #pp .sub { border-radius: 18px; }
  #pp .sub small { color: var(--mut); }
  #pp .row { font-weight: 500; }
  #pp .row span:last-child { color: var(--mut); font-weight: 500; }
  #pp .tot { border-radius: 12px; font-weight: 500; }
  #pp .tot b { font-size: 20px; font-weight: 600; color: #fff; }
  #pp .cols4 .c { border-radius: 16px; }
  #pp .cols4 .ico { width: auto; height: auto; background: none; color: var(--ink); border-radius: 0; }
  #pp .cols4 .ico svg { width: 20px; height: 20px; }
"""
_ico = {
 "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
 "bolt": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
 "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.3-8 9-4.6-.7-8-4.5-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
 "chat": '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-4.9A8 8 0 1 1 21 12z"/>',
}
def ic(k): return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + _ico[k] + "</svg>"
_rows = [("Nom de domaine", "Inclus"), ("Hébergement web", "Inclus"), ("Suivi technique et protection", "Incluses"), ("Copies de sécurité", "Incluses"), ("Conseil et accompagnement", "Inclus")]
_c = [("globe", "Une adresse toujours accessible", "L’hébergement et le nom de domaine sont suivis pour que vos clients puissent vous trouver à tout moment."),
      ("bolt", "Une expérience fluide", "Nous surveillons la bonne tenue technique du site et la rapidité de son affichage sur les différents écrans."),
      ("shield", "Un suivi sans angle mort", "Mises à jour, protection et copies de sécurité sont intégrées au fonctionnement de votre abonnement."),
      ("chat", "Un relais quand il le faut", "Pour une évolution qui dépasse la gestion quotidienne, vous avez un interlocuteur pour vous guider.")]
S7_HTML = """<section class="sec s7" data-framer-name="Suivi [clair]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Le suivi est déjà compris</span><h2>Vous vous occupez de vos clients. <em>Nous veillons sur votre site.</em></h2></div>
    <p class="intro">Votre mensualité ne sert pas seulement à conserver une page en ligne. Elle réunit les services techniques qui protègent votre site, le maintiennent à jour et vous évitent de gérer plusieurs prestataires.</p>
  </div>
  <div class="f-grid">
    <div class="f-ph rv" role="img" aria-label="Commerçante qui consulte son site sur un ordinateur portable" style="background-image:url('""" + IMG("photo-1485217988980-11786ced9454", 1200) + """')"><p>Le bon fonctionnement de votre site fait partie de la formule.</p></div>
    <div class="sub rv"><small>Dans votre abonnement</small>
      <div class="rows">""" + "".join('<div class="row"><span>%s</span><span><span class="ic ok">%s</span>%s</span></div>' % (a, ICONS["ok"], b) for a, b in _rows) + """</div>
      <div class="tot"><span>Votre mensualité</span><b>dès 69 €</b></div>
      <p>Le montant suit votre formule : 69 €, 89 € ou 99 € par mois. Votre site et votre nom de domaine restent les vôtres.</p>
    </div>
  </div>
  <div class="cols4">""" + "".join('<div class="c rv"><div class="top"><span class="ico">%s</span><span class="num">%02d</span></div><h3>%s</h3><p>%s</p></div>' % (ic(k), i + 1, t, p) for i, (k, t, p) in enumerate(_c)) + """</div>
</div></section>"""

def build_s7():
    return page("Suivi [clair]", "section « Le suivi est déjà compris » (09)", "  Ce que comprend l'abonnement mensuel, et les quatre engagements de suivi.", S7_CSS, S7_HTML)
