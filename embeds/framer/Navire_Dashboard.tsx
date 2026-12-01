// Navire_Dashboard.tsx
// Accueil de l'élève (page « / », bloc Dashboard) : un seul carrousel de cartes,
// sur ordinateur comme sur téléphone. Remplace l'embed embeds/home.html.
//
//   - Une carte par fonctionnalité + une carte par annonce de la console :
//     annonces, prochain cours (inscrit Prép'AdJuris) ou offre Prép'AdJuris,
//     actu, article, dernier cours Lib, NAVIRE AI, fichiers, QCM, flashcards,
//     classement, Discord.
//   - Effet « intérieur de cylindre » : la carte du centre est droite, celles
//     des côtés tournent vers le centre et se rapprochent, avec un flou qui
//     augmente vers les bords.
//   - Sous le carrousel, des petits boutons pills (texte) qui changent selon la
//     carte au centre, à la couleur de sa rubrique (actu orange, article violet,
//     cours bleu…).
//   - Glisser (souris / doigt), flèches, molette horizontale, clavier ← →,
//     clic sur une carte de côté pour l'amener au centre, clic sur la carte du
//     centre pour l'ouvrir.
//
// Données : un seul appel GET /home/dashboard (jeton `navire_token`). Sans
// jeton : cartes visiteur avec « Se connecter ». Dans l'éditeur Framer : données
// d'exemple. Code File `Navire_Dashboard`, largeur Fill, hauteur Fit content.

import * as React from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const API_BASE = "https://navire-app-api.onrender.com"
const SITE = "https://navire-ai.com"
const TOKEN_KEY = "navire_token"
const TZ = "Europe/Paris"

const URLS = {
    LOGIN: SITE + "/login",
    REGISTER: SITE + "/register",
    PROFIL: SITE + "/profile",
    CLASSEMENT: SITE + "/classement",
    ACTUS: SITE + "/actus", // ?actu=ID, ?actu=NA<ID> pour un article
    LIB: SITE + "/lib", // ?doc=ID
    FILES: SITE + "/files",
    QCM: SITE + "/qcm",
    FLASHCARDS: SITE + "/flashcards",
    PREPA: SITE + "/prepa",
    SUBSCRIBE: SITE + "/subscribe",
    PROFESSEURS: SITE + "/professeurs",
    AI: SITE + "/navire", // NAVIRE AI ; ?q= pose la question
}

// ---------------------------------------------------------------- rubriques
type Cat =
    | "annonce"
    | "prepa"
    | "actu"
    | "article"
    | "cours"
    | "ai"
    | "fichiers"
    | "qcm"
    | "flash"
    | "classement"
    | "discord"

// Charte : blanc, bleu et noir. Deux exceptions : les actus en orange et les
// articles en violet.
const CATS: Record<Cat, { label: string; color: string; img: string }> = {
    annonce: { label: "Annonce", color: "#FFFFFF", img: "https://images.unsplash.com/photo-1790339615076-1ca383c56471?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    prepa: { label: "Prép'AdJuris", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1557989048-03456d01a26e?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    actu: { label: "Actu", color: "#FF7A1A", img: "https://images.unsplash.com/photo-1613743575064-a645fae50d2e?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    article: { label: "Article", color: "#8B5CF6", img: "https://images.unsplash.com/photo-1751346914991-0e42cd7547f3?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    cours: { label: "Cours", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1535905557558-afc4877a26fc?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    ai: { label: "NAVIRE AI", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1741943092501-f892ec133a2c?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    fichiers: { label: "Fichiers", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1562240020-ce31ccb0fa7d?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    qcm: { label: "QCM", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1641203251058-3eb0ad540780?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    flash: { label: "Flashcards", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1648260296318-e91c8eb336f1?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    classement: { label: "Classement", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1790548156651-8a46f6b76715?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
    discord: { label: "Discord", color: "#4F7DFF", img: "https://images.unsplash.com/photo-1640646294664-9e184467bfbc?crop=entropy&cs=srgb&fm=jpg&q=80&w=720" },
}
const PREPA_PROMO_IMG = "https://images.unsplash.com/photo-1786985192308-56182946c4f4?crop=entropy&cs=srgb&fm=jpg&q=80&w=720"

type Pill = { label: string; href: string; primary?: boolean }
type Card = {
    key: string
    cat: Cat
    tag: string // pastille en haut de la carte
    caption: string // légende sous la carte
    title: string
    meta?: string
    badge?: string // « En direct », « Lib+ »…
    live?: boolean
    img: string
    href: string
    pills: Pill[]
}

// ---------------------------------------------------------------- outils
function getToken(): string {
    try {
        return localStorage.getItem(TOKEN_KEY) || ""
    } catch {
        return ""
    }
}
function safeUrl(u: any): string {
    const s = String(u || "").trim()
    return /^(https?:\/\/|\/)/i.test(s) ? s : ""
}
function fmt(d: string | Date, o: Intl.DateTimeFormatOptions) {
    return new Date(d).toLocaleString("fr-FR", { timeZone: TZ, ...o })
}
function cap(s: string) {
    return s ? s.charAt(0).toUpperCase() + s.slice(1) : s
}
function dayKey(d: Date) {
    return new Intl.DateTimeFormat("en-CA", { timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(d)
}
function dayLabel(iso: string) {
    const k = dayKey(new Date(iso))
    if (k === dayKey(new Date())) return "Aujourd’hui"
    if (k === dayKey(new Date(Date.now() + 864e5))) return "Demain"
    return cap(fmt(iso, { weekday: "long", day: "numeric", month: "long" }))
}
function heure(iso: string) {
    return fmt(iso, { hour: "2-digit", minute: "2-digit" })
}
function relTime(iso?: string | null) {
    if (!iso) return ""
    const t = new Date(iso).getTime()
    if (isNaN(t)) return ""
    const m = Math.floor(Math.max(0, Date.now() - t) / 60000)
    if (m < 1) return "à l’instant"
    if (m < 60) return `il y a ${m} min`
    const h = Math.floor(m / 60)
    if (h < 24) return `il y a ${h} h`
    const d = Math.floor(h / 24)
    if (d < 7) return `il y a ${d} j`
    return fmt(iso, { day: "numeric", month: "short" })
}
function plural(n: number, s: string, p?: string) {
    return `${n} ${n > 1 ? p || s + "s" : s}`
}
function hexToRgb(hex: string) {
    const h = hex.replace("#", "")
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16)
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255]
}
function rgba(hex: string, a: number) {
    const [r, g, b] = hexToRgb(hex)
    return `rgba(${r},${g},${b},${a})`
}
function isLight(hex: string) {
    const [r, g, b] = hexToRgb(hex)
    return 0.299 * r + 0.587 * g + 0.114 * b > 150
}
function imgSrc(v: any): string {
    if (!v) return ""
    if (typeof v === "string") return v
    return v.src || ""
}
const KINDS: Record<string, string> = {
    cours: "Cours",
    fiche: "Fiche",
    fiche_arret: "Fiche d’arrêt",
    commentaire: "Commentaire",
    dissertation: "Dissertation",
    cas_pratique: "Cas pratique",
}

// ---------------------------------------------------------------- cartes
function buildCards(d: any, img: (c: Cat) => string): Card[] {
    const cards: Card[] = []
    const u = d.user || {}
    const prepa = !!(d.prepa && d.prepa.inscrit)
    const dc = d.discord || {}

    // Annonces de la console
    for (const a of d.annonces || []) {
        const url = safeUrl(a.bouton_url)
        cards.push({
            key: "annonce-" + a.id,
            cat: "annonce",
            tag: "Annonce",
            caption: "Annonce",
            title: a.titre,
            meta: a.sous_titre || "",
            img: safeUrl(a.image_url) || img("annonce"),
            href: url || "",
            pills: url && a.bouton_label ? [{ label: a.bouton_label, href: url, primary: true }] : [],
        })
    }

    // Prochain cours (inscrit) ou offre Prép'AdJuris
    if (prepa) {
        const now = Date.now()
        const cal: any[] = d.calendrier || []
        const e = cal.find(
            (x) => x.type === "cours" && !x.annule && new Date(x.date).getTime() + (x.duree_minutes || 0) * 60000 >= now
        )
        const dv = d.devoir || {}
        const devoirs: Pill[] = dv.nb_a_faire ? [{ label: `${plural(dv.nb_a_faire, "devoir")} à faire`, href: URLS.PREPA }] : []
        const salon: Pill[] = dc.linked && safeUrl(dc.cours_url) ? [{ label: "Salon des cours", href: safeUrl(dc.cours_url) }] : []
        if (e) {
            const t = new Date(e.date).getTime()
            const live = now >= t && now <= t + (e.duree_minutes || 60) * 60000
            const fin = new Date(t + (e.duree_minutes || 0) * 60000).toISOString()
            const lien = safeUrl(e.lien)
            cards.push({
                key: "prepa",
                cat: "prepa",
                tag: "Prochain cours",
                caption: "Prochain cours",
                title: live ? e.titre : dayLabel(e.date),
                meta: `${heure(e.date)}${e.duree_minutes ? " – " + heure(fin) : ""} · ${live ? e.sous_titre || "Séance en cours" : e.titre}`,
                badge: live ? "En direct" : undefined,
                live,
                img: img("prepa"),
                href: live && lien ? lien : URLS.PREPA,
                pills: [
                    live && lien
                        ? { label: "Rejoindre la séance", href: lien, primary: true }
                        : { label: "Espace Prépa", href: URLS.PREPA, primary: true },
                    ...devoirs,
                    ...salon,
                ],
            })
        } else {
            cards.push({
                key: "prepa",
                cat: "prepa",
                tag: "Prochain cours",
                caption: "Prochain cours",
                title: "Rien de prévu pour l’instant",
                meta: "Tes prochains cours apparaîtront ici.",
                img: img("prepa"),
                href: URLS.PREPA,
                pills: [{ label: "Emploi du temps", href: URLS.PREPA, primary: true }, ...devoirs, ...salon],
            })
        }
    } else {
        cards.push(promoCard())
    }

    // Actu
    const a = d.actu
    cards.push({
        key: "actu",
        cat: "actu",
        tag: a && a.today ? "Actu du jour" : "Actu",
        caption: "Veille juridique",
        title: a ? a.title : "Les actus juridiques du jour",
        meta: a ? [a.category_label, relTime(a.published_at)].filter(Boolean).join(" · ") : "Lois, décisions, réformes : l’essentiel en 2 minutes.",
        img: img("actu"),
        href: a ? URLS.ACTUS + "?actu=" + a.id : URLS.ACTUS,
        pills: a
            ? [
                  { label: "Lire l’actu", href: URLS.ACTUS + "?actu=" + a.id, primary: true },
                  { label: "Toutes les actus", href: URLS.ACTUS },
                  { label: "Expliquer avec NAVIRE AI", href: URLS.AI + "?q=" + encodeURIComponent("Explique-moi cette actu : " + a.title) },
              ]
            : [{ label: "Voir les actus", href: URLS.ACTUS, primary: true }],
    })

    // Article
    const ar = d.article
    if (ar) {
        const url = safeUrl(ar.url) || URLS.ACTUS + "?actu=NA" + ar.id
        cards.push({
            key: "article",
            cat: "article",
            tag: "Article",
            caption: "Articles",
            title: ar.title,
            meta: [ar.source_name || "Rédigé sur NAVIRE", relTime(ar.published_at)].filter(Boolean).join(" · "),
            img: img("article"),
            href: url,
            pills: [
                { label: "Lire l’article", href: url, primary: true },
                { label: "Tous les articles", href: URLS.ACTUS },
            ],
        })
    }

    // Dernier cours Lib
    const c = d.cours
    cards.push({
        key: "cours",
        cat: "cours",
        tag: c ? KINDS[c.kind] || "Cours" : "NAVIRE Lib",
        caption: "NAVIRE Lib",
        title: c ? c.titre : "Cours, fiches et méthodo",
        meta: c ? [c.matiere, c.niveau, c.minutes ? c.minutes + " min" : ""].filter(Boolean).join(" · ") : "Toute la bibliothèque NAVIRE, classée par matière.",
        badge: c && c.plus ? "Lib+" : undefined,
        img: img("cours"),
        href: c ? URLS.LIB + "?doc=" + c.id : URLS.LIB,
        pills: c
            ? [
                  { label: "Ouvrir le cours", href: URLS.LIB + "?doc=" + c.id, primary: true },
                  { label: "NAVIRE Lib", href: URLS.LIB },
                  { label: "M’entraîner en QCM", href: URLS.QCM },
              ]
            : [{ label: "Ouvrir la Lib", href: URLS.LIB, primary: true }],
    })

    // NAVIRE AI
    cards.push({
        key: "ai",
        cat: "ai",
        tag: "NAVIRE AI",
        caption: "NAVIRE AI",
        title: "Pose ta question de droit",
        meta: "Réponses sourcées sur la Lib, les actus et tes PDF.",
        img: img("ai"),
        href: URLS.AI,
        pills: [
            { label: "Poser une question", href: URLS.AI, primary: true },
            { label: "Analyser un PDF", href: URLS.FILES },
        ],
    })

    // Fichiers
    const f = d.fichiers || { total: 0, items: [] }
    cards.push({
        key: "fichiers",
        cat: "fichiers",
        tag: f.total ? plural(f.total, "fichier") : "Fichiers",
        caption: "Mes fichiers",
        title: f.items && f.items.length ? f.items[0].name : "Tes documents et tes PDF",
        meta: f.items && f.items.length ? "Ajouté " + relTime(f.items[0].created_at) : "Dépose tes cours pour les réviser avec NAVIRE AI.",
        img: img("fichiers"),
        href: URLS.FILES,
        pills: [
            { label: "Mes fichiers", href: URLS.FILES, primary: true },
            { label: "Ajouter un PDF", href: URLS.FILES },
            { label: "Flashcards depuis un PDF", href: URLS.FLASHCARDS },
        ],
    })

    // QCM
    cards.push({
        key: "qcm",
        cat: "qcm",
        tag: "QCM",
        caption: "Entraînement",
        title: "Entraîne-toi en QCM",
        meta: "Chaque bonne série te fait gagner de l’elo.",
        img: img("qcm"),
        href: URLS.QCM,
        pills: [
            { label: "Lancer un QCM", href: URLS.QCM, primary: true },
            { label: "Classement", href: URLS.CLASSEMENT },
        ],
    })

    // Flashcards
    cards.push({
        key: "flash",
        cat: "flash",
        tag: "Flashcards",
        caption: "Mémorisation",
        title: "Révise avec tes flashcards",
        meta: "Crée un deck depuis un PDF en un clic.",
        img: img("flash"),
        href: URLS.FLASHCARDS,
        pills: [
            { label: "Réviser", href: URLS.FLASHCARDS, primary: true },
            { label: "Créer un deck", href: URLS.FLASHCARDS },
        ],
    })

    // Classement
    if (u.id) {
        cards.push({
            key: "classement",
            cat: "classement",
            tag: u.tier ? "Rang " + u.tier : "Classement",
            caption: "Classement",
            title: `#${u.rank} · ${u.elo} elo`,
            meta: u.next_tier && u.next_tier_min ? `Encore ${Math.max(0, u.next_tier_min - u.elo)} elo pour ${u.next_tier}` : "Tu es au sommet. Garde ta place !",
            img: img("classement"),
            href: URLS.CLASSEMENT,
            pills: [
                { label: "Voir le classement", href: URLS.CLASSEMENT, primary: true },
                { label: "Mon profil", href: URLS.PROFIL },
            ],
        })
    }

    // Discord
    const dcUrl = safeUrl(prepa && dc.cours_url) || safeUrl(dc.server_url) || safeUrl(dc.invite_url)
    cards.push(
        dc.linked
            ? {
                  key: "discord",
                  cat: "discord",
                  tag: "Discord",
                  caption: "Communauté",
                  title: "Le serveur NAVIRE",
                  meta: "Entraide, annonces et salons des cours.",
                  img: img("discord"),
                  href: dcUrl || URLS.PROFIL,
                  pills: dcUrl ? [{ label: prepa && dc.cours_url ? "Salon des cours" : "Ouvrir Discord", href: dcUrl, primary: true }] : [],
              }
            : {
                  key: "discord",
                  cat: "discord",
                  tag: "Discord",
                  caption: "Communauté",
                  title: "Connecte ton Discord",
                  meta: "Rejoins la communauté et ton salon de cours.",
                  img: img("discord"),
                  href: URLS.PROFIL,
                  pills: [
                      { label: "Connecter Discord", href: URLS.PROFIL, primary: true },
                      ...(safeUrl(dc.invite_url) ? [{ label: "Rejoindre le serveur", href: safeUrl(dc.invite_url) }] : []),
                  ],
              }
    )
    return cards

    function promoCard(): Card {
        return {
            key: "prepa",
            cat: "prepa",
            tag: "Prép'AdJuris",
            caption: "Prép'AdJuris",
            title: "Fais-toi encadrer toute l’année",
            meta: "Un cours en direct chaque semaine, des copies corrigées et Lib+.",
            img: PREPA_PROMO_IMG,
            href: URLS.SUBSCRIBE,
            pills: [
                { label: "Rejoindre la Prép'AdJuris", href: URLS.SUBSCRIBE, primary: true },
                { label: "Nos professeurs", href: URLS.PROFESSEURS },
            ],
        }
    }
}

function guestCards(img: (c: Cat) => string, loading: boolean): Card[] {
    const login: Pill[] = loading
        ? []
        : [
              { label: "Se connecter", href: URLS.LOGIN, primary: true },
              { label: "Créer un compte", href: URLS.REGISTER },
          ]
    const base = buildCards({ annonces: [], discord: { linked: false } }, img).filter((c) => c.key !== "prepa")
    return base.map((c) => ({ ...c, pills: login, href: loading ? c.href : URLS.LOGIN }))
}

// Données d'exemple (éditeur Framer)
const DEMO = {
    user: { id: 1, username: "julie", elo: 1284, rank: 37, tier: "Or", next_tier: "Platine", next_tier_min: 1400 },
    prepa: { inscrit: true },
    discord: { linked: true, server_url: "https://discord.com", cours_url: "https://discord.com" },
    annonces: [
        { id: 1, titre: "Partiels de janvier : le planning des révisions est en ligne", sous_titre: "Un cours de méthodo chaque soir jusqu’au 10 janvier.", bouton_label: "Voir le planning", bouton_url: "/prepa" },
    ],
    actu: { id: 12, title: "Responsabilité du fait des choses : la Cour de cassation précise la garde", category_label: "Civil", published_at: new Date(Date.now() - 3 * 3600e3).toISOString(), today: true },
    article: { id: 4, title: "Comment réussir son commentaire d’arrêt en L2", source_name: "Rédigé sur NAVIRE", published_at: new Date(Date.now() - 2 * 864e5).toISOString() },
    cours: { id: 8, kind: "fiche", titre: "Les vices du consentement", matiere: "Droit des contrats", niveau: "L2", minutes: 12, plus: true },
    fichiers: { total: 14, items: [{ name: "TD5 - Droit administratif.pdf", created_at: new Date(Date.now() - 864e5).toISOString() }] },
    calendrier: [
        { type: "cours", titre: "Droit civil", sous_titre: "Groupe L2 · Séance 9", date: new Date(Date.now() + 864e5).toISOString(), duree_minutes: 120 },
    ],
    devoir: { mode: "prepa", nb_a_faire: 2 },
}

// ---------------------------------------------------------------- géométrie
// Profil de la courbe, par carte d'écart avec le centre (0 = centre) : les
// cartes des côtés tournent vers le centre et grandissent (« intérieur de
// cylindre »). Les positions sont calculées de proche en proche à partir de la
// largeur visible de chaque carte, pour garder un écart régulier.
const ROT = [0, 17, 31, 43, 52, 58, 62]
const SCALE = [1, 1.08, 1.21, 1.38, 1.58, 1.8, 2]
function geometry(w: number) {
    const sm = w < 720
    const cardW = sm ? Math.round(Math.min(240, w * 0.6)) : w < 1100 ? 190 : 205
    const cardH = Math.round(cardW * 1.34)
    const gap = sm ? 14 : 20
    const xs = [0]
    const proj = (k: number) => cardW * SCALE[k] * Math.cos((ROT[k] * Math.PI) / 180)
    for (let k = 1; k < ROT.length; k++) xs[k] = xs[k - 1] + (proj(k - 1) + proj(k)) / 2 + gap
    return {
        sm,
        cardW,
        cardH,
        xs,
        persp: sm ? 800 : 1100,
        vis: sm ? 2.4 : Math.min(5, Math.max(2.4, (w / 2 - cardW * 0.3) / (cardW + gap))), // cartes visibles de chaque côté
        blurFrom: sm ? 0.6 : 1, // le flou commence après cette distance
        blur: sm ? 4 : 2.8, // px de flou par carte d'écart
        spacing: xs[1],
    }
}
function interp(arr: number[], ad: number) {
    const k = Math.min(arr.length - 2, Math.floor(ad))
    const t = Math.min(1, ad - k)
    return arr[k] + (arr[k + 1] - arr[k]) * t
}

// ---------------------------------------------------------------- composant
type Props = {
    theme: "dark" | "light"
    headerOffset: number
    fitScreen: boolean
    showDate: boolean
    images: Partial<Record<Cat, any>>
    style?: React.CSSProperties
}

/**
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight auto
 * @framerIntrinsicWidth 1200
 */
export default function Navire_Dashboard(props: Props) {
    const { theme = "dark", headerOffset = 120, fitScreen = true, showDate = true, images = {} } = props
    const onCanvas = RenderTarget.current() === RenderTarget.canvas
    const dark = theme !== "light"
    const T = dark
        ? { text: "#FFFFFF", sub: "rgba(255,255,255,0.62)", faint: "rgba(255,255,255,0.38)", ghost: "rgba(255,255,255,0.08)", ghostHi: "rgba(255,255,255,0.14)" }
        : { text: "#0B0B14", sub: "rgba(11,11,20,0.62)", faint: "rgba(11,11,20,0.4)", ghost: "rgba(11,11,20,0.05)", ghostHi: "rgba(11,11,20,0.1)" }

    const img = React.useCallback((c: Cat) => imgSrc((images as any)[c]) || CATS[c].img, [images])

    // ---- données
    const [data, setData] = React.useState<any>(onCanvas ? DEMO : null)
    const [status, setStatus] = React.useState<"loading" | "ok" | "guest">(onCanvas ? "ok" : "loading")
    React.useEffect(() => {
        if (onCanvas) return
        const token = getToken()
        if (!token) {
            setStatus("guest")
            return
        }
        let alive = true
        fetch(API_BASE + "/home/dashboard", { headers: { Authorization: "Bearer " + token } })
            .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
            .then((d) => {
                if (!alive) return
                setData(d)
                setStatus("ok")
            })
            .catch(() => alive && setStatus("guest"))
        return () => {
            alive = false
        }
    }, [onCanvas])

    const cards = React.useMemo<Card[]>(() => {
        if (status === "ok" && data) return buildCards(data, img)
        return guestCards(img, status === "loading")
    }, [data, status, img])
    const N = cards.length

    // Carte de départ : le cours en direct s'il y en a un, sinon la première.
    const startIndex = React.useMemo(() => Math.max(0, cards.findIndex((c) => c.live)), [cards])

    // ---- taille
    const rootRef = React.useRef<HTMLDivElement>(null)
    const [width, setWidth] = React.useState(1200)
    React.useEffect(() => {
        const el = rootRef.current
        if (!el) return
        const measure = () => setWidth(el.clientWidth || 1200)
        measure()
        if (typeof ResizeObserver === "undefined") return
        const ro = new ResizeObserver(measure)
        ro.observe(el)
        return () => ro.disconnect()
    }, [])
    const G = geometry(width)

    // ---- animation (position continue, ressort vers la cible)
    const pos = React.useRef(0)
    const target = React.useRef(0)
    const vel = React.useRef(0)
    const raf = React.useRef(0)
    const [, force] = React.useReducer((x: number) => x + 1, 0)

    const loop = React.useCallback(() => {
        const d = target.current - pos.current
        vel.current = vel.current * 0.72 + d * 0.11
        pos.current += vel.current
        if (Math.abs(d) < 0.0008 && Math.abs(vel.current) < 0.0008) {
            pos.current = target.current
            vel.current = 0
            raf.current = 0
            force()
            return
        }
        force()
        raf.current = requestAnimationFrame(loop)
    }, [])
    const kick = React.useCallback(() => {
        if (!raf.current && typeof requestAnimationFrame !== "undefined") raf.current = requestAnimationFrame(loop)
    }, [loop])
    React.useEffect(() => () => cancelAnimationFrame(raf.current), [])

    // Nouvelles cartes (chargement terminé) : on se place sur la carte de départ.
    const keySig = cards.map((c) => c.key).join("|")
    React.useEffect(() => {
        pos.current = target.current = startIndex
        vel.current = 0
        force()
    }, [keySig, startIndex])

    const go = React.useCallback(
        (delta: number) => {
            target.current = Math.round(target.current) + delta
            kick()
        },
        [kick]
    )
    const goTo = React.useCallback(
        (i: number) => {
            // chemin le plus court sur la boucle
            const cur = Math.round(target.current)
            let diff = (((i - cur) % N) + N) % N
            if (diff > N / 2) diff -= N
            target.current = cur + diff
            kick()
        },
        [N, kick]
    )

    const active = N ? ((Math.round(pos.current) % N) + N) % N : 0
    const activeTarget = N ? ((Math.round(target.current) % N) + N) % N : 0
    const cur = cards[activeTarget]

    // ---- glisser
    const drag = React.useRef({ on: false, moved: false, x0: 0, p0: 0, lastX: 0, lastT: 0, v: 0, id: -1 })
    const spacing = G.spacing
    const onPointerDown = (e: React.PointerEvent) => {
        if (e.button !== 0 && e.pointerType === "mouse") return
        drag.current = { on: true, moved: false, x0: e.clientX, p0: pos.current, lastX: e.clientX, lastT: performance.now(), v: 0, id: e.pointerId }
    }
    const onPointerMove = (e: React.PointerEvent) => {
        const s = drag.current
        if (!s.on) return
        const dx = e.clientX - s.x0
        if (!s.moved && Math.abs(dx) > 6) {
            s.moved = true
            try {
                ;(e.currentTarget as HTMLElement).setPointerCapture(s.id)
            } catch {}
        }
        if (!s.moved) return
        const now = performance.now()
        const dt = Math.max(1, now - s.lastT)
        s.v = 0.8 * s.v + 0.2 * ((e.clientX - s.lastX) / dt)
        s.lastX = e.clientX
        s.lastT = now
        pos.current = s.p0 - dx / spacing
        target.current = pos.current
        vel.current = 0
        cancelAnimationFrame(raf.current)
        raf.current = 0
        force()
    }
    const onPointerUp = () => {
        const s = drag.current
        if (!s.on) return
        s.on = false
        if (s.moved) {
            const fling = (-s.v * 180) / spacing
            target.current = Math.round(pos.current + Math.max(-3, Math.min(3, fling)))
            kick()
            // le clic qui suit un glisser est ignoré (voir onCardClick)
            setTimeout(() => (drag.current.moved = false), 0)
        }
    }

    // ---- molette horizontale et clavier
    const wheelAcc = React.useRef(0)
    const wheelT = React.useRef(0)
    const onWheel = (e: React.WheelEvent) => {
        if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return
        wheelAcc.current += e.deltaX
        const now = performance.now()
        if (Math.abs(wheelAcc.current) > 40 && now - wheelT.current > 220) {
            go(wheelAcc.current > 0 ? 1 : -1)
            wheelAcc.current = 0
            wheelT.current = now
        }
    }
    const onKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === "ArrowRight") {
            e.preventDefault()
            go(1)
        } else if (e.key === "ArrowLeft") {
            e.preventDefault()
            go(-1)
        }
    }

    const onCardClick = (e: React.MouseEvent, i: number, card: Card) => {
        if (drag.current.moved) {
            e.preventDefault()
            return
        }
        if (i !== activeTarget || !card.href) {
            e.preventDefault()
            goTo(i)
        }
    }

    // ---- rendu des cartes
    const stageH = Math.round(G.cardH * (G.sm ? 1.25 : 1.5) + 40)
    const items: React.ReactNode[] = []
    if (N) {
        const p = pos.current
        for (let i = 0; i < N; i++) {
            let d = i - p
            d = ((((d + N / 2) % N) + N) % N) - N / 2 // boucle
            const ad = Math.abs(d)
            if (ad > G.vis + 0.6) continue
            const sgn = d < 0 ? -1 : 1
            const x = sgn * interp(G.xs, ad)
            const rot = -sgn * interp(ROT, ad)
            const sc = interp(SCALE, ad)
            const blur = Math.min(12, Math.max(0, ad - G.blurFrom) * G.blur)
            const fade = ad > G.vis - 0.4 ? Math.max(0, 1 - (ad - (G.vis - 0.4)) / 1) : 1
            const card = cards[i]
            const color = CATS[card.cat].color
            const isAct = i === active
            const num = String(i + 1).padStart(2, "0")
            items.push(
                <a
                    key={card.key}
                    href={card.href || undefined}
                    target={card.href && /^https?:/i.test(card.href) && !card.href.startsWith(SITE) ? "_blank" : undefined}
                    rel="noopener"
                    draggable={false}
                    onClick={(e) => onCardClick(e, i, card)}
                    aria-label={`${card.tag} : ${card.title}`}
                    tabIndex={isAct ? 0 : -1}
                    style={{
                        position: "absolute",
                        left: "50%",
                        top: "50%",
                        width: G.cardW,
                        marginTop: -(G.cardH + 32) / 2,
                        marginLeft: -G.cardW / 2,
                        transform: `perspective(${G.persp}px) translateX(${x.toFixed(1)}px) rotateY(${rot.toFixed(2)}deg) scale(${sc.toFixed(4)})`,
                        transformOrigin: "50% 50%",
                        zIndex: 1000 - Math.round(ad * 10),
                        filter: blur > 0.05 ? `blur(${blur.toFixed(2)}px)` : undefined,
                        opacity: fade,
                        textDecoration: "none",
                        color: "inherit",
                        WebkitTapHighlightColor: "transparent",
                        cursor: isAct && card.href ? "pointer" : "grab",
                        willChange: "transform, filter",
                        pointerEvents: fade < 0.15 ? "none" : "auto",
                    }}
                >
                    <div
                        style={{
                            position: "relative",
                            width: G.cardW,
                            height: G.cardH,
                            borderRadius: G.sm ? 22 : 26,
                            overflow: "hidden",
                            background: `linear-gradient(160deg, ${rgba(color, 0.9)} 0%, ${rgba(color, 0.35)} 55%, #0B0C18 100%)`,
                            boxShadow: isAct
                                ? `0 24px 60px -18px ${rgba(color, 0.65)}, 0 0 0 1px ${rgba(color, 0.55)}`
                                : `0 18px 40px -20px rgba(0,0,0,0.6), 0 0 0 1px ${dark ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"}`,
                            transition: "box-shadow .35s ease",
                        }}
                    >
                        {status === "loading" ? null : (
                            <img
                                src={card.img}
                                alt=""
                                draggable={false}
                                loading="lazy"
                                onError={(e) => ((e.currentTarget as HTMLImageElement).style.display = "none")}
                                style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: "cover", userSelect: "none", pointerEvents: "none" }}
                            />
                        )}
                        <div
                            style={{
                                position: "absolute",
                                inset: 0,
                                background: `linear-gradient(180deg, rgba(0,0,0,0.28) 0%, rgba(0,0,0,0) 26%, rgba(0,0,0,0.05) 44%, ${rgba(
                                    "#06070F",
                                    0.82
                                )} 78%, ${rgba("#06070F", 0.94)} 100%)`,
                            }}
                        />
                        <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: "46%", background: `linear-gradient(180deg, transparent, ${rgba(color, 0.28)})`, mixBlendMode: "screen" }} />
                        {/* pastilles du haut */}
                        <div style={{ position: "absolute", top: 12, left: 12, right: 12, display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                            <span
                                style={{
                                    padding: "5px 10px",
                                    borderRadius: 999,
                                    background: color,
                                    color: isLight(color) ? "#0A0A12" : "#fff",
                                    fontSize: 11,
                                    fontWeight: 700,
                                    letterSpacing: "0.01em",
                                    lineHeight: 1,
                                    whiteSpace: "nowrap",
                                }}
                            >
                                {card.tag}
                            </span>
                            {card.badge ? (
                                <span
                                    style={{
                                        display: "inline-flex",
                                        alignItems: "center",
                                        gap: 5,
                                        padding: "5px 9px",
                                        borderRadius: 999,
                                        background: "rgba(10,10,18,0.55)",
                                        backdropFilter: "blur(8px)",
                                        WebkitBackdropFilter: "blur(8px)",
                                        color: "#fff",
                                        fontSize: 11,
                                        fontWeight: 600,
                                        lineHeight: 1,
                                    }}
                                >
                                    {card.live ? <i className="nvd-live" style={{ width: 6, height: 6, borderRadius: 9, background: "#FF4D5E", display: "inline-block" }} /> : null}
                                    {card.badge}
                                </span>
                            ) : null}
                        </div>
                        {/* texte */}
                        <div style={{ position: "absolute", left: 16, right: 16, bottom: 16, display: "flex", flexDirection: "column", gap: 6 }}>
                            {status === "loading" ? (
                                <>
                                    <span className="nvd-sk" style={{ height: 14, width: "80%" }} />
                                    <span className="nvd-sk" style={{ height: 14, width: "55%" }} />
                                </>
                            ) : (
                                <>
                                    <span
                                        style={{
                                            fontFamily: "'Inter Display', Inter, sans-serif",
                                            fontWeight: 700,
                                            fontSize: G.sm ? 18 : 19,
                                            lineHeight: 1.18,
                                            letterSpacing: "-0.015em",
                                            color: "#fff",
                                            display: "-webkit-box",
                                            WebkitLineClamp: 3,
                                            WebkitBoxOrient: "vertical",
                                            overflow: "hidden",
                                        }}
                                    >
                                        {card.title}
                                    </span>
                                    {card.meta ? (
                                        <span
                                            style={{
                                                fontSize: 12.5,
                                                lineHeight: 1.4,
                                                color: "rgba(255,255,255,0.72)",
                                                display: "-webkit-box",
                                                WebkitLineClamp: 2,
                                                WebkitBoxOrient: "vertical",
                                                overflow: "hidden",
                                            }}
                                        >
                                            {card.meta}
                                        </span>
                                    ) : null}
                                </>
                            )}
                        </div>
                    </div>
                    {/* légende sous la carte */}
                    <div style={{ marginTop: 14, textAlign: "center", fontSize: 12.5, lineHeight: 1.3, color: T.sub, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        <b style={{ color, fontWeight: 700, fontVariantNumeric: "tabular-nums" }}>#{num}</b>
                        <span style={{ marginLeft: 6, color: isAct ? T.text : T.sub, fontWeight: isAct ? 600 : 500 }}>{card.caption}</span>
                    </div>
                </a>
            )
        }
    }

    // ---- pills
    const color = cur ? CATS[cur.cat].color : "#7AA7FF"
    const arrow = (dir: -1 | 1) => (
        <button
            type="button"
            aria-label={dir < 0 ? "Carte précédente" : "Carte suivante"}
            onClick={() => go(dir)}
            className="nvd-arrow"
            style={{
                width: 38,
                height: 38,
                flex: "0 0 auto",
                borderRadius: 999,
                border: "none",
                background: T.ghost,
                color: T.text,
                display: G.sm ? "none" : "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                cursor: "pointer",
                transition: "background .2s ease, transform .2s ease",
            }}
        >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
                {dir < 0 ? <path d="m15 18-6-6 6-6" /> : <path d="m9 18 6-6-6-6" />}
            </svg>
        </button>
    )

    const minH = fitScreen && !onCanvas && !G.sm ? `calc(100svh - ${headerOffset}px)` : undefined

    return (
        <div
            ref={rootRef}
            style={{
                ...props.style,
                position: "relative",
                width: "100%",
                minHeight: minH,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: G.sm ? 14 : 18,
                padding: G.sm ? "18px 0 24px" : "28px 0 36px",
                boxSizing: "border-box",
                fontFamily: "Inter, system-ui, sans-serif",
                color: T.text,
                overflow: "clip" as any,
            }}
        >
            <style>{CSS}</style>

            {showDate ? (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6, padding: "0 16px", textAlign: "center" }}>
                    <span style={{ fontSize: 13, fontWeight: 600, color, transition: "color .35s ease" }}>
                        {cap(fmt(new Date(), { weekday: "long", day: "numeric", month: "long" }))}
                    </span>
                </div>
            ) : null}

            {/* scène */}
            <div
                role="region"
                aria-roledescription="carrousel"
                aria-label="Accueil NAVIRE"
                tabIndex={0}
                onKeyDown={onKeyDown}
                onPointerDown={onPointerDown}
                onPointerMove={onPointerMove}
                onPointerUp={onPointerUp}
                onPointerCancel={onPointerUp}
                onWheel={onWheel}
                className="nvd-stage"
                style={{
                    position: "relative",
                    width: "100%",
                    height: stageH,
                    touchAction: "pan-y",
                    userSelect: "none",
                    WebkitUserSelect: "none",
                    outline: "none",
                    boxSizing: "border-box",
                    WebkitMaskImage: "linear-gradient(90deg, transparent 0%, #000 9%, #000 91%, transparent 100%)",
                    maskImage: "linear-gradient(90deg, transparent 0%, #000 9%, #000 91%, transparent 100%)",
                }}
            >
                {items}
                {/* voile flouté sur les bords */}
                <div className="nvd-veil" style={{ left: 0, WebkitMaskImage: "linear-gradient(90deg, #000 0%, transparent 100%)", maskImage: "linear-gradient(90deg, #000 0%, transparent 100%)" }} />
                <div className="nvd-veil" style={{ right: 0, WebkitMaskImage: "linear-gradient(270deg, #000 0%, transparent 100%)", maskImage: "linear-gradient(270deg, #000 0%, transparent 100%)" }} />
            </div>

            {/* pills de la carte au centre */}
            <div style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 12, width: "100%", maxWidth: 820, padding: "0 16px", boxSizing: "border-box" }}>
                {arrow(-1)}
                <div key={cur ? cur.key : "none"} className="nvd-pills" style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: 8, minHeight: 36, flex: "1 1 auto" }}>
                    {status === "loading" ? (
                        <>
                            <span className="nvd-sk" style={{ height: 36, width: 132, borderRadius: 999 }} />
                            <span className="nvd-sk" style={{ height: 36, width: 104, borderRadius: 999 }} />
                        </>
                    ) : (
                        (cur ? cur.pills : []).map((p, k) => {
                            const ext = /^https?:/i.test(p.href) && !p.href.startsWith(SITE)
                            const primary = !!p.primary
                            return (
                                <a
                                    key={k}
                                    href={p.href}
                                    target={ext ? "_blank" : undefined}
                                    rel="noopener"
                                    className="nvd-pill"
                                    style={
                                        {
                                            "--c": color,
                                            "--c-soft": rgba(color, dark ? 0.16 : 0.12),
                                            "--c-soft-hi": rgba(color, dark ? 0.26 : 0.2),
                                            display: "inline-flex",
                                            alignItems: "center",
                                            gap: 6,
                                            height: 36,
                                            padding: "0 16px",
                                            borderRadius: 999,
                                            fontSize: 13.5,
                                            fontWeight: 600,
                                            textDecoration: "none",
                                            whiteSpace: "nowrap",
                                            background: primary ? color : "var(--c-soft)",
                                            color: primary ? (isLight(color) ? "#0A0A12" : "#fff") : dark ? mixToWhite(color) : darken(color),
                                            boxShadow: primary ? `0 10px 24px -12px ${rgba(color, 0.9)}` : "none",
                                            animationDelay: `${k * 45}ms`,
                                        } as React.CSSProperties
                                    }
                                    data-primary={primary ? "1" : undefined}
                                >
                                    {p.label}
                                    {primary ? (
                                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
                                            <path d="M7 17 17 7M8 7h9v9" />
                                        </svg>
                                    ) : null}
                                </a>
                            )
                        })
                    )}
                </div>
                {arrow(1)}
            </div>

            {/* repère */}
            <div style={{ display: "flex", alignItems: "center", gap: 6 }} aria-hidden="true">
                {cards.map((c, i) => (
                    <button
                        key={c.key}
                        type="button"
                        tabIndex={-1}
                        onClick={() => goTo(i)}
                        style={{
                            width: i === activeTarget ? 18 : 6,
                            height: 6,
                            padding: 0,
                            border: "none",
                            borderRadius: 9,
                            background: i === activeTarget ? CATS[c.cat].color : T.ghostHi,
                            transition: "width .3s ease, background .3s ease",
                            cursor: "pointer",
                        }}
                    />
                ))}
            </div>
        </div>
    )
}

function mixToWhite(hex: string) {
    const [r, g, b] = hexToRgb(hex)
    const m = (v: number) => Math.round(v + (255 - v) * 0.35)
    return `rgb(${m(r)},${m(g)},${m(b)})`
}
function darken(hex: string) {
    const [r, g, b] = hexToRgb(hex)
    const m = (v: number) => Math.round(v * 0.62)
    return `rgb(${m(r)},${m(g)},${m(b)})`
}

const CSS = `
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
.nvd-stage:focus-visible { outline: none; }
.nvd-veil { position: absolute; top: 0; bottom: 0; width: 12%; pointer-events: none; z-index: 2000;
  backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px); }
.nvd-pills > * { animation: nvd-in .38s cubic-bezier(.2,.8,.2,1) both; }
@keyframes nvd-in { from { opacity: 0; transform: translateY(6px) scale(.97); } to { opacity: 1; transform: none; } }
.nvd-pill { transition: background .2s ease, transform .2s ease, filter .2s ease; }
.nvd-pill:hover { transform: translateY(-1px); background: var(--c-soft-hi) !important; }
.nvd-pill[data-primary]:hover { background: var(--c) !important; filter: brightness(1.08); }
.nvd-pill:active { transform: scale(.97); }
.nvd-arrow:hover { transform: scale(1.06); }
.nvd-live { animation: nvd-pulse 1.4s ease-in-out infinite; }
@keyframes nvd-pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(255,77,94,.7); } 50% { box-shadow: 0 0 0 5px rgba(255,77,94,0); } }
.nvd-sk { display: block; border-radius: 8px; background: linear-gradient(90deg, rgba(255,255,255,.08), rgba(255,255,255,.18), rgba(255,255,255,.08));
  background-size: 200% 100%; animation: nvd-sh 1.2s linear infinite; }
@keyframes nvd-sh { from { background-position: 200% 0; } to { background-position: -200% 0; } }
@media (prefers-reduced-motion: reduce) { .nvd-pills > *, .nvd-live, .nvd-sk { animation: none; } }
`

addPropertyControls(Navire_Dashboard, {
    theme: {
        type: ControlType.Enum,
        title: "Thème",
        options: ["dark", "light"],
        optionTitles: ["Sombre", "Clair"],
        defaultValue: "dark",
        displaySegmentedControl: true,
    },
    fitScreen: { type: ControlType.Boolean, title: "Plein écran", defaultValue: true, description: "Ordinateur : prend la hauteur de l’écran sous le header." },
    headerOffset: { type: ControlType.Number, title: "Header", defaultValue: 120, min: 0, max: 400, unit: "px", hidden: (p: any) => !p.fitScreen },
    showDate: { type: ControlType.Boolean, title: "Date", defaultValue: true },
    images: {
        type: ControlType.Object,
        title: "Images",
        controls: Object.fromEntries(
            (Object.keys(CATS) as Cat[]).map((k) => [k, { type: ControlType.ResponsiveImage, title: CATS[k].label }])
        ) as any,
    },
})
