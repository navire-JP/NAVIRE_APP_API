// Navire_Gestion.tsx
// Groupe « Gestion » de la console (Navire_ConsoleDashboard.tsx), fond blanc,
// mêmes cartes en aplat gris très clair que la vue d'ensemble.
//
// Code File Framer nommé `Navire_Gestion`, importé par le tableau de bord :
//   - GestionHub      : le hub (chiffres clés, visites, à surveiller, Stripe,
//                       Brevo, URSSAF, Render, sites Framer, console, liens)
//   - VisitesSection  : statistiques du pixel interne, par page
//   - UrssafSection   : chiffre d'affaires encaissé, déclarations, cotisations
//
// Routes : /admin/gestion/* (app/routers/gestion.py), compte admin.
// Pixel : <script defer src="https://navire-app-api.onrender.com/t/navire.js"></script>
// dans Framer → Site Settings → Custom Code → End of <body>.

import * as React from "react"

const API_BASE = "https://navire-app-api.onrender.com"
const TOKEN_KEY = "navire_token"
const ADMIN_CODE = "THORKISHERE"
const NO_TRACK_KEY = "navire_no_track"
const PIXEL_SNIPPET = `<script defer src="${API_BASE}/t/navire.js"></script>`

const C = {
    bg: "#ffffff",
    card: "#f7f8fa",
    hover: "#eef0f4",
    field: "#ffffff",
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
const SERIES = { a: "#257de0", aSoft: "#bcd6f6", b: "#f47230", c: "#00b894", gray: "#cfd4dc" }
const FONT = "'Inter', system-ui, -apple-system, sans-serif"
const MONO = "'IBM Plex Mono', ui-monospace, monospace"

type Tone = "ok" | "warn" | "bad" | "neutral" | "accent"
type GoFn = (view: any) => void

// ── Données ──

function getToken(): string {
    try {
        return localStorage.getItem(TOKEN_KEY) || ""
    } catch {
        return ""
    }
}

async function api(path: string, method = "GET", body?: any): Promise<any> {
    const res = await fetch(`${API_BASE}${path}`, {
        method,
        headers: {
            Authorization: `Bearer ${getToken()}`,
            "X-Admin-Code": ADMIN_CODE,
            ...(body ? { "Content-Type": "application/json" } : {}),
        },
        body: body ? JSON.stringify(body) : undefined,
    })
    const raw = await res.text()
    let data: any = null
    try {
        data = raw ? JSON.parse(raw) : null
    } catch {
        data = raw
    }
    if (!res.ok) throw new Error((data && data.detail) || `HTTP ${res.status}`)
    return data
}

interface Load<T> {
    data: T | null
    error: string | null
    loading: boolean
    reload: (fresh?: boolean) => void
}

function useLoad<T = any>(path: string | null, deps: any[] = []): Load<T> {
    const [data, setData] = React.useState<T | null>(null)
    const [error, setError] = React.useState<string | null>(null)
    const [loading, setLoading] = React.useState(false)
    const seq = React.useRef(0)
    const reload = React.useCallback(
        (fresh = false) => {
            if (!path) return
            const n = ++seq.current
            setLoading(true)
            const sep = path.includes("?") ? "&" : "?"
            api(fresh ? `${path}${sep}fresh=1` : path)
                .then((d) => {
                    if (n !== seq.current) return
                    setData(d)
                    setError(null)
                })
                .catch((e) => n === seq.current && setError(String(e.message || e)))
                .finally(() => n === seq.current && setLoading(false))
        },
        // eslint-disable-next-line react-hooks/exhaustive-deps
        [path]
    )
    React.useEffect(() => {
        reload(false)
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [reload, ...deps])
    return { data, error, loading, reload }
}

// ── Formatage ──

const nf = new Intl.NumberFormat("fr-FR")
function num(n: number | null | undefined): string {
    return n == null ? "—" : nf.format(n)
}
// Centimes affichés sous 1 000 € seulement (au-delà : à l'euro près).
function euros(cents: number | null | undefined, decimals?: boolean): string {
    if (cents == null) return "—"
    const showCents = decimals || (cents % 100 !== 0 && Math.abs(cents) < 100000)
    return new Intl.NumberFormat("fr-FR", {
        style: "currency",
        currency: "EUR",
        maximumFractionDigits: showCents ? 2 : 0,
        minimumFractionDigits: showCents ? 2 : 0,
    }).format(Math.abs(cents) >= 100000 && !decimals ? Math.round(cents / 100) : cents / 100)
}
function dec(n: number | null | undefined, digits = 1): string {
    return n == null ? "—" : n.toLocaleString("fr-FR", { maximumFractionDigits: digits })
}
function pct(n: number | null | undefined, digits = 1): string {
    return n == null ? "—" : `${n.toLocaleString("fr-FR", { maximumFractionDigits: digits })} %`
}
function dur(s: number | null | undefined): string {
    if (s == null) return "—"
    if (s < 60) return `${s} s`
    const m = Math.floor(s / 60)
    const r = s % 60
    return r ? `${m} min ${r} s` : `${m} min`
}
function bytes(n: number | null | undefined): string {
    if (n == null) return "—"
    const u = ["o", "Ko", "Mo", "Go", "To"]
    let i = 0
    let v = n
    while (v >= 1024 && i < u.length - 1) {
        v /= 1024
        i++
    }
    return `${v.toLocaleString("fr-FR", { maximumFractionDigits: v < 10 ? 1 : 0 })} ${u[i]}`
}
function since(iso: string | null | undefined): string {
    if (!iso) return "—"
    const s = (Date.now() - new Date(iso).getTime()) / 1000
    if (s < 0) return until(iso)
    if (s < 60) return "à l'instant"
    if (s < 3600) return `il y a ${Math.round(s / 60)} min`
    if (s < 86400) return `il y a ${Math.round(s / 3600)} h`
    const j = Math.round(s / 86400)
    return j < 30 ? `il y a ${j} j` : new Date(iso).toLocaleDateString("fr-FR")
}
function until(iso: string): string {
    const s = (new Date(iso).getTime() - Date.now()) / 1000
    if (s < 3600) return `dans ${Math.max(1, Math.round(s / 60))} min`
    if (s < 86400) return `dans ${Math.round(s / 3600)} h`
    return `dans ${Math.round(s / 86400)} j`
}
function dayLabel(isoDay: string, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short" }): string {
    return new Date(`${isoDay}T12:00:00`).toLocaleDateString("fr-FR", opts)
}
function uptime(s: number): string {
    if (s < 3600) return `${Math.round(s / 60)} min`
    if (s < 86400) return `${Math.round(s / 3600)} h`
    return `${Math.round(s / 86400)} j`
}
function trend(cur: number | null | undefined, prev: number | null | undefined): number | null {
    if (cur == null || prev == null || prev === 0) return null
    return Math.round(((cur - prev) / prev) * 100)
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

function Icon({ name, size = 16, color = "currentColor" }: { name: string; size?: number; color?: string }) {
    const p: Record<string, React.ReactNode> = {
        chevron: <path d="m6 3.5 4.5 4.5L6 12.5" />,
        ext: (
            <>
                <path d="M9 2.5h4.5V7M13.5 2.5 7.5 8.5" />
                <path d="M11.5 9.5v3a1 1 0 0 1-1 1h-7a1 1 0 0 1-1-1v-7a1 1 0 0 1 1-1h3" />
            </>
        ),
        check: <path d="m3 8.5 3 3 7-7" />,
        alert: (
            <>
                <path d="M8 2 14.5 13.5h-13z" />
                <path d="M8 6.5v3.2M8 11.6v.1" />
            </>
        ),
        copy: (
            <>
                <rect x="5" y="5" width="8.5" height="8.5" rx="1.5" />
                <path d="M3 10.5V3.5a1 1 0 0 1 1-1h6.5" />
            </>
        ),
        refresh: (
            <>
                <path d="M13 8a5 5 0 1 1-1.5-3.6" />
                <path d="M13 2.5V5h-2.5" />
            </>
        ),
        rocket: (
            <>
                <path d="M9.5 2.5c2.4 0 4 1.6 4 4L9 11l-4-4 4.5-4.5Z" />
                <path d="M5 7 3 7.5 2.5 10l2.5-.5M9 11l-.5 2L6 13.5l.5-2.5M5.5 10.5l-2 2" />
            </>
        ),
        close: <path d="m4 4 8 8M12 4l-8 8" />,
        download: <path d="M8 2.5v8M4.5 7 8 10.5 11.5 7M3 13.5h10" />,
        plus: <path d="M8 3v10M3 8h10" />,
        trash: <path d="M3 4.5h10M6.5 4.5V3h3v1.5M4.5 4.5l.6 8.5h5.8l.6-8.5" />,
        sheet: (
            <>
                <rect x="2.5" y="2.5" width="11" height="11" rx="1.5" />
                <path d="M2.5 6.5h11M2.5 10h11M6.5 6.5v7" />
            </>
        ),
        back: <path d="M10 3.5 5.5 8l4.5 4.5" />,
        dot: <circle cx="8" cy="8" r="3" fill="currentColor" stroke="none" />,
        info: (
            <>
                <circle cx="8" cy="8" r="6" />
                <path d="M8 7.2v3.8M8 5v.1" />
            </>
        ),
    }
    return (
        <svg
            width={size}
            height={size}
            viewBox="0 0 16 16"
            fill="none"
            style={{ stroke: color, color, strokeWidth: 1.4, strokeLinecap: "round", strokeLinejoin: "round", flexShrink: 0 }}
            aria-hidden
        >
            {p[name] || null}
        </svg>
    )
}

// ── Logos des services (pastilles carrées arrondies) ──

export type Brand = "stripe" | "brevo" | "framer" | "render" | "urssaf" | "cloudinary" | "google" | "impots" | "navire"

const BRAND_INFO: Record<Brand, { bg: string; fg: string; name: string }> = {
    stripe: { bg: "#635BFF", fg: "#ffffff", name: "Stripe" },
    brevo: { bg: "#0B996E", fg: "#ffffff", name: "Brevo" },
    framer: { bg: "#0a0a0a", fg: "#ffffff", name: "Framer" },
    render: { bg: "#0a0a0a", fg: "#ffffff", name: "Render" },
    urssaf: { bg: "#0063AF", fg: "#ffffff", name: "Urssaf" },
    cloudinary: { bg: "#3448C5", fg: "#ffffff", name: "Cloudinary" },
    google: { bg: "#ffffff", fg: "#4285F4", name: "Google" },
    impots: { bg: "#000091", fg: "#ffffff", name: "impots.gouv" },
    navire: { bg: "#ffffff", fg: "#0a0a0a", name: "NAVIRE" },
}

// Dessiné dans un carré de 24 unités : il suit `size` (px ou longueur CSS).
export function BrandLogo({ brand, size = 24, radius }: { brand: Brand; size?: number | string; radius?: number }) {
    const b = BRAND_INFO[brand]
    const rx = radius != null && typeof size === "number" ? (radius / size) * 24 : 6.5
    const glyph = (d: string, k: number, fill = true) => {
        const o = (24 - 24 * k) / 2
        return (
            <g transform={`translate(${o} ${o}) scale(${k})`}>
                <path d={d} fill={fill ? b.fg : "none"} stroke={fill ? "none" : b.fg} strokeWidth={fill ? 0 : 2.2} strokeLinecap="round" strokeLinejoin="round" />
            </g>
        )
    }
    const letter = (t: string, fs = 13.5) => (
        <text x="12" y="12.6" textAnchor="middle" dominantBaseline="central" fill={b.fg} style={{ fontFamily: FONT, fontWeight: 800, fontSize: fs, letterSpacing: -0.3 }}>
            {t}
        </text>
    )
    let mark: React.ReactNode
    switch (brand) {
        case "stripe":
            mark = glyph(
                "M13.976 9.15c-2.172-.806-3.356-1.426-3.356-2.409 0-.831.683-1.305 1.901-1.305 2.227 0 4.515.858 6.09 1.631l.89-5.494C18.252.975 15.697 0 12.165 0 9.667 0 7.589.654 6.104 1.872 4.56 3.147 3.757 4.992 3.757 7.218c0 4.039 2.467 5.76 6.476 7.219 2.585.92 3.445 1.574 3.445 2.583 0 .98-.84 1.545-2.354 1.545-1.875 0-4.965-.921-6.99-2.109l-.9 5.555C5.175 22.99 8.385 24 11.714 24c2.641 0 4.843-.624 6.328-1.813 1.664-1.305 2.525-3.236 2.525-5.732 0-4.128-2.524-5.851-6.591-7.305z",
                0.56
            )
            break
        case "framer":
            mark = glyph("M4 0h16v8h-8zM4 8h8l8 8H4zM4 16h8v8z", 0.5)
            break
        case "render":
            mark = glyph(
                "M18.263.007c-3.121-.147-5.744 2.109-6.192 5.082-.018.138-.045.272-.067.405-.696 3.703-3.936 6.507-7.827 6.507-1.388 0-2.691-.356-3.825-.979a.202.202 0 0 0-.302.178V24H12v-8.999c0-1.656 1.338-3 2.987-3h2.988c3.382 0 6.103-2.817 5.97-6.244-.12-3.084-2.61-5.603-5.682-5.75",
                0.5
            )
            break
        case "cloudinary":
            mark = glyph("M7 18a4.5 4.5 0 0 1-.6-8.96A6 6 0 0 1 18 8.5a4.75 4.75 0 0 1-.5 9.5z", 0.66, false)
            break
        case "navire":
            mark = <image href={`${API_BASE}/assets/logo-navire-app.png`} x="0" y="0" width="24" height="24" preserveAspectRatio="xMidYMid slice" />
            break
        case "brevo":
            mark = letter("b", 15)
            break
        case "urssaf":
            mark = letter("U")
            break
        case "google":
            mark = letter("G")
            break
        case "impots":
            mark = letter("€", 12)
            break
    }
    const id = `nvlogo-${brand}`
    return (
        <span role="img" aria-label={b.name} title={b.name} style={{ width: size, height: size, display: "inline-flex", flexShrink: 0 }}>
            <svg width="100%" height="100%" viewBox="0 0 24 24" aria-hidden>
                <defs>
                    <clipPath id={id}>
                        <rect width="24" height="24" rx={rx} />
                    </clipPath>
                </defs>
                <g clipPath={`url(#${id})`}>
                    <rect width="24" height="24" fill={b.bg} />
                    {mark}
                </g>
                {b.bg === "#ffffff" && <rect x="0.25" y="0.25" width="23.5" height="23.5" rx={rx} fill="none" stroke="rgba(15,23,42,0.12)" strokeWidth="0.5" />}
            </svg>
        </span>
    )
}

function Card({
    title,
    action,
    children,
    style,
    sub,
    logo,
}: {
    title?: React.ReactNode
    action?: React.ReactNode
    sub?: React.ReactNode
    children: React.ReactNode
    style?: React.CSSProperties
    logo?: Brand
}) {
    return (
        <section style={{ background: C.card, borderRadius: 16, display: "flex", flexDirection: "column", minWidth: 0, ...style }}>
            {(title || action) && (
                <header style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12, padding: "14px 18px 0" }}>
                    {logo && <BrandLogo brand={logo} size={30} />}
                    <div style={{ minWidth: 0, flex: 1 }}>
                        <h3 style={{ margin: 0, fontSize: 13, fontWeight: 600, color: C.ink, letterSpacing: -0.1 }}>{title}</h3>
                        {sub && <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 2 }}>{sub}</div>}
                    </div>
                    {action}
                </header>
            )}
            <div style={{ padding: "12px 18px 16px", flex: 1, minHeight: 0 }}>{children}</div>
        </section>
    )
}

function LinkBtn({ onClick, href, children }: { onClick?: () => void; href?: string; children: React.ReactNode }) {
    const [h, setH] = React.useState(false)
    const style: React.CSSProperties = {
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
        textDecoration: "none",
        whiteSpace: "nowrap",
    }
    if (href)
        return (
            <a href={href} target="_blank" rel="noreferrer" style={style} onMouseEnter={() => setH(true)} onMouseLeave={() => setH(false)}>
                {children}
                <Icon name="ext" size={12} />
            </a>
        )
    return (
        <button onClick={onClick} style={style} onMouseEnter={() => setH(true)} onMouseLeave={() => setH(false)}>
            {children}
            <Icon name="chevron" size={12} />
        </button>
    )
}

function Btn({
    onClick,
    children,
    primary,
    disabled,
    small,
    title,
}: {
    onClick: () => void
    children: React.ReactNode
    primary?: boolean
    disabled?: boolean
    small?: boolean
    title?: string
}) {
    const [h, setH] = React.useState(false)
    return (
        <button
            onClick={onClick}
            disabled={disabled}
            title={title}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                height: small ? 26 : 32,
                padding: small ? "0 9px" : "0 13px",
                borderRadius: small ? 7 : 9,
                border: "none",
                background: primary ? (h ? "#1e293b" : C.ink) : h ? C.hover : C.bg,
                color: primary ? "#fff" : C.ink,
                fontFamily: FONT,
                fontSize: small ? 11.5 : 12.5,
                fontWeight: 600,
                cursor: disabled ? "default" : "pointer",
                opacity: disabled ? 0.5 : 1,
                display: "inline-flex",
                alignItems: "center",
                gap: 6,
                whiteSpace: "nowrap",
            }}
        >
            {children}
        </button>
    )
}

function Pill({ tone, children }: { tone: Tone; children: React.ReactNode }) {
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
                flexShrink: 0,
            }}
        >
            {children}
        </span>
    )
}

function Dot({ tone }: { tone: Tone }) {
    const c = { ok: C.ok, warn: C.warn, bad: C.bad, neutral: C.ink3, accent: C.accent }[tone]
    return <span style={{ width: 8, height: 8, borderRadius: 99, background: c, flexShrink: 0, display: "inline-block" }} />
}

function Empty({ children }: { children: React.ReactNode }) {
    return <div style={{ padding: "18px 0", fontSize: 12.5, color: C.ink3, textAlign: "center" }}>{children}</div>
}

function Skeleton({ h = 14, w = "60%" }: { h?: number; w?: number | string }) {
    return <div style={{ height: h, width: w, borderRadius: 6, background: C.hover }} />
}

function ErrorLine({ children }: { children: React.ReactNode }) {
    return (
        <div style={{ display: "flex", gap: 8, alignItems: "flex-start", fontSize: 12, color: C.bad, padding: "8px 0" }}>
            <Icon name="alert" size={14} color={C.bad} />
            <span style={{ minWidth: 0, overflowWrap: "anywhere" }}>{children}</span>
        </div>
    )
}

function NotConfigured({ env, what }: { env: string; what: string }) {
    return (
        <div style={{ fontSize: 12.5, color: C.ink2, lineHeight: 1.5, padding: "6px 0" }}>
            Ajoute <code style={{ fontFamily: MONO, fontSize: 11.5, background: C.bg, padding: "1px 5px", borderRadius: 5 }}>{env}</code> dans
            les variables d'environnement Render pour afficher {what}.
        </div>
    )
}

function Stat({
    label,
    value,
    sub,
    tone,
    onClick,
    loading,
}: {
    label: string
    value: React.ReactNode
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
                        whiteSpace: "nowrap",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                    }}
                >
                    {value}
                </span>
            )}
            <span style={{ fontSize: 12, color: C.ink2, minHeight: 16 }}>{loading ? "" : sub}</span>
        </button>
    )
}

function Trend({ value, invert }: { value: number | null; invert?: boolean }) {
    if (value == null) return null
    const good = invert ? value <= 0 : value >= 0
    return (
        <b style={{ color: value === 0 ? C.ink3 : good ? C.ok : C.bad, fontWeight: 600 }}>
            {value > 0 ? "+" : ""}
            {value} %
        </b>
    )
}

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
                padding: "8px 10px",
                margin: "0 -10px",
                borderRadius: 10,
                background: h && onClick ? C.hover : "transparent",
                cursor: onClick ? "pointer" : "default",
                minWidth: 0,
            }}
        >
            {left}
            <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 13, color: C.ink, fontWeight: 500, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                    {title}
                </div>
                {sub && (
                    <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {sub}
                    </div>
                )}
            </div>
            {right}
        </div>
    )
}

// Ligne « libellé … valeur » compacte.
function KV({ k, v, tone }: { k: React.ReactNode; v: React.ReactNode; tone?: Tone }) {
    const color = tone === "bad" ? C.bad : tone === "warn" ? C.warn : tone === "ok" ? C.ok : C.ink
    return (
        <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", gap: 12, padding: "5px 0", fontSize: 12.5 }}>
            <span style={{ color: C.ink2, minWidth: 0 }}>{k}</span>
            <span style={{ color, fontWeight: 600, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{v}</span>
        </div>
    )
}

function Big({ value, label }: { value: React.ReactNode; label: React.ReactNode }) {
    return (
        <div style={{ minWidth: 0 }}>
            <div style={{ fontSize: 20, fontWeight: 650, color: C.ink, letterSpacing: -0.4, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>
                {value}
            </div>
            <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 1 }}>{label}</div>
        </div>
    )
}

// ── Graphiques ──

// Barres par jour : série principale (a) et, en surimpression plus foncée, une
// sous-série (b ≤ a). Survol : info-bulle.
function Bars({
    points,
    height = 150,
    tip,
    color = SERIES.a,
    soft = SERIES.aSoft,
}: {
    points: { label: string; a: number; b?: number }[]
    height?: number
    tip: (i: number) => React.ReactNode
    color?: string
    soft?: string
}) {
    const [hover, setHover] = React.useState<number | null>(null)
    const max = Math.max(1, ...points.map((p) => Math.max(p.a, p.b || 0)))
    const n = points.length || 1
    const hasB = points.some((p) => p.b != null)
    return (
        <div>
            <div style={{ position: "relative", height, display: "flex" }}>
                {points.map((p, i) => (
                    <div
                        key={i}
                        onMouseEnter={() => setHover(i)}
                        onMouseLeave={() => setHover(null)}
                        style={{ flex: 1, height: "100%", display: "flex", alignItems: "flex-end", justifyContent: "center", padding: "0 1px" }}
                    >
                        <div
                            style={{
                                width: "100%",
                                maxWidth: n > 60 ? 6 : 14,
                                height: p.a ? Math.max(3, (p.a / max) * (height - 4)) : 2,
                                background: p.a ? (hasB ? soft : color) : C.hover,
                                borderRadius: "4px 4px 0 0",
                                position: "relative",
                                opacity: hover === null || hover === i ? 1 : 0.45,
                                transition: "opacity .12s",
                                overflow: "hidden",
                            }}
                        >
                            {hasB && p.b ? (
                                <div
                                    style={{
                                        position: "absolute",
                                        left: 0,
                                        right: 0,
                                        bottom: 0,
                                        height: `${Math.min(100, (p.b / Math.max(1, p.a)) * 100)}%`,
                                        background: color,
                                    }}
                                />
                            ) : null}
                        </div>
                    </div>
                ))}
                {hover !== null && (
                    <div
                        style={{
                            position: "absolute",
                            bottom: height + 6,
                            left: `${Math.min(88, Math.max(12, ((hover + 0.5) / n) * 100))}%`,
                            transform: "translateX(-50%)",
                            background: C.ink,
                            color: "#fff",
                            fontSize: 11.5,
                            padding: "5px 8px",
                            borderRadius: 8,
                            whiteSpace: "nowrap",
                            pointerEvents: "none",
                            fontVariantNumeric: "tabular-nums",
                            zIndex: 2,
                        }}
                    >
                        {tip(hover)}
                    </div>
                )}
            </div>
            {points.length > 1 && (
                <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, fontSize: 10.5, color: C.ink3 }}>
                    <span>{points[0].label}</span>
                    <span>{points[points.length - 1].label}</span>
                </div>
            )}
        </div>
    )
}

function Legend({ items }: { items: { color: string; label: string }[] }) {
    return (
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap" }}>
            {items.map((it) => (
                <span key={it.label} style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: 11.5, color: C.ink2 }}>
                    <span style={{ width: 8, height: 8, borderRadius: 2, background: it.color }} />
                    {it.label}
                </span>
            ))}
        </div>
    )
}

// Liste avec barres horizontales (pages, sources, appareils…).
function HList({
    items,
    fmt = (n: number) => num(n),
    onClick,
    max: maxItems = 8,
    labelMono,
}: {
    items: { label: string; count: number; sub?: React.ReactNode }[]
    fmt?: (n: number) => string
    onClick?: (label: string) => void
    max?: number
    labelMono?: boolean
}) {
    const list = items.slice(0, maxItems)
    const max = Math.max(1, ...list.map((i) => i.count))
    if (!list.length) return <Empty>Pas encore de données</Empty>
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
            {list.map((it) => (
                <HRow key={it.label} it={it} pct={(it.count / max) * 100} fmt={fmt} onClick={onClick} mono={labelMono} />
            ))}
        </div>
    )
}

function HRow({
    it,
    pct: p,
    fmt,
    onClick,
    mono,
}: {
    it: { label: string; count: number; sub?: React.ReactNode }
    pct: number
    fmt: (n: number) => string
    onClick?: (label: string) => void
    mono?: boolean
}) {
    const [h, setH] = React.useState(false)
    return (
        <div
            onClick={onClick ? () => onClick(it.label) : undefined}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                position: "relative",
                display: "flex",
                alignItems: "center",
                gap: 10,
                height: 30,
                padding: "0 8px",
                borderRadius: 8,
                cursor: onClick ? "pointer" : "default",
                background: h && onClick ? C.hover : "transparent",
            }}
        >
            <div
                style={{
                    position: "absolute",
                    left: 0,
                    top: 3,
                    bottom: 3,
                    width: `${Math.max(1.5, p)}%`,
                    background: C.accentSoft,
                    borderRadius: 6,
                }}
            />
            <span
                style={{
                    position: "relative",
                    flex: 1,
                    minWidth: 0,
                    fontSize: mono ? 12 : 12.5,
                    fontFamily: mono ? MONO : FONT,
                    color: C.ink,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                }}
            >
                {it.label}
            </span>
            {it.sub && <span style={{ position: "relative", fontSize: 11, color: C.ink3 }}>{it.sub}</span>}
            <span style={{ position: "relative", fontSize: 12.5, fontWeight: 600, color: C.ink, fontVariantNumeric: "tabular-nums" }}>
                {fmt(it.count)}
            </span>
        </div>
    )
}

// Jauge avec repère (seuils URSSAF, crédits…).
function Gauge({
    value,
    max,
    marker,
    label,
    right,
}: {
    value: number
    max: number
    marker?: number
    label: React.ReactNode
    right: React.ReactNode
}) {
    const ratio = max > 0 ? value / max : 0
    const color = ratio >= 1 ? C.bad : ratio >= 0.8 ? C.warn : SERIES.a
    return (
        <div style={{ padding: "6px 0" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 12, fontSize: 12, marginBottom: 6 }}>
                <span style={{ color: C.ink2 }}>{label}</span>
                <span style={{ color: C.ink, fontWeight: 600, fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{right}</span>
            </div>
            <div style={{ position: "relative", height: 8, borderRadius: 4, background: C.bg }}>
                <div style={{ width: `${Math.min(100, ratio * 100)}%`, height: "100%", background: color, borderRadius: 4, minWidth: value ? 4 : 0 }} />
                {marker != null && max > 0 && marker > value && (
                    <div
                        title="Projection fin d'année"
                        style={{
                            position: "absolute",
                            top: -3,
                            bottom: -3,
                            left: `${Math.min(100, (marker / max) * 100)}%`,
                            width: 2,
                            background: C.ink3,
                            borderRadius: 1,
                        }}
                    />
                )}
            </div>
        </div>
    )
}

function Segmented<T extends string | number>({
    value,
    options,
    onChange,
}: {
    value: T
    options: { v: T; label: string }[]
    onChange: (v: T) => void
}) {
    return (
        <div style={{ display: "inline-flex", background: C.card, borderRadius: 10, padding: 3, gap: 2 }}>
            {options.map((o) => (
                <button
                    key={String(o.v)}
                    onClick={() => onChange(o.v)}
                    style={{
                        height: 28,
                        padding: "0 11px",
                        borderRadius: 8,
                        border: "none",
                        background: value === o.v ? C.bg : "transparent",
                        boxShadow: value === o.v ? "0 1px 2px rgba(15,23,42,0.08)" : "none",
                        color: value === o.v ? C.ink : C.ink2,
                        fontFamily: FONT,
                        fontSize: 12.5,
                        fontWeight: value === o.v ? 600 : 500,
                        cursor: "pointer",
                        whiteSpace: "nowrap",
                    }}
                >
                    {o.label}
                </button>
            ))}
        </div>
    )
}

function Grid({ cols, children, gap = 16, tpl }: { cols: number; children: React.ReactNode; gap?: number; tpl?: string }) {
    return (
        <div style={{ display: "grid", gridTemplateColumns: tpl || `repeat(${cols}, minmax(0, 1fr))`, gap }}>{children}</div>
    )
}

function copyText(t: string) {
    try {
        navigator.clipboard.writeText(t)
    } catch {}
}

function deployTone(status?: string): Tone {
    if (!status) return "neutral"
    if (status === "live") return "ok"
    if (/fail|canceled/.test(status)) return "bad"
    if (status === "deactivated") return "neutral"
    return "accent"
}
const DEPLOY_LABEL: Record<string, string> = {
    live: "En ligne",
    build_failed: "Build échoué",
    update_failed: "Échec",
    pre_deploy_failed: "Pré-déploiement échoué",
    canceled: "Annulé",
    deactivated: "Remplacé",
    build_in_progress: "Build…",
    update_in_progress: "Mise à jour…",
    pre_deploy_in_progress: "Pré-déploiement…",
    created: "En file",
}

// ═══════════════════════════════════════════════════════════
// HUB
// ═══════════════════════════════════════════════════════════

interface Alert {
    tone: "bad" | "warn" | "accent"
    title: string
    sub?: string
    go?: string
    href?: string
}

export function GestionHub({ go, cols = 3 }: { go: GoFn; cols?: number }) {
    const stripe = useLoad("/admin/gestion/stripe")
    const brevo = useLoad("/admin/gestion/brevo")
    const render = useLoad("/admin/gestion/render")
    const sites = useLoad("/admin/gestion/sites")
    const apiH = useLoad("/admin/gestion/api")
    const vis = useLoad("/admin/gestion/visites?days=30")
    const urssaf = useLoad("/admin/gestion/urssaf")

    const s = stripe.data
    const b = brevo.data
    const r = render.data
    const st = sites.data
    const a = apiH.data
    const v = vis.data
    const u = urssaf.data

    // ── À surveiller ──
    const alerts: Alert[] = []
    if (s?.configured) {
        if (s.disputes?.length) alerts.push({ tone: "bad", title: `${s.disputes.length} litige(s) Stripe à traiter`, sub: s.disputes[0].due_by ? `Réponse attendue ${since(s.disputes[0].due_by)}` : undefined, href: "https://dashboard.stripe.com/disputes" })
        if (s.unpaid_invoices?.count) alerts.push({ tone: "warn", title: `${s.unpaid_invoices.count} facture(s) impayée(s)`, sub: euros(s.unpaid_invoices.amount), href: "https://dashboard.stripe.com/invoices?status=open" })
        if (s.subscriptions?.past_due) alerts.push({ tone: "warn", title: `${s.subscriptions.past_due} abonnement(s) en retard de paiement`, href: "https://dashboard.stripe.com/subscriptions?status=past_due" })
        if (s.failed_30d) alerts.push({ tone: "warn", title: `${s.failed_30d} paiement(s) échoué(s) sur 30 jours`, href: "https://dashboard.stripe.com/payments?status[0]=failed" })
        if (s.live === false) alerts.push({ tone: "accent", title: "Stripe est en mode test", sub: "La clé configurée n'est pas une clé live" })
    }
    if (b?.configured) {
        const t = b.transac
        if (t?.bounce_rate != null && t.bounce_rate > 5) alerts.push({ tone: "warn", title: `Taux de rebond Brevo à ${pct(t.bounce_rate)}`, sub: "Au-delà de 5 %, la délivrabilité baisse" })
        if (t?.spam) alerts.push({ tone: "warn", title: `${t.spam} signalement(s) spam sur 30 jours` })
        for (const d of b.domains || []) if (!d.authenticated) alerts.push({ tone: "bad", title: `Domaine ${d.name} non authentifié chez Brevo`, sub: "Les emails risquent d'arriver en spam", href: "https://app.brevo.com/senders/domain/list" })
        for (const p of b.account?.plans || []) if (p.credits_type === "sendLimit" && p.credits != null && p.credits < 300) alerts.push({ tone: "warn", title: `Plus que ${num(p.credits)} crédits d'envoi Brevo` })
    }
    for (const svc of r?.services || []) {
        const last = svc.deploys?.[0]
        if (last && /fail/.test(last.status)) alerts.push({ tone: "bad", title: `Déploiement échoué : ${svc.name}`, sub: last.message, href: svc.dashboard })
        if (svc.suspended) alerts.push({ tone: "warn", title: `Service Render suspendu : ${svc.name}` })
    }
    for (const x of st?.sites || []) {
        if (!x.ok) alerts.push({ tone: "bad", title: `${x.name} ne répond pas`, sub: x.status ? `HTTP ${x.status}` : x.error || "Hors ligne", href: x.url })
        else if (x.ssl_days != null && x.ssl_days < 15) alerts.push({ tone: "warn", title: `Certificat SSL de ${x.host} expire dans ${x.ssl_days} j` })
    }
    if (u) {
        const late = (u.periods || []).concat(u.previous_last ? [u.previous_last] : []).filter((p: any) => p.status === "en_retard")
        for (const p of late) alerts.push({ tone: "bad", title: `Déclaration URSSAF ${p.label} en retard`, go: "urssaf" })
        const nd = u.next_due
        if (nd && nd.status === "a_declarer" && nd.days_left <= 15) alerts.push({ tone: "warn", title: `Déclarer ${nd.label} avant le ${dayLabel(nd.due, { day: "numeric", month: "long" })}`, sub: `${euros(nd.ca)} de CA · J-${nd.days_left}`, go: "urssaf" })
    }
    if (a) {
        const missing = (a.env || []).filter((e: any) => !e.ok)
        if (missing.length) alerts.push({ tone: "accent", title: `${missing.length} variable(s) non configurée(s)`, sub: missing.map((e: any) => e.label).join(", ") })
        const cp = a.cloudinary?.credits_percent
        if (cp != null && cp >= 80) alerts.push({ tone: "warn", title: `Cloudinary : ${pct(cp, 0)} des crédits utilisés` })
    }
    if (v && v.tracking_total === 0) alerts.push({ tone: "accent", title: "Pixel de visites pas encore installé", sub: "Colle le script dans Framer → Custom Code", go: "visites" })
    alerts.sort((x, y) => ["bad", "warn", "accent"].indexOf(x.tone) - ["bad", "warn", "accent"].indexOf(y.tone))

    // ── Chiffres clés ──
    const vsum = v?.summary
    const sitesOk = (st?.sites || []).filter((x: any) => x.ok).length
    const sitesTotal = (st?.sites || []).length
    const nd = u?.next_due

    const statCols = cols >= 3 ? 6 : cols === 2 ? 3 : 2
    const grid2 = cols >= 3 ? "minmax(0, 1.6fr) minmax(0, 1fr)" : "minmax(0, 1fr)"
    const g3 = cols >= 3 ? 3 : cols === 2 ? 2 : 1

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <Grid cols={statCols} gap={12}>
                <Stat
                    label="Visiteurs (30 j)"
                    value={num(vsum?.visitors)}
                    sub={vsum ? <><Trend value={trend(vsum.visitors, v.previous?.visitors)} /> {num(vsum.views)} pages vues</> : "—"}
                    onClick={() => go("visites")}
                    loading={vis.loading && !v}
                />
                <Stat
                    label="Encaissé ce mois"
                    value={s?.configured ? euros(s.revenue_month) : "—"}
                    sub={s?.revenue_30d ? `${euros(s.revenue_30d.net)} net sur 30 j` : s?.configured === false ? "Stripe non configuré" : "—"}
                    loading={stripe.loading && !s}
                />
                <Stat
                    label="Revenu récurrent (MRR)"
                    value={s?.subscriptions ? euros(s.subscriptions.mrr) : "—"}
                    sub={s?.subscriptions ? `${num(s.subscriptions.active)} abonnés actifs` : "—"}
                    loading={stripe.loading && !s}
                />
                <Stat
                    label="Emails délivrés (30 j)"
                    value={num(b?.transac?.delivered)}
                    sub={b?.transac ? `${pct(b.transac.open_rate)} d'ouverture` : b?.configured === false ? "Brevo non configuré" : "—"}
                    tone={b?.transac?.bounce_rate > 5 ? "warn" : undefined}
                    loading={brevo.loading && !b}
                />
                <Stat
                    label="Prochaine déclaration"
                    value={nd ? (nd.days_left < 0 ? "En retard" : `J-${nd.days_left}`) : "—"}
                    tone={nd ? (nd.status === "en_retard" ? "bad" : nd.status === "a_declarer" && nd.days_left <= 10 ? "warn" : undefined) : undefined}
                    sub={nd ? `${nd.label} · ${euros(nd.ca)}` : "—"}
                    onClick={() => go("urssaf")}
                    loading={urssaf.loading && !u}
                />
                <Stat
                    label="Sites en ligne"
                    value={st ? `${sitesOk}/${sitesTotal}` : "—"}
                    tone={st ? (sitesOk < sitesTotal ? "bad" : "ok") : undefined}
                    sub={st ? `vérifié ${since(st.checked_at)}` : "—"}
                    loading={sites.loading && !st}
                />
            </Grid>

            <Grid cols={1} tpl={grid2}>
                <VisitesCard load={vis} go={go} />
                <Card title="À surveiller" action={alerts.length ? <Pill tone={alerts[0].tone === "bad" ? "bad" : "warn"}>{alerts.length}</Pill> : null}>
                    {alerts.length === 0 ? (
                        [stripe, brevo, render, sites, apiH, urssaf].some((l) => l.loading) ? (
                            <Skeleton h={120} w="100%" />
                        ) : (
                            <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "14px 0", color: C.ok, fontSize: 13 }}>
                                <Icon name="check" color={C.ok} /> Rien à signaler
                            </div>
                        )
                    ) : (
                        <div style={{ maxHeight: 330, overflowY: "auto", margin: "0 -4px", padding: "0 4px" }}>
                            {alerts.map((al, i) => (
                                <Row
                                    key={i}
                                    left={
                                        <span
                                            style={{
                                                width: 30,
                                                height: 30,
                                                borderRadius: 9,
                                                background: al.tone === "bad" ? C.badSoft : al.tone === "warn" ? C.warnSoft : C.accentSoft,
                                                display: "inline-flex",
                                                alignItems: "center",
                                                justifyContent: "center",
                                                flexShrink: 0,
                                            }}
                                        >
                                            <Icon name={al.tone === "accent" ? "info" : "alert"} size={14} color={al.tone === "bad" ? C.bad : al.tone === "warn" ? C.warn : C.accent} />
                                        </span>
                                    }
                                    title={al.title}
                                    sub={al.sub}
                                    right={al.href ? <Icon name="ext" size={13} color={C.ink3} /> : al.go ? <Icon name="chevron" size={13} color={C.ink3} /> : null}
                                    onClick={al.go ? () => go(al.go) : al.href ? () => window.open(al.href, "_blank", "noopener") : undefined}
                                />
                            ))}
                        </div>
                    )}
                </Card>
            </Grid>

            <Grid cols={g3}>
                <StripeCard load={stripe} />
                <BrevoCard load={brevo} go={go} />
                <UrssafCard load={urssaf} go={go} />
            </Grid>

            <Grid cols={g3}>
                <RenderCard load={render} />
                <SitesCard load={sites} />
                <ConsoleCard load={apiH} />
            </Grid>

            <QuickLinks cols={cols} />
        </div>
    )
}

// ── Carte Visites ──

function VisitesCard({ load, go }: { load: Load<any>; go: GoFn }) {
    const v = load.data
    return (
        <Card
            title="Visites du site"
            sub={v ? `Pixel interne · 30 derniers jours` : undefined}
            action={
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    {v?.live?.visitors ? (
                        <Pill tone="ok">
                            <Icon name="dot" size={10} /> {v.live.visitors} en ce moment
                        </Pill>
                    ) : null}
                    <LinkBtn onClick={() => go("visites")}>Détail</LinkBtn>
                </div>
            }
        >
            {!v ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={180} w="100%" />
            ) : v.tracking_total === 0 ? (
                <PixelInstall compact />
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                    <div style={{ display: "flex", gap: 28, flexWrap: "wrap" }}>
                        <Big value={num(v.summary.visitors)} label="visiteurs" />
                        <Big value={num(v.summary.views)} label="pages vues" />
                        <Big value={dur(v.summary.avg_duration_s)} label="durée moyenne" />
                        <Big value={pct(v.summary.bounce_rate, 0)} label="rebond" />
                    </div>
                    <Bars
                        height={130}
                        points={v.series.map((d: any) => ({ label: dayLabel(d.date), a: d.views, b: d.visitors }))}
                        tip={(i) => (
                            <>
                                {dayLabel(v.series[i].date, { weekday: "short", day: "numeric", month: "short" })} · <b>{v.series[i].views}</b> vues ·{" "}
                                <b>{v.series[i].visitors}</b> visiteurs
                            </>
                        )}
                    />
                    <Legend items={[{ color: SERIES.aSoft, label: "Pages vues" }, { color: SERIES.a, label: "Visiteurs" }]} />
                    <div>
                        <div style={{ fontSize: 11.5, color: C.ink3, fontWeight: 600, margin: "4px 0 4px", textTransform: "uppercase", letterSpacing: 0.5 }}>
                            Pages les plus vues
                        </div>
                        <HList
                            items={v.pages.map((p: any) => ({ label: p.path, count: p.views }))}
                            max={5}
                            labelMono
                            onClick={() => go("visites")}
                        />
                    </div>
                </div>
            )}
        </Card>
    )
}

// ── Carte Stripe ──

function StripeCard({ load }: { load: Load<any> }) {
    const s = load.data
    return (
        <Card logo="stripe" title="Stripe" sub={s?.configured ? (s.live ? "Compte live" : "Mode test") : undefined} action={<LinkBtn href="https://dashboard.stripe.com">Ouvrir</LinkBtn>}>
            {!s ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={200} w="100%" />
            ) : !s.configured ? (
                <NotConfigured env="STRIPE_SECRET_KEY" what="les paiements" />
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
                        <Big value={euros(s.balance?.available)} label="disponible" />
                        <Big value={euros(s.balance?.pending)} label="en attente" />
                        <Big value={euros(s.subscriptions?.mrr)} label="MRR" />
                    </div>
                    {s.revenue_30d && (
                        <Bars
                            height={70}
                            points={s.revenue_30d.series.map((d: any) => ({ label: dayLabel(d.date), a: Math.max(0, d.gross) }))}
                            tip={(i) => (
                                <>
                                    {dayLabel(s.revenue_30d.series[i].date, { weekday: "short", day: "numeric", month: "short" })} ·{" "}
                                    <b>{euros(s.revenue_30d.series[i].gross)}</b>
                                </>
                            )}
                            color={SERIES.c}
                        />
                    )}
                    <div>
                        <KV k="Encaissé sur 30 j (brut)" v={euros(s.revenue_30d?.gross)} />
                        <KV k="Frais Stripe" v={euros(s.revenue_30d?.fees, true)} />
                        <KV k="Remboursé" v={euros(s.revenue_30d?.refunds)} />
                        <KV
                            k="Abonnements : nouveaux / résiliés (30 j)"
                            v={s.subscriptions ? `+${s.subscriptions.new_30d} / −${s.subscriptions.canceled_30d}` : "—"}
                        />
                        <KV k="Paiements échoués (30 j)" v={num(s.failed_30d)} tone={s.failed_30d ? "warn" : undefined} />
                        {s.payouts?.[0] && (
                            <KV
                                k={s.payouts[0].status === "paid" ? "Dernier virement" : "Prochain virement"}
                                v={`${euros(s.payouts[0].amount)} · ${s.payouts[0].arrival ? new Date(s.payouts[0].arrival).toLocaleDateString("fr-FR", { day: "numeric", month: "short" }) : ""}`}
                            />
                        )}
                    </div>
                    {s.subscriptions?.by_plan?.length ? (
                        <div>
                            <SubTitle>Revenu récurrent par offre</SubTitle>
                            <HList items={s.subscriptions.by_plan.map((p: any) => ({ label: p.label, count: p.mrr, sub: `${p.count} abo.` }))} fmt={(n) => euros(n)} max={5} />
                        </div>
                    ) : null}
                    {s.recent?.length ? (
                        <div>
                            <SubTitle>Derniers paiements</SubTitle>
                            {s.recent.slice(0, 5).map((c: any) => (
                                <Row
                                    key={c.id}
                                    left={<Dot tone={c.status === "succeeded" ? (c.refunded ? "warn" : "ok") : c.status === "failed" ? "bad" : "neutral"} />}
                                    title={c.name || c.email || c.description || c.id}
                                    sub={c.failure ? `${c.failure} · ${since(c.created)}` : since(c.created)}
                                    right={<span style={{ fontSize: 12.5, fontWeight: 600, fontVariantNumeric: "tabular-nums", color: c.status === "failed" ? C.bad : C.ink }}>{euros(c.amount)}</span>}
                                    onClick={() => window.open(`https://dashboard.stripe.com/payments/${c.id}`, "_blank", "noopener")}
                                />
                            ))}
                        </div>
                    ) : null}
                    {s.errors?.length ? <ErrorLine>{s.errors.join(" · ")}</ErrorLine> : null}
                </div>
            )}
        </Card>
    )
}

function SubTitle({ children }: { children: React.ReactNode }) {
    return (
        <div style={{ fontSize: 11, color: C.ink3, fontWeight: 600, margin: "4px 0 4px", textTransform: "uppercase", letterSpacing: 0.5 }}>{children}</div>
    )
}

// ── Carte Brevo ──

const BREVO_PLAN: Record<string, string> = {
    free: "Gratuit",
    payAsYouGo: "Crédits",
    subscription: "Abonnement",
    sms: "SMS",
    reseller: "Revendeur",
}

function BrevoCard({ load, go }: { load: Load<any>; go: GoFn }) {
    const b = load.data
    const t = b?.transac
    return (
        <Card
            logo="brevo"
            title="Brevo"
            sub={b?.account?.company || b?.account?.email || undefined}
            action={
                <div style={{ display: "flex", gap: 2 }}>
                    <LinkBtn onClick={() => go("mails")}>Mails</LinkBtn>
                    <LinkBtn href="https://app.brevo.com">Ouvrir</LinkBtn>
                </div>
            }
        >
            {!b ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={200} w="100%" />
            ) : !b.configured ? (
                <NotConfigured env="BREVO_API_KEY" what="les emails" />
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
                        <Big value={num(t?.requests)} label="envoyés (30 j)" />
                        <Big value={pct(t?.delivery_rate)} label="délivrés" />
                        <Big value={num(b.contacts)} label="contacts" />
                    </div>
                    {b.daily?.length ? (
                        <Bars
                            height={70}
                            points={b.daily.map((d: any) => ({ label: dayLabel(d.date), a: d.requests, b: d.opens }))}
                            tip={(i) => (
                                <>
                                    {dayLabel(b.daily[i].date, { weekday: "short", day: "numeric", month: "short" })} · <b>{b.daily[i].requests}</b> envoyés ·{" "}
                                    <b>{b.daily[i].opens}</b> ouverts
                                </>
                            )}
                        />
                    ) : null}
                    <div>
                        <KV k="Taux d'ouverture" v={pct(t?.open_rate)} />
                        <KV k="Taux de clic" v={pct(t?.click_rate)} />
                        <KV k="Rebonds" v={t ? `${num(t.bounces)} · ${pct(t.bounce_rate)}` : "—"} tone={t?.bounce_rate > 5 ? "warn" : undefined} />
                        <KV k="Signalements spam" v={num(t?.spam)} tone={t?.spam ? "warn" : undefined} />
                        <KV k="Désinscriptions" v={num(t?.unsubscribed)} />
                        {(b.account?.plans || []).map((p: any, i: number) => (
                            <KV
                                key={i}
                                k={`Formule ${BREVO_PLAN[p.type] || p.type}${p.credits_type === "sendLimit" ? " · crédits restants" : ""}`}
                                v={p.credits != null ? num(p.credits) : "—"}
                            />
                        ))}
                    </div>
                    {b.domains?.length ? (
                        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                            {b.domains.map((d: any) => (
                                <Pill key={d.name} tone={d.authenticated ? "ok" : "bad"}>
                                    {d.authenticated ? <Icon name="check" size={11} /> : <Icon name="alert" size={11} />} {d.name}
                                </Pill>
                            ))}
                        </div>
                    ) : null}
                    {b.campaigns?.length ? (
                        <div>
                            <SubTitle>Dernières campagnes</SubTitle>
                            {b.campaigns.slice(0, 3).map((c: any) => (
                                <Row
                                    key={c.id}
                                    title={c.name || c.subject}
                                    sub={`${num(c.sent)} envois · ${c.sent_at ? since(c.sent_at) : ""}`}
                                    right={<Pill tone="accent">{pct(c.open_rate, 0)} ouv.</Pill>}
                                    onClick={() => window.open(`https://app.brevo.com/camp/report/email/${c.id}`, "_blank", "noopener")}
                                />
                            ))}
                        </div>
                    ) : null}
                    {b.errors?.length ? <ErrorLine>{b.errors.join(" · ")}</ErrorLine> : null}
                </div>
            )}
        </Card>
    )
}

// ── Carte URSSAF ──

const URSSAF_STATUS: Record<string, { label: string; tone: Tone }> = {
    declare: { label: "Déclarée", tone: "ok" },
    en_retard: { label: "En retard", tone: "bad" },
    a_declarer: { label: "À déclarer", tone: "warn" },
    en_cours: { label: "En cours", tone: "accent" },
    a_venir: { label: "À venir", tone: "neutral" },
    hors_suivi: { label: "Avant le suivi", tone: "neutral" },
}

function UrssafCard({ load, go }: { load: Load<any>; go: GoFn }) {
    const u = load.data
    const cfg = u?.config
    const current = (u?.periods || []).find((p: any) => p.status === "en_cours")
    const nd = u?.next_due
    return (
        <Card logo="urssaf" title="Déclarations URSSAF" sub={cfg ? `${cfg.periodicite === "mensuelle" ? "Mensuelle" : "Trimestrielle"} · ${pct(u.taux_total, 2)} de cotisations` : undefined} action={<LinkBtn onClick={() => go("urssaf")}>Gérer</LinkBtn>}>
            {!u ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={200} w="100%" />
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {nd && (
                        <div
                            style={{
                                background: C.bg,
                                borderRadius: 12,
                                padding: "12px 14px",
                                display: "flex",
                                alignItems: "center",
                                gap: 12,
                            }}
                        >
                            <div style={{ flex: 1, minWidth: 0 }}>
                                <div style={{ fontSize: 11.5, color: C.ink3 }}>Prochaine déclaration</div>
                                <div style={{ fontSize: 15, fontWeight: 650, color: C.ink, marginTop: 2 }}>{nd.label}</div>
                                <div style={{ fontSize: 12, color: C.ink2, marginTop: 2 }}>
                                    avant le {dayLabel(nd.due, { day: "numeric", month: "long", year: "numeric" })}
                                </div>
                            </div>
                            <div style={{ textAlign: "right" }}>
                                <Pill tone={URSSAF_STATUS[nd.status]?.tone || "neutral"}>
                                    {nd.days_left < 0 ? "En retard" : `J-${nd.days_left}`}
                                </Pill>
                                <div style={{ fontSize: 15, fontWeight: 650, marginTop: 6, fontVariantNumeric: "tabular-nums" }}>{euros(nd.ca)}</div>
                                <div style={{ fontSize: 11, color: C.ink3 }}>≈ {euros(nd.cotisations)} à payer</div>
                            </div>
                        </div>
                    )}
                    <div>
                        <KV k={`CA encaissé ${u.year}`} v={euros(u.ca_year)} />
                        {current && current.key !== nd?.key && <KV k={`Période en cours (${current.label})`} v={euros(current.ca)} />}
                        <KV k="Cotisations estimées sur l'année" v={euros(u.cotisations_year)} />
                        <KV k="Projection fin d'année" v={euros(u.projection_year)} />
                        {u.pending > 0 && <KV k="Périodes à déclarer" v={u.pending} tone="warn" />}
                    </div>
                    <div>
                        <SubTitle>Périodes {u.year}</SubTitle>
                        {u.periods.map((p: any) => {
                            const stt = URSSAF_STATUS[p.status] || { label: p.status, tone: "neutral" as Tone }
                            return (
                                <Row
                                    key={p.key}
                                    title={p.label}
                                    sub={`avant le ${dayLabel(p.due, { day: "numeric", month: "short", year: "numeric" })}`}
                                    right={
                                        <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
                                            <span style={{ fontSize: 12.5, fontWeight: 600, fontVariantNumeric: "tabular-nums", color: p.status === "a_venir" ? C.ink3 : C.ink }}>
                                                {p.status === "a_venir" ? "—" : euros(p.ca)}
                                            </span>
                                            <Pill tone={stt.tone}>{stt.label}</Pill>
                                        </span>
                                    }
                                    onClick={() => go("urssaf")}
                                />
                            )
                        })}
                    </div>
                    {cfg && (
                        <div>
                            <Gauge label="Seuil de franchise TVA" value={u.ca_year} max={cfg.seuil_tva} marker={u.projection_year} right={`${pct(cfg.seuil_tva ? (u.ca_year / cfg.seuil_tva) * 100 : null, 0)}`} />
                            <Gauge label="Plafond micro-entreprise" value={u.ca_year} max={cfg.plafond_ca} marker={u.projection_year} right={`${pct(cfg.plafond_ca ? (u.ca_year / cfg.plafond_ca) * 100 : null, 0)}`} />
                        </div>
                    )}
                    {u.stripe_error && <ErrorLine>Stripe : {u.stripe_error}</ErrorLine>}
                </div>
            )}
        </Card>
    )
}

// ── Carte Render ──

function RenderCard({ load }: { load: Load<any> }) {
    const r = load.data
    const [busy, setBusy] = React.useState<string | null>(null)
    const [msg, setMsg] = React.useState<string | null>(null)

    async function deploy(svc: any) {
        if (!window.confirm(`Redéployer « ${svc.name} » sur Render ?\nLe service redémarre avec le dernier commit de ${svc.branch || "sa branche"}.`)) return
        setBusy(svc.id)
        setMsg(null)
        try {
            await api(`/admin/gestion/render/${svc.id}/deploy`, "POST", {})
            setMsg(`Déploiement de ${svc.name} lancé.`)
            setTimeout(() => load.reload(true), 1500)
        } catch (e: any) {
            setMsg(String(e.message || e))
        } finally {
            setBusy(null)
        }
    }

    return (
        <Card logo="render" title="Render" sub={r?.current?.commit ? `API en ligne : ${String(r.current.commit).slice(0, 7)}` : undefined} action={<LinkBtn href="https://dashboard.render.com">Ouvrir</LinkBtn>}>
            {!r ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={180} w="100%" />
            ) : !r.configured ? (
                <>
                    <NotConfigured env="RENDER_API_KEY" what="les services et déploiements (Account Settings → API Keys)" />
                    {r.current?.service && <KV k="Service actuel" v={r.current.service} />}
                </>
            ) : r.services.length === 0 ? (
                <Empty>Aucun service</Empty>
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 2 }}>
                    {r.services.map((svc: any) => {
                        const last = svc.deploys?.[0]
                        const tone = svc.suspended ? "warn" : deployTone(last?.status)
                        return (
                            <div key={svc.id} style={{ padding: "8px 0" }}>
                                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                                    <Dot tone={tone} />
                                    <a
                                        href={svc.dashboard || "https://dashboard.render.com"}
                                        target="_blank"
                                        rel="noreferrer"
                                        style={{ flex: 1, minWidth: 0, fontSize: 13, fontWeight: 600, color: C.ink, textDecoration: "none", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}
                                    >
                                        {svc.name}
                                    </a>
                                    <Pill tone={tone}>{svc.suspended ? "Suspendu" : DEPLOY_LABEL[last?.status] || last?.status || "—"}</Pill>
                                    {svc.type === "web_service" || svc.type === "background_worker" ? (
                                        <Btn small onClick={() => deploy(svc)} disabled={busy === svc.id} title="Redéployer le dernier commit">
                                            <Icon name="rocket" size={12} /> {busy === svc.id ? "…" : "Déployer"}
                                        </Btn>
                                    ) : null}
                                </div>
                                {last && (
                                    <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 3, paddingLeft: 18, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                                        <span style={{ fontFamily: MONO }}>{last.commit}</span> {last.message} · {since(last.finished_at || last.created_at)}
                                    </div>
                                )}
                            </div>
                        )
                    })}
                    {msg && <div style={{ fontSize: 12, color: C.ink2, paddingTop: 6 }}>{msg}</div>}
                    {r.errors?.length ? <ErrorLine>{r.errors.join(" · ")}</ErrorLine> : null}
                </div>
            )}
        </Card>
    )
}

// ── Carte Sites (Framer) ──

function SitesCard({ load }: { load: Load<any> }) {
    const st = load.data
    return (
        <Card
            logo="framer"
            title="Site & Framer"
            sub={st ? `Disponibilité et certificats · ${since(st.checked_at)}` : undefined}
            action={
                <div style={{ display: "flex", gap: 2 }}>
                    <button
                        onClick={() => load.reload(true)}
                        aria-label="Vérifier maintenant"
                        title="Vérifier maintenant"
                        style={{ border: "none", background: "transparent", cursor: "pointer", padding: 4, borderRadius: 6, color: C.ink3, display: "inline-flex" }}
                    >
                        <span style={{ display: "inline-flex", animation: load.loading ? "nvspin 0.9s linear infinite" : "none" }}>
                            <Icon name="refresh" size={13} />
                        </span>
                    </button>
                    <LinkBtn href="https://framer.com/projects">Framer</LinkBtn>
                </div>
            }
        >
            {!st ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={180} w="100%" />
            ) : (
                <div>
                    {st.sites.map((x: any) => {
                        const tone: Tone = !x.ok ? "bad" : x.ms > 2500 ? "warn" : "ok"
                        return (
                            <Row
                                key={x.url}
                                left={<Dot tone={tone} />}
                                title={x.name}
                                sub={
                                    <>
                                        {x.host}
                                        {x.server === "Framer" ? " · Framer" : ""}
                                        {x.ssl_days != null ? ` · SSL ${x.ssl_days} j` : ""}
                                    </>
                                }
                                right={
                                    <span style={{ fontSize: 12, fontWeight: 600, fontVariantNumeric: "tabular-nums", color: tone === "bad" ? C.bad : tone === "warn" ? C.warn : C.ink2 }}>
                                        {x.ok ? `${num(x.ms)} ms` : x.status ? `HTTP ${x.status}` : "Hors ligne"}
                                    </span>
                                }
                                onClick={() => window.open(x.url, "_blank", "noopener")}
                            />
                        )
                    })}
                    <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 8, lineHeight: 1.45 }}>
                        Une API Render endormie répond en 30 s au réveil : un temps élevé juste après une période calme est normal.
                    </div>
                </div>
            )}
        </Card>
    )
}

// ── Carte Console / API ──

function ConsoleCard({ load }: { load: Load<any> }) {
    const a = load.data
    return (
        <Card logo="navire" title="Console & API" sub={a ? `v${a.version}${a.commit ? ` · ${a.commit}` : ""} · Python ${a.python}` : undefined}>
            {!a ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={180} w="100%" />
            ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    <div style={{ display: "flex", gap: 24, flexWrap: "wrap" }}>
                        <Big value={uptime(a.uptime_s)} label="depuis le démarrage" />
                        <Big value={`${dec(a.db.ms)} ms`} label={`${a.db.engine}${a.db.ok ? "" : " · erreur"}`} />
                        <Big value={num(a.views_today)} label="vues aujourd'hui" />
                    </div>
                    {a.jobs?.length ? (
                        <div>
                            <SubTitle>Tâches planifiées</SubTitle>
                            {a.jobs.slice(0, 5).map((j: any) => (
                                <KV key={j.id} k={<span style={{ fontFamily: MONO, fontSize: 11.5 }}>{j.name}</span>} v={<span style={{ fontWeight: 500, color: C.ink2 }}>{j.next_run ? since(j.next_run) : "en pause"}</span>} />
                            ))}
                        </div>
                    ) : null}
                    <div>
                        <SubTitle>Configuration</SubTitle>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                            {(a.env || []).map((e: any) => (
                                <Pill key={e.key} tone={e.ok ? "ok" : "warn"}>
                                    {e.ok ? <Icon name="check" size={11} /> : <Icon name="close" size={11} />} {e.label}
                                </Pill>
                            ))}
                        </div>
                    </div>
                    {a.cloudinary && !a.cloudinary.error && (
                        <div>
                            <Gauge
                                label={`Cloudinary${a.cloudinary.plan ? ` (${a.cloudinary.plan})` : ""} · ${bytes(a.cloudinary.storage_bytes)} stockés`}
                                value={a.cloudinary.credits_used || 0}
                                max={a.cloudinary.credits_limit || 0}
                                right={a.cloudinary.credits_limit ? `${num(Math.round(a.cloudinary.credits_used * 10) / 10)} / ${num(a.cloudinary.credits_limit)} crédits` : "—"}
                            />
                        </div>
                    )}
                </div>
            )}
        </Card>
    )
}

// ── Liens rapides ──

const LINKS: { group: string; items: { label: string; href: string; sub: string; brand: Brand }[] }[] = [
    {
        group: "Paiements",
        items: [
            { label: "Stripe", href: "https://dashboard.stripe.com", sub: "Paiements, abonnements", brand: "stripe" },
            { label: "Stripe · virements", href: "https://dashboard.stripe.com/payouts", sub: "Versements sur le compte", brand: "stripe" },
        ],
    },
    {
        group: "Emails",
        items: [
            { label: "Brevo", href: "https://app.brevo.com", sub: "Campagnes, contacts", brand: "brevo" },
            { label: "Brevo · transactionnel", href: "https://app.brevo.com/transactional/email/logs", sub: "Journal des envois", brand: "brevo" },
        ],
    },
    {
        group: "Hébergement",
        items: [
            { label: "Render", href: "https://dashboard.render.com", sub: "API, base, logs", brand: "render" },
            { label: "Framer", href: "https://framer.com/projects", sub: "Sites et CMS", brand: "framer" },
            { label: "Cloudinary", href: "https://console.cloudinary.com", sub: "Images", brand: "cloudinary" },
        ],
    },
    {
        group: "Administratif",
        items: [
            { label: "URSSAF auto-entrepreneur", href: "https://www.autoentrepreneur.urssaf.fr", sub: "Déclarer, payer", brand: "urssaf" },
            { label: "impots.gouv · espace pro", href: "https://www.impots.gouv.fr/professionnel", sub: "CFE, TVA", brand: "impots" },
            { label: "Search Console", href: "https://search.google.com/search-console", sub: "Référencement Google", brand: "google" },
        ],
    },
]

function QuickLinks({ cols }: { cols: number }) {
    const all = LINKS.flatMap((g) => g.items)
    const c = cols >= 3 ? 5 : cols === 2 ? 3 : 2
    return (
        <Card title="Liens rapides">
            <div style={{ display: "grid", gridTemplateColumns: `repeat(${c}, minmax(0, 1fr))`, gap: 8 }}>
                {all.map((l) => (
                    <QuickLink key={l.href} {...l} />
                ))}
            </div>
        </Card>
    )
}

function QuickLink({ label, href, sub, brand }: { label: string; href: string; sub: string; brand: Brand }) {
    const [h, setH] = React.useState(false)
    return (
        <a
            href={href}
            target="_blank"
            rel="noreferrer"
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "10px 12px",
                borderRadius: 11,
                background: h ? C.hover : C.bg,
                textDecoration: "none",
                minWidth: 0,
                transition: "background .12s",
            }}
        >
            <BrandLogo brand={brand} size={28} />
            <div style={{ flex: 1, minWidth: 0 }}>
                <div style={{ fontSize: 12.5, fontWeight: 600, color: C.ink, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{label}</div>
                <div style={{ fontSize: 11, color: C.ink3, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{sub}</div>
            </div>
            <Icon name="ext" size={13} color={C.ink3} />
        </a>
    )
}

// ═══════════════════════════════════════════════════════════
// VISITES
// ═══════════════════════════════════════════════════════════

const DEVICE_LABEL: Record<string, string> = { desktop: "Ordinateur", mobile: "Téléphone", tablet: "Tablette" }

function PixelInstall({ compact }: { compact?: boolean }) {
    const [copied, setCopied] = React.useState(false)
    const [noTrack, setNoTrack] = React.useState(false)
    React.useEffect(() => {
        try {
            setNoTrack(localStorage.getItem(NO_TRACK_KEY) === "1")
        } catch {}
    }, [])
    function toggle() {
        const next = !noTrack
        try {
            if (next) localStorage.setItem(NO_TRACK_KEY, "1")
            else localStorage.removeItem(NO_TRACK_KEY)
        } catch {}
        setNoTrack(next)
    }
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            <div style={{ fontSize: 12.5, color: C.ink2, lineHeight: 1.5 }}>
                {compact ? "Aucune visite enregistrée pour l'instant. " : ""}
                Colle ce script une fois dans Framer → <b>Site Settings → Custom Code → End of &lt;body&gt;</b>, puis publie. Toutes les pages sont
                mesurées, navigation Framer comprise. Sans cookie ni adresse IP stockée ; la page /console n'est jamais comptée.
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, background: C.bg, borderRadius: 10, padding: "8px 8px 8px 12px" }}>
                <code style={{ flex: 1, minWidth: 0, fontFamily: MONO, fontSize: 11.5, color: C.ink, overflowX: "auto", whiteSpace: "nowrap" }}>{PIXEL_SNIPPET}</code>
                <Btn
                    small
                    onClick={() => {
                        copyText(PIXEL_SNIPPET)
                        setCopied(true)
                        setTimeout(() => setCopied(false), 1600)
                    }}
                >
                    <Icon name={copied ? "check" : "copy"} size={12} /> {copied ? "Copié" : "Copier"}
                </Btn>
            </div>
            {!compact && (
                <label style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 12.5, color: C.ink2, cursor: "pointer" }}>
                    <input type="checkbox" checked={noTrack} onChange={toggle} />
                    Ne pas compter mes visites sur ce navigateur
                </label>
            )}
        </div>
    )
}

export function VisitesSection() {
    const ref = React.useRef<HTMLDivElement>(null)
    const width = useWidth(ref)
    const cols = width < 720 ? 1 : width < 1100 ? 2 : 3
    const [days, setDays] = React.useState(30)
    const [page, setPage] = React.useState<string | null>(null)
    const [q, setQ] = React.useState("")
    const load = useLoad(`/admin/gestion/visites?days=${days}`)
    const v = load.data

    const pages = (v?.pages || []).filter((p: any) => !q.trim() || p.path.toLowerCase().includes(q.trim().toLowerCase()))
    const prev = v?.previous

    return (
        <div ref={ref} style={{ display: "flex", flexDirection: "column", gap: 16, fontFamily: FONT, color: C.ink }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <Segmented<number>
                    value={days}
                    onChange={(d) => setDays(d)}
                    options={[
                        { v: 1, label: "Aujourd'hui" },
                        { v: 7, label: "7 jours" },
                        { v: 30, label: "30 jours" },
                        { v: 90, label: "90 jours" },
                        { v: 365, label: "12 mois" },
                    ]}
                />
                <div style={{ flex: 1 }} />
                {v?.live && (
                    <Pill tone={v.live.visitors ? "ok" : "neutral"}>
                        <Icon name="dot" size={10} /> {v.live.visitors} visiteur{v.live.visitors > 1 ? "s" : ""} en ce moment
                    </Pill>
                )}
                <Btn small onClick={() => load.reload()}>
                    <span style={{ display: "inline-flex", animation: load.loading ? "nvspin 0.9s linear infinite" : "none" }}>
                        <Icon name="refresh" size={12} />
                    </span>
                    Actualiser
                </Btn>
                <style>{`@keyframes nvspin{to{transform:rotate(360deg)}}`}</style>
            </div>

            {load.error && <ErrorLine>{load.error}</ErrorLine>}

            <Grid cols={cols >= 3 ? 6 : cols === 2 ? 3 : 2} gap={12}>
                <Stat label="Visiteurs" value={num(v?.summary.visitors)} sub={v ? <><Trend value={trend(v.summary.visitors, prev?.visitors)} /> vs période préc.</> : ""} loading={!v} />
                <Stat label="Pages vues" value={num(v?.summary.views)} sub={v ? <><Trend value={trend(v.summary.views, prev?.views)} /> vs période préc.</> : ""} loading={!v} />
                <Stat label="Sessions" value={num(v?.summary.sessions)} sub={v ? `${dec(v.summary.pages_per_session, 2)} pages / session` : ""} loading={!v} />
                <Stat label="Durée moyenne" value={dur(v?.summary.avg_duration_s)} sub={v ? <>par page · <Trend value={trend(v.summary.avg_duration_s, prev?.avg_duration_s)} /></> : ""} loading={!v} />
                <Stat label="Rebond" value={pct(v?.summary.bounce_rate, 0)} sub="sessions d'une seule page" loading={!v} />
                <Stat label="Connectés" value={pct(v?.summary.logged_rate, 0)} sub="des vues avec un compte NAVIRE" loading={!v} />
            </Grid>

            {page ? (
                <PageDetail path={page} days={days} onClose={() => setPage(null)} />
            ) : (
                <Card title="Fréquentation" action={<Legend items={[{ color: SERIES.aSoft, label: "Pages vues" }, { color: SERIES.a, label: "Visiteurs" }]} />}>
                    {!v ? (
                        <Skeleton h={180} w="100%" />
                    ) : (
                        <Bars
                            height={190}
                            points={v.series.map((d: any) => ({ label: dayLabel(d.date), a: d.views, b: d.visitors }))}
                            tip={(i) => (
                                <>
                                    {dayLabel(v.series[i].date, { weekday: "short", day: "numeric", month: "short" })} · <b>{v.series[i].views}</b> vues ·{" "}
                                    <b>{v.series[i].visitors}</b> visiteurs
                                </>
                            )}
                        />
                    )}
                </Card>
            )}

            <Grid cols={1} tpl={cols >= 3 ? "minmax(0, 1.7fr) minmax(0, 1fr)" : "minmax(0, 1fr)"}>
                <Card
                    title="Pages"
                    sub="Clique une page pour son détail"
                    action={
                        <input
                            value={q}
                            onChange={(e) => setQ(e.target.value)}
                            placeholder="Filtrer…"
                            style={{ height: 30, width: 160, borderRadius: 8, border: "none", background: C.bg, padding: "0 10px", fontSize: 12.5, fontFamily: FONT, color: C.ink, outline: "none" }}
                        />
                    }
                >
                    {!v ? <Skeleton h={220} w="100%" /> : <PagesTable pages={pages} onOpen={setPage} active={page} narrow={cols === 1} />}
                </Card>
                <div style={{ display: "flex", flexDirection: "column", gap: 16, minWidth: 0 }}>
                    <Card title="Sources" sub="Site d'où arrive le visiteur">
                        {!v ? <Skeleton h={120} w="100%" /> : <HList items={v.referrers} />}
                    </Card>
                    {v?.utm?.length ? (
                        <Card title="Campagnes" sub="utm_source ou ?ref= dans le lien">
                            <HList items={v.utm} />
                        </Card>
                    ) : null}
                    <Card title="Appareils">
                        {!v ? (
                            <Skeleton h={80} w="100%" />
                        ) : (
                            <>
                                <HList items={v.devices.map((d: any) => ({ ...d, label: DEVICE_LABEL[d.label] || d.label, sub: `${d.share} %` }))} />
                                <div style={{ height: 8 }} />
                                <SubTitle>Navigateurs</SubTitle>
                                <HList items={v.browsers.map((d: any) => ({ ...d, sub: `${d.share} %` }))} max={5} />
                                <div style={{ height: 8 }} />
                                <SubTitle>Systèmes</SubTitle>
                                <HList items={v.os.map((d: any) => ({ ...d, sub: `${d.share} %` }))} max={5} />
                            </>
                        )}
                    </Card>
                    {v?.live?.pages?.length ? (
                        <Card title="En ce moment" sub="5 dernières minutes">
                            <HList items={v.live.pages} labelMono onClick={(p) => setPage(p)} />
                        </Card>
                    ) : null}
                    <Card title="Installation du pixel">
                        <PixelInstall />
                    </Card>
                </div>
            </Grid>
        </div>
    )
}

function PagesTable({ pages, onOpen, active, narrow }: { pages: any[]; onOpen: (p: string) => void; active: string | null; narrow: boolean }) {
    if (!pages.length) return <Empty>Aucune page sur la période</Empty>
    const max = Math.max(1, ...pages.map((p) => p.views))
    const th: React.CSSProperties = { fontSize: 11, color: C.ink3, fontWeight: 600, textAlign: "right", padding: "6px 8px", whiteSpace: "nowrap" }
    const td: React.CSSProperties = { fontSize: 12.5, textAlign: "right", padding: "0 8px", fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }
    return (
        <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: "0 2px" }}>
                <thead>
                    <tr>
                        <th style={{ ...th, textAlign: "left" }}>Page</th>
                        <th style={th}>Vues</th>
                        <th style={th}>Visiteurs</th>
                        {!narrow && <th style={th}>Entrées</th>}
                        {!narrow && <th style={th}>Durée moy.</th>}
                        <th style={th}>Évol.</th>
                    </tr>
                </thead>
                <tbody>
                    {pages.map((p) => (
                        <PageRow key={p.path} p={p} max={max} td={td} onOpen={onOpen} active={active === p.path} narrow={narrow} />
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function PageRow({ p, max, td, onOpen, active, narrow }: { p: any; max: number; td: React.CSSProperties; onOpen: (p: string) => void; active: boolean; narrow: boolean }) {
    const [h, setH] = React.useState(false)
    const bg = active ? C.accentSoft : h ? C.hover : "transparent"
    return (
        <tr onClick={() => onOpen(p.path)} onMouseEnter={() => setH(true)} onMouseLeave={() => setH(false)} style={{ cursor: "pointer" }}>
            <td style={{ padding: 0, background: bg, borderRadius: "8px 0 0 8px", maxWidth: 0, width: "50%" }}>
                <div style={{ position: "relative", height: 32, display: "flex", alignItems: "center", padding: "0 8px" }}>
                    <div style={{ position: "absolute", left: 0, top: 4, bottom: 4, width: `${(p.views / max) * 100}%`, background: C.accentSoft, borderRadius: 6, opacity: active ? 0 : 1 }} />
                    <span style={{ position: "relative", fontFamily: MONO, fontSize: 12, color: C.ink, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{p.path}</span>
                </div>
            </td>
            <td style={{ ...td, background: bg, fontWeight: 600 }}>{num(p.views)}</td>
            <td style={{ ...td, background: bg }}>{num(p.visitors)}</td>
            {!narrow && <td style={{ ...td, background: bg }}>{num(p.entries)}</td>}
            {!narrow && <td style={{ ...td, background: bg }}>{dur(p.avg_duration_s)}</td>}
            <td style={{ ...td, background: bg, borderRadius: "0 8px 8px 0" }}>
                {p.trend == null ? (
                    <span style={{ color: C.ink3 }}>{p.prev_views ? "—" : "nouv."}</span>
                ) : (
                    <Trend value={Math.round(p.trend)} />
                )}
            </td>
        </tr>
    )
}

function PageDetail({ path, days, onClose }: { path: string; days: number; onClose: () => void }) {
    const load = useLoad(`/admin/gestion/visites/page?path=${encodeURIComponent(path)}&days=${days}`)
    const d = load.data
    return (
        <Card
            title={<span style={{ fontFamily: MONO, fontSize: 13 }}>{path}</span>}
            sub="Détail de la page"
            action={
                <div style={{ display: "flex", gap: 6 }}>
                    <LinkBtn href={`https://navire-ai.com${path}`}>Voir</LinkBtn>
                    <Btn small onClick={onClose}>
                        <Icon name="close" size={12} /> Fermer
                    </Btn>
                </div>
            }
        >
            {!d ? (
                load.error ? <ErrorLine>{load.error}</ErrorLine> : <Skeleton h={180} w="100%" />
            ) : (
                <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 2fr) minmax(220px, 1fr)", gap: 20 }}>
                    <div style={{ display: "flex", flexDirection: "column", gap: 14, minWidth: 0 }}>
                        <div style={{ display: "flex", gap: 28, flexWrap: "wrap" }}>
                            <Big value={<>{num(d.summary.views)} <span style={{ fontSize: 12 }}><Trend value={trend(d.summary.views, d.previous.views)} /></span></>} label="vues" />
                            <Big value={num(d.summary.visitors)} label="visiteurs" />
                            <Big value={dur(d.summary.avg_duration_s)} label="durée moyenne" />
                        </div>
                        <Bars
                            height={150}
                            points={d.series.map((x: any) => ({ label: dayLabel(x.date), a: x.views, b: x.visitors }))}
                            tip={(i) => (
                                <>
                                    {dayLabel(d.series[i].date, { weekday: "short", day: "numeric", month: "short" })} · <b>{d.series[i].views}</b> vues ·{" "}
                                    <b>{d.series[i].visitors}</b> visiteurs
                                </>
                            )}
                        />
                    </div>
                    <div style={{ minWidth: 0 }}>
                        <SubTitle>Sources</SubTitle>
                        <HList items={d.referrers} max={6} />
                        <div style={{ height: 8 }} />
                        <SubTitle>Appareils</SubTitle>
                        <HList items={d.devices.map((x: any) => ({ ...x, label: DEVICE_LABEL[x.label] || x.label }))} />
                    </div>
                </div>
            )}
        </Card>
    )
}

// ═══════════════════════════════════════════════════════════
// URSSAF
// ═══════════════════════════════════════════════════════════

export function UrssafSection() {
    const ref = React.useRef<HTMLDivElement>(null)
    const width = useWidth(ref)
    const cols = width < 720 ? 1 : width < 1100 ? 2 : 3
    const [year, setYear] = React.useState(new Date().getFullYear())
    const load = useLoad(`/admin/gestion/urssaf?year=${year}`)
    const u = load.data
    const cfg = u?.config
    const nd = u?.next_due

    async function patchPeriode(key: string, body: any) {
        await api(`/admin/gestion/urssaf/periodes/${key}`, "PUT", body)
        load.reload()
    }

    return (
        <div ref={ref} style={{ display: "flex", flexDirection: "column", gap: 16, fontFamily: FONT, color: C.ink }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <Segmented<number>
                    value={year}
                    onChange={(y) => setYear(y)}
                    options={[new Date().getFullYear() - 1, new Date().getFullYear()].map((y) => ({ v: y, label: String(y) }))}
                />
                <div style={{ flex: 1 }} />
                <Btn small onClick={() => load.reload(true)}>
                    <span style={{ display: "inline-flex", animation: load.loading ? "nvspin 0.9s linear infinite" : "none" }}>
                        <Icon name="refresh" size={12} />
                    </span>
                    Recalculer depuis Stripe
                </Btn>
                <a
                    href="https://www.autoentrepreneur.urssaf.fr"
                    target="_blank"
                    rel="noreferrer"
                    style={{
                        height: 26,
                        padding: "0 11px",
                        borderRadius: 7,
                        background: C.ink,
                        color: "#fff",
                        fontSize: 11.5,
                        fontWeight: 600,
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 6,
                        textDecoration: "none",
                    }}
                >
                    Déclarer sur l'URSSAF <Icon name="ext" size={12} color="#fff" />
                </a>
                <style>{`@keyframes nvspin{to{transform:rotate(360deg)}}`}</style>
            </div>

            {load.error && <ErrorLine>{load.error}</ErrorLine>}
            {u?.stripe_error && <ErrorLine>Stripe : {u.stripe_error}</ErrorLine>}

            <Grid cols={cols >= 3 ? 4 : 2} gap={12}>
                <Stat label={`CA encaissé ${year}`} value={euros(u?.ca_year)} sub={u ? `projection : ${euros(u.projection_year)}` : ""} loading={!u} />
                <Stat label="Cotisations estimées" value={euros(u?.cotisations_year)} sub={u ? `${pct(u.taux_total, 2)} du CA` : ""} loading={!u} />
                <Stat
                    label="Prochaine échéance"
                    value={nd ? (nd.days_left < 0 ? "En retard" : `J-${nd.days_left}`) : "—"}
                    tone={nd ? (nd.status === "en_retard" ? "bad" : nd.status === "a_declarer" ? "warn" : undefined) : undefined}
                    sub={nd ? `${nd.label} · avant le ${dayLabel(nd.due, { day: "numeric", month: "short" })}` : ""}
                    loading={!u}
                />
                <Stat label="À déclarer" value={u ? num(u.pending) : "—"} tone={u?.pending ? "warn" : u ? "ok" : undefined} sub={u?.pending ? "période(s) terminée(s)" : "Tout est à jour"} loading={!u} />
            </Grid>

            <Grid cols={1} tpl={cols >= 3 ? "minmax(0, 1.6fr) minmax(0, 1fr)" : "minmax(0, 1fr)"}>
                <Card title="Chiffre d'affaires par mois" sub={cfg?.inclure_stripe ? "Encaissements Stripe (date du paiement), remboursements déduits" : "Stripe exclu : seuls les ajustements comptent"}>
                    {!u ? (
                        <Skeleton h={170} w="100%" />
                    ) : (
                        <Bars
                            height={170}
                            color={SERIES.c}
                            points={u.monthly.map((m: any) => ({ label: dayLabel(`${m.month}-15`, { month: "short" }), a: Math.max(0, m.ca) }))}
                            tip={(i) => (
                                <>
                                    {dayLabel(`${u.monthly[i].month}-15`, { month: "long", year: "numeric" })} · <b>{euros(u.monthly[i].ca)}</b>
                                </>
                            )}
                        />
                    )}
                </Card>
                <Card title="Seuils de l'année">
                    {!u ? (
                        <Skeleton h={120} w="100%" />
                    ) : (
                        <div>
                            <Gauge label="Franchise de TVA" value={u.ca_year} max={cfg.seuil_tva} marker={u.projection_year} right={`${euros(u.ca_year)} / ${euros(cfg.seuil_tva)}`} />
                            <Gauge label="Franchise TVA (seuil majoré)" value={u.ca_year} max={cfg.seuil_tva_majore} marker={u.projection_year} right={euros(cfg.seuil_tva_majore)} />
                            <Gauge label="Plafond micro-entreprise" value={u.ca_year} max={cfg.plafond_ca} marker={u.projection_year} right={euros(cfg.plafond_ca)} />
                            <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 8, lineHeight: 1.45 }}>
                                Le trait gris marque la projection de fin d'année. Seuils modifiables dans les réglages : ils évoluent, vérifie-les chaque
                                année sur urssaf.fr et impots.gouv.fr.
                            </div>
                        </div>
                    )}
                </Card>
            </Grid>

            <Card title="Périodes de déclaration" sub="Montant à déclarer = CA Stripe + ajustement (virements, espèces, ou montant à exclure)">
                {!u ? (
                    <Skeleton h={220} w="100%" />
                ) : (
                    <PeriodsTable
                        periods={(year === new Date().getFullYear() && u.previous_last && !u.previous_last.declare && u.previous_last.status !== "hors_suivi" ? [u.previous_last] : []).concat(u.periods)}
                        onPatch={patchPeriode}
                        narrow={cols === 1}
                    />
                )}
            </Card>

            <Grid cols={1} tpl={cols >= 3 ? "minmax(0, 1.6fr) minmax(0, 1fr)" : "minmax(0, 1fr)"}>
                {cfg ? <UrssafSettings cfg={cfg} activites={u.activites} onSaved={() => load.reload()} /> : <Card title="Réglages"><Skeleton h={160} w="100%" /></Card>}
                <Card title="Autres échéances" sub="Dates indicatives">
                    {!u ? (
                        <Skeleton h={80} w="100%" />
                    ) : (
                        u.reminders.map((r: any) => (
                            <Row
                                key={r.label}
                                title={r.label}
                                sub={`${r.approx ? "vers le " : "le "}${dayLabel(r.date, { day: "numeric", month: "long", year: "numeric" })}`}
                                right={<Pill tone={r.days_left <= 15 ? "warn" : "neutral"}>J-{r.days_left}</Pill>}
                            />
                        ))
                    )}
                    <div style={{ fontSize: 11.5, color: C.ink3, marginTop: 10, lineHeight: 1.45 }}>
                        Estimation indicative pour préparer la déclaration : le montant officiel est celui saisi sur le site de l'URSSAF. Arrondis à l'euro
                        en déclarant.
                    </div>
                </Card>
            </Grid>
        </div>
    )
}

function PeriodsTable({ periods, onPatch, narrow }: { periods: any[]; onPatch: (key: string, body: any) => Promise<void>; narrow: boolean }) {
    const th: React.CSSProperties = { fontSize: 11, color: C.ink3, fontWeight: 600, textAlign: "right", padding: "6px 8px", whiteSpace: "nowrap" }
    return (
        <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "separate", borderSpacing: "0 3px", minWidth: narrow ? 640 : undefined }}>
                <thead>
                    <tr>
                        <th style={{ ...th, textAlign: "left" }}>Période</th>
                        <th style={{ ...th, textAlign: "left" }}>Échéance</th>
                        <th style={th}>CA Stripe</th>
                        <th style={th}>Ajustement</th>
                        <th style={th}>À déclarer</th>
                        <th style={th}>Cotisations</th>
                        <th style={{ ...th, textAlign: "left" }}>Statut</th>
                        <th style={th} />
                    </tr>
                </thead>
                <tbody>
                    {periods.map((p) => (
                        <PeriodRow key={p.key} p={p} onPatch={onPatch} />
                    ))}
                </tbody>
            </table>
        </div>
    )
}

function PeriodRow({ p, onPatch }: { p: any; onPatch: (key: string, body: any) => Promise<void> }) {
    const [adj, setAdj] = React.useState(p.ajustement ? String(p.ajustement / 100).replace(".", ",") : "")
    const [busy, setBusy] = React.useState(false)
    const [copied, setCopied] = React.useState(false)
    React.useEffect(() => setAdj(p.ajustement ? String(p.ajustement / 100).replace(".", ",") : ""), [p.ajustement])
    const st = URSSAF_STATUS[p.status] || { label: p.status, tone: "neutral" as Tone }
    const future = p.status === "a_venir"
    const td: React.CSSProperties = {
        fontSize: 12.5,
        textAlign: "right",
        padding: "8px 8px",
        background: C.bg,
        fontVariantNumeric: "tabular-nums",
        whiteSpace: "nowrap",
        color: future ? C.ink3 : C.ink,
    }

    async function run(body: any) {
        setBusy(true)
        try {
            await onPatch(p.key, body)
        } catch (e: any) {
            window.alert(String(e.message || e))
        } finally {
            setBusy(false)
        }
    }
    function saveAdj() {
        const raw = adj.trim().replace(/\s/g, "").replace(",", ".")
        const cents = raw ? Math.round(parseFloat(raw) * 100) : 0
        if (Number.isNaN(cents) || cents === (p.ajustement || 0)) return
        run({ ajustement: cents })
    }

    return (
        <tr>
            <td style={{ ...td, textAlign: "left", borderRadius: "10px 0 0 10px", fontWeight: 600 }}>{p.label}</td>
            <td style={{ ...td, textAlign: "left", color: C.ink2 }}>
                {dayLabel(p.due, { day: "numeric", month: "short", year: "numeric" })}
                {!p.declare && p.status !== "a_venir" && p.status !== "hors_suivi" && (
                    <span style={{ color: p.days_left < 0 ? C.bad : p.days_left <= 10 ? C.warn : C.ink3, marginLeft: 6, fontSize: 11.5 }}>
                        {p.days_left < 0 ? `+${-p.days_left} j` : `J-${p.days_left}`}
                    </span>
                )}
            </td>
            <td style={td}>{euros(p.ca_stripe)}</td>
            <td style={{ ...td, padding: "4px 8px" }}>
                <input
                    value={adj}
                    onChange={(e) => setAdj(e.target.value)}
                    onBlur={saveAdj}
                    onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
                    placeholder="0"
                    inputMode="decimal"
                    disabled={busy}
                    style={{
                        width: 84,
                        height: 28,
                        borderRadius: 7,
                        border: "none",
                        background: C.card,
                        textAlign: "right",
                        padding: "0 8px",
                        fontSize: 12.5,
                        fontFamily: FONT,
                        color: C.ink,
                        outline: "none",
                        fontVariantNumeric: "tabular-nums",
                    }}
                />
                <span style={{ fontSize: 11.5, color: C.ink3, marginLeft: 4 }}>€</span>
            </td>
            <td style={{ ...td, fontWeight: 650 }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    {euros(p.ca)}
                    {!future && (
                        <button
                            title="Copier le montant arrondi à l'euro"
                            onClick={() => {
                                copyText(String(Math.round(p.ca / 100)))
                                setCopied(true)
                                setTimeout(() => setCopied(false), 1400)
                            }}
                            style={{ border: "none", background: "transparent", cursor: "pointer", padding: 2, display: "inline-flex", color: C.ink3 }}
                        >
                            <Icon name={copied ? "check" : "copy"} size={12} color={copied ? C.ok : C.ink3} />
                        </button>
                    )}
                </span>
            </td>
            <td style={{ ...td, color: C.ink2 }}>{euros(p.cotisations)}</td>
            <td style={{ ...td, textAlign: "left" }}>
                <span style={{ display: "inline-flex", gap: 6 }}>
                    <Pill tone={st.tone}>{st.label}</Pill>
                    {p.declare && <Pill tone={p.paye ? "ok" : "warn"}>{p.paye ? "Payée" : "Paiement ?"}</Pill>}
                </span>
            </td>
            <td style={{ ...td, borderRadius: "0 10px 10px 0" }}>
                {!future && (
                    <span style={{ display: "inline-flex", gap: 6 }}>
                        <Btn small primary={!p.declare && (p.status === "a_declarer" || p.status === "en_retard")} disabled={busy} onClick={() => run({ declare: !p.declare, montant_declare: !p.declare ? Math.round(p.ca / 100) * 100 : undefined })}>
                            {p.declare ? "Annuler" : "Déclarée"}
                        </Btn>
                        {p.declare && (
                            <Btn small disabled={busy} onClick={() => run({ paye: !p.paye })}>
                                {p.paye ? "Non payée" : "Payée"}
                            </Btn>
                        )}
                    </span>
                )}
            </td>
        </tr>
    )
}

function Field({ label, children, hint }: { label: string; children: React.ReactNode; hint?: string }) {
    return (
        <label style={{ display: "flex", flexDirection: "column", gap: 5, minWidth: 0 }}>
            <span style={{ fontSize: 11.5, color: C.ink3, fontWeight: 600 }}>{label}</span>
            {children}
            {hint && <span style={{ fontSize: 11, color: C.ink3 }}>{hint}</span>}
        </label>
    )
}

const inputStyle: React.CSSProperties = {
    height: 34,
    borderRadius: 9,
    border: "none",
    background: C.bg,
    padding: "0 10px",
    fontSize: 13,
    fontFamily: FONT,
    color: C.ink,
    outline: "none",
    width: "100%",
    minWidth: 0,
}

function UrssafSettings({ cfg, activites, onSaved }: { cfg: any; activites: Record<string, { label: string }>; onSaved: () => void }) {
    const [f, setF] = React.useState<any>(cfg)
    const [busy, setBusy] = React.useState(false)
    const [msg, setMsg] = React.useState<string | null>(null)
    React.useEffect(() => setF(cfg), [cfg])
    const set = (k: string, v: any) => setF((x: any) => ({ ...x, [k]: v }))
    const eurosIn = (cents: number) => (cents == null ? "" : String(Math.round(cents / 100)))
    const eurosOut = (s: string) => Math.max(0, Math.round(parseFloat(String(s).replace(/\s/g, "").replace(",", ".") || "0") * 100))
    const numOut = (s: string) => parseFloat(String(s).replace(",", ".") || "0")

    async function save(extra: any = {}) {
        setBusy(true)
        setMsg(null)
        try {
            await api("/admin/gestion/urssaf/config", "PUT", {
                activite: f.activite,
                periodicite: f.periodicite,
                taux: numOut(f.taux),
                taux_cfp: numOut(f.taux_cfp),
                versement_liberatoire: !!f.versement_liberatoire,
                taux_vl: numOut(f.taux_vl),
                plafond_ca: f.plafond_ca,
                seuil_tva: f.seuil_tva,
                seuil_tva_majore: f.seuil_tva_majore,
                inclure_stripe: !!f.inclure_stripe,
                siret: f.siret || "",
                ...(f.suivi_depuis ? { suivi_depuis: String(f.suivi_depuis).slice(0, 10) } : {}),
                ...extra,
            })
            setMsg("Enregistré")
            onSaved()
        } catch (e: any) {
            setMsg(String(e.message || e))
        } finally {
            setBusy(false)
        }
    }

    return (
        <Card
            title="Réglages"
            sub="Micro-entreprise"
            action={
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    {msg && <span style={{ fontSize: 12, color: msg === "Enregistré" ? C.ok : C.bad }}>{msg}</span>}
                    <Btn small onClick={() => save({ reset_taux: true })} disabled={busy} title="Reprendre les taux et seuils par défaut de l'activité">
                        Taux par défaut
                    </Btn>
                    <Btn small primary onClick={() => save()} disabled={busy}>
                        Enregistrer
                    </Btn>
                </div>
            }
        >
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))", gap: 14 }}>
                <Field label="Activité" hint="Changer d'activité reprend ses taux par défaut">
                    <select value={f.activite} onChange={(e) => set("activite", e.target.value)} style={inputStyle}>
                        {Object.entries(activites).map(([k, a]) => (
                            <option key={k} value={k}>
                                {a.label}
                            </option>
                        ))}
                    </select>
                </Field>
                <Field label="Périodicité">
                    <select value={f.periodicite} onChange={(e) => set("periodicite", e.target.value)} style={inputStyle}>
                        <option value="trimestrielle">Trimestrielle</option>
                        <option value="mensuelle">Mensuelle</option>
                    </select>
                </Field>
                <Field label="Cotisations sociales (%)">
                    <input value={f.taux} onChange={(e) => set("taux", e.target.value)} inputMode="decimal" style={inputStyle} />
                </Field>
                <Field label="Formation pro. CFP (%)">
                    <input value={f.taux_cfp} onChange={(e) => set("taux_cfp", e.target.value)} inputMode="decimal" style={inputStyle} />
                </Field>
                <Field label="Versement libératoire">
                    <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                        <input type="checkbox" checked={!!f.versement_liberatoire} onChange={(e) => set("versement_liberatoire", e.target.checked)} />
                        <input
                            value={f.taux_vl}
                            onChange={(e) => set("taux_vl", e.target.value)}
                            inputMode="decimal"
                            disabled={!f.versement_liberatoire}
                            style={{ ...inputStyle, opacity: f.versement_liberatoire ? 1 : 0.5 }}
                        />
                        <span style={{ fontSize: 12, color: C.ink3 }}>%</span>
                    </div>
                </Field>
                <Field label="Suivi depuis" hint="Échéances plus anciennes : jamais « en retard »">
                    <input type="date" value={String(f.suivi_depuis || "").slice(0, 10)} onChange={(e) => set("suivi_depuis", e.target.value)} style={inputStyle} />
                </Field>
                <Field label="SIRET">
                    <input value={f.siret || ""} onChange={(e) => set("siret", e.target.value)} placeholder="Facultatif" style={inputStyle} />
                </Field>
                <Field label="Seuil franchise TVA (€)">
                    <input value={eurosIn(f.seuil_tva)} onChange={(e) => set("seuil_tva", eurosOut(e.target.value))} inputMode="numeric" style={inputStyle} />
                </Field>
                <Field label="Seuil TVA majoré (€)">
                    <input value={eurosIn(f.seuil_tva_majore)} onChange={(e) => set("seuil_tva_majore", eurosOut(e.target.value))} inputMode="numeric" style={inputStyle} />
                </Field>
                <Field label="Plafond micro (€)">
                    <input value={eurosIn(f.plafond_ca)} onChange={(e) => set("plafond_ca", eurosOut(e.target.value))} inputMode="numeric" style={inputStyle} />
                </Field>
                <Field label="Source du CA">
                    <label style={{ display: "flex", gap: 8, alignItems: "center", height: 34, fontSize: 12.5, color: C.ink2 }}>
                        <input type="checkbox" checked={!!f.inclure_stripe} onChange={(e) => set("inclure_stripe", e.target.checked)} />
                        Encaissements Stripe
                    </label>
                </Field>
            </div>
        </Card>
    )
}

// ════════════════════════════════════════════════════════════
// Livre de recettes
// ════════════════════════════════════════════════════════════
// Mêmes lignes et mêmes colonnes que l'export Excel et la feuille Google
// Sheet : tout vient de GET /admin/gestion/livre (app/services/livre.py).

const MOIS = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
const MODES = ["Virement", "Espèces", "Chèque", "Carte (hors Stripe)", "PayPal", "Autre"]

async function download(path: string, filename: string) {
    const res = await fetch(`${API_BASE}${path}`, { headers: { Authorization: `Bearer ${getToken()}`, "X-Admin-Code": ADMIN_CODE } })
    if (!res.ok) {
        let msg = `HTTP ${res.status}`
        try {
            msg = (await res.json()).detail || msg
        } catch {}
        throw new Error(msg)
    }
    const url = URL.createObjectURL(await res.blob())
    const a = document.createElement("a")
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(url), 2000)
}

function frDate(iso: string): string {
    const [y, m, d] = iso.split("-")
    return `${d}/${m}/${y}`
}

function eurCell(cents: number): string {
    return euros(cents, true)
}

function cell(row: any, col: { key: string; type: string }): React.ReactNode {
    const v = row[col.key]
    if (col.type === "eur") return eurCell(v)
    if (col.type === "date") return frDate(v)
    return v === "" || v == null ? "" : String(v)
}

export function LivreSection() {
    const ref = React.useRef<HTMLDivElement>(null)
    const width = useWidth(ref)
    const narrow = width < 720
    const thisYear = new Date().getFullYear()
    const [year, setYear] = React.useState(thisYear)
    const [month, setMonth] = React.useState<number>(0)
    const [adding, setAdding] = React.useState(false)
    const [busy, setBusy] = React.useState<string | null>(null)
    const [msg, setMsg] = React.useState<string | null>(null)
    const load = useLoad(`/admin/gestion/livre?year=${year}${month ? `&month=${month}` : ""}`)
    const d = load.data
    const t = d?.totals
    const years: number[] = d?.years?.length ? d.years : [thisYear - 1, thisYear]

    async function run(label: string, fn: () => Promise<any>) {
        setBusy(label)
        setMsg(null)
        try {
            await fn()
        } catch (e: any) {
            setMsg(String(e.message || e))
        } finally {
            setBusy(null)
        }
    }

    const sync = (full = false) =>
        run(full ? "full" : "sync", async () => {
            const r = await api(`/admin/gestion/livre/sync${full ? "?full=1" : ""}`, "POST")
            setMsg(r.running ? "Une synchronisation est déjà en cours." : `Stripe : ${r.added} ligne(s) ajoutée(s), ${r.updated} mise(s) à jour.`)
            load.reload()
        })

    const excel = () =>
        run("xlsx", () =>
            download(
                `/admin/gestion/livre.xlsx?year=${year}${month ? `&month=${month}` : ""}`,
                `NAVIRE_livre_recettes_${year}${month ? `_${String(month).padStart(2, "0")}` : ""}.xlsx`
            )
        )

    return (
        <div ref={ref} style={{ display: "flex", flexDirection: "column", gap: 16, fontFamily: FONT, color: C.ink }}>
            <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
                <Segmented<number> value={year} onChange={setYear} options={years.map((y) => ({ v: y, label: String(y) }))} />
                <select value={month} onChange={(e) => setMonth(Number(e.target.value))} style={{ ...inputStyle, width: 160, height: 34, background: C.card }}>
                    <option value={0}>Toute l'année</option>
                    {MOIS.map((m, i) => (
                        <option key={m} value={i + 1}>
                            {m}
                        </option>
                    ))}
                </select>
                <div style={{ flex: 1 }} />
                <Btn small onClick={() => sync(false)} disabled={!!busy} title="Recopier les derniers paiements Stripe">
                    <span style={{ display: "inline-flex", animation: busy === "sync" || load.loading ? "nvspin 0.9s linear infinite" : "none" }}>
                        <Icon name="refresh" size={12} />
                    </span>
                    Synchroniser Stripe
                </Btn>
                <Btn small onClick={() => setAdding((a) => !a)}>
                    <Icon name="plus" size={12} /> Encaissement hors Stripe
                </Btn>
                <Btn small primary onClick={excel} disabled={!!busy || !d}>
                    <Icon name="download" size={12} color="#fff" /> {busy === "xlsx" ? "Préparation…" : "Télécharger Excel"}
                </Btn>
                <style>{`@keyframes nvspin{to{transform:rotate(360deg)}}`}</style>
            </div>

            {load.error && <ErrorLine>{load.error}</ErrorLine>}
            {d?.sync?.error && <ErrorLine>Stripe : {d.sync.error}</ErrorLine>}
            {msg && <div style={{ fontSize: 12, color: C.ink2 }}>{msg}</div>}

            <Grid cols={narrow ? 2 : 5} gap={12}>
                <Stat label={month ? `Encaissé · ${MOIS[month - 1]}` : `Encaissé ${year}`} value={euros(t?.encaisse, true)} sub={t ? `${num(t.nb)} opération(s)` : ""} loading={!d} />
                <Stat label="Remboursé" value={euros(t?.rembourse, true)} tone={t?.rembourse ? "warn" : undefined} loading={!d} />
                <Stat label="Recettes (à déclarer)" value={euros(t?.total, true)} tone={d ? "ok" : undefined} sub="encaissé − remboursé" loading={!d} />
                <Stat label="Frais Stripe" value={euros(t?.frais, true)} loading={!d} />
                <Stat label="Net reçu" value={euros(t?.net, true)} sub="après frais" loading={!d} />
            </Grid>

            {adding && <LivreAjout onDone={() => { setAdding(false); load.reload() }} onCancel={() => setAdding(false)} />}

            <Card
                title={`Livre de recettes ${month ? `· ${MOIS[month - 1]} ` : ""}${year}`}
                sub={
                    d
                        ? `Ordre chronologique des encaissements · montants bruts, remboursements en négatif · ${
                              d.sync?.synced_at ? `Stripe synchronisé ${since(d.sync.synced_at)}` : "Stripe jamais synchronisé"
                          }`
                        : ""
                }
                logo="stripe"
            >
                {!d ? <Skeleton h={240} w="100%" /> : <LivreTable data={d} onChanged={() => load.reload()} />}
            </Card>

            <Grid cols={1} tpl={narrow ? "minmax(0, 1fr)" : "minmax(0, 1.25fr) minmax(0, 1fr)"}>
                <Card title={`Récapitulatif par mois ${year}`} sub="Le même tableau que l'onglet « Récap » d'Excel et de Google Sheet">
                    {!d ? <Skeleton h={200} w="100%" /> : <RecapTable data={d} onPick={(m) => setMonth(m)} />}
                </Card>
                <GoogleSheetCard />
            </Grid>

            <div style={{ fontSize: 11.5, color: C.ink3, lineHeight: 1.5 }}>
                Recopié automatiquement depuis Stripe toutes les heures (et à l'ouverture de cette page) : client, nature, n° de facture, mode de règlement.
                Les notes et les encaissements hors Stripe se saisissent ici ; Excel et Google Sheet reprennent exactement ce tableau.{" "}
                <button
                    onClick={() => sync(true)}
                    disabled={!!busy}
                    style={{ border: "none", background: "none", padding: 0, color: C.accent, fontSize: 11.5, cursor: "pointer", fontFamily: FONT }}
                >
                    {busy === "full" ? "Resynchronisation…" : "Tout resynchroniser depuis le 1er janvier " + (thisYear - 1)}
                </button>
            </div>
        </div>
    )
}

function LivreTable({ data, onChanged }: { data: any; onChanged: () => void }) {
    const cols: { key: string; label: string; type: string }[] = data.columns
    const rows: any[] = data.rows
    const th: React.CSSProperties = {
        fontSize: 11,
        color: C.ink3,
        fontWeight: 600,
        padding: "8px 8px",
        whiteSpace: "nowrap",
        position: "sticky",
        top: 0,
        background: C.card,
        textAlign: "left",
    }
    if (!rows.length)
        return <Empty>Aucun encaissement sur la période{data.sync?.configured ? "" : " (Stripe non configuré)"}.</Empty>
    const total = data.totals
    return (
        <div style={{ overflow: "auto", maxHeight: 620, margin: "0 -8px" }}>
            <table style={{ borderCollapse: "collapse", width: "100%", fontSize: 12.5, minWidth: 1180 }}>
                <thead>
                    <tr>
                        {cols.map((c) => (
                            <th key={c.key} style={{ ...th, textAlign: c.type === "eur" || c.type === "int" ? "right" : "left" }}>
                                {c.label}
                            </th>
                        ))}
                        <th style={th} />
                    </tr>
                </thead>
                <tbody>
                    {rows.map((r) => (
                        <LivreRow key={r.id} r={r} cols={cols} onChanged={onChanged} />
                    ))}
                </tbody>
                <tfoot>
                    <tr>
                        {cols.map((c, i) => (
                            <td
                                key={c.key}
                                style={{
                                    padding: "10px 8px",
                                    fontWeight: 700,
                                    borderTop: `2px solid ${C.hover}`,
                                    textAlign: c.type === "eur" ? "right" : "left",
                                    whiteSpace: "nowrap",
                                    fontVariantNumeric: "tabular-nums",
                                }}
                            >
                                {i === 0 ? "Total" : c.key === "montant" ? eurCell(total.total) : c.key === "frais" ? eurCell(total.frais) : c.key === "net" ? eurCell(total.net) : ""}
                            </td>
                        ))}
                        <td style={{ borderTop: `2px solid ${C.hover}` }} />
                    </tr>
                </tfoot>
            </table>
        </div>
    )
}

function LivreRow({ r, cols, onChanged }: { r: any; cols: { key: string; label: string; type: string }[]; onChanged: () => void }) {
    const [h, setH] = React.useState(false)
    const [note, setNote] = React.useState<string | null>(null)
    const [err, setErr] = React.useState<string | null>(null)

    async function saveNote() {
        if (note == null || note === r.note) return setNote(null)
        try {
            await api(`/admin/gestion/livre/lignes/${r.id}`, "PUT", { note })
            setNote(null)
            onChanged()
        } catch (e: any) {
            setErr(String(e.message || e))
        }
    }
    async function remove() {
        if (!window.confirm(`Supprimer la ligne n° ${r.n} (${r.nature}, ${eurCell(r.montant)}) ?`)) return
        try {
            await api(`/admin/gestion/livre/lignes/${r.id}`, "DELETE")
            onChanged()
        } catch (e: any) {
            setErr(String(e.message || e))
        }
    }

    const td: React.CSSProperties = { padding: "8px 8px", borderTop: `1px solid ${C.hover}`, verticalAlign: "top" }
    return (
        <tr onMouseEnter={() => setH(true)} onMouseLeave={() => setH(false)} style={{ background: h ? C.bg : "transparent" }}>
            {cols.map((c) => {
                if (c.key === "note")
                    return (
                        <td key={c.key} style={{ ...td, minWidth: 170 }}>
                            {note != null ? (
                                <input
                                    autoFocus
                                    value={note}
                                    maxLength={500}
                                    onChange={(e) => setNote(e.target.value)}
                                    onBlur={saveNote}
                                    onKeyDown={(e) => {
                                        if (e.key === "Enter") saveNote()
                                        if (e.key === "Escape") setNote(null)
                                    }}
                                    style={{ ...inputStyle, height: 26, fontSize: 12, padding: "0 6px" }}
                                />
                            ) : (
                                <button
                                    onClick={() => setNote(r.note || "")}
                                    title="Modifier la note"
                                    style={{
                                        border: "none",
                                        background: "none",
                                        padding: 0,
                                        textAlign: "left",
                                        cursor: "text",
                                        color: r.note ? C.ink2 : C.ink3,
                                        fontFamily: FONT,
                                        fontSize: 12,
                                    }}
                                >
                                    {r.note || (h ? "+ note" : "")}
                                </button>
                            )}
                            {err && <div style={{ color: C.bad, fontSize: 11 }}>{err}</div>}
                        </td>
                    )
                const isNum = c.type === "eur" || c.type === "int"
                const neg = c.type === "eur" && r[c.key] < 0
                return (
                    <td
                        key={c.key}
                        style={{
                            ...td,
                            textAlign: isNum ? "right" : "left",
                            whiteSpace: c.key === "nature" ? "normal" : "nowrap",
                            minWidth: c.key === "nature" ? 190 : undefined,
                            maxWidth: c.key === "nature" ? 300 : c.key === "email" ? 200 : undefined,
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            fontVariantNumeric: isNum ? "tabular-nums" : undefined,
                            color: neg ? C.bad : c.key === "n" || c.key === "origine" ? C.ink3 : c.key === "montant" ? C.ink : C.ink2,
                            fontWeight: c.key === "montant" ? 600 : 400,
                            fontFamily: c.key === "reference" ? MONO : FONT,
                            fontSize: c.key === "reference" ? 11.5 : 12.5,
                        }}
                        title={c.key === "email" || c.key === "nature" ? String(r[c.key] || "") : undefined}
                    >
                        {c.key === "type" && r.kind !== "paiement" ? <Pill tone={r.kind === "litige" ? "bad" : "warn"}>{r.type}</Pill> : cell(r, c)}
                    </td>
                )
            })}
            <td style={{ ...td, whiteSpace: "nowrap", textAlign: "right" }}>
                {r.stripe_url ? (
                    <a href={r.stripe_url} target="_blank" rel="noreferrer" title="Ouvrir dans Stripe" style={{ color: C.ink3, display: "inline-flex" }}>
                        <Icon name="ext" size={13} />
                    </a>
                ) : r.manual ? (
                    <button onClick={remove} title="Supprimer cette saisie" style={{ border: "none", background: "none", cursor: "pointer", color: C.ink3, padding: 0 }}>
                        <Icon name="trash" size={13} />
                    </button>
                ) : null}
            </td>
        </tr>
    )
}

function RecapTable({ data, onPick }: { data: any; onPick: (m: number) => void }) {
    const cols: { key: string; label: string; type: string }[] = data.recap_columns
    const ty = data.totals_year
    const th: React.CSSProperties = { fontSize: 11, color: C.ink3, fontWeight: 600, padding: "6px 8px", whiteSpace: "nowrap" }
    const fmt = (v: any, type: string) => (type === "eur" ? eurCell(v) : type === "int" ? num(v) : v)
    return (
        <div style={{ overflowX: "auto", margin: "0 -8px" }}>
            <table style={{ borderCollapse: "collapse", width: "100%", fontSize: 12.5, minWidth: 560 }}>
                <thead>
                    <tr>
                        {cols.map((c) => (
                            <th key={c.key} style={{ ...th, textAlign: c.type === "text" ? "left" : "right" }}>
                                {c.label}
                            </th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {data.recap.map((m: any) => (
                        <tr key={m.month} onClick={() => onPick(m.month)} style={{ cursor: "pointer", opacity: m.nb ? 1 : 0.45 }} title="Voir ce mois">
                            {cols.map((c) => (
                                <td
                                    key={c.key}
                                    style={{
                                        padding: "6px 8px",
                                        borderTop: `1px solid ${C.hover}`,
                                        textAlign: c.type === "text" ? "left" : "right",
                                        fontVariantNumeric: "tabular-nums",
                                        fontWeight: c.key === "total" ? 600 : 400,
                                        color: c.key === "rembourse" && m[c.key] ? C.warn : C.ink2,
                                        whiteSpace: "nowrap",
                                    }}
                                >
                                    {fmt(m[c.key], c.type)}
                                </td>
                            ))}
                        </tr>
                    ))}
                </tbody>
                <tfoot>
                    <tr>
                        {cols.map((c, i) => (
                            <td
                                key={c.key}
                                style={{
                                    padding: "8px 8px",
                                    borderTop: `2px solid ${C.hover}`,
                                    fontWeight: 700,
                                    textAlign: c.type === "text" ? "left" : "right",
                                    fontVariantNumeric: "tabular-nums",
                                    whiteSpace: "nowrap",
                                }}
                            >
                                {i === 0 ? `Total ${data.year}` : fmt(ty[c.key], c.type)}
                            </td>
                        ))}
                    </tr>
                </tfoot>
            </table>
        </div>
    )
}

function LivreAjout({ onDone, onCancel }: { onDone: () => void; onCancel: () => void }) {
    const today = new Date()
    const iso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`
    const [f, setF] = React.useState<any>({ date: iso, montant: "", client: "", email: "", nature: "", reference: "", mode: "Virement", note: "" })
    const [err, setErr] = React.useState<string | null>(null)
    const [saving, setSaving] = React.useState(false)
    const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value })
    const fin: React.CSSProperties = { ...inputStyle, boxSizing: "border-box" }

    async function save() {
        const cents = Math.round(parseFloat(String(f.montant).replace(/\s/g, "").replace(",", ".")) * 100)
        if (!cents || isNaN(cents)) return setErr("Montant invalide (ex. 120,50 ; négatif pour un remboursement)")
        if (!f.nature.trim()) return setErr("Nature obligatoire (ex. Atelier méthodologie)")
        setSaving(true)
        setErr(null)
        try {
            await api("/admin/gestion/livre/lignes", "POST", { ...f, montant: cents })
            onDone()
        } catch (e: any) {
            setErr(String(e.message || e))
        } finally {
            setSaving(false)
        }
    }

    return (
        <Card title="Encaissement hors Stripe" sub="Virement, espèces, chèque… Il apparaît dans le livre, Excel et Google Sheet.">
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(170px, 1fr))", gap: 12 }}>
                <Field label="Date d'encaissement">
                    <input type="date" value={f.date} onChange={set("date")} style={fin} />
                </Field>
                <Field label="Montant (€)">
                    <input value={f.montant} onChange={set("montant")} placeholder="120,00" inputMode="decimal" style={fin} />
                </Field>
                <Field label="Mode de règlement">
                    <select value={f.mode} onChange={set("mode")} style={fin}>
                        {MODES.map((m) => (
                            <option key={m}>{m}</option>
                        ))}
                    </select>
                </Field>
                <Field label="Client">
                    <input value={f.client} onChange={set("client")} maxLength={200} style={fin} />
                </Field>
                <Field label="Email">
                    <input value={f.email} onChange={set("email")} maxLength={200} style={fin} />
                </Field>
                <Field label="Nature">
                    <input value={f.nature} onChange={set("nature")} maxLength={300} placeholder="Prestation vendue" style={fin} />
                </Field>
                <Field label="Référence (facture)">
                    <input value={f.reference} onChange={set("reference")} maxLength={120} style={fin} />
                </Field>
                <Field label="Note">
                    <input value={f.note} onChange={set("note")} maxLength={500} style={fin} />
                </Field>
            </div>
            {err && <div style={{ marginTop: 10 }}><ErrorLine>{err}</ErrorLine></div>}
            <div style={{ display: "flex", gap: 8, marginTop: 14 }}>
                <Btn primary onClick={save} disabled={saving}>
                    {saving ? "Enregistrement…" : "Ajouter au livre"}
                </Btn>
                <Btn onClick={onCancel}>Annuler</Btn>
            </div>
        </Card>
    )
}

function GoogleSheetCard() {
    const load = useLoad("/admin/gestion/livre/google")
    const g = load.data
    const [copied, setCopied] = React.useState(false)
    const [show, setShow] = React.useState(false)

    async function regen() {
        if (!window.confirm("Créer un nouveau jeton ? La feuille actuelle ne se synchronisera plus tant que le script n'est pas remplacé.")) return
        await api("/admin/gestion/livre/google/token", "POST")
        load.reload()
    }

    const step = (n: number, children: React.ReactNode) => (
        <div style={{ display: "flex", gap: 10, fontSize: 12.5, color: C.ink2, lineHeight: 1.45 }}>
            <span
                style={{
                    flex: "none",
                    width: 20,
                    height: 20,
                    borderRadius: 10,
                    background: C.bg,
                    color: C.ink,
                    fontSize: 11,
                    fontWeight: 700,
                    display: "inline-flex",
                    alignItems: "center",
                    justifyContent: "center",
                }}
            >
                {n}
            </span>
            <span>{children}</span>
        </div>
    )

    return (
        <Card
            title="Google Sheet"
            logo="google"
            sub={g ? (g.last_read_at ? `Dernière lecture par la feuille ${since(g.last_read_at)}` : "Pas encore reliée") : ""}
            action={
                <LinkBtn href="https://sheets.new">Nouvelle feuille</LinkBtn>
            }
        >
            {load.error && <ErrorLine>{load.error}</ErrorLine>}
            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {step(1, <>Crée une feuille Google Sheet (ex. « NAVIRE — Livre de recettes ») dans ton Drive.</>)}
                {step(2, <>Menu <b>Extensions → Apps Script</b>, efface le contenu et colle le script ci-dessous, puis enregistre.</>)}
                {step(3, <>Recharge la feuille : menu <b>NAVIRE → Activer la synchro auto</b> (Google demande une autorisation la première fois).</>)}
                <div style={{ fontSize: 11.5, color: C.ink3 }}>
                    Les onglets « Recettes {new Date().getFullYear()} » et « Récap » sont réécrits toutes les heures avec exactement ce tableau.
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    <Btn
                        small
                        primary
                        disabled={!g}
                        onClick={() => {
                            copyText(g.script)
                            setCopied(true)
                            setTimeout(() => setCopied(false), 1800)
                        }}
                    >
                        <Icon name={copied ? "check" : "copy"} size={12} color="#fff" /> {copied ? "Copié" : "Copier le script"}
                    </Btn>
                    <Btn small onClick={() => setShow((s) => !s)} disabled={!g}>
                        {show ? "Masquer" : "Voir le script"}
                    </Btn>
                    <Btn small onClick={regen} disabled={!g} title="Si le script a été partagé par erreur">
                        Nouveau jeton
                    </Btn>
                </div>
                {show && g && (
                    <pre
                        style={{
                            margin: 0,
                            maxHeight: 260,
                            overflow: "auto",
                            background: C.bg,
                            borderRadius: 10,
                            padding: 12,
                            fontFamily: MONO,
                            fontSize: 11,
                            lineHeight: 1.5,
                            color: C.ink2,
                            whiteSpace: "pre",
                        }}
                    >
                        {g.script}
                    </pre>
                )}
                <div style={{ fontSize: 11, color: C.ink3 }}>
                    Le script contient un jeton secret : ne partage pas la feuille en modification avec quelqu'un d'extérieur.
                </div>
            </div>
        </Card>
    )
}
