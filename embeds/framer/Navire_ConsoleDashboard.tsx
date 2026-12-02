// Navire_ConsoleDashboard.tsx
// Console admin NAVIRE en tableau de bord plein écran, fond blanc.
//
// Code File Framer nommé `Navire_ConsoleDashboard`, composant par défaut.
// Sur la page /console, sous le header du site : une seule instance, largeur
// Fill, hauteur = écran moins le header (ex. 100vh dans un cadre, ou réglage
// « Plein écran » à 100vh). Elle remplace l'ancien cadre
// `withAdminConsoleFrame` + le panneau `withAdminUserPanel`.
//
// Minimaliste : pas de logo ni de nom (le header du site s'en charge), pas de
// traits de séparation, cartes en aplat gris très clair sur fond blanc.
//
// - Barre latérale groupée (Pilotage, Clients, Contenu, Équipe, Outils),
//   repliable sur ordinateur ; sur téléphone, overlay glass plein écran
//   (même verre clair que le menu du header).
// - « Vue d'ensemble » : comptes, abonnés, élèves Prép'AdJuris, paiements à
//   surveiller, parrainage, ambassadeurs, inscriptions sur 30 jours,
//   répartition des offres, prochaines séances, alertes de facturation,
//   derniers inscrits, demandes à traiter.
// - Toutes les sections de la console (Utilisateurs avec la fiche élève à
//   droite, Prép'AdJuris, Prépa, Parrainage, Ambassadeurs, Accueil, Actus,
//   Lib, Avis, Professeurs, Mails, Promos, Catégories, Terminal), en thème
//   clair grâce aux variables --nv-* définies ici.
//
// Dépend des Code Files déjà présents : Navire_AdminConsole (qui exporte
// UsersSection, PromosSection, ActusSection, PrepaSection, TerminalSection,
// AdjurisSection, UserPanelUI), Navire_Ambassadeurs, Navire_Parrainage,
// Navire_Lib, Navire_Professeurs, Navire_Mails, Navire_Categories,
// Navire_Avis, Navire_Accueil.

import * as React from "react"
import { createPortal } from "react-dom"
import { addPropertyControls, ControlType } from "framer"
import {
    UsersSection,
    PromosSection,
    ActusSection,
    PrepaSection,
    TerminalSection,
    AdjurisSection,
    UserPanelUI,
} from "./Navire_AdminConsole.tsx"
import { AmbassadeursSection } from "./Navire_Ambassadeurs.tsx"
import { ParrainageSection } from "./Navire_Parrainage.tsx"
import { LibSection } from "./Navire_Lib.tsx"
import { ProfesseursSection } from "./Navire_Professeurs.tsx"
import { MailsSection } from "./Navire_Mails.tsx"
import { CategoriesSection } from "./Navire_Categories.tsx"
import { AvisSection } from "./Navire_Avis.tsx"
import { AccueilSection } from "./Navire_Accueil.tsx"
import { AgendaSection } from "./Navire_Agenda.tsx"

const API_BASE = "https://navire-app-api.onrender.com"
const TOKEN_KEY = "navire_token"
const ADMIN_CODE = "THORKISHERE"
const SESSION_KEY = "navire_admin_v1"
const VIEW_KEY = "navire_console_view"
const COLLAPSE_KEY = "navire_console_collapsed"

// ── Couleurs du tableau de bord (fond blanc) ──
const C = {
    bg: "#ffffff",
    card: "#f7f8fa",
    hover: "#eef0f4",
    active: "#f1f3f6",
    field: "#f1f3f6",
    ink: "#0f172a",
    ink2: "#475569",
    ink3: "#7b8494",
    accent: "#1d4ed8",
    accentSoft: "#eef3ff",
    ok: "#0f8a5f",
    okSoft: "#e8f6ef",
    warn: "#a76100",
    warnSoft: "#fff4e0",
    bad: "#d4343b",
    badSoft: "#fdecec",
}
// Graphiques : palette de référence validée (bleu, orange, vert), gris neutre
// pour l'offre gratuite.
const SERIES = { free: "#cfd4dc", membre: "#257de0", plus: "#f47230", autre: "#00b894" }

// Variables lues par les sections existantes (voir Navire_AdminConsole.tsx).
const LIGHT_VARS: Record<string, string> = {
    "--nv-ink": "15, 23, 42",
    "--nv-t0": C.ink,
    "--nv-t1": "rgba(15, 23, 42, 0.64)",
    "--nv-t2": "rgba(15, 23, 42, 0.46)",
    "--nv-b0": "transparent", // pas de traits de séparation dans les sections
    "--nv-b1": "rgba(15, 23, 42, 0.13)",
    "--nv-b2": "rgba(15, 23, 42, 0.22)",
    "--nv-s0": "rgba(15, 23, 42, 0.025)",
    "--nv-sh": "rgba(15, 23, 42, 0.05)",
    "--nv-sa": "rgba(15, 23, 42, 0.08)",
    "--nv-ink-hover": "#1e293b",
    "--nv-on-ink": "#ffffff",
    "--nv-field": "#ffffff",
    "--nv-panel": "#ffffff",
    "--nv-paper": "255, 255, 255",
    "--nv-fade": "255, 255, 255",
    "--nv-backdrop": "rgba(15, 23, 42, 0.32)",
    "--nv-well": "rgba(15, 23, 42, 0.04)",
    "--nv-ok": C.ok,
    "--nv-warn": C.warn,
    "--nv-bad": C.bad,
    "--nv-violet": "#6a4ce2",
    "--nv-blue": "#2563eb",
    "--nv-indigo": "#4f5bd5",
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
function readLS(key: string, fallback: string): string {
    try {
        return localStorage.getItem(key) || fallback
    } catch {
        return fallback
    }
}
function writeLS(key: string, value: string) {
    try {
        localStorage.setItem(key, value)
    } catch {}
}

async function api(path: string): Promise<any> {
    const token = getToken()
    const res = await fetch(`${API_BASE}${path}`, {
        headers: { Authorization: `Bearer ${token}`, "X-Admin-Code": ADMIN_CODE },
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    return res.json()
}

// Une requête qui échoue ne casse pas la vue d'ensemble : la carte affiche « — ».
async function soft<T>(p: Promise<T>): Promise<T | null> {
    try {
        return await p
    } catch {
        return null
    }
}

interface Overview {
    me: any
    users: any[] | null
    etudiants: any | null
    inscriptions: any[] | null
    alertes: any[] | null
    agenda: any[] | null
    parrainage: any | null
    ambassadeurs: any | null
    verifications: number | null
    loadedAt: Date
}

async function loadOverview(): Promise<Overview> {
    const [me, users, etudiants, inscriptions, alertes, agenda, parrainage, ambassadeurs, verifs] =
        await Promise.all([
            soft(api("/auth/me")),
            soft(api("/admin/users")),
            soft(api("/prepa/adjuris/admin/etudiants")),
            soft(api("/prepa/adjuris/admin/inscriptions")),
            soft(api("/prepa/adjuris/admin/alertes")),
            soft(api("/prepa/adjuris/admin/agenda")),
            soft(api("/parrainage/admin/summary")),
            soft(api("/ambassadors/admin/summary")),
            soft(api("/admin/verifications?status=pending")),
        ])
    return {
        me,
        users: users?.users ?? null,
        etudiants,
        inscriptions: inscriptions?.items ?? null,
        alertes: alertes?.items ?? null,
        agenda: agenda?.items ?? null,
        parrainage,
        ambassadeurs,
        verifications: verifs ? Number(verifs.pending_count || 0) : null,
        loadedAt: new Date(),
    }
}

// ── Formatage ──

const nf = new Intl.NumberFormat("fr-FR")
function num(n: number | null | undefined): string {
    return n == null ? "—" : nf.format(n)
}
function euros(cents: number | null | undefined): string {
    if (cents == null) return "—"
    return new Intl.NumberFormat("fr-FR", {
        style: "currency",
        currency: "EUR",
        maximumFractionDigits: cents % 100 === 0 ? 0 : 2,
    }).format(cents / 100)
}
function dayKey(d: Date): string {
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
}
function relDay(iso: string): string {
    const d = new Date(iso)
    const today = new Date()
    const diff = Math.round(
        (new Date(dayKey(d)).getTime() - new Date(dayKey(today)).getTime()) / 86400000
    )
    if (diff === 0) return "Aujourd'hui"
    if (diff === 1) return "Demain"
    if (diff === -1) return "Hier"
    return d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" })
}
function hhmm(iso: string): string {
    return new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })
}
function since(iso: string | null): string {
    if (!iso) return "—"
    const s = (Date.now() - new Date(iso).getTime()) / 1000
    if (s < 3600) return `il y a ${Math.max(1, Math.round(s / 60))} min`
    if (s < 86400) return `il y a ${Math.round(s / 3600)} h`
    const j = Math.round(s / 86400)
    return j < 30 ? `il y a ${j} j` : new Date(iso).toLocaleDateString("fr-FR")
}
function planGroup(tier: string | null): "free" | "membre" | "plus" | "autre" {
    const t = (tier || "free").toLowerCase()
    if (t === "free" || t === "") return "free"
    if (t.includes("plus")) return "plus"
    if (t.includes("membre")) return "membre"
    return "autre"
}

// ── Navigation ──

type View =
    | "overview"
    | "users"
    | "adjuris"
    | "prepa"
    | "parrainage"
    | "ambassadeurs"
    | "accueil"
    | "agenda"
    | "actus"
    | "lib"
    | "avis"
    | "professeurs"
    | "mails"
    | "promos"
    | "categories"
    | "terminal"

interface NavItem {
    id: View
    label: string
    icon: string
    hint: string
}
const NAV: { group: string; items: NavItem[] }[] = [
    {
        group: "Pilotage",
        items: [{ id: "overview", label: "Vue d'ensemble", icon: "grid", hint: "Les chiffres du jour" }],
    },
    {
        group: "Clients",
        items: [
            { id: "users", label: "Utilisateurs", icon: "users", hint: "Comptes, offres, crédits, fiche élève" },
            { id: "adjuris", label: "Prép'AdJuris", icon: "cap", hint: "Élèves, agenda, facturation, codes promo" },
            { id: "prepa", label: "Prépa", icon: "doc", hint: "Exercices, copies et corrections" },
            { id: "parrainage", label: "Parrainage", icon: "gift", hint: "Parrains et récompenses Stripe" },
            { id: "ambassadeurs", label: "Ambassadeurs", icon: "star", hint: "Candidatures et commissions" },
        ],
    },
    {
        group: "Contenu",
        items: [
            { id: "agenda", label: "Agenda", icon: "cal", hint: "Cours Prép'AdJuris et événements" },
            { id: "accueil", label: "Accueil", icon: "home", hint: "Annonces et événements de l'accueil élève" },
            { id: "actus", label: "Actus", icon: "news", hint: "Veille juridique" },
            { id: "lib", label: "Lib", icon: "book", hint: "Import des cours NAVIRE Lib" },
            { id: "avis", label: "Avis", icon: "quote", hint: "Avis de la page d'accueil" },
        ],
    },
    {
        group: "Équipe",
        items: [
            { id: "professeurs", label: "Professeurs", icon: "prof", hint: "Groupes, présences, fiches, rémunération" },
        ],
    },
    {
        group: "Outils",
        items: [
            { id: "mails", label: "Mails", icon: "mail", hint: "Envoi par catégorie (Brevo)" },
            { id: "promos", label: "Promos", icon: "tag", hint: "Codes promo des abonnements" },
            { id: "categories", label: "Catégories", icon: "list", hint: "Universités, niveaux, vérifications" },
            { id: "terminal", label: "Terminal", icon: "term", hint: "Commandes avancées" },
        ],
    },
]
const ALL_ITEMS = NAV.flatMap((g) => g.items)

// Icônes au trait, 16 px.
function Icon({ name, size = 16, color = "currentColor" }: { name: string; size?: number; color?: string }) {
    const p: Record<string, React.ReactNode> = {
        grid: (
            <>
                <rect x="2.5" y="2.5" width="4.5" height="4.5" rx="1.2" />
                <rect x="9" y="2.5" width="4.5" height="4.5" rx="1.2" />
                <rect x="2.5" y="9" width="4.5" height="4.5" rx="1.2" />
                <rect x="9" y="9" width="4.5" height="4.5" rx="1.2" />
            </>
        ),
        users: (
            <>
                <circle cx="6" cy="5.5" r="2.3" />
                <path d="M2 13c0-2.2 1.8-3.8 4-3.8s4 1.6 4 3.8" />
                <path d="M10.5 3.6a2.2 2.2 0 0 1 0 4.1M12 9.4c1.2.5 2 1.8 2 3.4" />
            </>
        ),
        cap: (
            <>
                <path d="M1.5 6 8 3l6.5 3L8 9 1.5 6Z" />
                <path d="M4.5 7.4v3.1c0 .9 1.6 1.9 3.5 1.9s3.5-1 3.5-1.9V7.4M14.5 6v3.5" />
            </>
        ),
        doc: (
            <>
                <path d="M4 1.8h5l3 3v9.4H4z" />
                <path d="M9 1.8v3h3M6 8.5h4M6 11h4" />
            </>
        ),
        gift: (
            <>
                <rect x="2" y="6" width="12" height="3" rx=".8" />
                <path d="M3 9v5h10V9M8 6v8M8 6c-1.5 0-3.2-.4-3.2-1.8C4.8 2.6 7 3 8 6Zm0 0c1.5 0 3.2-.4 3.2-1.8C11.2 2.6 9 3 8 6Z" />
            </>
        ),
        star: <path d="m8 2 1.8 3.8 4.2.5-3.1 2.9.8 4.1L8 11.3l-3.7 2 .8-4.1L2 6.3l4.2-.5L8 2Z" />,
        cal: (
            <>
                <rect x="2.5" y="3.5" width="11" height="10" rx="1.8" />
                <path d="M2.5 6.8h11M5.5 2v3M10.5 2v3" />
            </>
        ),
        home: (
            <>
                <path d="M2.5 7.2 8 2.5l5.5 4.7" />
                <path d="M4 6v7.5h8V6M6.6 13.5V10h2.8v3.5" />
            </>
        ),
        news: (
            <>
                <rect x="2" y="3" width="12" height="10" rx="1.5" />
                <path d="M5 6h6M5 8.5h6M5 11h3.5" />
            </>
        ),
        book: (
            <>
                <path d="M2.5 3.2c2-.6 3.9-.4 5.5.8v9.3c-1.6-1.2-3.5-1.4-5.5-.8z" />
                <path d="M13.5 3.2c-2-.6-3.9-.4-5.5.8v9.3c1.6-1.2 3.5-1.4 5.5-.8z" />
            </>
        ),
        quote: (
            <>
                <path d="M2.5 3.5h11v7h-6l-3 2.5v-2.5h-2z" />
            </>
        ),
        prof: (
            <>
                <circle cx="8" cy="5" r="2.5" />
                <path d="M3 14c0-2.8 2.2-4.6 5-4.6s5 1.8 5 4.6M8 9.4l-1 2.1L8 14l1-2.5z" />
            </>
        ),
        mail: (
            <>
                <rect x="2" y="3.5" width="12" height="9" rx="1.5" />
                <path d="m2.5 4.5 5.5 4 5.5-4" />
            </>
        ),
        tag: (
            <>
                <path d="M2.5 2.5h5.3l5.7 5.7-5.3 5.3-5.7-5.7z" />
                <circle cx="5.4" cy="5.4" r="1" />
            </>
        ),
        list: (
            <>
                <path d="M6 4h7.5M6 8h7.5M6 12h7.5" />
                <circle cx="3" cy="4" r=".6" />
                <circle cx="3" cy="8" r=".6" />
                <circle cx="3" cy="12" r=".6" />
            </>
        ),
        term: (
            <>
                <rect x="2" y="3" width="12" height="10" rx="1.5" />
                <path d="m5 6.5 2 1.5-2 1.5M8.5 10H11" />
            </>
        ),
        refresh: (
            <>
                <path d="M13 8a5 5 0 1 1-1.5-3.6" />
                <path d="M13 2.5V5h-2.5" />
            </>
        ),
        menu: <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" />,
        close: <path d="m4 4 8 8M12 4l-8 8" />,
        chevron: <path d="m6 3.5 4.5 4.5L6 12.5" />,
        collapse: (
            <>
                <rect x="2" y="2.5" width="12" height="11" rx="1.5" />
                <path d="M6 2.5v11" />
            </>
        ),
        alert: (
            <>
                <path d="M8 2 14.5 13.5h-13z" />
                <path d="M8 6.5v3.2M8 11.6v.1" />
            </>
        ),
        check: <path d="m3 8.5 3 3 7-7" />,
        out: (
            <>
                <path d="M6.5 13.5h-3a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1h3" />
                <path d="M10.5 11 13.5 8l-3-3M13.5 8H6" />
            </>
        ),
    }
    return (
        <svg
            width={size}
            height={size}
            viewBox="0 0 16 16"
            fill="none"
            style={{ stroke: color, strokeWidth: 1.4, strokeLinecap: "round", strokeLinejoin: "round", flexShrink: 0 }}
            aria-hidden
        >
            {p[name] || null}
        </svg>
    )
}

// ── Petits éléments ──

function useWidth(ref: React.RefObject<HTMLElement>): number {
    const [w, setW] = React.useState(1280)
    React.useEffect(() => {
        const el = ref.current
        if (!el || typeof ResizeObserver === "undefined") return
        const ro = new ResizeObserver((entries) => setW(entries[0].contentRect.width))
        ro.observe(el)
        return () => ro.disconnect()
    }, [ref])
    return w
}

function Card({
    title,
    action,
    children,
    pad = true,
    style,
}: {
    title?: React.ReactNode
    action?: React.ReactNode
    children: React.ReactNode
    pad?: boolean
    style?: React.CSSProperties
}) {
    return (
        <section
            style={{
                background: C.card,
                borderRadius: 16,
                display: "flex",
                flexDirection: "column",
                minWidth: 0,
                ...style,
            }}
        >
            {(title || action) && (
                <header
                    style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 12,
                        padding: "14px 18px 0",
                    }}
                >
                    <h3 style={{ margin: 0, fontSize: 13, fontWeight: 600, color: C.ink, letterSpacing: -0.1 }}>
                        {title}
                    </h3>
                    {action}
                </header>
            )}
            <div style={{ padding: pad ? "12px 18px 16px" : 0, flex: 1, minHeight: 0 }}>{children}</div>
        </section>
    )
}

function LinkBtn({ onClick, children }: { onClick: () => void; children: React.ReactNode }) {
    const [h, setH] = React.useState(false)
    return (
        <button
            onClick={onClick}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                border: "none",
                background: h ? C.hover : "transparent",
                color: C.ink2,
                fontFamily: FONT,
                fontSize: 12,
                fontWeight: 500,
                padding: "4px 8px",
                borderRadius: 8,
                cursor: "pointer",
                display: "inline-flex",
                alignItems: "center",
                gap: 4,
            }}
        >
            {children}
            <Icon name="chevron" size={12} />
        </button>
    )
}

function Pill({ tone, children }: { tone: "ok" | "warn" | "bad" | "neutral" | "accent"; children: React.ReactNode }) {
    const map = {
        ok: [C.okSoft, C.ok],
        warn: [C.warnSoft, C.warn],
        bad: [C.badSoft, C.bad],
        neutral: [C.bg, C.ink2],
        accent: [C.accentSoft, C.accent],
    }[tone]
    return (
        <span
            style={{
                display: "inline-flex",
                alignItems: "center",
                gap: 4,
                height: 20,
                padding: "0 8px",
                borderRadius: 99,
                background: map[0],
                color: map[1],
                fontSize: 11,
                fontWeight: 600,
                whiteSpace: "nowrap",
            }}
        >
            {children}
        </span>
    )
}

function Empty({ children }: { children: React.ReactNode }) {
    return <div style={{ padding: "18px 0", fontSize: 12.5, color: C.ink3, textAlign: "center" }}>{children}</div>
}

function Skeleton({ h = 14, w = "60%" }: { h?: number; w?: number | string }) {
    return <div style={{ height: h, width: w, borderRadius: 6, background: C.hover }} />
}

// ── Tuile chiffre clé ──

function Stat({
    label,
    value,
    sub,
    tone,
    onClick,
    loading,
}: {
    label: string
    value: string
    sub?: React.ReactNode
    tone?: "ok" | "warn" | "bad"
    onClick?: () => void
    loading?: boolean
}) {
    const [h, setH] = React.useState(false)
    const toneColor = tone === "bad" ? C.bad : tone === "warn" ? C.warn : tone === "ok" ? C.ok : C.ink
    return (
        <button
            onClick={onClick}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                textAlign: "left",
                fontFamily: FONT,
                background: h && onClick ? C.hover : C.card,
                border: "none",
                borderRadius: 16,
                padding: "16px 18px 17px",
                cursor: onClick ? "pointer" : "default",
                display: "flex",
                flexDirection: "column",
                gap: 6,
                minWidth: 0,
                transition: "background .15s",
            }}
        >
            <span style={{ fontSize: 12, color: C.ink3, fontWeight: 500 }}>{label}</span>
            {loading ? (
                <Skeleton h={26} w={70} />
            ) : (
                <span
                    style={{
                        fontSize: 26,
                        lineHeight: "30px",
                        fontWeight: 650,
                        color: toneColor,
                        letterSpacing: -0.6,
                        fontVariantNumeric: "tabular-nums",
                    }}
                >
                    {value}
                </span>
            )}
            <span style={{ fontSize: 12, color: C.ink2, minHeight: 16 }}>{loading ? "" : sub}</span>
        </button>
    )
}

// ── Inscriptions sur 30 jours (une série, barres fines + survol) ──

function SignupsChart({ users }: { users: any[] }) {
    const days = 30
    const today = new Date()
    const buckets: { key: string; date: Date; n: number }[] = []
    for (let i = days - 1; i >= 0; i--) {
        const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() - i)
        buckets.push({ key: dayKey(d), date: d, n: 0 })
    }
    const index: Record<string, number> = {}
    buckets.forEach((b, i) => (index[b.key] = i))
    for (const u of users) {
        if (!u.created_at) continue
        const k = dayKey(new Date(u.created_at))
        if (k in index) buckets[index[k]].n++
    }
    const max = Math.max(1, ...buckets.map((b) => b.n))
    const total = buckets.reduce((s, b) => s + b.n, 0)
    const [hover, setHover] = React.useState<number | null>(null)
    const H = 168

    return (
        <div>
            <div style={{ display: "flex", alignItems: "baseline", gap: 8, marginBottom: 12 }}>
                <span style={{ fontSize: 22, fontWeight: 650, color: C.ink, letterSpacing: -0.4, fontVariantNumeric: "tabular-nums" }}>
                    {num(total)}
                </span>
                <span style={{ fontSize: 12, color: C.ink3 }}>nouveaux comptes sur 30 jours</span>
            </div>
            <div style={{ position: "relative", height: H, display: "flex", gap: 0 }}>
                {buckets.map((b, i) => (
                    <div
                        key={b.key}
                        onMouseEnter={() => setHover(i)}
                        onMouseLeave={() => setHover(null)}
                        style={{
                            flex: 1,
                            height: "100%",
                            display: "flex",
                            alignItems: "flex-end",
                            justifyContent: "center",
                            padding: "0 1px",
                            cursor: "default",
                        }}
                    >
                        <div
                            style={{
                                width: "100%",
                                maxWidth: 14,
                                height: b.n ? Math.max(3, (b.n / max) * (H - 4)) : 2,
                                background: b.n ? SERIES.membre : C.hover,
                                opacity: hover === null || hover === i ? 1 : 0.45,
                                borderRadius: "4px 4px 0 0",
                                transition: "opacity .12s",
                            }}
                        />
                    </div>
                ))}
                {hover !== null && (
                    <div
                        style={{
                            position: "absolute",
                            bottom: H + 6,
                            left: `${((hover + 0.5) / days) * 100}%`,
                            transform: "translateX(-50%)",
                            background: C.ink,
                            color: "#fff",
                            fontSize: 11.5,
                            padding: "5px 8px",
                            borderRadius: 8,
                            whiteSpace: "nowrap",
                            pointerEvents: "none",
                            fontVariantNumeric: "tabular-nums",
                        }}
                    >
                        {buckets[hover].date.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" })} ·{" "}
                        <b>{buckets[hover].n}</b> compte{buckets[hover].n > 1 ? "s" : ""}
                    </div>
                )}
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, fontSize: 10.5, color: C.ink3 }}>
                <span>{buckets[0].date.toLocaleDateString("fr-FR", { day: "numeric", month: "short" })}</span>
                <span>Aujourd'hui</span>
            </div>
        </div>
    )
}

// ── Répartition des offres (barre segmentée + légende chiffrée) ──

function PlansBar({ users }: { users: any[] }) {
    const counts = { free: 0, membre: 0, plus: 0, autre: 0 }
    for (const u of users) counts[planGroup(u.subscription_tier)]++
    const total = users.length || 1
    const parts: { key: keyof typeof counts; label: string }[] = [
        { key: "membre", label: "Membre" },
        { key: "plus", label: "Membre+" },
        { key: "autre", label: "Autres offres" },
        { key: "free", label: "Gratuit" },
    ]
    const visible = parts.filter((p) => counts[p.key] > 0)
    const [hover, setHover] = React.useState<string | null>(null)
    return (
        <div>
            <div style={{ display: "flex", height: 10, borderRadius: 5, overflow: "hidden", gap: 2 }}>
                {visible.map((p) => (
                    <div
                        key={p.key}
                        title={`${p.label} : ${counts[p.key]}`}
                        onMouseEnter={() => setHover(p.key)}
                        onMouseLeave={() => setHover(null)}
                        style={{
                            width: `${(counts[p.key] / total) * 100}%`,
                            minWidth: 3,
                            background: SERIES[p.key],
                            opacity: hover === null || hover === p.key ? 1 : 0.45,
                            transition: "opacity .12s",
                        }}
                    />
                ))}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "10px 16px", marginTop: 14 }}>
                {parts.filter((p) => p.key !== "autre" || counts.autre > 0).map((p) => (
                    <div
                        key={p.key}
                        onMouseEnter={() => setHover(p.key)}
                        onMouseLeave={() => setHover(null)}
                        style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}
                    >
                        <span style={{ width: 8, height: 8, borderRadius: 2, background: SERIES[p.key], flexShrink: 0 }} />
                        <span style={{ fontSize: 12.5, color: C.ink2, flex: 1, minWidth: 0 }}>{p.label}</span>
                        <span style={{ fontSize: 12.5, color: C.ink, fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>
                            {num(counts[p.key])}
                        </span>
                        <span style={{ fontSize: 11, color: C.ink3, width: 34, textAlign: "right", fontVariantNumeric: "tabular-nums" }}>
                            {Math.round((counts[p.key] / total) * 100)} %
                        </span>
                    </div>
                ))}
            </div>
        </div>
    )
}

// ── Lignes de liste ──

function Row({
    left,
    title,
    sub,
    right,
    onClick,
}: {
    left?: React.ReactNode
    title: React.ReactNode
    sub?: React.ReactNode
    right?: React.ReactNode
    onClick?: () => void
}) {
    const [h, setH] = React.useState(false)
    return (
        <div
            onClick={onClick}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                display: "flex",
                alignItems: "center",
                gap: 12,
                padding: "9px 10px",
                margin: "0 -10px",
                borderRadius: 10,
                background: h && onClick ? C.hover : "transparent",
                cursor: onClick ? "pointer" : "default",
                minWidth: 0,
            }}
        >
            {left}
            <div style={{ flex: 1, minWidth: 0 }}>
                <div
                    style={{
                        fontSize: 13,
                        color: C.ink,
                        fontWeight: 500,
                        whiteSpace: "nowrap",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                    }}
                >
                    {title}
                </div>
                {sub && (
                    <div
                        style={{
                            fontSize: 11.5,
                            color: C.ink3,
                            marginTop: 1,
                            whiteSpace: "nowrap",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                        }}
                    >
                        {sub}
                    </div>
                )}
            </div>
            {right}
        </div>
    )
}

function Avatar({ name }: { name: string }) {
    const letter = (name || "?").trim().charAt(0).toUpperCase()
    return (
        <span
            style={{
                width: 30,
                height: 30,
                borderRadius: 99,
                background: C.bg,
                color: C.ink2,
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 12,
                fontWeight: 600,
                flexShrink: 0,
            }}
        >
            {letter}
        </span>
    )
}

function DateChip({ iso }: { iso: string }) {
    const d = new Date(iso)
    return (
        <span
            style={{
                width: 38,
                flexShrink: 0,
                borderRadius: 9,
                background: C.bg,
                display: "inline-flex",
                flexDirection: "column",
                alignItems: "center",
                padding: "3px 0 4px",
                lineHeight: 1.1,
            }}
        >
            <span style={{ fontSize: 9.5, color: C.ink3, textTransform: "uppercase", letterSpacing: 0.4 }}>
                {d.toLocaleDateString("fr-FR", { month: "short" }).replace(".", "")}
            </span>
            <span style={{ fontSize: 15, fontWeight: 650, color: C.ink, fontVariantNumeric: "tabular-nums" }}>{d.getDate()}</span>
        </span>
    )
}

// ── Vue d'ensemble ──

function OverviewView({
    data,
    loading,
    go,
    openUser,
    cols,
}: {
    data: Overview | null
    loading: boolean
    go: (v: View) => void
    openUser: (u: any) => void
    cols: number
}) {
    const users = data?.users || []
    const now = Date.now()
    const week = users.filter((u) => u.created_at && now - new Date(u.created_at).getTime() < 7 * 86400000).length
    const payants = users.filter((u) => planGroup(u.subscription_tier) !== "free").length

    const etu = data?.etudiants
    const etuItems: any[] = etu?.items || []
    const impayes = etuItems.filter((e) => e.a_un_impaye).length
    const sansDiscord = etuItems.filter((e) => !e.discord_lie).length

    const alertes = data?.alertes || []
    const graves = alertes.filter((a) => a.niveau === "erreur").length
    const aSurveiller = alertes.filter((a) => a.niveau !== "info").length

    const prochaines = (data?.agenda || [])
        .filter((s) => s.date_debut && s.statut !== "annulee" && new Date(s.date_debut).getTime() > now - 2 * 3600000)
        .sort((a, b) => new Date(a.date_debut).getTime() - new Date(b.date_debut).getTime())
        .slice(0, 6)

    const parr = data?.parrainage
    const amb = data?.ambassadeurs
    const candidatures = amb?.ambassadors?.pending ?? null
    const aVerser = amb ? (amb.commissions?.available_cents || 0) : null
    const prospects = data?.inscriptions?.length ?? null

    const todo: { label: string; n: number | null; view: View; tone: "warn" | "bad" | "accent" }[] = [
        { label: "Vérifications de statut en attente", n: data?.verifications ?? null, view: "categories", tone: "warn" },
        { label: "Candidatures ambassadeur à examiner", n: candidatures, view: "ambassadeurs", tone: "warn" },
        { label: "Élèves Prép'AdJuris avec un impayé", n: etu ? impayes : null, view: "adjuris", tone: "bad" },
        { label: "Formulaires Prép'AdJuris sans paiement", n: prospects, view: "adjuris", tone: "accent" },
        { label: "Élèves Prép'AdJuris sans Discord lié", n: etu ? sansDiscord : null, view: "adjuris", tone: "accent" },
    ]

    const statCols = cols >= 3 ? 6 : cols === 2 ? 3 : 2
    const grid2 = cols >= 3 ? "minmax(0, 1.6fr) minmax(0, 1fr)" : "minmax(0, 1fr)"
    const grid3 = cols >= 3 ? "repeat(3, minmax(0, 1fr))" : cols === 2 ? "repeat(2, minmax(0, 1fr))" : "minmax(0, 1fr)"

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div style={{ display: "grid", gridTemplateColumns: `repeat(${statCols}, minmax(0, 1fr))`, gap: 12 }}>
                <Stat
                    label="Comptes"
                    value={num(data?.users ? users.length : null)}
                    sub={data?.users ? <><b style={{ color: C.ok, fontWeight: 600 }}>+{week}</b> sur 7 jours</> : "—"}
                    onClick={() => go("users")}
                    loading={loading && !data}
                />
                <Stat
                    label="Abonnés payants"
                    value={num(data?.users ? payants : null)}
                    sub={data?.users ? `${users.length ? Math.round((payants / users.length) * 100) : 0} % des comptes` : "—"}
                    onClick={() => go("users")}
                    loading={loading && !data}
                />
                <Stat
                    label="Élèves Prép'AdJuris"
                    value={num(etu ? etuItems.length : null)}
                    sub={etu ? `${num(etu.total_matieres_actives || 0)} matières actives` : "—"}
                    onClick={() => go("adjuris")}
                    loading={loading && !data}
                />
                <Stat
                    label="Paiements à surveiller"
                    value={num(data?.alertes ? aSurveiller : null)}
                    tone={graves > 0 ? "bad" : aSurveiller > 0 ? "warn" : data?.alertes ? "ok" : undefined}
                    sub={data?.alertes ? (graves ? `${graves} en erreur` : aSurveiller ? "Alertes de facturation" : "Rien à signaler") : "—"}
                    onClick={() => go("adjuris")}
                    loading={loading && !data}
                />
                <Stat
                    label="Parrainage"
                    value={num(parr?.referrals ?? null)}
                    sub={parr ? `filleuls · ${euros(parr.rewards?.pending_cents || 0)} en attente` : "—"}
                    onClick={() => go("parrainage")}
                    loading={loading && !data}
                />
                <Stat
                    label="Ambassadeurs"
                    value={num(amb ? amb.ambassadors?.approved || 0 : null)}
                    sub={amb ? `${euros(aVerser)} à verser` : "—"}
                    onClick={() => go("ambassadeurs")}
                    loading={loading && !data}
                />
            </div>

            <div style={{ display: "grid", gridTemplateColumns: grid2, gap: 16 }}>
                <Card title="Inscriptions" action={<LinkBtn onClick={() => go("users")}>Utilisateurs</LinkBtn>}>
                    {data?.users ? <SignupsChart users={users} /> : loading ? <Skeleton h={140} w="100%" /> : <Empty>Données indisponibles</Empty>}
                </Card>
                <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
                    <Card title="Offres" action={<span style={{ fontSize: 11.5, color: C.ink3 }}>{num(users.length)} comptes</span>}>
                        {data?.users ? <PlansBar users={users} /> : loading ? <Skeleton h={60} w="100%" /> : <Empty>Données indisponibles</Empty>}
                    </Card>
                    <Card title="Prép'AdJuris par niveau" action={<LinkBtn onClick={() => go("adjuris")}>Élèves</LinkBtn>} style={{ flex: 1 }}>
                        {loading && !data ? <Skeleton h={100} w="100%" /> : !etu ? <Empty>Données indisponibles</Empty> : <NiveauxBreakdown items={etuItems} />}
                    </Card>
                </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: grid3, gap: 16 }}>
                <Card title="Prochaines séances" action={<LinkBtn onClick={() => go("adjuris")}>Agenda</LinkBtn>}>
                    {loading && !data ? (
                        <Skeleton h={120} w="100%" />
                    ) : prochaines.length === 0 ? (
                        <Empty>Aucune séance prévue</Empty>
                    ) : (
                        prochaines.map((s) => (
                            <Row
                                key={s.id}
                                left={<DateChip iso={s.date_debut} />}
                                title={s.matiere_label || s.titre}
                                sub={`${relDay(s.date_debut)} · ${hhmm(s.date_debut)} · ${s.duree_minutes} min`}
                                right={<Pill tone="neutral">{s.niveau}</Pill>}
                                onClick={() => go("adjuris")}
                            />
                        ))
                    )}
                </Card>

                <Card title="Facturation" action={<LinkBtn onClick={() => go("adjuris")}>Détail</LinkBtn>}>
                    {loading && !data ? (
                        <Skeleton h={120} w="100%" />
                    ) : !data?.alertes ? (
                        <Empty>Données indisponibles</Empty>
                    ) : alertes.length === 0 ? (
                        <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "14px 0", color: C.ok, fontSize: 13 }}>
                            <Icon name="check" color={C.ok} /> Tous les échéanciers sont à jour
                        </div>
                    ) : (
                        alertes
                            .slice()
                            .sort((a, b) => (a.niveau === "erreur" ? -1 : 0) - (b.niveau === "erreur" ? -1 : 0))
                            .slice(0, 6)
                            .map((a, i) => (
                                <Row
                                    key={i}
                                    left={
                                        <span
                                            style={{
                                                width: 30,
                                                height: 30,
                                                borderRadius: 9,
                                                background: a.niveau === "erreur" ? C.badSoft : a.niveau === "alerte" ? C.warnSoft : C.hover,
                                                display: "inline-flex",
                                                alignItems: "center",
                                                justifyContent: "center",
                                                flexShrink: 0,
                                            }}
                                        >
                                            <Icon
                                                name="alert"
                                                size={14}
                                                color={a.niveau === "erreur" ? C.bad : a.niveau === "alerte" ? C.warn : C.ink3}
                                            />
                                        </span>
                                    }
                                    title={a.message}
                                    sub={a.niveau === "erreur" ? "Erreur" : a.niveau === "alerte" ? "Alerte" : "Info"}
                                    onClick={() => go("adjuris")}
                                />
                            ))
                    )}
                </Card>

                <Card title="À traiter">
                    {todo.map((t) => (
                        <Row
                            key={t.label}
                            title={t.label}
                            right={
                                t.n == null ? (
                                    <span style={{ fontSize: 12, color: C.ink3 }}>—</span>
                                ) : t.n === 0 ? (
                                    <Pill tone="ok">0</Pill>
                                ) : (
                                    <Pill tone={t.tone}>{num(t.n)}</Pill>
                                )
                            }
                            onClick={() => go(t.view)}
                        />
                    ))}
                </Card>
            </div>

                <Card title="Derniers inscrits" action={<LinkBtn onClick={() => go("users")}>Tous les comptes</LinkBtn>}>
                    {loading && !data ? (
                        <Skeleton h={160} w="100%" />
                    ) : users.length === 0 ? (
                        <Empty>Aucun compte</Empty>
                    ) : (
                        <div style={{ display: "grid", gridTemplateColumns: `repeat(${cols >= 3 ? 4 : cols}, minmax(0, 1fr))`, columnGap: 28 }}>
                            {users.slice(0, cols >= 3 ? 12 : 8).map((u) => {
                                const g = planGroup(u.subscription_tier)
                                return (
                                    <Row
                                        key={u.id}
                                        left={<Avatar name={u.username} />}
                                        title={u.username}
                                        sub={`${u.universite || u.email} · ${since(u.created_at)}`}
                                        right={
                                            g === "free" ? null : (
                                                <Pill tone="accent">{g === "plus" ? "Membre+" : g === "membre" ? "Membre" : u.subscription_tier}</Pill>
                                            )
                                        }
                                        onClick={() => openUser(u)}
                                    />
                                )
                            })}
                        </div>
                    )}
                </Card>

        </div>
    )
}

// Élèves par niveau (L1–M1) : barres horizontales, une seule couleur.
function NiveauxBreakdown({ items }: { items: any[] }) {
    const niveaux = ["L1", "L2", "L3", "M1"]
    const counts: Record<string, number> = { L1: 0, L2: 0, L3: 0, M1: 0 }
    // Un élève inscrit en L2 et L3 compte dans les deux niveaux.
    for (const e of items) {
        const set = new Set<string>(
            (e.matieres || []).map((m: any) => String(m.niveau || "").toUpperCase()).filter(Boolean)
        )
        if (!set.size && e.niveau) set.add(String(e.niveau).toUpperCase())
        for (const k of niveaux) if (set.has(k)) counts[k]++
    }
    const max = Math.max(1, ...Object.values(counts))
    const comptes = items.filter((e) => e.compte_cree).length
    return (
        <div>
            {niveaux.map((k) => (
                <div key={k} style={{ display: "flex", alignItems: "center", gap: 12, padding: "7px 0" }}>
                    <span style={{ width: 24, fontSize: 12.5, fontWeight: 600, color: C.ink2 }}>{k}</span>
                    <div style={{ flex: 1, height: 8, background: C.bg, borderRadius: 4, overflow: "hidden" }}>
                        <div
                            style={{
                                width: `${(counts[k] / max) * 100}%`,
                                height: "100%",
                                background: SERIES.membre,
                                borderRadius: "0 5px 5px 0",
                                minWidth: counts[k] ? 4 : 0,
                            }}
                        />
                    </div>
                    <span style={{ width: 28, textAlign: "right", fontSize: 12.5, fontWeight: 600, color: C.ink, fontVariantNumeric: "tabular-nums" }}>
                        {counts[k]}
                    </span>
                </div>
            ))}
            <div
                style={{
                    display: "flex",
                    justifyContent: "space-between",
                    marginTop: 12,
                    fontSize: 12,
                    color: C.ink2,
                }}
            >
                <span>Comptes créés</span>
                <span style={{ color: C.ink, fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>
                    {comptes} / {items.length}
                </span>
            </div>
        </div>
    )
}

// ── Utilisateurs : liste + fiche élève côte à côte ──

function UsersView({ selected, onSelect, narrow }: { selected: any; onSelect: (u: any) => void; narrow: boolean }) {
    return (
        <div
            style={{
                display: "grid",
                gridTemplateColumns: narrow ? "minmax(0, 1fr)" : "minmax(0, 1fr) 340px",
                gridTemplateRows: narrow ? "minmax(420px, 1fr) auto" : "minmax(0, 1fr)",
                gap: 16,
                height: "100%",
                minHeight: 0,
            }}
        >
            <SectionFrame>
                <UsersSection selectedUser={selected} onSelectUser={onSelect} />
            </SectionFrame>
            <SectionFrame minHeight={narrow ? 520 : undefined} soft={!selected}>
                {selected ? (
                    <UserPanelUI />
                ) : (
                    <div
                        style={{
                            height: "100%",
                            display: "flex",
                            flexDirection: "column",
                            alignItems: "center",
                            justifyContent: "center",
                            gap: 8,
                            padding: 24,
                            textAlign: "center",
                        }}
                    >
                        <Icon name="users" size={22} color={C.ink3} />
                        <span style={{ fontSize: 13, color: C.ink2, fontWeight: 500 }}>Aucun élève sélectionné</span>
                        <span style={{ fontSize: 12, color: C.ink3, maxWidth: 220 }}>
                            Choisis un compte dans la liste pour voir sa fiche, son offre, ses crédits et son activité.
                        </span>
                    </div>
                )}
            </SectionFrame>
        </div>
    )
}

// Cadre blanc qui contient une section existante (elle gère son défilement).
function SectionFrame({ children, minHeight, soft }: { children: React.ReactNode; minHeight?: number; soft?: boolean }) {
    return (
        <div
            style={{
                background: soft ? C.card : C.bg,
                borderRadius: soft ? 16 : 0,
                overflow: "hidden",
                display: "flex",
                flexDirection: "column",
                height: "100%",
                minHeight: minHeight ?? 0,
                color: C.ink,
                fontFamily: FONT,
            }}
        >
            <div style={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex", flexDirection: "column" }}>{children}</div>
        </div>
    )
}

// ── Accès ──

function Gate({ onOk }: { onOk: () => void }) {
    const [code, setCode] = React.useState("")
    const [err, setErr] = React.useState(false)
    function submit() {
        if (code.trim() === ADMIN_CODE) {
            try {
                sessionStorage.setItem(SESSION_KEY, "1")
            } catch {}
            onOk()
        } else {
            setErr(true)
            setCode("")
        }
    }
    return (
        <Center>
            <div style={{ fontSize: 13, color: C.ink3, marginBottom: 14 }}>Code administrateur</div>
            <input
                autoFocus
                type="password"
                value={code}
                onChange={(e) => {
                    setCode(e.target.value)
                    setErr(false)
                }}
                onKeyDown={(e) => e.key === "Enter" && submit()}
                placeholder="••••••••"
                style={{
                    width: 260,
                    height: 42,
                    borderRadius: 10,
                    border: `1px solid ${err ? C.bad : "transparent"}`,
                    padding: "0 14px",
                    fontSize: 15,
                    fontFamily: FONT,
                    textAlign: "center",
                    letterSpacing: 3,
                    color: C.ink,
                    outline: "none",
                    background: C.field,
                }}
            />
            <div style={{ height: 18, fontSize: 12, color: C.bad, marginTop: 6 }}>{err ? "Code invalide" : ""}</div>
            <button
                onClick={submit}
                style={{
                    width: 260,
                    height: 40,
                    borderRadius: 10,
                    border: "none",
                    background: C.ink,
                    color: "#fff",
                    fontSize: 13.5,
                    fontWeight: 600,
                    fontFamily: FONT,
                    cursor: "pointer",
                }}
            >
                Entrer
            </button>
        </Center>
    )
}

function Center({ children }: { children: React.ReactNode }) {
    return (
        <div
            style={{
                width: "100%",
                height: "100%",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                padding: 24,
                textAlign: "center",
            }}
        >
            {children}
        </div>
    )
}

// ── Composant principal ──

interface Props {
    fullscreen: boolean
    loginUrl: string
    style?: React.CSSProperties
}

/**
 * @framerSupportedLayoutWidth any-prefer-fixed
 * @framerSupportedLayoutHeight any-prefer-fixed
 * @framerIntrinsicWidth 1440
 * @framerIntrinsicHeight 900
 */
export default function Navire_ConsoleDashboard(props: Props) {
    const { fullscreen = false, loginUrl = "/login", style } = props
    const rootRef = React.useRef<HTMLDivElement>(null)
    const width = useWidth(rootRef)
    const mobile = width < 760
    const narrow = width < 1100

    const [hasToken, setHasToken] = React.useState(true)
    const [authed, setAuthed] = React.useState(false)
    const [view, setViewState] = React.useState<View>("overview")
    const [collapsed, setCollapsed] = React.useState(false)
    const [drawer, setDrawer] = React.useState(false)
    const [data, setData] = React.useState<Overview | null>(null)
    const [loading, setLoading] = React.useState(false)
    const [selected, setSelected] = React.useState<any>(null)
    const [sectionKey, setSectionKey] = React.useState(0)

    // Lecture du navigateur après le montage (rendu serveur stable).
    React.useEffect(() => {
        setHasToken(!!getToken())
        try {
            setAuthed(sessionStorage.getItem(SESSION_KEY) === "1")
        } catch {}
        const v = readLS(VIEW_KEY, "overview") as View
        if (ALL_ITEMS.some((i) => i.id === v)) setViewState(v)
        setCollapsed(readLS(COLLAPSE_KEY, "0") === "1")
        // Fonts et barres de défilement fines.
        if (typeof document !== "undefined" && !document.getElementById("navire-console-dash")) {
            const s = document.createElement("style")
            s.id = "navire-console-dash"
            s.textContent = `.nv-dash *{box-sizing:border-box}.nv-dash ::selection{background:#dbe6ff}.nv-dash input,.nv-dash select,.nv-dash textarea{color-scheme:light}`
            document.head.appendChild(s)
        }
        if (typeof document !== "undefined" && !document.getElementById("navire-fonts")) {
            const f = document.createElement("link")
            f.id = "navire-fonts"
            f.rel = "stylesheet"
            f.href = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;600&display=swap"
            document.head.appendChild(f)
        }
    }, [])

    const refresh = React.useCallback(() => {
        setLoading(true)
        loadOverview()
            .then(setData)
            .finally(() => setLoading(false))
    }, [])

    React.useEffect(() => {
        if (hasToken && authed) refresh()
    }, [hasToken, authed, refresh])

    function setView(v: View) {
        setViewState(v)
        writeLS(VIEW_KEY, v)
        setDrawer(false)
    }
    function toggleCollapse() {
        const next = !collapsed
        setCollapsed(next)
        writeLS(COLLAPSE_KEY, next ? "1" : "0")
    }
    // Ouvre la fiche d'un élève depuis la vue d'ensemble : la fiche
    // (UserPanelUI) lit l'élève choisi dans le localStorage au montage.
    function openUser(u: any) {
        try {
            localStorage.setItem("navire_admin_selected_user", JSON.stringify(u))
            window.dispatchEvent(new CustomEvent("navire:admin:user_selected", { detail: u }))
        } catch {}
        setSelected(u)
        setView("users")
    }
    function refreshAll() {
        refresh()
        setSectionKey((k) => k + 1) // remonte la section ouverte : elle recharge ses données
    }

    // Pastilles de la barre latérale.
    const badges: Partial<Record<View, { n: number; tone: "warn" | "bad" }>> = {}
    if (data) {
        const graves = (data.alertes || []).filter((a) => a.niveau === "erreur").length
        const alertes = (data.alertes || []).filter((a) => a.niveau !== "info").length
        if (alertes) badges.adjuris = { n: alertes, tone: graves ? "bad" : "warn" }
        if (data.verifications) badges.categories = { n: data.verifications, tone: "warn" }
        const cand = data.ambassadeurs?.ambassadors?.pending || 0
        if (cand) badges.ambassadeurs = { n: cand, tone: "warn" }
    }

    const rootStyle: React.CSSProperties = {
        ...(LIGHT_VARS as any),
        ...style,
        width: "100%",
        height: fullscreen ? "100vh" : "100%",
        minHeight: fullscreen ? "100vh" : undefined,
        background: C.bg,
        color: C.ink,
        fontFamily: FONT,
        WebkitFontSmoothing: "antialiased",
        display: "flex",
        overflow: "hidden",
        position: "relative",
        colorScheme: "light",
    }

    if (!hasToken)
        return (
            <div ref={rootRef} className="nv-dash" style={rootStyle}>
                <Center>
                    <div style={{ fontSize: 13, color: C.ink3, marginBottom: 16 }}>Connecte-toi avec un compte administrateur.</div>
                    <a
                        href={loginUrl}
                        style={{
                            height: 40,
                            padding: "0 20px",
                            borderRadius: 10,
                            background: C.ink,
                            color: "#fff",
                            fontSize: 13.5,
                            fontWeight: 600,
                            display: "inline-flex",
                            alignItems: "center",
                            textDecoration: "none",
                        }}
                    >
                        Se connecter
                    </a>
                </Center>
            </div>
        )

    if (!authed)
        return (
            <div ref={rootRef} className="nv-dash" style={rootStyle}>
                <Gate onOk={() => setAuthed(true)} />
            </div>
        )

    const current = ALL_ITEMS.find((i) => i.id === view) || ALL_ITEMS[0]
    const sideCollapsed = !mobile && collapsed
    const sideW = sideCollapsed ? 68 : 224
    function lock() {
        try {
            sessionStorage.removeItem(SESSION_KEY)
        } catch {}
        setDrawer(false)
        setAuthed(false)
    }

    // Ordinateur et tablette : barre latérale fixe. Téléphone : GlassMenu.
    const sidebar = (
        <aside
            style={{
                width: sideW,
                flexShrink: 0,
                height: "100%",
                background: C.bg,
                display: "flex",
                flexDirection: "column",
                transition: "width .18s ease",
            }}
        >
            <nav style={{ flex: 1, overflowY: "auto", padding: "14px 12px 16px" }}>
                {NAV.map((g) => (
                    <div key={g.group} style={{ marginBottom: 10 }}>
                        {!sideCollapsed ? (
                            <div
                                style={{
                                    fontSize: 10.5,
                                    fontWeight: 600,
                                    color: C.ink3,
                                    textTransform: "uppercase",
                                    letterSpacing: 0.7,
                                    padding: "10px 10px 6px",
                                }}
                            >
                                {g.group}
                            </div>
                        ) : (
                            <div style={{ height: 14 }} />
                        )}
                        {g.items.map((it) => (
                            <NavButton
                                key={it.id}
                                item={it}
                                active={view === it.id}
                                collapsed={sideCollapsed}
                                badge={badges[it.id]}
                                onClick={() => setView(it.id)}
                            />
                        ))}
                    </div>
                ))}
            </nav>

            <div style={{ padding: "8px 12px 14px", display: "flex", flexDirection: "column", gap: 2, flexShrink: 0 }}>
                <SideAction
                    icon="collapse"
                    label={sideCollapsed ? "Déplier" : "Replier le menu"}
                    collapsed={sideCollapsed}
                    onClick={toggleCollapse}
                />
                <SideAction icon="out" label="Verrouiller" collapsed={sideCollapsed} onClick={lock} />
            </div>
        </aside>
    )

    const pad = mobile ? 16 : 24
    const fillsHeight = view !== "overview"

    return (
        <div ref={rootRef} className="nv-dash" style={rootStyle}>
            {mobile ? (
                <GlassMenu
                    open={drawer}
                    view={view}
                    badges={badges}
                    onPick={setView}
                    onClose={() => setDrawer(false)}
                    onLock={lock}
                />
            ) : (
                sidebar
            )}

            <main style={{ flex: 1, minWidth: 0, height: "100%", display: "flex", flexDirection: "column" }}>
                <header
                    style={{
                        height: 60,
                        flexShrink: 0,
                        display: "flex",
                        alignItems: "center",
                        gap: 12,
                        padding: `0 ${pad}px`,
                        background: C.bg,
                    }}
                >
                    {mobile && (
                        <IconBtn label="Ouvrir le menu" onClick={() => setDrawer(true)}>
                            <Icon name="menu" />
                        </IconBtn>
                    )}
                    <div style={{ minWidth: 0, flex: 1 }}>
                        <h1 style={{ margin: 0, fontSize: 16, fontWeight: 650, letterSpacing: -0.2, whiteSpace: "nowrap" }}>
                            {current.label}
                        </h1>
                        {!mobile && (
                            <div style={{ fontSize: 12, color: C.ink3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                                {view === "overview"
                                    ? new Date().toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" })
                                    : current.hint}
                            </div>
                        )}
                    </div>
                    <button
                        onClick={refreshAll}
                        disabled={loading}
                        aria-label="Actualiser"
                        title={data ? `Actualiser · données de ${data.loadedAt.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "Actualiser"}
                        style={{
                            width: 34,
                            height: 34,
                            padding: 0,
                            justifyContent: "center",
                            borderRadius: 9,
                            border: "none",
                            background: C.card,
                            color: C.ink,
                            fontSize: 12.5,
                            fontWeight: 500,
                            fontFamily: FONT,
                            display: "inline-flex",
                            alignItems: "center",
                            gap: 6,
                            cursor: loading ? "default" : "pointer",
                        }}
                    >
                        <span
                            style={{
                                display: "inline-flex",
                                animation: loading ? "nvspin 0.9s linear infinite" : "none",
                            }}
                        >
                            <Icon name="refresh" size={14} />
                        </span>
                    </button>
                    <style>{`@keyframes nvspin{to{transform:rotate(360deg)}}`}</style>
                </header>

                <div
                    style={{
                        flex: 1,
                        minHeight: 0,
                        overflowY: fillsHeight && !(view === "users" && narrow) ? "hidden" : "auto",
                        padding: pad,
                        background: C.bg,
                    }}
                >
                    {view === "overview" ? (
                        <div style={{ maxWidth: 1440, margin: "0 auto" }}>
                            <OverviewView
                                data={data}
                                loading={loading}
                                go={setView}
                                openUser={openUser}
                                cols={width < 760 ? 1 : width < 1180 ? 2 : 3}
                            />
                        </div>
                    ) : view === "users" ? (
                        <UsersView key={sectionKey} selected={selected} onSelect={setSelected} narrow={narrow} />
                    ) : (
                        <SectionFrame key={`${view}-${sectionKey}`}>
                            {view === "adjuris" && <AdjurisSection />}
                            {view === "prepa" && <PrepaSection />}
                            {view === "parrainage" && <ParrainageSection />}
                            {view === "ambassadeurs" && <AmbassadeursSection />}
                            {view === "agenda" && <AgendaSection />}
                            {view === "accueil" && <AccueilSection />}
                            {view === "actus" && <ActusSection />}
                            {view === "lib" && <LibSection />}
                            {view === "avis" && <AvisSection />}
                            {view === "professeurs" && <ProfesseursSection />}
                            {view === "mails" && <MailsSection />}
                            {view === "promos" && <PromosSection />}
                            {view === "categories" && <CategoriesSection />}
                            {view === "terminal" && <TerminalSection />}
                        </SectionFrame>
                    )}
                </div>
            </main>
        </div>
    )
}

// ── Menu téléphone : overlay glass ──
// Même verre que le menu du header en version claire (#navire-glass-menu) :
// plein écran, flou 28 px, fond crème translucide, rubriques qui apparaissent
// en cascade. Rendu dans <body> : un ancêtre transformé (effet d'apparition
// de la page) ferait sinon de position: fixed un simple absolu.
const GLASS = {
    bg: "rgba(246, 245, 241, 0.6)",
    blur: "blur(28px) saturate(160%)",
    ink: "#090914",
    ink2: "rgba(9, 9, 20, 0.55)",
    ink3: "rgba(9, 9, 20, 0.4)",
    on: "rgba(9, 9, 20, 0.05)",
    glow: "0 0 14px rgba(91, 111, 255, 0.3)",
}
const GLASS_CSS = `.nv-gm-row:hover,.nv-gm-row:focus-visible{color:${GLASS.ink}!important}.nv-gm-row:focus-visible,.nv-gm-x:focus-visible{outline:2px solid #5B6FFF;outline-offset:2px}.nv-gm-x:hover{opacity:1!important}@media (prefers-reduced-motion: reduce){.nv-gm,.nv-gm *{transition:none!important}}`

function GlassMenu({
    open,
    view,
    badges,
    onPick,
    onClose,
    onLock,
}: {
    open: boolean
    view: View
    badges: Partial<Record<View, { n: number; tone: "warn" | "bad" }>>
    onPick: (v: View) => void
    onClose: () => void
    onLock: () => void
}) {
    const [mounted, setMounted] = React.useState(false)
    const closeRef = React.useRef(onClose)
    closeRef.current = onClose
    React.useEffect(() => setMounted(true), [])

    // Échap ferme ; la page ne défile pas derrière le menu ouvert.
    React.useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => {
            if (e.key === "Escape") closeRef.current()
        }
        const html = document.documentElement
        const prev = html.style.overflow
        html.style.overflow = "hidden"
        document.addEventListener("keydown", onKey)
        return () => {
            html.style.overflow = prev
            document.removeEventListener("keydown", onKey)
        }
    }, [open])

    if (!mounted || typeof document === "undefined") return null

    let step = 0
    const appear = (): React.CSSProperties => {
        const delay = 40 + step++ * 22
        return {
            opacity: open ? 1 : 0,
            transform: open ? "none" : "translateY(6px)",
            transition: `color .15s, opacity .3s ease ${open ? delay : 0}ms, transform .3s ease ${open ? delay : 0}ms`,
        }
    }
    const row = (active: boolean): React.CSSProperties => ({
        width: "100%",
        display: "flex",
        alignItems: "center",
        gap: 14,
        padding: "9px 14px",
        borderRadius: 12,
        border: "none",
        background: active ? GLASS.on : "transparent",
        color: active ? GLASS.ink : GLASS.ink2,
        textShadow: active ? GLASS.glow : "none",
        fontFamily: FONT,
        fontSize: 17,
        fontWeight: 600,
        letterSpacing: -0.3,
        textAlign: "left",
        cursor: "pointer",
        WebkitTapHighlightColor: "transparent",
        ...appear(),
    })

    return createPortal(
        <div
            className="nv-gm"
            role="dialog"
            aria-modal="true"
            aria-label="Menu de la console"
            aria-hidden={!open}
            onClick={(e) => {
                if (e.target === e.currentTarget) onClose()
            }}
            style={{
                position: "fixed",
                inset: 0,
                zIndex: 2147483646,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                overflowY: "auto",
                boxSizing: "border-box",
                padding: "calc(68px + env(safe-area-inset-top)) 24px calc(32px + env(safe-area-inset-bottom))",
                background: GLASS.bg,
                WebkitBackdropFilter: GLASS.blur,
                backdropFilter: GLASS.blur,
                fontFamily: FONT,
                WebkitFontSmoothing: "antialiased",
                colorScheme: "light",
                opacity: open ? 1 : 0,
                visibility: open ? "visible" : "hidden",
                transition: open ? "opacity .25s ease" : "opacity .25s ease, visibility 0s linear .25s",
            }}
        >
            <style>{GLASS_CSS}</style>
            <button
                className="nv-gm-x"
                type="button"
                aria-label="Fermer le menu"
                onClick={onClose}
                style={{
                    position: "fixed",
                    top: "calc(18px + env(safe-area-inset-top))",
                    right: 18,
                    width: 40,
                    height: 40,
                    padding: 0,
                    border: "none",
                    borderRadius: 99,
                    background: "transparent",
                    color: GLASS.ink,
                    opacity: 0.8,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    cursor: "pointer",
                }}
            >
                <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden="true">
                    <path d="M3 3l12 12M15 3 3 15" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                </svg>
            </button>

            <nav style={{ width: "100%", maxWidth: 300, margin: "auto 0", display: "flex", flexDirection: "column", gap: 2 }}>
                {NAV.map((g) => (
                    <React.Fragment key={g.group}>
                        <div
                            style={{
                                padding: "14px 14px 4px",
                                fontSize: 11,
                                fontWeight: 600,
                                letterSpacing: 0.8,
                                textTransform: "uppercase",
                                color: GLASS.ink3,
                                ...appear(),
                            }}
                        >
                            {g.group}
                        </div>
                        {g.items.map((it) => {
                            const active = view === it.id
                            const b = badges[it.id]
                            return (
                                <button
                                    key={it.id}
                                    className="nv-gm-row"
                                    type="button"
                                    aria-current={active ? "page" : undefined}
                                    tabIndex={open ? 0 : -1}
                                    onClick={() => onPick(it.id)}
                                    style={row(active)}
                                >
                                    <Icon name={it.icon} size={19} />
                                    <span style={{ flex: 1, minWidth: 0, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                                        {it.label}
                                    </span>
                                    {b && (
                                        <span
                                            style={{
                                                minWidth: 22,
                                                height: 20,
                                                padding: "0 7px",
                                                borderRadius: 99,
                                                background: b.tone === "bad" ? C.badSoft : C.warnSoft,
                                                color: b.tone === "bad" ? C.bad : C.warn,
                                                fontSize: 11.5,
                                                fontWeight: 650,
                                                textShadow: "none",
                                                display: "inline-flex",
                                                alignItems: "center",
                                                justifyContent: "center",
                                                fontVariantNumeric: "tabular-nums",
                                            }}
                                        >
                                            {b.n}
                                        </span>
                                    )}
                                </button>
                            )
                        })}
                    </React.Fragment>
                ))}
                <div style={{ height: 1, margin: "14px 14px 6px", background: "rgba(9, 9, 20, 0.08)", ...appear() }} />
                <button
                    className="nv-gm-row"
                    type="button"
                    tabIndex={open ? 0 : -1}
                    onClick={onLock}
                    style={{ ...row(false), fontSize: 15, color: GLASS.ink3 }}
                >
                    <Icon name="out" size={17} />
                    <span style={{ flex: 1 }}>Verrouiller</span>
                </button>
            </nav>
        </div>,
        document.body
    )
}

function NavButton({
    item,
    active,
    collapsed,
    badge,
    onClick,
}: {
    item: NavItem
    active: boolean
    collapsed: boolean
    badge?: { n: number; tone: "warn" | "bad" }
    onClick: () => void
}) {
    const [h, setH] = React.useState(false)
    return (
        <button
            onClick={onClick}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            title={collapsed ? item.label : undefined}
            aria-current={active ? "page" : undefined}
            style={{
                width: "100%",
                height: 34,
                display: "flex",
                alignItems: "center",
                justifyContent: collapsed ? "center" : "flex-start",
                gap: 10,
                padding: collapsed ? 0 : "0 10px",
                marginBottom: 1,
                borderRadius: 9,
                border: "none",
                background: active ? C.active : h ? C.hover : "transparent",
                color: active ? C.ink : C.ink2,
                fontFamily: FONT,
                fontSize: 13,
                fontWeight: active ? 600 : 500,
                cursor: "pointer",
                position: "relative",
                textAlign: "left",
            }}
        >
            <Icon name={item.icon} color={active ? C.ink : C.ink3} />
            {!collapsed && <span style={{ flex: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{item.label}</span>}
            {badge &&
                (collapsed ? (
                    <span
                        style={{
                            position: "absolute",
                            top: 6,
                            right: 12,
                            width: 7,
                            height: 7,
                            borderRadius: 99,
                            background: badge.tone === "bad" ? C.bad : C.warn,
                        }}
                    />
                ) : (
                    <span
                        style={{
                            minWidth: 20,
                            height: 18,
                            padding: "0 6px",
                            borderRadius: 99,
                            background: badge.tone === "bad" ? C.badSoft : C.warnSoft,
                            color: badge.tone === "bad" ? C.bad : C.warn,
                            fontSize: 11,
                            fontWeight: 650,
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            fontVariantNumeric: "tabular-nums",
                        }}
                    >
                        {badge.n}
                    </span>
                ))}
        </button>
    )
}

function SideAction({ icon, label, collapsed, onClick }: { icon: string; label: string; collapsed: boolean; onClick: () => void }) {
    const [h, setH] = React.useState(false)
    return (
        <button
            onClick={onClick}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            title={collapsed ? label : undefined}
            style={{
                width: "100%",
                height: 32,
                display: "flex",
                alignItems: "center",
                justifyContent: collapsed ? "center" : "flex-start",
                gap: 10,
                padding: collapsed ? 0 : "0 10px",
                borderRadius: 9,
                border: "none",
                background: h ? C.hover : "transparent",
                color: C.ink2,
                fontFamily: FONT,
                fontSize: 12.5,
                fontWeight: 500,
                cursor: "pointer",
            }}
        >
            <Icon name={icon} color={C.ink3} />
            {!collapsed && label}
        </button>
    )
}

function IconBtn({ label, onClick, children }: { label: string; onClick: () => void; children: React.ReactNode }) {
    return (
        <button
            aria-label={label}
            onClick={onClick}
            style={{
                width: 34,
                height: 34,
                borderRadius: 9,
                border: "none",
                background: C.card,
                color: C.ink,
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center",
                cursor: "pointer",
                flexShrink: 0,
            }}
        >
            {children}
        </button>
    )
}

addPropertyControls(Navire_ConsoleDashboard, {
    fullscreen: {
        type: ControlType.Boolean,
        title: "Plein écran",
        defaultValue: false,
        enabledTitle: "100vh",
        disabledTitle: "Cadre",
    },
    loginUrl: {
        type: ControlType.String,
        title: "Connexion",
        defaultValue: "/login",
    },
})
