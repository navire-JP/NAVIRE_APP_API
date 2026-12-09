from base import *

IMG = lambda pid, w=1200: "https://images.unsplash.com/%s?crop=entropy&cs=srgb&fm=jpg&q=80&w=%d" % (pid, w)

# ---------------- S3 : méthode ----------------
S3_CSS = r"""
  #pp .s3 { background: var(--cream); }
  #pp .sig { display: inline-flex; align-items: center; gap: 12px; margin-top: 28px; font-size: 18px; font-weight: 700; letter-spacing: -.02em; }
  #pp .sig svg { width: 22px; height: 22px; color: var(--red); }
  #pp .sig em { color: var(--red); font-size: 1.1em; }
  #pp .m-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 56px; }
  #pp .m-card { border-radius: 26px; padding: 36px; background: var(--paper); border: 1px solid var(--line); }
  #pp .m-card.dk { background: var(--ink); color: #fff; border-color: var(--ink); }
  #pp .m-card h3 { display: flex; align-items: baseline; gap: 14px; font-size: 26px; font-weight: 800; letter-spacing: -.03em; line-height: 1.15; margin: 0; }
  #pp .m-card.dk .num { color: var(--redl); }
  #pp .m-card p.s { color: var(--mut); font-size: 15.5px; margin: 10px 0 26px; }
  #pp .m-card.dk p.s { color: var(--mutd); }
  #pp .m-card.dk ul.li li { color: rgba(255,255,255,.9); }
  #pp .m-card ul.li li { padding-bottom: 12px; border-bottom: 1px solid var(--line); }
  #pp .m-card.dk ul.li li { border-color: var(--lined); }
  #pp .m-card ul.li li:last-child { border: 0; padding-bottom: 0; }
  #pp .final { margin-top: 20px; display: grid; grid-template-columns: 1.2fr .8fr; border-radius: 28px; overflow: hidden; min-height: 340px; }
  #pp .final .ph { background: center / cover no-repeat; min-height: 280px; }
  #pp .final .tx { background: var(--ink); color: #fff; padding: 44px; display: flex; flex-direction: column; justify-content: flex-end; }
  #pp .final .tx small { font-size: 12px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--redl); }
  #pp .final .tx p { font-size: 21px; line-height: 1.45; letter-spacing: -.015em; margin: 14px 0 0; font-weight: 500; }
  @media (max-width: 900px) { #pp .m-grid, #pp .final { grid-template-columns: 1fr; } #pp .m-card, #pp .final .tx { padding: 28px; } #pp .final .tx p { font-size: 18px; } }
  /* minimaliste */
  #pp .m-card { border-radius: 18px; padding: 32px; }
  #pp .m-card h3 { font-size: 21px; gap: 12px; }
  #pp .m-card.dk .num { color: var(--mutd); }
  #pp .final { border-radius: 18px; min-height: 300px; }
  #pp .final .tx small { color: var(--mutd); }
  #pp .final .tx p { font-size: 18px; font-weight: 400; }
"""
S3_HTML = """<section class="sec s3" data-framer-name="Méthode [clair]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Notre manière de travailler</span><h2>Une méthode carrée. <em>Une réalisation qui ne ressemble qu’à vous.</em></h2>
    </div>
    <p class="intro">Nous séparons ce qui doit être fiable et efficace de ce qui doit être personnel. Les fondations techniques suivent un processus maîtrisé ; les choix éditoriaux et visuels, eux, naissent de votre commerce et de vos clients.</p>
  </div>
  <div class="m-grid">
    <article class="m-card rv"><h3><span class="num">01</span>Le cadre qui sécurise votre projet</h3><p class="s">Un processus précis pour avancer sans zone d’ombre.</p>""" + li(["Un cadre de création précis, du premier échange à la mise en ligne", "Une structure technique solide et adaptée à chaque écran", "Les réglages de performance et de sécurité", "Les fondations nécessaires à votre visibilité en ligne", "L’hébergement, le nom de domaine et les sauvegardes"], "go") + """</article>
    <article class="m-card dk rv"><h3><span class="num">02</span>Les choix qui vous distinguent</h3><p class="s">Votre identité guide chaque décision utile.</p>""" + li(["Votre histoire, vos clients et ce qui vous différencie", "La hiérarchie de vos pages et de vos appels à l’action", "Des mots justes pour expliquer votre valeur et rassurer", "Une direction visuelle fidèle à votre univers", "Des parcours adaptés à la réservation, au retrait ou à la vente"], "ok") + """</article>
  </div>
  <div class="final rv">
    <div class="ph" role="img" aria-label="Croquis de maquettes de pages web" style="background-image:url('""" + IMG("photo-1522542550221-31fd19575a2d", 1400) + """')"></div>
    <div class="tx"><small>Votre site, au final</small><p>Une présence en ligne cohérente avec votre commerce : claire pour vos clients, simple pour vous, et prête à accueillir vos prochaines demandes, réservations ou commandes.</p></div>
  </div>
</div></section>"""

def build_s3():
    return page("Méthode [clair]", "section « Notre manière de travailler » (05)", "  Le cadre (01) et les choix qui vous distinguent (02), puis « Votre site, au final ».", S3_CSS, S3_HTML)

# ---------------- S4 : chaque détail a son rôle ----------------
S4_CSS = r"""
  #pp .d-grid { display: grid; grid-template-columns: .9fr 1.1fr; gap: 56px; margin-top: 64px; align-items: start; }
  #pp .d-ph { position: sticky; top: 90px; border-radius: 26px; overflow: hidden; aspect-ratio: 4 / 5; background: center / cover no-repeat; display: flex; align-items: flex-end; }
  #pp .d-ph::before { content: ""; position: absolute; inset: 0; background: linear-gradient(0deg, rgba(10,10,10,.85) 0%, rgba(10,10,10,0) 55%); }
  #pp .d-ph p { position: relative; margin: 0; padding: 30px; font-size: 22px; line-height: 1.35; letter-spacing: -.02em; }
  #pp .d-ph p b { color: var(--redl); }
  #pp .d-list { display: grid; }
  #pp .d-it { display: grid; grid-template-columns: 56px 1fr; gap: 18px; padding: 26px 0; border-top: 1px solid var(--lined); }
  #pp .d-it:last-child { border-bottom: 1px solid var(--lined); }
  #pp .d-it .num { font-size: 30px; }
  #pp .d-it h3 { font-size: 21px; font-weight: 800; letter-spacing: -.025em; margin: 0; line-height: 1.25; }
  #pp .d-it p { color: var(--mutd); font-size: 15.5px; line-height: 1.6; margin: 8px 0 0; }
  #pp .d-it .mini { display: flex; gap: 14px; align-items: center; margin-top: 16px; }
  #pp .d-it .mini span { width: 120px; height: 76px; border-radius: 14px; background: center / cover no-repeat; flex-shrink: 0; }
  #pp .d-it .mini small { font-size: 13px; color: var(--mutd); }
  @media (max-width: 900px) { #pp .d-grid { grid-template-columns: 1fr; gap: 36px; margin-top: 44px; } #pp .d-ph { position: relative; top: 0; aspect-ratio: 4 / 3.4; } #pp .d-ph p { font-size: 18px; padding: 22px; } #pp .d-it { grid-template-columns: 44px 1fr; } }
  /* minimaliste */
  #pp .d-ph { border-radius: 18px; }
  #pp .d-ph p { font-size: 18px; }
  #pp .d-ph p b { color: #fff; font-weight: 600; }
  #pp .d-it { grid-template-columns: 40px 1fr; padding: 24px 0; }
  #pp .d-it h3 { font-size: 18px; }
  #pp .d-it .mini span { border-radius: 10px; }
"""
_d = [
 ("Votre identité se reconnaît tout de suite", "Vos spécialités, votre ton et vos visuels donnent immédiatement le sentiment d’entrer dans votre commerce."),
 ("L’action utile ne se cherche pas", "Prendre rendez-vous, commander ou demander un renseignement : chaque page propose une suite simple et visible."),
 ("La confiance se construit avec des preuves", "Vos réalisations, vos avis et vos engagements répondent aux hésitations au moment où elles apparaissent."),
 ("Tout reste simple sur téléphone", "Depuis la rue ou le canapé, vos clients consultent vos informations et passent à l’action sans multiplier les manipulations."),
 ("Votre activité gagne en lisibilité sur Google", "Des titres explicites, une structure propre et des informations locales aident les moteurs à comprendre ce que vous proposez."),
 ("Votre site suit votre rythme", "Nouvelle collection, horaires particuliers ou offre du moment : vos contenus peuvent évoluer avec votre quotidien."),
]
_items = ""
for i, (t, p) in enumerate(_d):
    extra = ""
    if i == 5:
        extra = '<div class="mini"><span style="background-image:url(\'' + IMG("photo-1639696194673-67b86204b885", 400) + '\')" role="img" aria-label="Fleuriste et ses compositions du moment"></span><small>L’offre du moment, en ligne dès aujourd’hui.</small></div>'
    _items += '<div class="d-it rv"><span class="num">%02d</span><div><h3>%s</h3><p>%s</p>%s</div></div>' % (i + 1, t, p, extra)
S4_HTML = """<section class="sec dark s4" data-framer-name="Quotidien [sombre]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Pensé pour votre quotidien</span><h2>Du premier regard à la première commande, <em>chaque détail a son rôle</em></h2></div>
    <p class="intro">Votre site doit rendre votre activité compréhensible, votre univers désirable et la prochaine action évidente. Voici comment cette intention se traduit dans chaque page.</p>
  </div>
  <div class="d-grid">
    <div class="d-ph rv" role="img" aria-label="Commerçante souriante qui accueille une cliente au comptoir" style="background-image:url('""" + IMG("photo-1556741533-6e6a62bd8b49", 1200) + """')"><p><b>Votre univers</b> ne se contente pas d’être visible. Il se reconnaît.</p></div>
    <div class="d-list">""" + _items + """</div>
  </div>
</div></section>"""

def build_s4():
    return page("Quotidien [sombre]", "section « Pensé pour votre quotidien » (06)", "  Photo + les six rôles d'un bon site de commerce (01 à 06).", S4_CSS, S4_HTML)

# ---------------- S5 : votre site reste entre vos mains ----------------
S5_CSS = r"""
  #pp .s5 { background: var(--paper); }
  #pp .a-grid { display: grid; grid-template-columns: .8fr 1.2fr; gap: 20px; margin-top: 60px; }
  #pp .a-ph { border-radius: 26px; overflow: hidden; background: center / cover no-repeat; min-height: 420px; position: relative; display: flex; align-items: flex-end; }
  #pp .a-ph::before { content: ""; position: absolute; inset: 0; background: linear-gradient(0deg, rgba(10,10,10,.82) 0%, rgba(10,10,10,0) 55%); }
  #pp .a-ph p { position: relative; color: #fff; margin: 0; padding: 28px; font-size: 20px; line-height: 1.4; letter-spacing: -.02em; }
  #pp .a-ph p b { color: #ffb59f; }
  #pp .admin { border-radius: 26px; border: 1px solid var(--line); background: var(--cream); overflow: hidden; display: flex; flex-direction: column; }
  #pp .admin .bar { display: flex; align-items: center; gap: 8px; padding: 12px 16px; background: #fff; border-bottom: 1px solid var(--line); }
  #pp .admin .bar i { width: 10px; height: 10px; border-radius: 50%; background: #e3ddd7; }
  #pp .admin .bar span { margin: 0 auto; font-size: 12.5px; color: var(--mut); background: var(--cream); border-radius: 99px; padding: 5px 14px; }
  #pp .adm { display: grid; grid-template-columns: 170px 1fr; flex: 1; }
  #pp .adm nav { border-right: 1px solid var(--line); padding: 18px 12px; display: grid; align-content: start; gap: 4px; background: #fff; }
  #pp .adm nav span { font-size: 13.5px; font-weight: 600; color: var(--mut); padding: 9px 12px; border-radius: 10px; }
  #pp .adm nav span.on { background: var(--peach); color: var(--red); }
  #pp .adm .form { padding: 26px; display: grid; gap: 16px; align-content: start; }
  #pp .adm .form small { font-size: 11.5px; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--red); }
  #pp .adm label { display: grid; gap: 7px; font-size: 13px; font-weight: 700; }
  #pp .adm .inp { background: #fff; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; font-size: 15px; font-weight: 500; color: var(--ink); display: flex; justify-content: space-between; align-items: center; gap: 10px; }
  #pp .adm .inp.focus { border-color: var(--red); box-shadow: 0 0 0 4px rgba(194,54,31,.1); }
  #pp .adm .caret { width: 2px; height: 18px; background: var(--red); animation: pp-blink 1s steps(1) infinite; }
  @keyframes pp-blink { 50% { opacity: 0; } }
  #pp .adm .save { display: flex; align-items: center; gap: 12px; margin-top: 4px; }
  #pp .adm .save .btn { padding: 12px 20px; font-size: 14px; }
  #pp .adm .save span { font-size: 13px; color: var(--good, #15803d); font-weight: 600; opacity: 0; transition: opacity .3s; }
  #pp .adm .save span.show { opacity: 1; }
  #pp .cols4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 28px; margin-top: 56px; }
  #pp .cols4 .c { border-top: 2px solid var(--ink); padding-top: 20px; }
  #pp .cols4 h3 { font-size: 18px; font-weight: 800; letter-spacing: -.02em; margin: 14px 0 0; line-height: 1.25; }
  #pp .cols4 p { color: var(--mut); font-size: 14.5px; line-height: 1.6; margin: 8px 0 0; }
  #pp .a-foot { display: flex; justify-content: space-between; align-items: center; gap: 24px; margin-top: 56px; padding-top: 32px; border-top: 1px solid var(--line); flex-wrap: wrap; }
  #pp .a-foot p { margin: 0; color: var(--mut); font-size: 15px; max-width: 520px; text-align: right; }
  #pp .a-foot p b { color: var(--ink); }
  @media (max-width: 1000px) { #pp .a-grid { grid-template-columns: 1fr; } #pp .a-ph { min-height: 300px; } #pp .cols4 { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 600px) { #pp .adm { grid-template-columns: 1fr; } #pp .adm nav { display: flex; overflow-x: auto; border-right: 0; border-bottom: 1px solid var(--line); } #pp .adm nav span { white-space: nowrap; } #pp .cols4 { grid-template-columns: 1fr; } #pp .a-foot p { text-align: left; } }
  /* minimaliste */
  #pp .a-ph, #pp .admin { border-radius: 18px; }
  #pp .a-ph p { font-size: 18px; }
  #pp .a-ph p b { color: #fff; font-weight: 600; }
  #pp .admin .bar i { background: #e5e5e5; }
  #pp .admin .bar span { background: #f5f5f4; }
  #pp .adm nav span { font-weight: 500; }
  #pp .adm nav span.on { background: #f5f5f4; color: var(--ink); }
  #pp .adm .form small { color: var(--mut); }
  #pp .adm label { font-weight: 500; }
  #pp .adm .inp { border-radius: 10px; }
  #pp .adm .inp.focus { border-color: var(--ink); box-shadow: none; }
  #pp .adm .caret { background: var(--ink); }
  #pp .cols4 .c { border-top-width: 1px; border-color: var(--line); }
"""
_c4 = [("Un espace qui va à l’essentiel", "Vos pages et vos contenus sont organisés selon votre site, pas dans un tableau de bord interminable."),
       ("Vos accès restent personnels", "Votre interface est protégée et vos modifications passent par une connexion sécurisée."),
       ("Des champs plutôt que du code", "Vous modifiez le contenu présenté, vous vérifiez, puis vous enregistrez."),
       ("Une autonomie utile au quotidien", "Un horaire exceptionnel, un nouveau prix ou une actualité : vous pouvez les actualiser vous-même.")]
S5_HTML = """<section class="sec s5" data-framer-name="Gestion [clair]"><div class="wrap">
  <div class="head2 rv">
    <div><span class="tag">Votre site reste entre vos mains</span><h2>Changez une info, un prix ou une photo. <em>Sans dépendre de nous.</em></h2></div>
    <p class="intro">Votre formule comprend un accès de gestion conçu pour les tâches réelles d’un commerce. Les réglages complexes restent de notre côté ; les contenus du quotidien restent à votre portée.</p>
  </div>
  <div class="a-grid">
    <div class="a-ph rv" role="img" aria-label="Boulanger qui enfourne ses pains" style="background-image:url('""" + IMG("photo-1560427183-4efd29c38997", 1000) + """')"><p><b>Votre commerce évolue.</b> Votre site peut suivre immédiatement.</p></div>
    <div class="admin rv">
      <div class="bar"><i></i><i></i><i></i><span>votre-enseigne.fr/admin</span></div>
      <div class="adm">
        <nav><span class="on">Accueil</span><span>Prestations</span><span>Offres</span><span>Photos</span><span>Contact</span></nav>
        <div class="form">
          <small>Page en cours : Accueil</small>
          <label>Titre de la page<div class="inp">Le caractère du quartier, à portée de clic</div></label>
          <label>Mise en avant<div class="inp focus"><span id="pp-type">L’offre du moment, directement en ligne</span><i class="caret"></i></div></label>
          <div class="save"><button type="button" class="btn red" id="pp-save">Mettre à jour</button><span id="pp-ok">✓ Modifications en ligne</span></div>
        </div>
      </div>
    </div>
  </div>
  <div class="cols4">""" + "".join('<div class="c rv"><span class="num">%02d</span><h3>%s</h3><p>%s</p></div>' % (i + 1, t, p) for i, (t, p) in enumerate(_c4)) + """</div>
  <div class="a-foot rv"><a class="btn" href="#formules">Choisir ma formule """ + ARROW + """</a><p><b>L’accès de gestion est compris dans chaque formule.</b> Le suivi du site démarre à 69 € / mois.</p></div>
</div></section>"""
S5_JS = r"""
window.PP_INIT = function () {
  var b = document.getElementById("pp-save"), ok = document.getElementById("pp-ok");
  b.addEventListener("click", function () { ok.classList.add("show"); setTimeout(function () { ok.classList.remove("show"); }, 2200); });
};
"""

def build_s5():
    return page("Gestion [clair]", "section « Votre site reste entre vos mains » (07)", "  L'accès de gestion : photo, maquette d'interface d'administration, quatre engagements.", S5_CSS, S5_HTML, S5_JS)
