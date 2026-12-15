// Navire_ConsoleHub.tsx
// Accueil de la console NAVIRE : la même grille que l'accueil élève
// (embeds/home_minimal.html), en clair et avec les chiffres de la console.
//
//     ┌──────┬──────┬──────┬──────┐
//     │ à    │  1   │  2   │  3   │
//     │ trai-├──────┼──────┼──────┤
//     │ ter  │  4   │  5   │  6   │
//     └──────┴──────┴──────┴──────┘
//                Personnaliser
//
// - À gauche, une carte verticale « À traiter » qui fait défiler ce qui
//   demande une action (déclaration URSSAF, paiements, vérifications,
//   déploiement en échec, site injoignable…). Rien en attente : « Tout est
//   à jour ».
// - Six encarts carrés au choix (« Personnaliser », retenu dans le
//   navigateur) : inscrits, abonnés (Stripe), chiffre d'affaires (Stripe),
//   visites, URSSAF, agenda, Prép'AdJuris, site (Framer), Render, emails
//   (Brevo), dernière actu, vérifications, parrainage, ambassadeurs.
// - Un clic sur un encart ouvre la rubrique correspondante de la console.
// - Uniquement NAVIRE : site navire-ai.com, API, compte Stripe et Brevo NAVIRE.
//
// Code File Framer nommé `Navire_ConsoleHub`, importé par
// Navire_ConsoleDashboard (export `ConsoleHub`). Logos des services :
// `BrandLogo` de Navire_Gestion.

import * as React from "react"
import { BrandLogo, type Brand } from "./Navire_Gestion.tsx"

const API_BASE = "https://navire-app-api.onrender.com"
const TOKEN_KEY = "navire_token"
const ADMIN_CODE = "THORKISHERE"
const WIDGETS_KEY = "navire_console_hub_widgets"
const TZ = "Europe/Paris"
const MAX = 6

// ── Couleurs (fond blanc, comme le reste de la console) ──
const C = {
    bg: "#ffffff",
    panel: "#f4f5f8",
    panelHover: "#eceef3",
    ink: "#0f172a",
    ink2: "rgba(15, 23, 42, 0.72)",
    ink3: "rgba(15, 23, 42, 0.5)",
    ink4: "rgba(15, 23, 42, 0.38)",
    hair: "rgba(15, 23, 42, 0.08)",
    accent: "#1d4ed8",
    blue: "#4F7DFF",
    ok: "#0f8a5f",
    warn: "#b26a00",
    bad: "#d4343b",
    navy: "#0b1020",
}
const FONT = "'Inter', system-ui, -apple-system, sans-serif"
const MONO = "'IBM Plex Mono', ui-monospace, monospace"

// ── Données ──

function getToken(): string {
    try {
        return localStorage.getItem(TOKEN_KEY) || ""
    } catch {
        return ""
    }
}

const memo = new Map<string, { at: number; data: any }>()

async function api(path: string): Promise<any> {
    const res = await fetch(`${API_BASE}${path}`, {
        headers: { Authorization: `Bearer ${getToken()}`, "X-Admin-Code": ADMIN_CODE },
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
}

// Une route par encart ; les réponses sont gardées une minute pour que le
// retour sur l'accueil soit immédiat.
function useApi(path: string | null, nonce: number): { data: any; loading: boolean; error: boolean } {
    const hit = path ? memo.get(path) : undefined
    const [state, setState] = React.useState<{ data: any; loading: boolean; error: boolean }>({
        data: hit?.data ?? null,
        loading: !!path && !hit,
        error: false,
    })
    React.useEffect(() => {
        if (!path) return
        const cached = memo.get(path)
        if (cached && nonce === 0 && Date.now() - cached.at < 60000) {
            setState({ data: cached.data, loading: false, error: false })
            return
        }
        let alive = true
        setState((s) => ({ ...s, loading: true }))
        const url = nonce > 0 ? path + (path.includes("?") ? "&" : "?") + "fresh=true" : path
        api(url)
            .then((d) => {
                memo.set(path, { at: Date.now(), data: d })
                if (alive) setState({ data: d, loading: false, error: false })
            })
            .catch(() => alive && setState((s) => ({ ...s, loading: false, error: true })))
        return () => {
            alive = false
        }
    }, [path, nonce])
    return state
}

// ── Formatage ──

const nf = new Intl.NumberFormat("fr-FR")
function num(n: number | null | undefined): string {
    return n == null ? "—" : nf.format(n)
}
function euros(cents: number | null | undefined): string {
    if (cents == null) return "—"
    const v = cents / 100
    return v.toLocaleString("fr-FR", { minimumFractionDigits: Math.abs(v) < 1000 && v % 1 ? 2 : 0, maximumFractionDigits: Math.abs(v) < 1000 ? 2 : 0 }) + " €"
}
function cap(s: string) {
    return s.charAt(0).toUpperCase() + s.slice(1)
}
function dateFr(iso: string, o: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }) {
    return new Date(iso.length === 10 ? iso + "T12:00:00" : iso).toLocaleDateString("fr-FR", { timeZone: TZ, ...o })
}
function since(iso?: string | null): string {
    if (!iso) return ""
    const s = (Date.now() - new Date(iso).getTime()) / 1000
    if (s < 60) return "à l'instant"
    if (s < 3600) return `il y a ${Math.floor(s / 60)} min`
    if (s < 86400) return `il y a ${Math.floor(s / 3600)} h`
    const d = Math.floor(s / 86400)
    return d === 1 ? "hier" : `il y a ${d} j`
}
function dayKey(d: Date) {
    return d.toLocaleDateString("en-CA", { timeZone: TZ })
}
function initials(name: string) {
    const p = (name || "?").replace(/[^\p{L}\p{N} ]/gu, " ").trim().split(/\s+/)
    return ((p[0]?.[0] || "?") + (p[1]?.[0] || "")).toUpperCase()
}
function hue(s: string) {
    let h = 0
    for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 360
    return h
}
const asset = (name: string) => `url("${API_BASE}/assets/${name}")`

// ── Encarts ──

type WKey =
    | "inscrits"
    | "abonnes"
    | "ca"
    | "visites"
    | "urssaf"
    | "agenda"
    | "adjuris"
    | "site"
    | "render"
    | "emails"
    | "actu"
    | "verifs"
    | "parrainage"
    | "ambassadeurs"

interface WDef {
    label: string
    desc: string
    go: string
    art?: string // visuel 3D (assets NAVIRE)
    brand?: Brand // ou logo du service
}

const WIDGETS: Record<WKey, WDef> = {
    inscrits: { label: "Inscrits", desc: "Comptes créés, derniers arrivés", go: "users", art: "files-cristal.png" },
    abonnes: { label: "Abonnés", desc: "Abonnements Stripe actifs et revenu mensuel", go: "gestion", brand: "stripe" },
    ca: { label: "Chiffre d'affaires", desc: "Encaissé ce mois sur Stripe", go: "urssaf", brand: "stripe" },
    visites: { label: "Visites", desc: "Aujourd'hui sur navire-ai.com (pixel interne)", go: "visites", art: "profil-qcm.png" },
    urssaf: { label: "URSSAF", desc: "Prochaine déclaration et cotisations", go: "urssaf", brand: "urssaf" },
    agenda: { label: "Agenda", desc: "Séances des cours particuliers du mois", go: "agenda", art: "home-agenda.png" },
    adjuris: { label: "Cours particuliers", desc: "Élèves inscrits et impayés", go: "adjuris", art: "certification.png" },
    site: { label: "Site", desc: "navire-ai.com et l'API : en ligne, certificat", go: "gestion", brand: "framer" },
    render: { label: "Render", desc: "Dernier déploiement de l'API", go: "gestion", brand: "render" },
    emails: { label: "Emails", desc: "Envois Brevo sur 30 jours", go: "mails", brand: "brevo" },
    actu: { label: "Dernière actu", desc: "Dernière actu publiée dans la veille", go: "actus", art: "NAVIRE_Articles_icon.png" },
    verifs: { label: "Vérifications", desc: "Statuts étudiants à vérifier", go: "categories", art: "profil-rang.png" },
    parrainage: { label: "Parrainage", desc: "Filleuls et récompenses", go: "parrainage", art: "files-diamant.png" },
    ambassadeurs: { label: "Ambassadeurs", desc: "Candidatures et commissions", go: "ambassadeurs", art: "profil-deepwork.png" },
}
const ORDER = Object.keys(WIDGETS) as WKey[]
const DEFAULT: WKey[] = ["inscrits", "agenda", "abonnes", "visites", "ca", "urssaf"]

// Route de chaque encart (les autres lisent les données déjà chargées par
// la console : comptes, élèves, agenda, vérifications…).
const PATHS: Partial<Record<WKey, string>> = {
    abonnes: "/admin/gestion/stripe",
    ca: "/admin/gestion/stripe",
    visites: "/admin/gestion/visites?days=1",
    urssaf: "/admin/gestion/urssaf",
    site: "/admin/gestion/sites",
    render: "/admin/gestion/render",
    emails: "/admin/gestion/brevo",
    actu: "/veille/actus?limit=1&kind=actu",
}

function readWidgets(): WKey[] {
    try {
        const v = JSON.parse(localStorage.getItem(WIDGETS_KEY) || "null")
        if (Array.isArray(v)) return v.filter((k) => k in WIDGETS).slice(0, MAX) as WKey[]
    } catch {}
    return DEFAULT
}

// ── Styles (survol, tailles relatives à l'encart) ──

const CSS = `
.nvh{--cell:220px;--gap:18px;--r:22px}
.nvh *{box-sizing:border-box}
@keyframes nvh-rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes nvh-pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.4;transform:scale(.75)}}
@keyframes nvh-sweep{from{transform:translateX(-100%)}to{transform:translateX(260%)}}
@keyframes nvh-shimmer{from{background-position:150% 0}to{background-position:-50% 0}}
.nvh-grid{display:grid;grid-template-columns:repeat(4,var(--cell));grid-auto-rows:var(--cell);gap:var(--gap)}
.nvh.is-sm .nvh-grid{grid-template-columns:repeat(2,var(--cell));grid-auto-flow:row dense}
.nvh-w{position:relative;container-type:size;min-width:0;display:flex;flex-direction:column;padding:18px;border-radius:var(--r);background:${C.panel};overflow:hidden;cursor:pointer;border:0;text-align:left;font:inherit;color:inherit;transition:background .25s,transform .3s cubic-bezier(.2,.8,.2,1),box-shadow .25s;animation:nvh-rise .5s cubic-bezier(.2,.8,.2,1) both}
.nvh-w:hover{background:${C.panelHover};transform:translateY(-2px)}
.nvh-w:focus-visible{outline:2px solid ${C.blue};outline-offset:2px}
.nvh.is-sm .nvh-w{padding:14px;border-radius:18px}
.nvh-wh{display:flex;align-items:center;gap:9px;flex-shrink:0;min-width:0}
.nvh-ico{width:clamp(22px,13cqw,34px);height:clamp(22px,13cqw,34px);flex-shrink:0;background:center/contain no-repeat;transition:transform .4s cubic-bezier(.2,.8,.2,1)}
.nvh-w:hover .nvh-ico{transform:translateY(-2px) scale(1.06) rotate(-3deg)}
.nvh-lbl{font-family:${MONO};font-size:9.5px;font-weight:600;letter-spacing:1.3px;text-transform:uppercase;color:${C.ink4};white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.nvh.is-sm .nvh-lbl{font-size:8.5px;letter-spacing:.5px}
.nvh-go{margin-left:auto;width:14px;height:14px;color:${C.ink4};opacity:0;transform:translate(-3px,3px);transition:opacity .2s,transform .25s;flex-shrink:0}
.nvh-w:hover .nvh-go{opacity:1;transform:none}
.nvh-wb{margin-top:auto;min-height:0;display:flex;flex-direction:column}
.nvh-big{font-size:clamp(28px,19cqw,58px);font-weight:300;letter-spacing:-.04em;line-height:1;font-variant-numeric:tabular-nums;color:${C.ink};white-space:nowrap}
.nvh-big small{font-size:.38em;font-weight:400;letter-spacing:0;color:${C.ink3};margin-left:4px}
.nvh-t{font-size:clamp(13px,7.4cqw,21px);font-weight:600;letter-spacing:-.02em;line-height:1.25;color:${C.ink};display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}
.nvh-s{margin-top:6px;font-size:clamp(10.5px,5cqw,13px);color:${C.ink3};line-height:1.45;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden}
.nvh-s b{color:${C.ink2};font-weight:600}
.nvh-kick{margin-bottom:8px;font-size:clamp(9.5px,4.4cqw,11px);font-weight:650;letter-spacing:.6px;text-transform:uppercase;color:var(--c,${C.ink3})}
.nvh-faces{display:flex;margin-top:12px}
.nvh-faces span{width:clamp(20px,11cqw,28px);height:clamp(20px,11cqw,28px);margin-right:-6px;border-radius:50%;box-shadow:0 0 0 2px ${C.panel};display:inline-flex;align-items:center;justify-content:center;font-size:clamp(8px,4cqw,10.5px);font-weight:700;color:#fff}
.nvh-w:hover .nvh-faces span{box-shadow:0 0 0 2px ${C.panelHover}}
.nvh-bar{height:3px;border-radius:9px;background:rgba(15,23,42,.08);margin-top:12px;overflow:hidden}
.nvh-bar i{position:relative;display:block;height:100%;border-radius:9px;overflow:hidden;background:linear-gradient(90deg,#4F7DFF,#9DBBFF);transition:width 1s cubic-bezier(.2,.8,.2,1) .3s}
.nvh-bar i::after{content:'';position:absolute;top:0;bottom:0;left:0;width:45%;background:linear-gradient(90deg,transparent,rgba(255,255,255,.8),transparent);animation:nvh-sweep 2.2s ease-in-out infinite}
.nvh-live{display:inline-block;width:7px;height:7px;border-radius:50%;background:${C.ok};margin-right:6px;vertical-align:1px;animation:nvh-pulse 1.6s ease-in-out infinite}
.nvh-dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:6px;vertical-align:1px}
.nvh-skel{border-radius:8px;background:linear-gradient(90deg,rgba(15,23,42,.05) 25%,rgba(15,23,42,.09) 37%,rgba(15,23,42,.05) 63%);background-size:400% 100%;animation:nvh-shimmer 1.4s ease infinite}
.nvh-w.is-white{background:#fff;box-shadow:0 1px 2px rgba(15,23,42,.06),0 10px 30px rgba(15,23,42,.08),inset 0 0 0 1px rgba(15,23,42,.06)}
.nvh-w.is-white:hover{background:#fff;box-shadow:0 2px 4px rgba(15,23,42,.06),0 16px 40px rgba(15,23,42,.12),inset 0 0 0 1px rgba(15,23,42,.06)}
.nvh-w.is-empty{align-items:center;justify-content:center;gap:8px;background:transparent;box-shadow:inset 0 0 0 1.5px rgba(15,23,42,.1);color:${C.ink4};font-size:12px;font-weight:500}
.nvh-w.is-empty:hover{box-shadow:inset 0 0 0 1.5px rgba(79,125,255,.5);color:${C.accent};background:rgba(79,125,255,.04)}
.nvh-cal-nav{width:24px;height:24px;border:0;border-radius:8px;background:${C.panel};color:${C.ink2};display:inline-flex;align-items:center;justify-content:center;cursor:pointer;padding:0}
.nvh-cal-nav:hover{background:${C.panelHover};color:${C.ink}}
.nvh-ann{position:relative;overflow:hidden;border-radius:var(--r);isolation:isolate;animation:nvh-rise .5s cubic-bezier(.2,.8,.2,1) both;background:${C.navy}}
.nvh.is-sm .nvh-ann{border-radius:18px}
.nvh-slide{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:flex-end;padding:30px 18px 18px;border-radius:inherit;container-type:size;color:#fff;opacity:0;visibility:hidden;transition:opacity .8s cubic-bezier(.2,.8,.2,1),visibility 0s .8s}
.nvh-slide.is-on{opacity:1;visibility:visible;transition:opacity .8s cubic-bezier(.2,.8,.2,1)}
.nvh-slide>*{position:relative}
.nvh-tag{align-self:flex-start;display:inline-flex;align-items:center;gap:6px;height:22px;margin-bottom:auto;padding:0 9px 0 4px;border-radius:99px;background:rgba(255,255,255,.14);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);font-size:10px;font-weight:650}
.nvh-medal{width:clamp(36px,22cqw,60px);height:clamp(36px,22cqw,60px);margin:0 0 14px;background:center/contain no-repeat}
.nvh-slide h2{margin:0;font-size:clamp(16px,10cqw,26px);font-weight:650;letter-spacing:-.03em;line-height:1.15}
.nvh-slide p{margin:8px 0 0;font-size:clamp(11px,5.4cqw,13.5px);line-height:1.5;color:rgba(255,255,255,.78);display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:5;overflow:hidden}
.nvh-cta{display:inline-flex;align-items:center;justify-content:center;gap:6px;height:34px;margin-top:16px;padding:0 14px;border:0;border-radius:99px;background:#fff;color:${C.ink};font:inherit;font-size:12px;font-weight:650;cursor:pointer;transition:transform .2s}
.nvh-cta:hover{transform:translateY(-1px)}
.nvh-bars{position:absolute;z-index:3;left:16px;right:16px;top:14px;display:flex;gap:4px}
.nvh-bars button{flex:1;height:3px;padding:0;border:0;border-radius:9px;background:rgba(255,255,255,.25);cursor:pointer;transition:background .3s}
.nvh-bars button.is-on{background:#fff}
.nvh-hello small{display:block;font-family:${MONO};font-size:9.5px;font-weight:600;letter-spacing:1.3px;text-transform:uppercase;color:${C.ink4}}
.nvh-hello h1{margin:6px 0 0;font-size:clamp(19px,calc(var(--cell)*.095),30px);font-weight:300;letter-spacing:-.03em;line-height:1.15;color:${C.ink2}}
.nvh-hello h1 b{font-weight:650;color:${C.ink}}
.nvh-ghost{display:inline-flex;align-items:center;gap:7px;height:30px;padding:0 14px;border:0;border-radius:99px;background:transparent;font:inherit;font-size:11.5px;font-weight:500;color:${C.ink4};cursor:pointer;transition:background .2s,color .2s}
.nvh-ghost:hover{background:${C.panel};color:${C.ink}}
.nvh-orow{display:flex;align-items:center;gap:10px;width:100%;height:44px;padding:0 10px;border:0;border-radius:12px;background:${C.panel};font:inherit;color:${C.ink};text-align:left;cursor:pointer;transition:background .15s}
.nvh-orow:hover{background:${C.panelHover}}
.nvh-orow:disabled{opacity:.4;cursor:default}
.nvh-mini{width:26px;height:26px;border:0;border-radius:8px;background:transparent;color:${C.ink3};display:inline-flex;align-items:center;justify-content:center;cursor:pointer;padding:0;flex-shrink:0}
.nvh-mini:hover{background:#fff;color:${C.ink}}
.nvh-mini:disabled{opacity:.3;cursor:default;background:transparent}
`

// ── Icônes au trait ──

function Svg({ d, size = 14, sw = 2 }: { d: string; size?: number; sw?: number }) {
    return (
        <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={sw} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
            <path d={d} />
        </svg>
    )
}
const I = {
    go: "M7 17 17 7M8 7h9v9",
    right: "m9 18 6-6-6-6",
    left: "m15 18-6-6 6-6",
    up: "m18 15-6-6-6 6",
    down: "m6 9 6 6 6-6",
    x: "M18 6 6 18M6 6l12 12",
    plus: "M12 5v14M5 12h14",
    sliders: "M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6",
    refresh: "M21 12a9 9 0 1 1-2.64-6.36L21 8M21 3v5h-5",
    menu: "M4 6h16M4 12h16M4 18h16",
}

// ── Composant principal ──

export function ConsoleHub({
    go,
    overview,
    loading,
    onRefresh,
    onMenu,
}: {
    go: (view: any) => void
    overview: any
    loading?: boolean
    onRefresh?: () => void
    onMenu?: () => void
}) {
    const rootRef = React.useRef<HTMLDivElement>(null)
    const [box, setBox] = React.useState({ w: 1200, h: 760 })
    const [widgets, setWidgets] = React.useState<WKey[]>(DEFAULT)
    const [editing, setEditing] = React.useState(false)
    const [nonce, setNonce] = React.useState(0)

    React.useEffect(() => {
        setWidgets(readWidgets())
        if (typeof document !== "undefined" && !document.getElementById("navire-console-hub")) {
            const s = document.createElement("style")
            s.id = "navire-console-hub"
            s.textContent = CSS
            document.head.appendChild(s)
        }
    }, [])

    React.useLayoutEffect(() => {
        const el = rootRef.current
        if (!el) return
        const measure = () => setBox({ w: el.clientWidth, h: el.clientHeight })
        measure()
        if (typeof ResizeObserver === "undefined") return
        const ro = new ResizeObserver(measure)
        ro.observe(el)
        return () => ro.disconnect()
    }, [])

    function save(next: WKey[]) {
        setWidgets(next)
        try {
            localStorage.setItem(WIDGETS_KEY, JSON.stringify(next))
        } catch {}
    }

    // Taille des encarts : la grille tient dans l'écran sous le header.
    const sm = box.w < 720
    let gap: number, padX: number, cell: number
    if (!sm) {
        gap = Math.round(Math.max(14, Math.min(22, box.w / 70)))
        padX = Math.max(28, Math.round(box.w * 0.05))
        const chrome = 64 + 52 // « Bonjour » au-dessus, « Personnaliser » dessous
        cell = Math.floor(Math.min((box.w - 2 * padX - 3 * gap) / 4, (box.h - 48 - chrome - gap) / 2))
        cell = Math.max(150, Math.min(300, cell))
    } else {
        gap = 12
        padX = 18
        cell = Math.max(130, Math.min(240, Math.floor((box.w - 2 * padX - gap) / 2)))
    }
    const radius = Math.round(Math.max(16, Math.min(24, cell / 10)))
    const gridW = sm ? 2 * cell + gap : 4 * cell + 3 * gap

    // Données des encarts affichés (et de la carte « À traiter »).
    const need = new Set<string>()
    widgets.forEach((k) => PATHS[k] && need.add(PATHS[k]!))
    ;["/admin/gestion/urssaf", "/admin/gestion/stripe", "/admin/gestion/sites", "/admin/gestion/render"].forEach((p) => need.add(p))
    const stripe = useApi(need.has("/admin/gestion/stripe") ? "/admin/gestion/stripe" : null, nonce)
    const visites = useApi(need.has(PATHS.visites!) ? PATHS.visites! : null, nonce)
    const urssaf = useApi("/admin/gestion/urssaf", nonce)
    const sites = useApi("/admin/gestion/sites", nonce)
    const render = useApi("/admin/gestion/render", nonce)
    const brevo = useApi(need.has(PATHS.emails!) ? PATHS.emails! : null, nonce)
    const actu = useApi(need.has(PATHS.actu!) ? PATHS.actu! : null, nonce)
    const ctx: Ctx = { ov: overview, stripe, visites, urssaf, sites, render, brevo, actu }

    const me = overview?.me
    const name = me?.username || me?.prenom || ""
    const today = cap(new Date().toLocaleDateString("fr-FR", { timeZone: TZ, weekday: "long", day: "numeric", month: "long" }))

    const slots: (WKey | null)[] = [...widgets]
    while (slots.length < MAX) slots.push(null)

    function refresh() {
        memo.clear()
        setNonce((n) => n + 1)
        onRefresh?.()
    }

    return (
        <div
            ref={rootRef}
            className={"nvh" + (sm ? " is-sm" : "")}
            style={
                {
                    "--cell": cell + "px",
                    "--gap": gap + "px",
                    "--r": radius + "px",
                    position: "relative",
                    width: "100%",
                    height: "100%",
                    minHeight: sm ? undefined : 560,
                    overflowY: "auto",
                    overflowX: "hidden",
                    fontFamily: FONT,
                    color: C.ink,
                    WebkitFontSmoothing: "antialiased",
                } as React.CSSProperties
            }
        >
            <div
                style={{
                    minHeight: "100%",
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                    justifyContent: sm ? "flex-start" : "center",
                    padding: sm ? `16px ${padX}px 32px` : `24px ${padX}px`,
                    filter: editing ? "blur(6px)" : "none",
                    transition: "filter .35s",
                }}
            >
                <div className="nvh-hello" style={{ width: gridW, marginBottom: gap + 6, display: "flex", alignItems: "flex-end", gap: 10, animation: "nvh-rise .5s both" }}>
                    {onMenu && (
                        <button className="nvh-mini" onClick={onMenu} aria-label="Ouvrir le menu" style={{ width: 34, height: 34, background: C.panel, marginBottom: 2 }}>
                            <Svg d={I.menu} size={16} />
                        </button>
                    )}
                    <div style={{ flex: 1, minWidth: 0 }}>
                        <small>{today}</small>
                        <h1>
                            Bonjour{name ? ", " : ""}
                            {name && <b>{name}</b>}
                        </h1>
                    </div>
                    <button className="nvh-ghost" onClick={refresh} aria-label="Actualiser" title="Actualiser" style={{ padding: "0 10px" }}>
                        <span style={{ display: "inline-flex", animation: loading ? "nvspin .9s linear infinite" : "none" }}>
                            <Svg d={I.refresh} size={14} />
                        </span>
                    </button>
                </div>

                <div className="nvh-grid">
                    <Announcements ctx={ctx} go={go} style={sm ? { gridColumn: 1, gridRow: "span 2" } : { gridColumn: 1, gridRow: "1 / span 2" }} />
                    {slots.map((k, i) => {
                        const pos: React.CSSProperties = sm ? {} : { gridColumn: 2 + (i % 3), gridRow: 1 + Math.floor(i / 3) }
                        const delay = { animationDelay: `${0.04 * (i + 1)}s` }
                        if (!k)
                            return (
                                <button key={"empty-" + i} className="nvh-w is-empty" style={{ ...pos, ...delay }} onClick={() => setEditing(true)}>
                                    <Svg d={I.plus} size={18} />
                                    Ajouter un encart
                                </button>
                            )
                        return <Widget key={k} k={k} ctx={ctx} go={go} style={{ ...pos, ...delay }} />
                    })}
                </div>

                <div style={{ display: "flex", justifyContent: "center", marginTop: gap + 6 }}>
                    <button className="nvh-ghost" onClick={() => setEditing(true)}>
                        <Svg d={I.sliders} size={14} />
                        Personnaliser
                    </button>
                </div>
            </div>

            {editing && <Customize value={widgets} onChange={save} onClose={() => setEditing(false)} sm={sm} />}
        </div>
    )
}

// ── Données partagées par les encarts ──

interface Ld {
    data: any
    loading: boolean
    error: boolean
}
interface Ctx {
    ov: any
    stripe: Ld
    visites: Ld
    urssaf: Ld
    sites: Ld
    render: Ld
    brevo: Ld
    actu: Ld
}

function Head({ k }: { k: WKey }) {
    const w = WIDGETS[k]
    return (
        <div className="nvh-wh">
            {w.brand ? (
                <span className="nvh-ico" style={{ display: "inline-flex" }}>
                    <BrandLogo brand={w.brand} size="100%" />
                </span>
            ) : (
                <span className="nvh-ico" style={{ backgroundImage: asset(w.art!) }} />
            )}
            <span className="nvh-lbl">{w.label}</span>
            <span className="nvh-go">
                <Svg d={I.go} size={14} />
            </span>
        </div>
    )
}

function Skel({ w = "60%", h = 14, mt = 8 }: { w?: number | string; h?: number; mt?: number }) {
    return <div className="nvh-skel" style={{ width: w, height: h, marginTop: mt }} />
}

function Tile({ k, go, style, children, white }: { k: WKey; go: (v: any) => void; style?: React.CSSProperties; children: React.ReactNode; white?: boolean }) {
    return (
        <div
            role="button"
            tabIndex={0}
            className={"nvh-w" + (white ? " is-white" : "")}
            style={style}
            onClick={() => go(WIDGETS[k].go)}
            onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault()
                    go(WIDGETS[k].go)
                }
            }}
            aria-label={WIDGETS[k].label}
        >
            <Head k={k} />
            <div className="nvh-wb">{children}</div>
        </div>
    )
}

function Loading() {
    return (
        <>
            <Skel w="55%" h={34} mt={0} />
            <Skel w="80%" h={11} />
        </>
    )
}

function Widget({ k, ctx, go, style }: { k: WKey; ctx: Ctx; go: (v: any) => void; style?: React.CSSProperties }) {
    if (k === "agenda") return <AgendaTile ctx={ctx} go={go} style={style} />
    return (
        <Tile k={k} go={go} style={style}>
            <WidgetBody k={k} ctx={ctx} />
        </Tile>
    )
}

function WidgetBody({ k, ctx }: { k: WKey; ctx: Ctx }) {
    const ov = ctx.ov
    const now = Date.now()

    switch (k) {
        case "inscrits": {
            const users: any[] | null = ov?.users ?? null
            if (!users) return <Loading />
            const t = dayKey(new Date())
            const today = users.filter((u) => u.created_at && dayKey(new Date(u.created_at)) === t).length
            const week = users.filter((u) => u.created_at && now - new Date(u.created_at).getTime() < 7 * 86400000).length
            const last = [...users].filter((u) => u.created_at).sort((a, b) => +new Date(b.created_at) - +new Date(a.created_at)).slice(0, 5)
            return (
                <>
                    <div className="nvh-big">{num(users.length)}</div>
                    <div className="nvh-s">
                        <b>+{num(week)}</b> cette semaine · <b>+{num(today)}</b> aujourd'hui
                    </div>
                    <div className="nvh-faces">
                        {last.map((u) => (
                            <span key={u.id} title={u.username} style={{ background: `hsl(${hue(u.username || u.email || "")} 62% 52%)` }}>
                                {initials(u.username || u.email)}
                            </span>
                        ))}
                    </div>
                </>
            )
        }
        case "abonnes": {
            const s = ctx.stripe.data
            if (ctx.stripe.loading && !s) return <Loading />
            const sub = s?.subscriptions
            if (!s?.configured || !sub) {
                const users: any[] = ov?.users || []
                const pay = users.filter((u) => u.subscription_tier && u.subscription_tier !== "free").length
                return (
                    <>
                        <div className="nvh-big">{ov?.users ? num(pay) : "—"}</div>
                        <div className="nvh-s">{s && !s.configured ? "Stripe non relié · d'après les comptes" : "Abonnés payants"}</div>
                    </>
                )
            }
            return (
                <>
                    <div className="nvh-big">{num(sub.active + (sub.trialing || 0))}</div>
                    <div className="nvh-s">
                        <b>{euros(sub.mrr)}</b> par mois{sub.past_due ? <> · <span style={{ color: C.bad, fontWeight: 600 }}>{sub.past_due} impayé{sub.past_due > 1 ? "s" : ""}</span></> : sub.trialing ? ` · ${sub.trialing} en essai` : ""}
                    </div>
                </>
            )
        }
        case "ca": {
            const s = ctx.stripe.data
            if (ctx.stripe.loading && !s) return <Loading />
            if (!s?.configured) return <Note>Stripe non relié</Note>
            const r30 = s.revenue_30d
            const month = cap(new Date().toLocaleDateString("fr-FR", { timeZone: TZ, month: "long" }))
            return (
                <>
                    <div className="nvh-kick" style={{ ["--c" as any]: C.accent }}>{month}</div>
                    <div className="nvh-big" style={{ fontSize: "clamp(24px,15cqw,46px)" }}>{euros(s.revenue_month)}</div>
                    <div className="nvh-s">{r30 ? <>Net 30 j <b>{euros(r30.net)}</b>{r30.fees ? ` · frais ${euros(r30.fees)}` : ""}</> : "Encaissé ce mois"}</div>
                </>
            )
        }
        case "visites": {
            const v = ctx.visites.data
            if (ctx.visites.loading && !v) return <Loading />
            if (!v) return <Note>Visites indisponibles</Note>
            if (!v.tracking_total) return <Note>Pixel installé : les premières visites arrivent.</Note>
            const views = v.summary?.views || 0
            const prev = v.previous?.views || 0
            const diff = prev ? Math.round(((views - prev) / prev) * 100) : null
            const live = v.live?.visitors || 0
            return (
                <>
                    <div className="nvh-big">
                        {num(views)}
                        <small>vues</small>
                    </div>
                    <div className="nvh-s">
                        <b>{num(v.summary?.visitors || 0)}</b> visiteurs aujourd'hui
                        {diff != null && <span style={{ color: diff >= 0 ? C.ok : C.bad, fontWeight: 600 }}> · {diff >= 0 ? "+" : ""}{diff} %</span>}
                    </div>
                    <div className="nvh-s" style={{ marginTop: 4 }}>
                        {live ? <span className="nvh-live" /> : <span className="nvh-dot" style={{ background: "rgba(15,23,42,.18)" }} />}
                        {live ? `${live} en ce moment` : "Personne en ce moment"}
                    </div>
                </>
            )
        }
        case "urssaf": {
            const u = ctx.urssaf.data
            if (ctx.urssaf.loading && !u) return <Loading />
            const nd = u?.next_due
            if (!nd) return <Note>Aucune échéance</Note>
            const late = nd.status === "en_retard"
            const todo = nd.status === "a_declarer" || late
            const tone = late ? C.bad : todo ? C.warn : C.accent
            return (
                <>
                    <div className="nvh-kick" style={{ ["--c" as any]: tone }}>
                        {nd.label} · {late ? "en retard" : todo ? "à déclarer" : "en cours"}
                    </div>
                    <div className="nvh-big" style={{ fontSize: "clamp(24px,15cqw,46px)" }}>{euros(nd.cotisations)}</div>
                    <div className="nvh-s">
                        Avant le <b>{dateFr(nd.due, { day: "numeric", month: "long" })}</b> · CA {euros(nd.ca)}
                    </div>
                </>
            )
        }
        case "adjuris": {
            const etu = ov?.etudiants
            if (!etu) return ov ? <Note>Indisponible</Note> : <Loading />
            const items: any[] = etu.items || []
            const imp = items.filter((e) => e.a_un_impaye).length
            const al = (ov.alertes || []).filter((a: any) => a.niveau !== "info").length
            return (
                <>
                    <div className="nvh-big">
                        {num(items.length)}
                        <small>élèves</small>
                    </div>
                    <div className="nvh-s">
                        {imp ? <span style={{ color: C.bad, fontWeight: 600 }}>{imp} impayé{imp > 1 ? "s" : ""}</span> : "Aucun impayé"}
                        {al ? ` · ${al} alerte${al > 1 ? "s" : ""}` : ""}
                    </div>
                </>
            )
        }
        case "site": {
            const st = ctx.sites.data
            if (ctx.sites.loading && !st) return <Loading />
            const list: any[] = st?.sites || []
            if (!list.length) return <Note>Indisponible</Note>
            const down = list.filter((x) => !x.ok)
            const main = list[0]
            const ssl = Math.min(...list.map((x) => (x.ssl_days == null ? 999 : x.ssl_days)))
            return (
                <>
                    <div className="nvh-t" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                        <span className={down.length ? "nvh-dot" : "nvh-live"} style={{ background: down.length ? C.bad : C.ok, margin: 0 }} />
                        {down.length ? `${down.map((x) => x.name).join(", ")} injoignable` : "En ligne"}
                    </div>
                    <div className="nvh-s">
                        {main.host}
                        {main.ms != null ? ` · ${main.ms} ms` : ""}
                        {ssl < 999 ? <> · certificat <b style={{ color: ssl < 14 ? C.bad : undefined }}>{ssl} j</b></> : ""}
                    </div>
                </>
            )
        }
        case "render": {
            const r = ctx.render.data
            if (ctx.render.loading && !r) return <Loading />
            if (!r?.configured)
                return (
                    <>
                        <div className="nvh-t">Clé API à ajouter</div>
                        <div className="nvh-s">
                            <b>RENDER_API_KEY</b> sur Render{r?.current?.commit ? ` · en ligne : ${String(r.current.commit).slice(0, 7)}` : ""}
                        </div>
                    </>
                )
            const svc = (r.services || [])[0]
            const d = svc?.deploys?.[0]
            if (!d) return <Note>Aucun déploiement</Note>
            const st = DEPLOY[d.status] || { label: d.status, c: C.ink3 }
            return (
                <>
                    <div className="nvh-kick" style={{ ["--c" as any]: st.c }}>{st.label}</div>
                    <div className="nvh-t" style={{ WebkitLineClamp: 2 }}>{d.message || svc.name}</div>
                    <div className="nvh-s">
                        {since(d.finished_at || d.created_at)}
                        {d.commit ? ` · ${d.commit}` : ""}
                    </div>
                </>
            )
        }
        case "emails": {
            const b = ctx.brevo.data
            if (ctx.brevo.loading && !b) return <Loading />
            if (!b?.configured) return <Note>Brevo non relié</Note>
            const t = b.transac
            const credits = (b.account?.plans || []).find((p: any) => p.credits != null)
            return (
                <>
                    <div className="nvh-big">
                        {num(t?.delivered ?? null)}
                        <small>emails</small>
                    </div>
                    <div className="nvh-s">
                        30 jours{t?.open_rate != null ? <> · ouverture <b>{String(t.open_rate).replace(".", ",")} %</b></> : ""}
                    </div>
                    {credits && <div className="nvh-s" style={{ marginTop: 2 }}>{num(credits.credits)} crédits restants</div>}
                </>
            )
        }
        case "actu": {
            const a = ctx.actu.data?.items?.[0]
            if (ctx.actu.loading && !a) return <Loading />
            if (!a) return <Note>Aucune actu</Note>
            return (
                <>
                    <div className="nvh-kick" style={{ ["--c" as any]: CAT[a.category] || C.accent }}>{a.category_label}</div>
                    <div className="nvh-t">{a.title}</div>
                    <div className="nvh-s">
                        {a.source_name || "NAVIRE"}
                        {a.published_at ? ` · ${dateFr(a.published_at)}` : ""}
                    </div>
                </>
            )
        }
        case "verifs": {
            if (!ov) return <Loading />
            const n = ov.verifications
            return (
                <>
                    <div className="nvh-big" style={{ color: n ? C.warn : C.ink }}>{num(n)}</div>
                    <div className="nvh-s">{n ? "Statuts étudiants à vérifier" : "Aucune vérification en attente"}</div>
                </>
            )
        }
        case "parrainage": {
            const p = ov?.parrainage
            if (!p) return ov ? <Note>Indisponible</Note> : <Loading />
            return (
                <>
                    <div className="nvh-big">
                        {num(p.referrals ?? 0)}
                        <small>filleuls</small>
                    </div>
                    <div className="nvh-s">
                        <b>{euros(p.rewards?.pending_cents || 0)}</b> de récompenses en attente
                    </div>
                </>
            )
        }
        case "ambassadeurs": {
            const a = ov?.ambassadeurs
            if (!a) return ov ? <Note>Indisponible</Note> : <Loading />
            const pending = a.ambassadors?.pending || 0
            return (
                <>
                    <div className="nvh-big" style={{ color: pending ? C.warn : C.ink }}>{num(pending)}</div>
                    <div className="nvh-s">
                        candidature{pending > 1 ? "s" : ""} à examiner · <b>{euros(a.commissions?.available_cents || 0)}</b> à verser
                    </div>
                </>
            )
        }
    }
    return null
}

function Note({ children }: { children: React.ReactNode }) {
    return <div className="nvh-s" style={{ marginTop: 0 }}>{children}</div>
}

const DEPLOY: Record<string, { label: string; c: string }> = {
    live: { label: "En ligne", c: C.ok },
    deactivated: { label: "Remplacé", c: C.ink3 },
    build_in_progress: { label: "Construction…", c: C.accent },
    update_in_progress: { label: "Mise en ligne…", c: C.accent },
    pre_deploy_in_progress: { label: "Préparation…", c: C.accent },
    created: { label: "En file", c: C.accent },
    build_failed: { label: "Échec de construction", c: C.bad },
    update_failed: { label: "Échec de mise en ligne", c: C.bad },
    pre_deploy_failed: { label: "Échec", c: C.bad },
    canceled: { label: "Annulé", c: C.ink3 },
}
const CAT: Record<string, string> = { civil: "#2563eb", penal: "#1d4ed8", public: "#0891b2", affaires: "#c2410c", general: "#6d28d9" }

// ── Agenda : mois en cours, points sur les jours de séance ──

function AgendaTile({ ctx, go, style }: { ctx: Ctx; go: (v: any) => void; style?: React.CSSProperties }) {
    const [offset, setOffset] = React.useState(0)
    const base = new Date()
    const first = new Date(base.getFullYear(), base.getMonth() + offset, 1)
    const month = cap(first.toLocaleDateString("fr-FR", { month: "long", year: "numeric" }))
    const startDow = (first.getDay() + 6) % 7
    const daysIn = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate()
    const todayK = dayKey(new Date())

    const sessions: any[] = (ctx.ov?.agenda || []).filter((s: any) => s.date_debut && s.statut !== "annulee")
    const byDay = new Map<string, number>()
    sessions.forEach((s) => {
        const k = dayKey(new Date(s.date_debut))
        byDay.set(k, (byDay.get(k) || 0) + 1)
    })
    const next = sessions
        .filter((s) => new Date(s.date_debut).getTime() > Date.now() - 2 * 3600000)
        .sort((a, b) => +new Date(a.date_debut) - +new Date(b.date_debut))[0]

    const cells: { d: number; k: string; out: boolean }[] = []
    for (let i = 0; i < 42; i++) {
        const dt = new Date(first.getFullYear(), first.getMonth(), i - startDow + 1)
        cells.push({ d: dt.getDate(), k: dayKey(dt), out: dt.getMonth() !== first.getMonth() })
    }
    const rows = Math.ceil((startDow + daysIn) / 7)
    const stop = (e: React.SyntheticEvent) => e.stopPropagation()

    return (
        <div
            role="button"
            tabIndex={0}
            className="nvh-w is-white"
            style={{ ...style, padding: "clamp(12px,7cqw,18px)" }}
            onClick={() => go("agenda")}
            onKeyDown={(e) => e.key === "Enter" && go("agenda")}
            aria-label="Agenda"
        >
            <div style={{ display: "flex", alignItems: "center", gap: 8, flexShrink: 0 }}>
                <span className="nvh-ico" style={{ backgroundImage: asset("home-agenda.png"), width: "clamp(16px,8cqw,22px)", height: "clamp(16px,8cqw,22px)" }} />
                <span style={{ fontSize: "clamp(11px,5.4cqw,13px)", fontWeight: 650 }}>Agenda</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", marginTop: "clamp(6px,4cqw,12px)", flexShrink: 0 }}>
                <span style={{ flex: 1, fontSize: "clamp(10.5px,5cqw,13px)", fontWeight: 650 }}>{month}</span>
                <button className="nvh-cal-nav" aria-label="Mois précédent" onClick={(e) => (stop(e), setOffset(offset - 1))}>
                    <Svg d={I.left} size={12} />
                </button>
                <button className="nvh-cal-nav" aria-label="Mois suivant" style={{ marginLeft: 4 }} onClick={(e) => (stop(e), setOffset(offset + 1))}>
                    <Svg d={I.right} size={12} />
                </button>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(7, 1fr)", marginTop: "clamp(4px,3cqw,8px)", flexShrink: 0 }}>
                {["L", "M", "M", "J", "V", "S", "D"].map((d, i) => (
                    <span key={i} style={{ textAlign: "center", fontSize: "clamp(8px,3.6cqw,10px)", fontWeight: 600, color: C.ink4 }}>
                        {d}
                    </span>
                ))}
            </div>
            <div style={{ flex: 1, minHeight: 0, display: "grid", gridTemplateColumns: "repeat(7, 1fr)", gridTemplateRows: `repeat(${rows}, 1fr)` }}>
                {cells.slice(0, rows * 7).map((c) => {
                    const isToday = c.k === todayK
                    const n = byDay.get(c.k) || 0
                    return (
                        <span key={c.k} style={{ display: "flex", alignItems: "center", justifyContent: "center", position: "relative" }}>
                            <span
                                style={{
                                    minWidth: "clamp(18px,11cqw,28px)",
                                    height: "clamp(16px,9.5cqw,24px)",
                                    borderRadius: 7,
                                    display: "inline-flex",
                                    alignItems: "center",
                                    justifyContent: "center",
                                    fontSize: "clamp(9px,4.6cqw,12.5px)",
                                    fontWeight: isToday || n > 0 ? 700 : 500,
                                    fontVariantNumeric: "tabular-nums",
                                    background: isToday ? C.navy : "transparent",
                                    color: isToday ? "#fff" : n > 0 ? (c.out ? "rgba(79,125,255,.45)" : C.blue) : c.out ? "rgba(15,23,42,.25)" : C.ink2,
                                }}
                            >
                                {c.d}
                            </span>
                        </span>
                    )
                })}
            </div>
            {next && (
                <div style={{ flexShrink: 0, marginTop: 4, fontSize: "clamp(9.5px,4.4cqw,11.5px)", color: C.ink3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    <span className="nvh-dot" style={{ background: C.blue, width: 6, height: 6 }} />
                    {cap(dateFr(next.date_debut, { weekday: "short", day: "numeric", month: "short" }))} ·{" "}
                    {new Date(next.date_debut).toLocaleTimeString("fr-FR", { timeZone: TZ, hour: "2-digit", minute: "2-digit" })} · {next.matiere_label || next.titre}
                </div>
            )}
        </div>
    )
}

// ── Carte verticale « À traiter » ──

interface Slide {
    id: string
    tag: string
    brand?: Brand
    art: string
    title: string
    text: string
    cta: string
    go: string
    glow: string
}

function buildSlides(ctx: Ctx): Slide[] {
    const out: Slide[] = []
    const ov = ctx.ov
    const BLUE = "79,125,255"
    const RED = "235,87,87"
    const AMBER = "245,158,11"

    const nd = ctx.urssaf.data?.next_due
    if (nd && (nd.status === "a_declarer" || nd.status === "en_retard")) {
        const late = nd.status === "en_retard"
        out.push({
            id: "urssaf",
            tag: "URSSAF",
            brand: "urssaf",
            art: "home-fichiers.png",
            title: late ? `Déclaration ${nd.label} en retard` : `Déclarer le ${nd.label}`,
            text: `Chiffre d'affaires ${euros(nd.ca)}, cotisations estimées ${euros(nd.cotisations)}. ${late ? "L'échéance était le" : "À faire avant le"} ${dateFr(nd.due, { day: "numeric", month: "long" })}.`,
            cta: "Déclarer",
            go: "urssaf",
            glow: late ? RED : AMBER,
        })
    }
    const down = (ctx.sites.data?.sites || []).filter((x: any) => !x.ok)
    if (down.length)
        out.push({
            id: "site",
            tag: "Site",
            brand: "framer",
            art: "logo-navire-app.png",
            title: `${down.map((x: any) => x.name).join(", ")} ne répond pas`,
            text: down.map((x: any) => `${x.host} : ${x.status ? "erreur " + x.status : x.error || "injoignable"}`).join(" · "),
            cta: "Voir les services",
            go: "gestion",
            glow: RED,
        })
    const failed = (ctx.render.data?.services || []).filter((s: any) => /failed/.test(s.deploys?.[0]?.status || ""))
    if (failed.length)
        out.push({
            id: "render",
            tag: "Render",
            brand: "render",
            art: "profil-deepwork.png",
            title: "Le dernier déploiement a échoué",
            text: `${failed[0].name} : ${failed[0].deploys[0].message || "voir les journaux sur Render"}. La version précédente reste en ligne.`,
            cta: "Voir Render",
            go: "gestion",
            glow: RED,
        })
    const pastDue = ctx.stripe.data?.subscriptions?.past_due || 0
    if (pastDue)
        out.push({
            id: "stripe",
            tag: "Stripe",
            brand: "stripe",
            art: "files-diamant.png",
            title: `${pastDue} abonnement${pastDue > 1 ? "s" : ""} impayé${pastDue > 1 ? "s" : ""}`,
            text: "Stripe relance automatiquement ; vérifie les cartes refusées si ça dure.",
            cta: "Voir Stripe",
            go: "gestion",
            glow: AMBER,
        })
    if (ov) {
        const al = (ov.alertes || []).filter((a: any) => a.niveau !== "info")
        if (al.length)
            out.push({
                id: "adjuris",
                tag: "Cours particuliers",
                art: "certification.png",
                title: `${al.length} paiement${al.length > 1 ? "s" : ""} à surveiller`,
                text: al[0]?.message || al[0]?.titre || "Alertes de facturation des élèves des cours particuliers.",
                cta: "Ouvrir",
                go: "adjuris",
                glow: al.some((a: any) => a.niveau === "erreur") ? RED : AMBER,
            })
        if (ov.verifications)
            out.push({
                id: "verifs",
                tag: "Vérifications",
                art: "profil-rang.png",
                title: `${ov.verifications} statut${ov.verifications > 1 ? "s" : ""} à vérifier`,
                text: "Des étudiants attendent la validation de leur statut (université, niveau).",
                cta: "Vérifier",
                go: "categories",
                glow: BLUE,
            })
        const cand = ov.ambassadeurs?.ambassadors?.pending || 0
        if (cand)
            out.push({
                id: "amb",
                tag: "Ambassadeurs",
                art: "profil-deepwork.png",
                title: `${cand} candidature${cand > 1 ? "s" : ""} ambassadeur`,
                text: "À examiner dans la rubrique Ambassadeurs.",
                cta: "Examiner",
                go: "ambassadeurs",
                glow: BLUE,
            })
    }
    if (ctx.render.data && !ctx.render.data.configured)
        out.push({
            id: "render-key",
            tag: "Render",
            brand: "render",
            art: "profil-deepwork.png",
            title: "Relier Render à la console",
            text: "Ajoute RENDER_API_KEY dans les variables d'environnement du service API pour suivre les déploiements d'ici.",
            cta: "Voir les services",
            go: "gestion",
            glow: BLUE,
        })
    if (!out.length)
        out.push({
            id: "ok",
            tag: "Console",
            brand: "navire",
            art: "logo-navire-app.png",
            title: "Tout est à jour",
            text: "Aucune déclaration, aucun paiement ni aucune vérification en attente.",
            cta: "Vue d'ensemble",
            go: "overview",
            glow: BLUE,
        })
    return out
}

function Announcements({ ctx, go, style }: { ctx: Ctx; go: (v: any) => void; style?: React.CSSProperties }) {
    const slides = buildSlides(ctx)
    const [i, setI] = React.useState(0)
    const [hover, setHover] = React.useState(false)
    const n = slides.length
    const cur = Math.min(i, n - 1)
    React.useEffect(() => {
        if (n < 2 || hover) return
        const t = setTimeout(() => setI((x) => (x + 1) % n), 7000)
        return () => clearTimeout(t)
    }, [cur, n, hover])

    return (
        <div className="nvh-ann" style={style} onMouseEnter={() => setHover(true)} onMouseLeave={() => setHover(false)}>
            {n > 1 && (
                <div className="nvh-bars">
                    {slides.map((s, j) => (
                        <button key={s.id} className={j === cur ? "is-on" : ""} aria-label={s.title} onClick={() => setI(j)} />
                    ))}
                </div>
            )}
            {slides.map((s, j) => (
                <div
                    key={s.id}
                    className={"nvh-slide" + (j === cur ? " is-on" : "")}
                    style={{
                        background: `radial-gradient(120% 70% at 0% 0%, rgba(${s.glow},0.55), rgba(${s.glow},0) 60%), radial-gradient(90% 60% at 100% 100%, rgba(79,125,255,0.25), rgba(79,125,255,0) 70%), ${C.navy}`,
                    }}
                    aria-hidden={j !== cur}
                >
                    <span className="nvh-tag">
                        {s.brand ? <BrandLogo brand={s.brand} size={16} radius={5} /> : <span style={{ width: 16, height: 16, background: `${asset(s.art)} center/contain no-repeat` }} />}
                        {s.tag}
                    </span>
                    <div className="nvh-medal" style={{ backgroundImage: asset(s.art) }} />
                    <h2>{s.title}</h2>
                    <p>{s.text}</p>
                    <button className="nvh-cta" tabIndex={j === cur ? 0 : -1} onClick={() => go(s.go)}>
                        {s.cta}
                        <Svg d={I.go} size={12} />
                    </button>
                </div>
            ))}
        </div>
    )
}

// ── « Personnaliser » : six encarts au plus, dans l'ordre choisi ──

function Customize({ value, onChange, onClose, sm }: { value: WKey[]; onChange: (v: WKey[]) => void; onClose: () => void; sm: boolean }) {
    React.useEffect(() => {
        const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose()
        window.addEventListener("keydown", onKey)
        return () => window.removeEventListener("keydown", onKey)
    }, [onClose])
    const full = value.length >= MAX
    const move = (i: number, d: number) => {
        const next = [...value]
        const j = i + d
        if (j < 0 || j >= next.length) return
        ;[next[i], next[j]] = [next[j], next[i]]
        onChange(next)
    }
    const icon = (k: WKey) =>
        WIDGETS[k].brand ? (
            <BrandLogo brand={WIDGETS[k].brand!} size={26} radius={8} />
        ) : (
            <span style={{ width: 26, height: 26, flexShrink: 0, background: `${asset(WIDGETS[k].art!)} center/contain no-repeat` }} />
        )
    const lbl: React.CSSProperties = { margin: "0 0 8px", fontFamily: MONO, fontSize: 9.5, fontWeight: 600, letterSpacing: 1.2, textTransform: "uppercase", color: C.ink4 }

    return (
        <div
            onClick={onClose}
            style={{ position: "absolute", inset: 0, zIndex: 40, display: "flex", alignItems: "center", justifyContent: "center", padding: 16, background: "rgba(15,23,42,0.18)" }}
        >
            <div
                onClick={(e) => e.stopPropagation()}
                role="dialog"
                aria-label="Personnaliser l'accueil"
                style={{
                    width: "100%",
                    maxWidth: 860,
                    maxHeight: "100%",
                    overflowY: "auto",
                    padding: sm ? 16 : "22px 24px",
                    borderRadius: 22,
                    background: "#fff",
                    boxShadow: "0 30px 90px rgba(15,23,42,0.22), inset 0 0 0 1px rgba(15,23,42,0.06)",
                    animation: "nvh-rise .35s both",
                }}
            >
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <b style={{ fontSize: 15, fontWeight: 650, letterSpacing: -0.2 }}>Personnaliser l'accueil</b>
                    <button className="nvh-mini" onClick={onClose} aria-label="Fermer" style={{ marginLeft: "auto", background: C.panel }}>
                        <Svg d={I.x} size={12} />
                    </button>
                </div>
                <p style={{ margin: "4px 0 16px", fontSize: 12, color: C.ink3 }}>Six encarts au plus, dans l'ordre d'affichage (de gauche à droite, ligne par ligne).</p>
                <div style={{ display: "grid", gridTemplateColumns: sm ? "minmax(0,1fr)" : "minmax(0,0.9fr) minmax(0,1.4fr)", gap: sm ? 16 : 28 }}>
                    <div>
                        <div style={lbl}>Affichés · {value.length}/{MAX}</div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                            {value.map((k, i) => (
                                <div key={k} className="nvh-orow" style={{ cursor: "default", paddingRight: 4 }}>
                                    <span style={{ width: 16, fontSize: 11, fontWeight: 600, color: C.ink4, fontVariantNumeric: "tabular-nums" }}>{i + 1}</span>
                                    {icon(k)}
                                    <span style={{ flex: 1, minWidth: 0, fontSize: 12.5, fontWeight: 600, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{WIDGETS[k].label}</span>
                                    <button className="nvh-mini" disabled={i === 0} onClick={() => move(i, -1)} aria-label="Monter">
                                        <Svg d={I.up} size={13} />
                                    </button>
                                    <button className="nvh-mini" disabled={i === value.length - 1} onClick={() => move(i, 1)} aria-label="Descendre">
                                        <Svg d={I.down} size={13} />
                                    </button>
                                    <button className="nvh-mini" onClick={() => onChange(value.filter((x) => x !== k))} aria-label="Retirer">
                                        <Svg d={I.x} size={12} />
                                    </button>
                                </div>
                            ))}
                            {!value.length && <div style={{ fontSize: 12, color: C.ink4, padding: "10px 2px" }}>Aucun encart : choisis-en à droite.</div>}
                        </div>
                    </div>
                    <div>
                        <div style={lbl}>Disponibles</div>
                        <div style={{ display: "grid", gridTemplateColumns: sm ? "minmax(0,1fr)" : "repeat(2, minmax(0,1fr))", gap: 6 }}>
                            {ORDER.filter((k) => !value.includes(k)).map((k) => (
                                <button key={k} className="nvh-orow" disabled={full} onClick={() => onChange([...value, k])} title={full ? "Retire d'abord un encart" : "Ajouter"} style={{ height: 52 }}>
                                    {icon(k)}
                                    <span style={{ flex: 1, minWidth: 0 }}>
                                        <span style={{ display: "block", fontSize: 12.5, fontWeight: 600 }}>{WIDGETS[k].label}</span>
                                        <span style={{ display: "block", fontSize: 11, color: C.ink3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{WIDGETS[k].desc}</span>
                                    </span>
                                    <Svg d={I.plus} size={13} />
                                </button>
                            ))}
                        </div>
                    </div>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", marginTop: 18 }}>
                    <button className="nvh-ghost" onClick={() => onChange(DEFAULT)}>
                        Par défaut
                    </button>
                    <button
                        onClick={onClose}
                        style={{ height: 36, padding: "0 18px", border: 0, borderRadius: 99, background: C.ink, color: "#fff", font: "inherit", fontSize: 12.5, fontWeight: 650, cursor: "pointer" }}
                    >
                        Terminé
                    </button>
                </div>
            </div>
        </div>
    )
}
