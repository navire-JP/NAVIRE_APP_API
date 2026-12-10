from base import *

# ---------------- Pages juridiques : mentions légales, CGU, CGV ----------------
# Une page Framer par document (/mentions-legales, /cgu, /cgv), chacune avec un seul Embed.
# Les informations d'identité de l'entreprise sont réunies dans ENTITY : une valeur entre crochets
# s'affiche surlignée en jaune sur le site, pour repérer ce qui reste à compléter.

UPDATED = "10 décembre 2026"

ENTITY = {
    "name": "[Dénomination sociale ou nom de l’entrepreneur]",
    "form": "[Forme juridique : SAS, SARL, entreprise individuelle…]",
    "capital": "[Capital social, le cas échéant]",
    "address": "[Adresse du siège]",
    "siren": "[SIREN et ville d’immatriculation au RCS]",
    "vat": "[N° de TVA intracommunautaire, ou « TVA non applicable, article 293 B du CGI »]",
    "director": "[Nom du directeur de la publication]",
    "phone": "[Numéro de téléphone]",
    "court": "[ville du siège]",
    "mediator": "[Nom, adresse postale et site internet du médiateur de la consommation]",
    "site": "procheetpro.fr",
}

DOCS = [("mentions", "Mentions légales", "/mentions-legales"), ("cgu", "CGU", "/cgu"), ("cgv", "CGV", "/cgv")]


def v(key, contact=""):
    """Valeur d'ENTITY ; les champs à compléter (entre crochets) sont surlignés."""
    val = contact if key == "email" else ENTITY[key]
    return '<span class="ph">%s</span>' % val if val.startswith("[") else val


LEGAL_CSS = r"""
  #pp .lg { background: var(--paper); padding: 150px 0 112px; }
  #pp .lg-head { display: grid; grid-template-columns: 1.15fr .85fr; gap: 56px; align-items: end; }
  #pp .lg h1 { font-size: clamp(32px, 3.6vw, 48px); font-weight: 600; letter-spacing: -.03em; line-height: 1.1; margin: 12px 0 0; }
  #pp .lg-head .intro { margin: 0; }
  #pp .lg-meta { margin-top: 14px; color: var(--mut); font-size: 13.5px; }
  #pp .lg-tabs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 36px; padding-bottom: 36px; border-bottom: 1px solid var(--line); }
  #pp .lg-tabs a { display: inline-flex; align-items: center; height: 38px; padding: 0 16px; border-radius: 999px; border: 1px solid rgba(10,10,10,.14); font-size: 14px; font-weight: 500; text-decoration: none; color: var(--ink); transition: background .15s; }
  #pp .lg-tabs a:hover { background: rgba(10,10,10,.05); }
  #pp .lg-tabs a[aria-current="page"] { background: var(--ink); border-color: var(--ink); color: #fff; }
  #pp .ess { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 36px; }
  #pp .ess div { background: #f5f5f4; border-radius: 14px; padding: 20px 22px; }
  #pp .ess b { display: block; font-size: 15px; font-weight: 600; letter-spacing: -.01em; }
  #pp .ess p { margin: 8px 0 0; color: var(--mut); font-size: 14px; line-height: 1.55; }
  #pp .lg-grid { display: grid; grid-template-columns: 260px 1fr; gap: 64px; margin-top: 48px; align-items: start; }
  #pp .toc p { margin: 0 0 12px; color: var(--mut); font-size: 13px; font-weight: 500; }
  #pp .toc ol { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; counter-reset: toc; }
  #pp .toc a { display: grid; grid-template-columns: 28px 1fr; padding: 7px 0; font-size: 14px; line-height: 1.4; text-decoration: none; color: #3a3a3a; }
  #pp .toc a:hover { color: var(--red); }
  #pp .toc a span { color: var(--mut); font-variant-numeric: tabular-nums; }
  #pp .doc { max-width: 760px; }
  #pp .art { padding: 30px 0; border-top: 1px solid var(--line); scroll-margin-top: 96px; }
  #pp .art:first-child { border-top: 0; padding-top: 0; }
  #pp .art h2 { font-size: 21px; font-weight: 600; letter-spacing: -.015em; line-height: 1.3; margin: 0; max-width: none; }
  #pp .art h2 span { color: var(--mut); font-weight: 500; margin-right: 10px; font-variant-numeric: tabular-nums; }
  #pp .art h3 { font-size: 16px; margin: 22px 0 0; letter-spacing: -.01em; }
  #pp .art p, #pp .art li { color: #3a3a3a; font-size: 15.5px; line-height: 1.7; }
  #pp .art p { margin: 12px 0 0; }
  #pp .art ul { margin: 12px 0 0; padding-left: 20px; display: grid; gap: 6px; }
  #pp .art a { color: var(--ink); text-decoration: underline; text-underline-offset: 3px; text-decoration-color: rgba(10,10,10,.3); }
  #pp .art a:hover { text-decoration-color: var(--ink); }
  #pp .art strong { color: var(--ink); font-weight: 600; }
  #pp .art .box { margin-top: 16px; background: #f5f5f4; border-radius: 14px; padding: 18px 22px; }
  #pp .art .box p:first-child { margin-top: 0; }
  #pp dl { display: grid; grid-template-columns: 220px 1fr; gap: 10px 24px; margin: 16px 0 0; font-size: 15.5px; line-height: 1.6; }
  #pp dt { color: var(--mut); }
  #pp dd { margin: 0; color: var(--ink); }
  #pp .ph { background: #fff1b8; color: #6b4e00; border-radius: 4px; padding: 1px 5px; box-decoration-break: clone; -webkit-box-decoration-break: clone; }
  @media (max-width: 1000px) {
    #pp .ess { grid-template-columns: 1fr 1fr; }
    #pp .lg-grid { grid-template-columns: 1fr; gap: 36px; }
    #pp .toc { border: 1px solid var(--line); border-radius: 14px; padding: 18px 20px; }
  }
  @media (max-width: 900px) {
    #pp .lg { padding: 120px 0 80px; }
    #pp .lg-head { grid-template-columns: 1fr; gap: 20px; }
  }
  @media (max-width: 560px) {
    #pp .lg { padding: 104px 0 72px; }
    #pp .ess { grid-template-columns: 1fr; }
    #pp dl { grid-template-columns: 1fr; gap: 2px; }
    #pp dd { margin-bottom: 10px; }
    #pp .art p, #pp .art li { font-size: 15px; }
  }
"""


def legal_page(key, title, kicker, intro, arts, essentials=None):
    tabs = "".join('<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if k == key else "", label) for k, label, href in DOCS)
    ess = ""
    if essentials:
        ess = '<div class="ess">' + "".join("<div><b>%s</b><p>%s</p></div>" % e for e in essentials) + "</div>"
    toc = "".join('<li><a href="#pp-%s-%d"><span>%d</span>%s</a></li>' % (key, i + 1, i + 1, t) for i, (t, _) in enumerate(arts))
    body = "".join('<article class="art" id="pp-%s-%d"><h2><span>%d</span>%s</h2>%s</article>' % (key, i + 1, i + 1, t, b) for i, (t, b) in enumerate(arts))
    return """<section class="lg" data-framer-name="%s [clair]"><div class="wrap">
  <div class="lg-head">
    <div><span class="tag">%s</span><h1>%s</h1><p class="lg-meta">Dernière mise à jour : %s</p></div>
    <p class="intro">%s</p>
  </div>
  <nav class="lg-tabs" aria-label="Documents juridiques">%s</nav>
  %s
  <div class="lg-grid">
    <nav class="toc" aria-label="Sommaire"><p>Sommaire</p><ol>%s</ol></nav>
    <div class="doc">%s</div>
  </div>
</div></section>""" % (title, kicker, title, UPDATED, intro, tabs, ess, toc, body)


# ---------------- Mentions légales ----------------
def _mentions(contact):
    e = lambda k: v(k, contact)
    return [
        ("Éditeur du site", """<p>Le site <strong>%s</strong> est édité par :</p>
<dl><dt>Dénomination</dt><dd>%s</dd><dt>Forme juridique</dt><dd>%s</dd><dt>Capital</dt><dd>%s</dd>
<dt>Siège</dt><dd>%s</dd><dt>Immatriculation</dt><dd>%s</dd><dt>TVA</dt><dd>%s</dd>
<dt>E-mail</dt><dd><a href="mailto:%s">%s</a></dd><dt>Téléphone</dt><dd>%s</dd></dl>
<p>Proche &amp; Pro est le nom commercial sous lequel l’éditeur conçoit et entretient des sites internet pour les commerces et artisans.</p>"""
         % (e("site"), e("name"), e("form"), e("capital"), e("address"), e("siren"), e("vat"), contact, contact, e("phone"))),
        ("Directeur de la publication", "<p>Le directeur de la publication est %s, joignable à l’adresse <a href=\"mailto:%s\">%s</a>.</p>" % (e("director"), contact, contact)),
        ("Hébergement", """<p>Le site est hébergé par <strong>Framer B.V.</strong>, Rozengracht 207B, 1016 LZ Amsterdam, Pays-Bas (<a href="https://www.framer.com" target="_blank" rel="noopener">framer.com</a>).</p>
<p>Certaines ressources du site (images, informations sur les formules) sont servies par l’interface technique de l’éditeur, hébergée par son prestataire d’infrastructure.</p>"""),
        ("Propriété intellectuelle", """<p>L’ensemble des éléments du site (textes, mise en page, logo Proche &amp; Pro, illustrations, code) est protégé par le droit de la propriété intellectuelle. Ils appartiennent à l’éditeur ou sont utilisés avec l’autorisation de leurs titulaires.</p>
<p>Toute reproduction, représentation ou adaptation, totale ou partielle, sans autorisation écrite préalable est interdite. Les photographies d’illustration proviennent de banques d’images sous licence.</p>
<p>Les sites réalisés pour nos clients et présentés en exemple restent la propriété de leurs titulaires respectifs.</p>"""),
        ("Données personnelles", """<p>L’éditeur traite des données personnelles lorsque vous le contactez, demandez un devis ou devenez client. Il agit en tant que responsable de traitement, dans le respect du règlement (UE) 2016/679 (RGPD) et de la loi « Informatique et Libertés ».</p>
<h3>Données et finalités</h3>
<ul><li><strong>Demandes de contact et de devis</strong> : nom, nom du commerce, e-mail, téléphone, contenu du message. Base légale : mesures précontractuelles prises à votre demande.</li>
<li><strong>Gestion des clients</strong> : coordonnées, contenus fournis pour le site, factures, échanges. Base légale : exécution du contrat et obligations comptables.</li>
<li><strong>Accès à l’espace client</strong> : identifiant, données de connexion. Base légale : exécution du contrat.</li></ul>
<h3>Durées de conservation</h3>
<ul><li>Prospects : 3 ans à compter du dernier échange.</li><li>Clients : pendant la relation contractuelle, puis 5 ans (prescription) ; pièces comptables : 10 ans.</li></ul>
<h3>Destinataires</h3>
<p>Les données sont destinées à l’éditeur et à ses prestataires techniques (hébergement, messagerie, paiement), dans la limite de leurs missions. Elles ne sont jamais vendues. Lorsqu’un prestataire est situé hors de l’Union européenne, le transfert est encadré par les garanties prévues par le RGPD.</p>
<h3>Vos droits</h3>
<p>Vous disposez d’un droit d’accès, de rectification, d’effacement, de limitation, d’opposition et de portabilité, ainsi que du droit de définir des directives relatives au sort de vos données après votre décès. Pour les exercer : <a href="mailto:%s">%s</a>. Vous pouvez aussi introduire une réclamation auprès de la CNIL (<a href="https://www.cnil.fr" target="_blank" rel="noopener">cnil.fr</a>).</p>""" % (contact, contact)),
        ("Cookies et mesure d’audience", """<p>Lors de votre première visite, un panneau vous permet d’accepter, de refuser ou de choisir par catégorie les cookies et traceurs non essentiels. Refuser est aussi simple qu’accepter, et rien n’est déposé avant votre choix.</p>
<ul><li><strong>Nécessaires</strong> (toujours actifs) : mémorisation de votre choix, sécurité, fonctionnement de l’espace client. Ils ne nécessitent pas de consentement.</li>
<li><strong>Statistiques</strong> : mesure d’audience (par exemple Google Analytics), uniquement avec votre accord.</li>
<li><strong>Marketing</strong> : mesure de l’efficacité de nos publicités et annonces adaptées à vos centres d’intérêt (par exemple Meta), uniquement avec votre accord.</li></ul>
<p>Votre choix est conservé 6 mois, puis vous est redemandé. Vous pouvez le modifier à tout moment via le lien « Gestion des cookies » en bas de chaque page, ou ici : <a href="#cookies">modifier mes choix</a>. Le retrait de votre consentement supprime les cookies de mesure concernés.</p>
<p>La mesure d’audience fournie par l’hébergeur est réalisée sans cookie. Les polices de caractères sont chargées depuis Google Fonts : votre adresse IP est alors transmise à Google pour l’affichage.</p>"""),
        ("Liens", "<p>Le site peut contenir des liens vers d’autres sites, notamment ceux de nos clients. L’éditeur n’exerce aucun contrôle sur ces sites et décline toute responsabilité quant à leur contenu.</p>"),
        ("Conditions applicables", "<p>L’utilisation du site est régie par les <a href=\"/cgu\">conditions générales d’utilisation</a>. Les prestations de création et de suivi sont régies par les <a href=\"/cgv\">conditions générales de vente</a>.</p>"),
    ]


# ---------------- CGU ----------------
def _cgu(contact):
    return [
        ("Objet", """<p>Les présentes conditions générales d’utilisation (« CGU ») encadrent l’accès et l’utilisation du site %s et de l’espace client Proche &amp; Pro, édités par %s (« Proche &amp; Pro », « nous »).</p>
<p>Elles ne régissent pas les prestations de création et de suivi de sites, qui relèvent des <a href="/cgv">conditions générales de vente</a>.</p>""" % (v("site"), v("name"))),
        ("Acceptation", "<p>En naviguant sur le site ou en utilisant l’espace client, vous acceptez les CGU en vigueur. Si vous ne les acceptez pas, nous vous invitons à ne pas utiliser le site.</p>"),
        ("Accès au site", """<p>Le site est accessible gratuitement à toute personne disposant d’un accès à internet. Les frais de connexion et d’équipement restent à votre charge.</p>
<p>Nous nous efforçons de maintenir le site accessible en permanence, sans obligation de résultat. L’accès peut être suspendu, notamment pour maintenance ou en cas de force majeure, sans que cela ouvre droit à une indemnité.</p>"""),
        ("Espace client", """<p>L’espace client est réservé aux clients ayant souscrit une formule. Il leur permet de suivre leur projet et de mettre à jour les contenus de leur site (textes, horaires, prix, photos, actualités, catalogue selon la formule).</p>
<ul><li>Vos identifiants sont personnels et confidentiels. Vous êtes responsable de leur conservation et des actions réalisées avec eux.</li>
<li>En cas de perte ou d’utilisation non autorisée, prévenez-nous sans délai à <a href="mailto:%s">%s</a>.</li>
<li>Vous pouvez donner accès à des collaborateurs ; vous restez responsable de leur utilisation de l’espace.</li></ul>""" % (contact, contact)),
        ("Contenus publiés par le client", """<p>Vous êtes seul responsable des contenus que vous publiez sur votre site depuis l’espace client (textes, images, prix, informations légales de votre commerce). Vous garantissez qu’ils sont exacts, licites et que vous détenez les droits nécessaires, notamment sur les photographies.</p>
<p>Sont notamment interdits les contenus illicites, trompeurs, diffamatoires, contrefaisants ou portant atteinte aux droits de tiers. Nous pouvons retirer ou rendre inaccessible un contenu manifestement illicite qui nous est signalé, et suspendre l’accès concerné, après vous en avoir informé lorsque c’est possible.</p>"""),
        ("Comportement attendu", """<p>Vous vous engagez à ne pas :</p>
<ul><li>tenter d’accéder sans autorisation à l’espace d’un autre client ou aux systèmes de Proche &amp; Pro ;</li>
<li>perturber le fonctionnement du site (surcharge, code malveillant, extraction automatisée massive) ;</li>
<li>utiliser le site à des fins contraires à la loi ou à l’ordre public.</li></ul>"""),
        ("Propriété intellectuelle", "<p>Le site, sa structure, ses textes, son logo et ses éléments graphiques sont protégés. Toute reproduction ou réutilisation sans autorisation écrite est interdite. Les droits sur le site réalisé pour un client sont régis par les <a href=\"/cgv\">CGV</a>.</p>"),
        ("Responsabilité", """<p>Les informations présentées sur le site (formules, prix de départ, exemples) sont fournies à titre indicatif ; seul le devis accepté engage les parties.</p>
<p>Nous ne saurions être tenus responsables des dommages résultant d’une utilisation du site non conforme aux CGU, d’une indisponibilité temporaire, ou du contenu de sites tiers accessibles par lien.</p>"""),
        ("Données personnelles", "<p>Les traitements de données réalisés via le site et l’espace client sont décrits dans les <a href=\"/mentions-legales\">mentions légales</a>, rubrique « Données personnelles ».</p>"),
        ("Modification des CGU", "<p>Nous pouvons faire évoluer les CGU, notamment pour suivre les évolutions du site ou de la réglementation. La version applicable est celle en ligne au moment de votre visite ; les clients sont informés par e-mail de toute modification importante.</p>"),
        ("Droit applicable", "<p>Les CGU sont soumises au droit français. En cas de difficulté, nous vous invitons à nous écrire en priorité à <a href=\"mailto:%s\">%s</a> afin de trouver une solution amiable. À défaut, les tribunaux français sont compétents, dans les conditions prévues par la loi.</p>" % (contact, contact)),
    ]


# ---------------- CGV ----------------
CGV_ESSENTIALS = [
    ("Un devis avant tout", "Chaque création fait l’objet d’un devis personnalisé. Le projet démarre quand vous l’acceptez."),
    ("3 tours de modifications", "Le prix de création comprend trois tours de modifications sur les versions que nous vous livrons."),
    ("14 jours pour répondre", "Sans demande de modification sous 14 jours après une livraison, la version est considérée comme validée."),
    ("Un abonnement pour le suivi", "Après la mise en ligne, l’abonnement couvre domaine, hébergement, maintenance et accompagnement."),
]


def _cgv(contact):
    return [
        ("Objet et champ d’application", """<p>Les présentes conditions générales de vente (« CGV ») s’appliquent aux prestations de création de sites internet et de suivi (abonnement) proposées sous le nom Proche &amp; Pro par %s (le « Prestataire ») à ses clients (le « Client »).</p>
<p>Elles s’appliquent à toute commande, à l’exclusion de toutes autres conditions, sauf dérogation écrite figurant au devis. En cas de contradiction, le devis accepté prévaut sur les CGV. Elles sont accessibles à tout moment sur le site et communiquées avec chaque devis.</p>""" % v("name")),
        ("Les prestations", """<p>Le Prestataire propose :</p>
<ul><li><strong>la création d’un site internet</strong>, selon l’une des formules présentées sur le site (Vitrine &amp; Réservation, Click &amp; Collect, E-commerce) ou selon un périmètre sur mesure ;</li>
<li><strong>un abonnement mensuel de suivi</strong>, qui comprend selon la formule : le nom de domaine, l’hébergement, les mises à jour et la protection technique, les copies de sécurité, l’accès à l’espace de gestion et un interlocuteur pour conseiller le Client.</li></ul>
<p>Les formules et prix affichés sur le site sont des points de départ indicatifs. Le contenu exact de chaque prestation est celui décrit dans le devis.</p>"""),
        ("Devis et commande", """<p>Toute création fait l’objet d’un <strong>devis personnalisé</strong>, établi après un premier échange sur l’activité, les besoins et les objectifs du Client. Le devis précise notamment :</p>
<ul><li>le périmètre de la création (pages, fonctionnalités, contenus pris en charge) ;</li>
<li>le prix de la création et le montant de l’abonnement mensuel ;</li>
<li>les modalités de paiement, dont l’éventuel acompte ;</li>
<li>un calendrier prévisionnel.</li></ul>
<p>Sauf mention contraire, le devis est valable 30 jours. La commande est ferme dès l’acceptation du devis par le Client (signature, mention « bon pour accord » ou acceptation électronique), accompagnée, le cas échéant, du versement de l’acompte prévu. L’acceptation du devis emporte acceptation des CGV.</p>
<p>Toute demande sortant du périmètre du devis (page ou fonctionnalité supplémentaire, changement de formule) fait l’objet d’un devis complémentaire.</p>"""),
        ("Déroulement de la création", """<p>La création suit les étapes présentées sur le site : échange sur le fonctionnement du commerce, conception du site par le Prestataire, relecture et ajustements par le Client, puis mise en ligne.</p>
<p>Le Client s’engage à collaborer activement : il transmet dans les délais convenus les éléments nécessaires (textes, photos, logo, informations pratiques, accès éventuels) et désigne un interlocuteur. Les retards dans la transmission de ces éléments décalent d’autant le calendrier, sans que la responsabilité du Prestataire puisse être engagée.</p>"""),
        ("Versions, modifications et validation", """<h3>5.1 Livraison des versions</h3>
<p>Le Prestataire livre au Client une première version du site (maquette ou site consultable sur une adresse de prévisualisation), puis les versions corrigées après chaque série de retours. Chaque livraison est notifiée par écrit (e-mail ou espace client).</p>
<h3>5.2 Trois tours de modifications inclus</h3>
<p>Le prix de la création comprend <strong>trois (3) tours de modifications</strong>. Un tour correspond à l’ensemble des demandes formulées par le Client <strong>en un seul envoi écrit</strong> sur une version livrée ; le Prestataire livre ensuite une version corrigée qui intègre ces demandes.</p>
<p>Les modifications portent sur les éléments compris dans le devis : textes, images, couleurs, ordre et contenu des sections, informations pratiques. Un ajout de page ou de fonctionnalité, ou la remise en cause d’une orientation déjà validée, ne constitue pas une modification et relève d’un devis complémentaire.</p>
<h3>5.3 Au-delà des trois tours</h3>
<p>Les demandes formulées après le troisième tour font l’objet d’un devis complémentaire, que le Client est libre d’accepter ou non.</p>
<h3>5.4 Délai de réponse de 14 jours et validation tacite</h3>
<div class="box"><p>À chaque livraison, le Client dispose d’un délai de <strong>quatorze (14) jours calendaires</strong> pour transmettre ses demandes de modifications ou valider la version.</p>
<p><strong>En l’absence de demande de modification dans ce délai, le silence du Client vaut validation</strong> de la version livrée, sans réserve. Le message de livraison rappelle la date à laquelle ce délai expire.</p></div>
<h3>5.5 Effets de la validation</h3>
<p>La validation de la version finale, expresse ou tacite, clôt la phase de création : elle autorise la mise en ligne et rend exigible le solde du prix de création. Les tours de modifications non utilisés ne sont ni reportés ni remboursés. Les évolutions ultérieures se font par le Client depuis son espace de gestion, ou sur devis.</p>"""),
        ("Mise en ligne et délais", """<p>Le site est mis en ligne sur le nom de domaine du Client après validation de la version finale et paiement des sommes exigibles.</p>
<p>Les délais indiqués au devis sont donnés à titre indicatif. Le Prestataire met tout en œuvre pour les respecter ; un dépassement raisonnable ne peut justifier l’annulation de la commande ni donner lieu à pénalités.</p>"""),
        ("Prix et paiement", """<p>Les prix sont exprimés en euros. Les prix affichés sur le site sont des prix de départ toutes taxes comprises ; le prix applicable est celui du devis accepté.</p>
<ul><li><strong>Création</strong> : payable selon l’échéancier du devis (acompte éventuel à la commande, solde à la validation de la version finale).</li>
<li><strong>Abonnement</strong> : payable mensuellement et d’avance, à compter du mois de mise en ligne, selon le moyen de paiement indiqué au devis.</li></ul>
<p>Les factures sont payables à réception, sauf délai mentionné au devis. Pour les Clients professionnels, tout retard de paiement entraîne de plein droit, sans rappel préalable, des pénalités au taux d’intérêt appliqué par la Banque centrale européenne à son opération de refinancement la plus récente majoré de 10 points, ainsi qu’une indemnité forfaitaire de 40 € pour frais de recouvrement (articles L441-10 et D441-5 du Code de commerce).</p>
<p>Après une mise en demeure restée sans effet pendant 15 jours, le Prestataire peut suspendre l’exécution des prestations, y compris la mise en ligne du site, jusqu’au complet paiement.</p>"""),
        ("Abonnement de suivi", """<p>L’abonnement démarre à la mise en ligne du site. Son montant dépend de la formule (à titre indicatif : 69 €, 89 € ou 99 € par mois) et figure au devis.</p>
<p>Sauf durée minimale indiquée au devis, l’abonnement est conclu pour une durée indéterminée. Le Client peut le résilier à tout moment par écrit (e-mail à <a href="mailto:%s">%s</a>), avec effet à la fin du mois en cours ; tout mois commencé reste dû. Le Prestataire peut le résilier avec un préavis d’un mois, ou sans préavis en cas de manquement grave du Client resté sans effet 15 jours après mise en demeure.</p>
<p>À la date d’effet de la résiliation, l’hébergement et la maintenance du site prennent fin. Sur demande, le Prestataire remet au Client ses contenus (textes, images) ainsi que le code de transfert de son nom de domaine.</p>
<p>Le Prestataire peut faire évoluer le prix de l’abonnement en informant le Client au moins deux mois à l’avance ; le Client peut alors résilier sans frais avant l’entrée en vigueur du nouveau prix.</p>""" % (contact, contact)),
        ("Nom de domaine", "<p>Le nom de domaine est enregistré <strong>au nom du Client</strong>, qui en est titulaire. Le Prestataire en assure la gestion technique (réservation, renouvellement, configuration) pendant la durée de l’abonnement. Le Client reste responsable du choix du nom et de son caractère non contrefaisant.</p>"),
        ("Propriété intellectuelle", """<p>Après paiement complet du prix de la création, le Client devient titulaire des droits patrimoniaux sur les éléments créés spécifiquement pour lui (textes rédigés, visuels, mise en forme de ses pages), pour le monde entier et pour la durée légale des droits, aux fins d’exploitation de son site et de sa communication.</p>
<p>Les outils, modèles, composants techniques et savoir-faire préexistants ou réutilisables du Prestataire restent sa propriété ; le Client en dispose d’un droit d’usage pour le fonctionnement de son site pendant la durée de l’abonnement.</p>
<p>Le Client garantit détenir les droits sur les contenus qu’il fournit (photos, logo, textes) et garantit le Prestataire contre toute réclamation à ce titre.</p>
<p>Sauf refus écrit du Client, le Prestataire peut mentionner la réalisation et en présenter des visuels parmi ses références.</p>"""),
        ("Responsabilité", """<p>Le Prestataire est tenu d’une obligation de moyens. Il n’est pas responsable des contenus publiés par le Client, de l’usage que le Client fait de son site, ni des interruptions dues à des tiers (hébergeur, registre de noms de domaine, opérateurs) ou à un cas de force majeure.</p>
<p>Pour les Clients professionnels, la responsabilité du Prestataire est limitée aux dommages directs et, tous préjudices confondus, au montant payé par le Client au titre des douze derniers mois.</p>
<p>Il appartient au Client de veiller à ce que son site respecte les règles propres à son activité (mentions obligatoires de son commerce, conditions de vente en ligne, prix). Le Prestataire peut le conseiller, sans se substituer à lui.</p>"""),
        ("Données personnelles", """<p>Le Prestataire traite les données du Client conformément à la rubrique « Données personnelles » des <a href="/mentions-legales">mentions légales</a>.</p>
<p>Pour les données des visiteurs et clients du site du Client (réservations, commandes, formulaires), le Client est responsable de traitement et le Prestataire agit en qualité de sous-traitant au sens de l’article 28 du RGPD : il ne traite ces données que sur instruction du Client, pour les besoins du fonctionnement du site, et en assure la sécurité et la confidentialité.</p>"""),
        ("Droit de rétractation", """<p>Les prestations sont destinées aux professionnels. Toutefois, le Client consommateur, ou le Client professionnel employant cinq salariés au plus qui conclut le contrat à distance ou hors établissement pour un objet n’entrant pas dans le champ de son activité principale (article L221-3 du Code de la consommation), dispose d’un délai de <strong>quatorze jours</strong> à compter de l’acceptation du devis pour se rétracter, sans motif, par écrit à <a href="mailto:%s">%s</a>.</p>
<p>Si ce Client demande expressément que la création commence avant la fin de ce délai et se rétracte ensuite, il verse un montant proportionnel aux prestations déjà fournies. Le droit de rétractation ne peut plus être exercé lorsque la prestation a été pleinement exécutée avec son accord préalable.</p>""" % (contact, contact)),
        ("Force majeure", "<p>Aucune des parties n’est responsable d’un manquement causé par un événement de force majeure au sens de l’article 1218 du Code civil. Les obligations concernées sont suspendues pendant la durée de l’empêchement ; si celui-ci dure plus de deux mois, chaque partie peut résilier le contrat par écrit.</p>"),
        ("Réclamations et médiation", """<p>Toute réclamation est à adresser par écrit à <a href="mailto:%s">%s</a>. Nous nous engageons à y répondre dans les meilleurs délais.</p>
<p>Le Client consommateur peut, après une réclamation écrite restée sans solution, recourir gratuitement au médiateur de la consommation : %s.</p>""" % (contact, contact, v("mediator"))),
        ("Droit applicable et litiges", "<p>Les CGV sont soumises au droit français. Les parties recherchent d’abord une solution amiable. À défaut, et si le Client est un professionnel, tout litige relève de la compétence exclusive du tribunal de commerce de %s. Le Client consommateur peut saisir la juridiction de son choix dans les conditions prévues par la loi.</p>" % v("court")),
    ]


def build_mentions(contact):
    html = legal_page("mentions", "Mentions légales", "Informations légales",
                      "Qui édite ce site, qui l’héberge, et comment nous traitons les informations que vous nous confiez.",
                      _mentions(contact))
    return page("Mentions légales [clair]", "page « Mentions légales » (13)", "  Éditeur, hébergeur, propriété intellectuelle, données personnelles, cookies. Page Framer /mentions-legales.", LEGAL_CSS, html)


def build_cgu(contact):
    html = legal_page("cgu", "Conditions générales d’utilisation", "Informations légales",
                      "Les règles d’utilisation du site Proche &amp; Pro et de l’espace client depuis lequel vous gérez votre site.",
                      _cgu(contact))
    return page("CGU [clair]", "page « Conditions générales d’utilisation » (14)", "  Utilisation du site et de l’espace client. Page Framer /cgu.", LEGAL_CSS, html)


def build_cgv(contact):
    html = legal_page("cgv", "Conditions générales de vente", "Informations légales",
                      "Comment se déroule la création de votre site, du devis à la mise en ligne, puis le suivi par abonnement.",
                      _cgv(contact), CGV_ESSENTIALS)
    return page("CGV [clair]", "page « Conditions générales de vente » (15)", "  Devis, 3 tours de modifications, validation tacite à 14 jours, abonnement. Page Framer /cgv.", LEGAL_CSS, html)
