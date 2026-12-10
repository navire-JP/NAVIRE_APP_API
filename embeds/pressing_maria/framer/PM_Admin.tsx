// PRESSING MARIA — console admin (page /admin, non indexée).
// ====================================================================
// Code File Framer « PM_Admin ». Largeur Fill, hauteur Fit content (min 100vh).
// Connexion par mot de passe (variable PRESSING_MARIA_ADMIN_PASSWORD côté API).
// Le jeton reste en sessionStorage : fermer l'onglet déconnecte.
//
// Onglets : Tableau de bord · Rendez-vous · Semaine · Devis · Catalogue · Réglages.
// Chaque changement de statut prévient le client par email (case « Prévenir »).
// Dans l'éditeur Framer, la console s'affiche avec des données de démonstration.

import * as React from "react"
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const INK = "#0E0E0E"
const PAPER = "#F4F2ED"
const MUTED = "#6B6862"
const LINE = "rgba(14,14,14,0.12)"
const SOFT = "#EAE7E0"
const SERIF = '"Instrument Serif", "Times New Roman", serif'
const SANS = '"Inter", system-ui, sans-serif'
const TOKEN_KEY = "pm_admin_token"

const STATUTS: Record<string, { label: string; bg: string; fg: string; border?: string }> = {
    en_attente: { label: "À confirmer", bg: "#fff", fg: INK, border: INK },
    confirme: { label: "Confirmé", bg: INK, fg: "#fff" },
    en_cours: { label: "En cours", bg: SOFT, fg: INK },
    pret: { label: "Prêt", bg: "#DCE8DA", fg: "#1F3A1C" },
    termine: { label: "Récupéré", bg: "transparent", fg: MUTED, border: LINE },
    refuse: { label: "Refusé", bg: "transparent", fg: "#9A3B2E", border: "rgba(154,59,46,0.35)" },
    annule: { label: "Annulé", bg: "transparent", fg: MUTED, border: LINE },
}
const NEXT: Record<string, { status: string; label: string } | undefined> = {
    en_attente: { status: "confirme", label: "Confirmer" },
    confirme: { status: "en_cours", label: "Vêtements déposés" },
    en_cours: { status: "pret", label: "Marquer prêt" },
    pret: { status: "termine", label: "Récupéré par le client" },
}
const JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
const TABS = [
    ["dash", "Tableau de bord"],
    ["rdv", "Rendez-vous"],
    ["week", "Semaine"],
    ["devis", "Devis"],
    ["cat", "Catalogue"],
    ["set", "Réglages"],
] as const
type Tab = (typeof TABS)[number][0]

const euros = (c: number | null | undefined) => (c == null ? "—" : (c / 100).toFixed(2).replace(".", ",") + " €")
const toCents = (s: string) => {
    const n = parseFloat(String(s).replace(",", ".").replace(/[^\d.]/g, ""))
    return isNaN(n) ? null : Math.round(n * 100)
}
const fromCents = (c: number | null | undefined) => (c == null ? "" : (c / 100).toFixed(2).replace(".", ","))
const parisToday = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" }).format(new Date())
const addDays = (iso: string, n: number) => {
    const d = new Date(iso + "T12:00:00")
    d.setDate(d.getDate() + n)
    return d.toISOString().slice(0, 10)
}
const mondayOf = (iso: string) => {
    const d = new Date(iso + "T12:00:00")
    return addDays(iso, -((d.getDay() + 6) % 7))
}
const frDate = (iso: string, long = false) => {
    if (!iso) return ""
    const d = new Date(iso.slice(0, 10) + "T12:00:00")
    return d.toLocaleDateString("fr-FR", long ? { weekday: "long", day: "numeric", month: "long" } : { weekday: "short", day: "numeric", month: "short" })
}

interface Props {
    apiUrl: string
    demo: boolean
    style?: React.CSSProperties
}

/**
 * @framerSupportedLayoutWidth fixed
 * @framerSupportedLayoutHeight auto
 */
export default function PM_Admin(props: Props) {
    const { apiUrl, style } = props
    const demo = props.demo || RenderTarget.current() === RenderTarget.canvas
    const rootRef = useRef<HTMLDivElement>(null)
    const [narrow, setNarrow] = useState(false)
    const [token, setToken] = useState<string>("")
    const [tab, setTab] = useState<Tab>("dash")
    const [toast, setToast] = useState("")
    const [open, setOpen] = useState<any>(null)
    const [tick, setTick] = useState(0)
    const demoDb = useRef<any>(null)

    useEffect(() => {
        const el = rootRef.current
        if (!el) return
        const ro = new ResizeObserver(() => setNarrow(el.getBoundingClientRect().width < 900))
        ro.observe(el)
        if (!demo) {
            try {
                setToken(sessionStorage.getItem(TOKEN_KEY) || "")
            } catch {}
        }
        return () => ro.disconnect()
    }, [demo])

    // Rafraîchissement automatique (nouveaux rendez-vous) toutes les 60 s.
    useEffect(() => {
        if (!token && !demo) return
        const t = setInterval(() => setTick((x) => x + 1), 60000)
        return () => clearInterval(t)
    }, [token, demo])

    const logout = useCallback(() => {
        try {
            sessionStorage.removeItem(TOKEN_KEY)
        } catch {}
        setToken("")
    }, [])

    const call = useCallback(
        async (path: string, init?: { method?: string; body?: any }) => {
            if (demo) return demoCall(demoDb, path, init)
            const r = await fetch(apiUrl.replace(/\/$/, "") + path, {
                method: init?.method || "GET",
                headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
                body: init?.body !== undefined ? JSON.stringify(init.body) : undefined,
            })
            const data = await r.json().catch(() => ({}))
            if (r.status === 401) {
                logout()
                throw new Error("Session expirée, reconnectez-vous.")
            }
            if (!r.ok) {
                const d = (data as any).detail
                throw new Error(typeof d === "string" ? d : "Vérifiez les champs.")
            }
            return data
        },
        [apiUrl, token, demo, logout]
    )

    const flash = useCallback((m: string) => {
        setToast(m)
        setTimeout(() => setToast(""), 2600)
    }, [])
    const refresh = useCallback(() => setTick((x) => x + 1), [])
    const ctx: Ctx = { call, flash, refresh, tick, narrow, openAppt: setOpen }

    if (!token && !demo) {
        return (
            <div ref={rootRef} style={{ ...style, width: "100%", minHeight: "100vh", background: PAPER, fontFamily: SANS, color: INK, display: "flex", alignItems: "center", justifyContent: "center" }}>
                <Login apiUrl={apiUrl} onToken={(t) => {
                    try {
                        sessionStorage.setItem(TOKEN_KEY, t)
                    } catch {}
                    setToken(t)
                }} />
            </div>
        )
    }

    return (
        <div ref={rootRef} style={{ ...style, width: "100%", minHeight: "100vh", background: PAPER, fontFamily: SANS, color: INK, display: "flex", flexDirection: narrow ? "column" : "row" }}>
            <nav style={{ background: INK, color: "#fff", width: narrow ? "100%" : 240, flexShrink: 0, boxSizing: "border-box", padding: narrow ? "14px 16px" : "28px 18px", display: "flex", flexDirection: narrow ? "column" : "column", gap: narrow ? 12 : 28, position: "sticky", top: 0, zIndex: 5, height: narrow ? "auto" : "100vh", alignSelf: "flex-start" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10, justifyContent: "space-between" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <Hanger color="#fff" />
                        <div>
                            <div style={{ fontFamily: SERIF, fontSize: 22, lineHeight: 1 }}>Pressing Maria</div>
                            <div style={{ fontSize: 11, opacity: 0.55, letterSpacing: "0.14em", textTransform: "uppercase", marginTop: 3 }}>Console</div>
                        </div>
                    </div>
                    {narrow && <button onClick={logout} style={ghostDark}>Quitter</button>}
                </div>
                <div style={{ display: "flex", flexDirection: narrow ? "row" : "column", gap: 4, overflowX: narrow ? "auto" : "visible", margin: narrow ? "0 -16px" : 0, padding: narrow ? "0 16px" : 0 }}>
                    {TABS.map(([k, label]) => (
                        <button key={k} onClick={() => setTab(k)} style={{ textAlign: "left", whiteSpace: "nowrap", height: 40, padding: "0 14px", borderRadius: 10, border: "none", cursor: "pointer", fontFamily: SANS, fontSize: 14, background: tab === k ? "#fff" : "transparent", color: tab === k ? INK : "rgba(255,255,255,0.75)" }}>
                            {label}
                        </button>
                    ))}
                </div>
                {!narrow && (
                    <div style={{ marginTop: "auto", display: "grid", gap: 8 }}>
                        {demo && <div style={{ fontSize: 12, opacity: 0.55, lineHeight: 1.5 }}>Mode démo — données fictives, rien n’est enregistré.</div>}
                        <button onClick={logout} style={ghostDark}>Se déconnecter</button>
                    </div>
                )}
            </nav>
            <main style={{ flex: 1, minWidth: 0, padding: narrow ? "20px 16px 60px" : "36px 40px 80px", boxSizing: "border-box" }}>
                {tab === "dash" && <Dashboard {...ctx} goTo={setTab} />}
                {tab === "rdv" && <Appointments {...ctx} />}
                {tab === "week" && <Week {...ctx} />}
                {tab === "devis" && <Quotes {...ctx} />}
                {tab === "cat" && <Catalogue {...ctx} />}
                {tab === "set" && <Settings {...ctx} />}
            </main>
            {open && <Detail {...ctx} appt={open} onClose={() => setOpen(null)} onSaved={(a: any) => { setOpen(a); refresh() }} />}
            {toast && (
                <div role="status" style={{ position: "fixed", left: "50%", bottom: 24, transform: "translateX(-50%)", background: INK, color: "#fff", padding: "12px 18px", borderRadius: 999, fontSize: 14, zIndex: 100, boxShadow: "0 10px 30px rgba(0,0,0,0.2)" }}>{toast}</div>
            )}
        </div>
    )
}

type Ctx = {
    call: (path: string, init?: { method?: string; body?: any }) => Promise<any>
    flash: (m: string) => void
    refresh: () => void
    tick: number
    narrow: boolean
    openAppt: (a: any) => void
}

// ------------------------------------------------------------------ Connexion
function Login({ apiUrl, onToken }: { apiUrl: string; onToken: (t: string) => void }) {
    const [pw, setPw] = useState("")
    const [err, setErr] = useState("")
    const [busy, setBusy] = useState(false)
    const submit = async (e: React.FormEvent) => {
        e.preventDefault()
        setBusy(true)
        setErr("")
        try {
            const r = await fetch(apiUrl.replace(/\/$/, "") + "/admin/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ password: pw }) })
            const data = await r.json().catch(() => ({}))
            if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Connexion impossible.")
            onToken(data.token)
        } catch (e: any) {
            setErr(e.message || "Connexion impossible.")
        } finally {
            setBusy(false)
        }
    }
    return (
        <form onSubmit={submit} style={{ ...card, width: "min(380px, calc(100% - 32px))", padding: 32, display: "grid", gap: 16 }}>
            <Hanger color={INK} />
            <div>
                <div style={{ fontFamily: SERIF, fontSize: 36, lineHeight: 1 }}>Console</div>
                <div style={{ color: MUTED, fontSize: 14, marginTop: 6 }}>Pressing Maria — accès réservé.</div>
            </div>
            <input type="password" autoFocus autoComplete="current-password" placeholder="Mot de passe" value={pw} onChange={(e) => setPw(e.target.value)} style={input} />
            {err && <div style={{ color: "#9A3B2E", fontSize: 13 }}>{err}</div>}
            <button disabled={busy || !pw} style={{ ...btn, opacity: busy || !pw ? 0.5 : 1 }}>{busy ? "Connexion…" : "Entrer"}</button>
        </form>
    )
}

// ------------------------------------------------------------------ Tableau de bord
function Dashboard(p: Ctx & { goTo: (t: Tab) => void }) {
    const [stats, setStats] = useState<any>(null)
    const [pending, setPending] = useState<any[]>([])
    const [today, setToday] = useState<any[]>([])
    const [ready, setReady] = useState<any[]>([])
    const [err, setErr] = useState("")
    useEffect(() => {
        const d = parisToday()
        Promise.all([
            p.call("/admin/stats"),
            p.call("/admin/rendez-vous?status=en_attente"),
            p.call(`/admin/rendez-vous?from=${d}&to=${d}&status=en_attente,confirme,en_cours`),
            p.call("/admin/rendez-vous?status=pret"),
        ])
            .then(([s, a, b, c]) => {
                setStats(s)
                setPending(a.items)
                setToday(b.items)
                setReady(c.items)
            })
            .catch((e) => setErr(e.message))
    }, [p.tick])

    const quick = async (a: any, status: string) => {
        try {
            await p.call(`/admin/rendez-vous/${a.id}`, { method: "PATCH", body: { status, notify: true } })
            p.flash(status === "confirme" ? `${a.ref} confirmé — client prévenu` : `${a.ref} refusé — client prévenu`)
            p.refresh()
        } catch (e: any) {
            p.flash(e.message)
        }
    }

    const tiles = stats
        ? [
              ["À confirmer", stats.a_confirmer, "rdv"],
              ["Aujourd’hui", stats.aujourd_hui, "week"],
              ["7 prochains jours", stats.semaine, "week"],
              ["En cours", stats.en_cours, "rdv"],
              ["Prêts à récupérer", stats.prets, "rdv"],
              ["Devis à traiter", stats.devis_nouveaux, "devis"],
              ["Encaissé ce mois", euros(stats.ca_mois_cents), "rdv"],
          ]
        : []
    return (
        <div style={{ display: "grid", gap: 28 }}>
            <Title title="Bonjour Maria" sub={frDate(parisToday(), true)} />
            {err && <ErrorBox text={err} />}
            <div style={{ display: "grid", gridTemplateColumns: `repeat(auto-fill, minmax(${p.narrow ? 140 : 170}px, 1fr))`, gap: 12 }}>
                {tiles.map(([label, value, to]) => (
                    <button key={label as string} onClick={() => p.goTo(to as Tab)} style={{ ...card, padding: 18, textAlign: "left", cursor: "pointer", fontFamily: SANS, color: INK }}>
                        <div style={{ fontSize: 12, color: MUTED }}>{label}</div>
                        <div style={{ fontFamily: SERIF, fontSize: String(value).length > 6 ? 30 : 40, lineHeight: 1.1, marginTop: 6, whiteSpace: "nowrap" }}>{value as any}</div>
                    </button>
                ))}
            </div>
            <Section title="À confirmer" count={pending.length} empty="Aucune demande en attente.">
                {pending.map((a) => (
                    <Row key={a.id} a={a} onOpen={() => p.openAppt(a)} narrow={p.narrow}>
                        <button onClick={(e) => { e.stopPropagation(); quick(a, "confirme") }} style={btnSm}>Confirmer</button>
                        <button onClick={(e) => { e.stopPropagation(); quick(a, "refuse") }} style={ghostSm}>Refuser</button>
                    </Row>
                ))}
            </Section>
            <Section title="Aujourd’hui" count={today.length} empty="Aucun rendez-vous aujourd’hui.">
                {today.map((a) => <Row key={a.id} a={a} onOpen={() => p.openAppt(a)} narrow={p.narrow} />)}
            </Section>
            <Section title="Prêts, en attente de retrait" count={ready.length} empty="Rien en attente de retrait.">
                {ready.map((a) => (
                    <Row key={a.id} a={a} onOpen={() => p.openAppt(a)} narrow={p.narrow}>
                        <button onClick={(e) => { e.stopPropagation(); quick(a, "termine") }} style={ghostSm}>Récupéré</button>
                    </Row>
                ))}
            </Section>
        </div>
    )
}

// ------------------------------------------------------------------ Liste des rendez-vous
const FILTERS = [
    ["avenir", "À venir"],
    ["en_attente", "À confirmer"],
    ["en_cours", "En cours"],
    ["pret", "Prêts"],
    ["termine", "Récupérés"],
    ["refuse,annule", "Refusés / annulés"],
    ["", "Tous"],
] as const

function Appointments(p: Ctx) {
    const [filter, setFilter] = useState<string>("avenir")
    const [q, setQ] = useState("")
    const [day, setDay] = useState("")
    const [items, setItems] = useState<any[]>([])
    const [err, setErr] = useState("")
    useEffect(() => {
        const params = new URLSearchParams()
        if (filter === "avenir") {
            params.set("status", "en_attente,confirme,en_cours,pret")
            if (!day) params.set("from", parisToday())
        } else if (filter) params.set("status", filter)
        if (day) {
            params.set("from", day)
            params.set("to", day)
        }
        if (q.trim()) params.set("q", q.trim())
        const t = setTimeout(() => {
            p.call(`/admin/rendez-vous?${params}`).then((r) => { setItems(r.items); setErr("") }).catch((e) => setErr(e.message))
        }, 250)
        return () => clearTimeout(t)
    }, [filter, q, day, p.tick])

    // Regroupement par jour.
    const groups = useMemo(() => {
        const g: Record<string, any[]> = {}
        for (const a of items) (g[a.date] = g[a.date] || []).push(a)
        return Object.entries(g)
    }, [items])

    return (
        <div style={{ display: "grid", gap: 20 }}>
            <Title title="Rendez-vous" sub={`${items.length} résultat${items.length > 1 ? "s" : ""}`} />
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {FILTERS.map(([k, label]) => (
                    <button key={k} onClick={() => setFilter(k)} style={chip(filter === k)}>{label}</button>
                ))}
            </div>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <input placeholder="Nom, email, téléphone, référence, ticket…" value={q} onChange={(e) => setQ(e.target.value)} style={{ ...input, flex: "1 1 260px" }} />
                <input type="date" value={day} onChange={(e) => setDay(e.target.value)} style={{ ...input, flex: "0 0 auto", width: 180 }} />
                {day && <button onClick={() => setDay("")} style={ghostSm}>Toutes dates</button>}
            </div>
            {err && <ErrorBox text={err} />}
            {groups.length === 0 && !err && <Empty text="Aucun rendez-vous pour ce filtre." />}
            {groups.map(([d, list]) => (
                <div key={d} style={{ display: "grid", gap: 8 }}>
                    <div style={{ fontSize: 12, letterSpacing: "0.12em", textTransform: "uppercase", color: MUTED, paddingLeft: 4 }}>{frDate(d, true)}</div>
                    <div style={{ ...card, overflow: "hidden" }}>
                        {list.map((a, i) => (
                            <div key={a.id} style={{ borderTop: i ? `1px solid ${LINE}` : "none" }}>
                                <Row a={a} bare onOpen={() => p.openAppt(a)} narrow={p.narrow} />
                            </div>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    )
}

// ------------------------------------------------------------------ Semaine
function Week(p: Ctx) {
    const [start, setStart] = useState(mondayOf(parisToday()))
    const [items, setItems] = useState<any[]>([])
    const [err, setErr] = useState("")
    const end = addDays(start, 6)
    useEffect(() => {
        p.call(`/admin/rendez-vous?from=${start}&to=${end}&status=en_attente,confirme,en_cours,pret,termine`).then((r) => { setItems(r.items); setErr("") }).catch((e) => setErr(e.message))
    }, [start, p.tick])
    const today = parisToday()
    const days = Array.from({ length: 7 }, (_, i) => addDays(start, i))
    return (
        <div style={{ display: "grid", gap: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", gap: 12, flexWrap: "wrap" }}>
                <Title title="Semaine" sub={`Du ${frDate(start)} au ${frDate(end)}`} />
                <div style={{ display: "flex", gap: 8 }}>
                    <button onClick={() => setStart(addDays(start, -7))} style={ghostSm} aria-label="Semaine précédente">←</button>
                    <button onClick={() => setStart(mondayOf(today))} style={ghostSm}>Aujourd’hui</button>
                    <button onClick={() => setStart(addDays(start, 7))} style={ghostSm} aria-label="Semaine suivante">→</button>
                </div>
            </div>
            {err && <ErrorBox text={err} />}
            <div style={{ display: "grid", gridTemplateColumns: p.narrow ? "1fr" : "repeat(7, minmax(0, 1fr))", gap: 10 }}>
                {days.map((d, i) => {
                    const list = items.filter((a) => a.date === d)
                    return (
                        <div key={d} style={{ ...card, padding: 12, minHeight: p.narrow ? 0 : 320, background: d === today ? "#fff" : "rgba(255,255,255,0.55)", borderColor: d === today ? INK : LINE }}>
                            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 10 }}>
                                <span style={{ fontSize: 12, textTransform: "uppercase", letterSpacing: "0.08em" }}>{JOURS[i].slice(0, 3)}</span>
                                <span style={{ fontFamily: SERIF, fontSize: 26, lineHeight: 1 }}>{new Date(d + "T12:00:00").getDate()}</span>
                            </div>
                            <div style={{ display: "grid", gap: 6 }}>
                                {list.length === 0 && <div style={{ fontSize: 12, color: "#B3AFA7" }}>—</div>}
                                {list.map((a) => {
                                    const s = STATUTS[a.status] || STATUTS.confirme
                                    return (
                                        <button key={a.id} onClick={() => p.openAppt(a)} style={{ textAlign: "left", border: `1px solid ${s.border || "transparent"}`, background: s.bg, color: s.fg, borderRadius: 10, padding: "8px 9px", cursor: "pointer", fontFamily: SANS }}>
                                            <div style={{ fontSize: 12, fontWeight: 600, fontVariantNumeric: "tabular-nums" }}>{a.time}{a.kind === "collecte" ? " · collecte" : ""}</div>
                                            <div style={{ fontSize: 12, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.customer_name}</div>
                                        </button>
                                    )
                                })}
                            </div>
                        </div>
                    )
                })}
            </div>
        </div>
    )
}

// ------------------------------------------------------------------ Détail d'un rendez-vous
function Detail(p: Ctx & { appt: any; onClose: () => void; onSaved: (a: any) => void }) {
    const a = p.appt
    const [f, setF] = useState<any>({})
    const [notify, setNotify] = useState(true)
    const [busy, setBusy] = useState(false)
    const [err, setErr] = useState("")
    useEffect(() => {
        setF({ date: a.date, time: a.time, message_client: a.message_client || "", admin_note: a.admin_note || "", final: fromCents(a.final_cents), ticket: a.ticket || "", ready_on: a.ready_on || "", paid: !!a.paid })
        setErr("")
    }, [a.id, a.status])
    useEffect(() => {
        const k = (e: KeyboardEvent) => e.key === "Escape" && p.onClose()
        window.addEventListener("keydown", k)
        return () => window.removeEventListener("keydown", k)
    }, [])

    const save = async (status?: string) => {
        setBusy(true)
        setErr("")
        const body: any = {
            message_client: f.message_client, admin_note: f.admin_note, ticket: f.ticket,
            final_cents: f.final === "" ? null : toCents(f.final), ready_on: f.ready_on || null, paid: f.paid, notify,
        }
        if (f.date !== a.date || f.time !== a.time) {
            body.date = f.date
            body.time = f.time
        }
        if (status) body.status = status
        try {
            const r = await p.call(`/admin/rendez-vous/${a.id}`, { method: "PATCH", body })
            p.flash(status ? `${STATUTS[status]?.label || status}${notify ? " — client prévenu" : ""}` : "Enregistré")
            p.onSaved(r)
        } catch (e: any) {
            setErr(e.message)
        } finally {
            setBusy(false)
        }
    }
    const next = NEXT[a.status]
    const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value })

    return (
        <div onClick={p.onClose} style={{ position: "fixed", inset: 0, background: "rgba(14,14,14,0.35)", zIndex: 50, display: "flex", justifyContent: "flex-end" }}>
            <aside onClick={(e) => e.stopPropagation()} role="dialog" aria-label={`Rendez-vous ${a.ref}`} style={{ width: "min(520px, 100%)", height: "100%", overflowY: "auto", background: PAPER, boxSizing: "border-box", padding: p.narrow ? 20 : 32, display: "grid", gap: 22, alignContent: "start", fontFamily: SANS, color: INK }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start", gap: 12 }}>
                    <div>
                        <div style={{ fontSize: 12, color: MUTED, letterSpacing: "0.1em" }}>{a.ref}</div>
                        <div style={{ fontFamily: SERIF, fontSize: 36, lineHeight: 1.05, marginTop: 4 }}>{a.customer_name}</div>
                        <div style={{ marginTop: 8 }}><Badge status={a.status} /></div>
                    </div>
                    <button onClick={p.onClose} aria-label="Fermer" style={{ ...ghostSm, width: 40, padding: 0 }}>✕</button>
                </div>

                <Pipeline status={a.status} />

                <div style={{ ...card, padding: 18, display: "grid", gap: 6, fontSize: 14, lineHeight: 1.5 }}>
                    <div><b>{a.kind === "collecte" ? "Collecte à domicile" : "Dépôt en boutique"}</b> · {frDate(a.date, true)} à {a.time}{a.express ? " · Express" : ""}</div>
                    {a.address && <div>{a.address}</div>}
                    <div><a href={`tel:${a.customer_phone}`} style={{ color: INK }}>{a.customer_phone}</a> · <a href={`mailto:${a.customer_email}`} style={{ color: INK }}>{a.customer_email}</a></div>
                    {a.notes && <div style={{ color: MUTED, fontStyle: "italic" }}>« {a.notes} »</div>}
                </div>

                <div style={{ display: "grid", gap: 6 }}>
                    <Label>Articles annoncés</Label>
                    <div style={{ ...card, padding: "6px 18px" }}>
                        {(a.items || []).length === 0 && <div style={{ padding: "10px 0", color: MUTED, fontSize: 14 }}>Aucun article précisé.</div>}
                        {(a.items || []).map((it: any, i: number) => (
                            <div key={i} style={{ display: "flex", justifyContent: "space-between", gap: 10, padding: "10px 0", borderTop: i ? `1px solid ${LINE}` : "none", fontSize: 14 }}>
                                <span>{it.qty} × {it.name}</span>
                                <span style={{ color: it.on_quote ? MUTED : INK, whiteSpace: "nowrap" }}>{it.on_quote ? "sur devis" : (it.from_price ? "dès " : "") + euros((it.unit_price_cents || 0) * it.qty)}</span>
                            </div>
                        ))}
                        <div style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderTop: `1px solid ${LINE}`, fontWeight: 600, fontSize: 14 }}>
                            <span>Estimation</span><span>{euros(a.estimated_cents)}</span>
                        </div>
                    </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                    <Field label="Date"><input type="date" value={f.date || ""} onChange={set("date")} style={input} /></Field>
                    <Field label="Heure"><input type="time" step={900} value={f.time || ""} onChange={set("time")} style={input} /></Field>
                    <Field label="Prix final (€)"><input inputMode="decimal" placeholder={fromCents(a.estimated_cents)} value={f.final ?? ""} onChange={set("final")} style={input} /></Field>
                    <Field label="N° de ticket"><input value={f.ticket ?? ""} onChange={set("ticket")} style={input} /></Field>
                    <Field label="Prêt le"><input type="date" value={f.ready_on || ""} onChange={set("ready_on")} style={input} /></Field>
                    <label style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 14, alignSelf: "end", height: 46 }}>
                        <input type="checkbox" checked={!!f.paid} onChange={set("paid")} style={{ width: 18, height: 18, accentColor: INK }} /> Payé
                    </label>
                </div>
                <Field label="Message au client (inclus dans l’email)">
                    <textarea rows={3} value={f.message_client ?? ""} onChange={set("message_client")} placeholder="Ex. : la tache sur le col part au second passage, prévoir 24 h de plus." style={{ ...input, height: "auto", padding: 12, resize: "vertical" }} />
                </Field>
                <Field label="Note interne (jamais envoyée)">
                    <textarea rows={2} value={f.admin_note ?? ""} onChange={set("admin_note")} style={{ ...input, height: "auto", padding: 12, resize: "vertical" }} />
                </Field>

                {err && <ErrorBox text={err} />}
                <label style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 14 }}>
                    <input type="checkbox" checked={notify} onChange={(e) => setNotify(e.target.checked)} style={{ width: 18, height: 18, accentColor: INK }} />
                    Prévenir le client par email au changement de statut
                </label>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                    {next && <button disabled={busy} onClick={() => save(next.status)} style={btn}>{next.label}</button>}
                    {a.status === "en_attente" && <button disabled={busy} onClick={() => save("refuse")} style={ghost}>Refuser</button>}
                    <button disabled={busy} onClick={() => save()} style={ghost}>Enregistrer</button>
                    {["confirme", "en_attente"].includes(a.status) && <button disabled={busy} onClick={() => save("annule")} style={{ ...ghost, color: "#9A3B2E" }}>Annuler le RDV</button>}
                </div>
                <Field label="Changer le statut manuellement">
                    <select value={a.status} onChange={(e) => save(e.target.value)} style={input}>
                        {Object.entries(STATUTS).map(([k, s]) => <option key={k} value={k}>{s.label}</option>)}
                    </select>
                </Field>
                {(a.history || []).length > 0 && (
                    <div style={{ display: "grid", gap: 6 }}>
                        <Label>Historique</Label>
                        {[...a.history].reverse().map((h: any, i: number) => (
                            <div key={i} style={{ fontSize: 13, color: MUTED, display: "flex", gap: 10 }}>
                                <span style={{ fontVariantNumeric: "tabular-nums", whiteSpace: "nowrap" }}>{new Date(h.at).toLocaleString("fr-FR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" })}</span>
                                <span>{STATUTS[h.status]?.label || h.status} · {h.by === "admin" ? "vous" : h.by}</span>
                            </div>
                        ))}
                    </div>
                )}
            </aside>
        </div>
    )
}

function Pipeline({ status }: { status: string }) {
    const steps = ["en_attente", "confirme", "en_cours", "pret", "termine"]
    const idx = steps.indexOf(status)
    if (idx < 0) return null
    return (
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
            {steps.map((s, i) => (
                <React.Fragment key={s}>
                    <div style={{ display: "grid", justifyItems: "center", gap: 6, flex: "0 0 auto" }}>
                        <span style={{ width: 12, height: 12, borderRadius: 99, border: `1px solid ${INK}`, background: i <= idx ? INK : "transparent" }} />
                        <span style={{ fontSize: 10, color: i <= idx ? INK : MUTED, whiteSpace: "nowrap" }}>{STATUTS[s].label}</span>
                    </div>
                    {i < steps.length - 1 && <span style={{ flex: 1, height: 1, background: i < idx ? INK : LINE, marginBottom: 16 }} />}
                </React.Fragment>
            ))}
        </div>
    )
}

// ------------------------------------------------------------------ Devis
function Quotes(p: Ctx) {
    const [filter, setFilter] = useState("nouveau")
    const [items, setItems] = useState<any[]>([])
    const [err, setErr] = useState("")
    useEffect(() => {
        p.call(`/admin/devis${filter ? `?status=${filter}` : ""}`).then((r) => { setItems(r.items); setErr("") }).catch((e) => setErr(e.message))
    }, [filter, p.tick])
    return (
        <div style={{ display: "grid", gap: 20 }}>
            <Title title="Devis" sub="Demandes de prix envoyées depuis la page Tarifs" />
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {[["nouveau", "Nouvelles"], ["repondu", "Répondues"], ["accepte", "Acceptées"], ["clos", "Closes"], ["", "Toutes"]].map(([k, l]) => (
                    <button key={k} onClick={() => setFilter(k)} style={chip(filter === k)}>{l}</button>
                ))}
            </div>
            {err && <ErrorBox text={err} />}
            {items.length === 0 && !err && <Empty text="Aucune demande ici." />}
            <div style={{ display: "grid", gridTemplateColumns: p.narrow ? "1fr" : "repeat(auto-fill, minmax(380px, 1fr))", gap: 14 }}>
                {items.map((q) => <QuoteCard key={q.id} q={q} {...p} />)}
            </div>
        </div>
    )
}

function QuoteCard(p: Ctx & { q: any }) {
    const { q } = p
    const [price, setPrice] = useState(fromCents(q.price_cents))
    const [reply, setReply] = useState(q.reply || "")
    const [busy, setBusy] = useState(false)
    const send = async (extra: any) => {
        setBusy(true)
        try {
            await p.call(`/admin/devis/${q.id}`, { method: "PATCH", body: { price_cents: price === "" ? null : toCents(price), reply, ...extra } })
            p.flash(extra.send ? "Réponse envoyée au client" : "Enregistré")
            p.refresh()
        } catch (e: any) {
            p.flash(e.message)
        } finally {
            setBusy(false)
        }
    }
    return (
        <div style={{ ...card, padding: 20, display: "grid", gap: 12, alignContent: "start" }}>
            <div style={{ display: "flex", justifyContent: "space-between", gap: 10 }}>
                <div>
                    <div style={{ fontWeight: 600 }}>{q.customer_name}</div>
                    <div style={{ fontSize: 13, color: MUTED }}>{q.ref} · {q.created_at ? new Date(q.created_at).toLocaleDateString("fr-FR") : ""}{q.category ? ` · ${q.category}` : ""}</div>
                </div>
                <span style={{ ...pill, alignSelf: "start" }}>{({ nouveau: "Nouvelle", repondu: "Répondue", accepte: "Acceptée", clos: "Close" } as any)[q.status] || q.status}</span>
            </div>
            <div style={{ fontSize: 14, lineHeight: 1.55, whiteSpace: "pre-wrap", background: PAPER, borderRadius: 12, padding: 12 }}>{q.description}</div>
            <div style={{ fontSize: 13 }}>
                <a href={`mailto:${q.customer_email}`} style={{ color: INK }}>{q.customer_email}</a>{q.customer_phone ? <> · <a href={`tel:${q.customer_phone}`} style={{ color: INK }}>{q.customer_phone}</a></> : null}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "140px 1fr", gap: 10, alignItems: "start" }}>
                <Field label="Prix (€)"><input inputMode="decimal" value={price} onChange={(e) => setPrice(e.target.value)} style={input} /></Field>
                <Field label="Réponse"><textarea rows={3} value={reply} onChange={(e) => setReply(e.target.value)} placeholder="Bonjour, pour cette robe en soie…" style={{ ...input, height: "auto", padding: 12, resize: "vertical" }} /></Field>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button disabled={busy} onClick={() => send({ send: true })} style={btnSm}>{q.replied_at ? "Renvoyer la réponse" : "Envoyer la réponse"}</button>
                <button disabled={busy} onClick={() => send({})} style={ghostSm}>Enregistrer</button>
                {q.status !== "accepte" && <button disabled={busy} onClick={() => send({ status: "accepte" })} style={ghostSm}>Acceptée</button>}
                {q.status !== "clos" && <button disabled={busy} onClick={() => send({ status: "clos" })} style={ghostSm}>Clore</button>}
            </div>
        </div>
    )
}

// ------------------------------------------------------------------ Catalogue
const EMPTY_SERVICE = { category: "", name: "", description: "", price: "", from_price: false, unit: "pièce", on_quote: false, delay: "", active: true }

function Catalogue(p: Ctx) {
    const [items, setItems] = useState<any[]>([])
    const [adding, setAdding] = useState<any>(null)
    const [err, setErr] = useState("")
    useEffect(() => {
        p.call("/admin/catalogue").then((r) => { setItems(r.items); setErr("") }).catch((e) => setErr(e.message))
    }, [p.tick])
    const cats = useMemo(() => Array.from(new Set(items.map((s) => s.category))), [items])
    return (
        <div style={{ display: "grid", gap: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "end", gap: 12, flexWrap: "wrap" }}>
                <Title title="Catalogue" sub="Les prix affichés sur la page Tarifs et dans la prise de rendez-vous" />
                <button onClick={() => setAdding({ ...EMPTY_SERVICE, category: cats[0] || "" })} style={btnSm}>+ Ajouter un article</button>
            </div>
            {err && <ErrorBox text={err} />}
            <datalist id="pm-cats">{cats.map((c) => <option key={c} value={c} />)}</datalist>
            {adding && (
                <div style={{ ...card, padding: 16, borderColor: INK }}>
                    <ServiceEditor {...p} s={adding} isNew onDone={() => { setAdding(null); p.refresh() }} />
                </div>
            )}
            {cats.map((c) => (
                <div key={c} style={{ display: "grid", gap: 8 }}>
                    <div style={{ fontFamily: SERIF, fontSize: 26 }}>{c}</div>
                    <div style={{ ...card, overflow: "hidden" }}>
                        {items.filter((s) => s.category === c).map((s, i) => (
                            <div key={s.id} style={{ borderTop: i ? `1px solid ${LINE}` : "none", padding: "12px 16px" }}>
                                <ServiceEditor {...p} s={{ ...s, price: fromCents(s.price_cents) }} onDone={p.refresh} />
                            </div>
                        ))}
                    </div>
                </div>
            ))}
        </div>
    )
}

function ServiceEditor(p: Ctx & { s: any; isNew?: boolean; onDone: () => void }) {
    const [s, setS] = useState<any>(p.s)
    const [busy, setBusy] = useState(false)
    useEffect(() => setS(p.s), [p.s.id, p.s.price_cents, p.s.name, p.s.active])
    const dirty = JSON.stringify(s) !== JSON.stringify(p.s)
    const set = (k: string) => (e: any) => setS({ ...s, [k]: e.target.type === "checkbox" ? e.target.checked : e.target.value })
    const save = async () => {
        setBusy(true)
        const body = {
            category: s.category.trim(), name: s.name.trim(), description: s.description || "", unit: s.unit || "pièce", delay: s.delay || "",
            price_cents: s.on_quote || s.price === "" ? null : toCents(s.price), from_price: !!s.from_price, on_quote: !!s.on_quote, active: !!s.active,
        }
        try {
            if (p.isNew) await p.call("/admin/catalogue", { method: "POST", body })
            else await p.call(`/admin/catalogue/${s.id}`, { method: "PATCH", body: { ...body, position: s.position } })
            p.flash(p.isNew ? "Article ajouté" : "Article mis à jour")
            p.onDone()
        } catch (e: any) {
            p.flash(e.message)
        } finally {
            setBusy(false)
        }
    }
    const del = async () => {
        if (!window.confirm(`Supprimer « ${s.name} » du catalogue ?`)) return
        try {
            await p.call(`/admin/catalogue/${s.id}`, { method: "DELETE" })
            p.flash("Article supprimé")
            p.onDone()
        } catch (e: any) {
            p.flash(e.message)
        }
    }
    const sm = { ...input, height: 38, fontSize: 14 }
    return (
        <div style={{ display: "grid", gap: 8, opacity: s.active ? 1 : 0.55 }}>
            <div style={{ display: "grid", gridTemplateColumns: p.narrow ? "1fr 1fr" : "minmax(0,2.2fr) 110px 100px minmax(0,1fr) auto", gap: 8, alignItems: "center" }}>
                <input aria-label="Nom" placeholder="Nom de l’article" value={s.name} onChange={set("name")} style={{ ...sm, gridColumn: p.narrow ? "1 / -1" : undefined, fontWeight: 500 }} />
                <input aria-label="Prix en euros" placeholder={s.on_quote ? "devis" : "Prix €"} disabled={s.on_quote} inputMode="decimal" value={s.on_quote ? "" : s.price} onChange={set("price")} style={sm} />
                <input aria-label="Unité" placeholder="pièce" value={s.unit} onChange={set("unit")} style={sm} />
                {p.isNew ? <input list="pm-cats" aria-label="Catégorie" placeholder="Catégorie" value={s.category} onChange={set("category")} style={sm} /> : <input aria-label="Délai" placeholder="Délai (ex. 48 h)" value={s.delay || ""} onChange={set("delay")} style={sm} />}
                <div style={{ display: "flex", gap: 6, gridColumn: p.narrow ? "1 / -1" : undefined, justifyContent: "flex-end" }}>
                    {(dirty || p.isNew) && <button disabled={busy || !s.name || !s.category} onClick={save} style={btnSm}>{p.isNew ? "Ajouter" : "Enregistrer"}</button>}
                    {p.isNew ? <button onClick={p.onDone} style={ghostSm}>Annuler</button> : <button onClick={del} aria-label="Supprimer" style={{ ...ghostSm, padding: "0 12px" }}>Suppr.</button>}
                </div>
            </div>
            <div style={{ display: "flex", gap: 16, flexWrap: "wrap", fontSize: 13, color: MUTED, alignItems: "center" }}>
                <label style={check}><input type="checkbox" checked={!!s.from_price} onChange={set("from_price")} style={box} /> « dès »</label>
                <label style={check}><input type="checkbox" checked={!!s.on_quote} onChange={set("on_quote")} style={box} /> Sur devis</label>
                <label style={check}><input type="checkbox" checked={!!s.active} onChange={set("active")} style={box} /> Visible</label>
                <input aria-label="Description" placeholder="Description courte (facultatif)" value={s.description || ""} onChange={set("description")} style={{ ...sm, height: 32, flex: "1 1 200px", fontSize: 13 }} />
            </div>
        </div>
    )
}

// ------------------------------------------------------------------ Réglages
function Settings(p: Ctx) {
    const [data, setData] = useState<any>(null)
    const [hours, setHours] = useState<string[]>([])
    const [closed, setClosed] = useState("")
    const [err, setErr] = useState("")
    useEffect(() => {
        p.call("/admin/reglages").then((r) => {
            setData(r)
            setHours(Array.from({ length: 7 }, (_, i) => (r.horaires[String(i)] || []).map((x: string[]) => `${x[0]}-${x[1]}`).join(", ")))
            setErr("")
        }).catch((e) => setErr(e.message))
    }, [])
    if (err) return <ErrorBox text={err} />
    if (!data) return <Empty text="Chargement…" />
    const b = data.boutique
    const ag = data.agenda
    const setB = (k: string) => (e: any) => setData({ ...data, boutique: { ...b, [k]: e.target.value } })
    const setA = (k: string, v: any) => setData({ ...data, agenda: { ...ag, [k]: v } })
    const put = async (key: string, value: any) => {
        try {
            const r = await p.call(`/admin/reglages/${key}`, { method: "PUT", body: value })
            setData({ ...data, [key]: r })
            p.flash("Réglages enregistrés")
        } catch (e: any) {
            p.flash(e.message)
        }
    }
    const saveHours = () => {
        const out: Record<string, string[][]> = {}
        hours.forEach((line, i) => {
            out[String(i)] = line.split(",").map((x) => x.trim()).filter(Boolean).map((x) => x.replace(/h/gi, ":").split(/\s*[-–]\s*/).map((t) => t.length === 4 ? "0" + t : t)).filter((r) => r.length === 2) as string[][]
        })
        put("horaires", out)
    }
    const num = (k: string, v: string) => setA(k, v === "" ? 0 : parseInt(v, 10) || 0)
    return (
        <div style={{ display: "grid", gap: 24, maxWidth: 860 }}>
            <Title title="Réglages" sub="Ces informations alimentent le site et les emails" />

            <Panel title="Boutique" onSave={() => put("boutique", b)}>
                <Grid narrow={p.narrow}>
                    <Field label="Nom"><input value={b.name || ""} onChange={setB("name")} style={input} /></Field>
                    <Field label="Téléphone"><input value={b.phone || ""} onChange={setB("phone")} style={input} /></Field>
                    <Field label="Adresse" wide><input value={b.address || ""} onChange={setB("address")} style={input} /></Field>
                    <Field label="Email de contact"><input value={b.email || ""} onChange={setB("email")} style={input} /></Field>
                    <Field label="Lien Google Maps"><input value={b.maps_url || ""} onChange={setB("maps_url")} style={input} /></Field>
                    <Field label="Instagram"><input value={b.instagram || ""} onChange={setB("instagram")} style={input} /></Field>
                    <Field label="Accroche"><input value={b.tagline || ""} onChange={setB("tagline")} style={input} /></Field>
                    <Field label="Présentation" wide><textarea rows={3} value={b.description || ""} onChange={setB("description")} style={{ ...input, height: "auto", padding: 12 }} /></Field>
                </Grid>
            </Panel>

            <Panel title="Horaires d’ouverture" hint="Format : 08:30-13:00, 14:30-19:30 — laisser vide pour fermé." onSave={saveHours}>
                <div style={{ display: "grid", gap: 8 }}>
                    {JOURS.map((j, i) => (
                        <div key={j} style={{ display: "grid", gridTemplateColumns: "110px 1fr", gap: 10, alignItems: "center" }}>
                            <span style={{ fontSize: 14 }}>{j}</span>
                            <input value={hours[i] || ""} placeholder="Fermé" onChange={(e) => setHours(hours.map((h, k) => (k === i ? e.target.value : h)))} style={input} />
                        </div>
                    ))}
                </div>
            </Panel>

            <Panel title="Rendez-vous" onSave={() => put("agenda", ag)}>
                <Grid narrow={p.narrow}>
                    <Field label="Durée d’un créneau (min)"><input type="number" min={10} step={5} value={ag.slot_minutes} onChange={(e) => num("slot_minutes", e.target.value)} style={input} /></Field>
                    <Field label="Délai minimum avant RDV (min)"><input type="number" min={0} step={15} value={ag.min_notice_minutes} onChange={(e) => num("min_notice_minutes", e.target.value)} style={input} /></Field>
                    <Field label="Dépôts par créneau"><input type="number" min={0} value={ag.capacity?.depot ?? 0} onChange={(e) => setA("capacity", { ...ag.capacity, depot: parseInt(e.target.value, 10) || 0 })} style={input} /></Field>
                    <Field label="Collectes par créneau"><input type="number" min={0} value={ag.capacity?.collecte ?? 0} onChange={(e) => setA("capacity", { ...ag.capacity, collecte: parseInt(e.target.value, 10) || 0 })} style={input} /></Field>
                    <Field label="Réservable jusqu’à (jours)"><input type="number" min={1} max={120} value={ag.max_days_ahead} onChange={(e) => num("max_days_ahead", e.target.value)} style={input} /></Field>
                    <Field label="Supplément express (%)"><input type="number" min={0} max={300} value={ag.express_fee_percent} onChange={(e) => num("express_fee_percent", e.target.value)} style={input} /></Field>
                    <Field label="Frais de collecte (€)"><input inputMode="decimal" value={fromCents(ag.collecte_fee_cents)} onChange={(e) => setA("collecte_fee_cents", toCents(e.target.value) ?? 0)} style={input} /></Field>
                    <Field label="Zone de collecte"><input value={ag.collecte_zone || ""} onChange={(e) => setA("collecte_zone", e.target.value)} style={input} /></Field>
                </Grid>
                <div style={{ display: "flex", gap: 20, flexWrap: "wrap", marginTop: 14, fontSize: 14 }}>
                    <label style={check}><input type="checkbox" checked={!!ag.collecte_enabled} onChange={(e) => setA("collecte_enabled", e.target.checked)} style={box} /> Proposer la collecte à domicile</label>
                    <label style={check}><input type="checkbox" checked={!!ag.auto_confirm} onChange={(e) => setA("auto_confirm", e.target.checked)} style={box} /> Confirmer automatiquement les rendez-vous</label>
                </div>
                <div style={{ marginTop: 18, display: "grid", gap: 8 }}>
                    <Label>Jours de fermeture exceptionnelle</Label>
                    <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                        <input type="date" value={closed} onChange={(e) => setClosed(e.target.value)} style={{ ...input, width: 180 }} />
                        <button disabled={!closed} onClick={() => { setA("closed_dates", Array.from(new Set([...(ag.closed_dates || []), closed])).sort()); setClosed("") }} style={ghostSm}>Ajouter</button>
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                        {(ag.closed_dates || []).map((d: string) => (
                            <button key={d} onClick={() => setA("closed_dates", ag.closed_dates.filter((x: string) => x !== d))} style={{ ...pill, cursor: "pointer" }} title="Retirer">{frDate(d)} ✕</button>
                        ))}
                        {!(ag.closed_dates || []).length && <span style={{ fontSize: 13, color: MUTED }}>Aucune.</span>}
                    </div>
                </div>
            </Panel>
        </div>
    )
}

// ------------------------------------------------------------------ Petits composants
function Title({ title, sub }: { title: string; sub?: string }) {
    return (
        <div>
            <h1 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 48, lineHeight: 1, margin: 0 }}>{title}</h1>
            {sub && <div style={{ color: MUTED, fontSize: 14, marginTop: 8, textTransform: "none" }}>{sub}</div>}
        </div>
    )
}
function Section({ title, count, empty, children }: { title: string; count: number; empty: string; children: React.ReactNode }) {
    return (
        <div style={{ display: "grid", gap: 10 }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                <span style={{ fontFamily: SERIF, fontSize: 28 }}>{title}</span>
                <span style={{ fontSize: 13, color: MUTED }}>{count}</span>
            </div>
            {count === 0 ? <Empty text={empty} /> : <div style={{ display: "grid", gap: 8 }}>{children}</div>}
        </div>
    )
}
function Row({ a, onOpen, narrow, bare, children }: { a: any; onOpen: () => void; narrow: boolean; bare?: boolean; children?: React.ReactNode }) {
    const n = (a.items || []).reduce((s: number, it: any) => s + (it.service_id ? it.qty : 0), 0)
    return (
        <div onClick={onOpen} role="button" tabIndex={0} onKeyDown={(e) => e.key === "Enter" && onOpen()} style={{ ...(bare ? {} : card), padding: "14px 16px", display: "grid", gridTemplateColumns: narrow ? "1fr auto" : "150px minmax(0,1.4fr) minmax(0,1fr) auto auto", gap: narrow ? 6 : 16, alignItems: "center", cursor: "pointer" }}>
            <div style={{ fontVariantNumeric: "tabular-nums", fontSize: 14, whiteSpace: "nowrap" }}>
                <b>{a.time}</b> <span style={{ color: MUTED }}>{narrow ? frDate(a.date) : frDate(a.date).replace(/\.$/, "")}</span>
            </div>
            {narrow && <span style={{ justifySelf: "end" }}><Badge status={a.status} /></span>}
            <div style={{ minWidth: 0, gridColumn: narrow ? "1 / -1" : undefined }}>
                <div style={{ fontWeight: 500, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{a.customer_name}</div>
                <div style={{ fontSize: 12, color: MUTED }}>{a.ref}{a.ticket ? ` · ticket ${a.ticket}` : ""}</div>
            </div>
            <div style={{ fontSize: 13, color: MUTED, minWidth: 0, gridColumn: narrow ? "1 / -1" : undefined, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {a.kind === "collecte" ? "Collecte" : "Dépôt"} · {n} article{n > 1 ? "s" : ""}{a.express ? " · Express" : ""} · {a.final_cents == null && !a.estimated_cents && (a.items || []).some((it: any) => it.on_quote) ? "sur devis" : euros(a.final_cents ?? a.estimated_cents)}
            </div>
            {!narrow && <Badge status={a.status} />}
            {children && <div style={{ display: "flex", gap: 6, gridColumn: narrow ? "1 / -1" : undefined }}>{children}</div>}
        </div>
    )
}
function Badge({ status }: { status: string }) {
    const s = STATUTS[status] || { label: status, bg: SOFT, fg: INK }
    return <span style={{ ...pill, background: s.bg, color: s.fg, borderColor: s.border || "transparent", justifySelf: "start" }}>{s.label}</span>
}
function Panel({ title, hint, onSave, children }: { title: string; hint?: string; onSave: () => void; children: React.ReactNode }) {
    return (
        <div style={{ ...card, padding: 24 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "start", gap: 12, marginBottom: 18 }}>
                <div>
                    <div style={{ fontFamily: SERIF, fontSize: 28, lineHeight: 1 }}>{title}</div>
                    {hint && <div style={{ fontSize: 13, color: MUTED, marginTop: 6 }}>{hint}</div>}
                </div>
                <button onClick={onSave} style={btnSm}>Enregistrer</button>
            </div>
            {children}
        </div>
    )
}
function Grid({ narrow, children }: { narrow: boolean; children: React.ReactNode }) {
    return <div style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 1fr", gap: 12 }}>{children}</div>
}
function Field({ label, wide, children }: { label: string; wide?: boolean; children: React.ReactNode }) {
    return (
        <label style={{ display: "grid", gap: 6, gridColumn: wide ? "1 / -1" : undefined, minWidth: 0 }}>
            <Label>{label}</Label>
            {children}
        </label>
    )
}
const Label = ({ children }: { children: React.ReactNode }) => <span style={{ fontSize: 12, color: MUTED }}>{children}</span>
const Empty = ({ text }: { text: string }) => <div style={{ ...card, padding: 20, color: MUTED, fontSize: 14, background: "transparent", borderStyle: "dashed" }}>{text}</div>
const ErrorBox = ({ text }: { text: string }) => <div style={{ ...card, padding: 14, color: "#9A3B2E", borderColor: "rgba(154,59,46,0.35)", fontSize: 14 }}>{text}</div>

function Hanger({ color }: { color: string }) {
    return (
        <svg width="34" height="24" viewBox="0 0 34 24" fill="none" stroke={color} strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
            <path d="M17 7.5V6.2c0-1 .8-1.4 1.6-2a2.6 2.6 0 1 0-4.2-2" />
            <path d="M17 7.5 2.2 18.6c-.9.7-.4 2.1.7 2.1h28.2c1.1 0 1.6-1.4.7-2.1L17 7.5Z" />
        </svg>
    )
}

// ------------------------------------------------------------------ Styles
const card: React.CSSProperties = { background: "#fff", border: `1px solid ${LINE}`, borderRadius: 18, boxSizing: "border-box" }
const input: React.CSSProperties = { height: 46, borderRadius: 12, border: `1px solid ${LINE}`, background: "#fff", padding: "0 14px", fontFamily: SANS, fontSize: 15, color: INK, outline: "none", width: "100%", boxSizing: "border-box", minWidth: 0 }
const btn: React.CSSProperties = { height: 46, padding: "0 22px", borderRadius: 999, border: "none", background: INK, color: "#fff", fontFamily: SANS, fontSize: 14, fontWeight: 500, cursor: "pointer" }
const ghost: React.CSSProperties = { ...btn, background: "transparent", color: INK, border: `1px solid ${LINE}` }
const btnSm: React.CSSProperties = { ...btn, height: 36, padding: "0 16px", fontSize: 13, whiteSpace: "nowrap" }
const ghostSm: React.CSSProperties = { ...ghost, height: 36, padding: "0 14px", fontSize: 13, whiteSpace: "nowrap", background: "#fff" }
const ghostDark: React.CSSProperties = { height: 36, padding: "0 14px", borderRadius: 999, border: "1px solid rgba(255,255,255,0.25)", background: "transparent", color: "#fff", fontFamily: SANS, fontSize: 13, cursor: "pointer" }
const pill: React.CSSProperties = { display: "inline-flex", alignItems: "center", height: 26, padding: "0 10px", borderRadius: 999, fontSize: 12, border: `1px solid ${LINE}`, background: "#fff", color: INK, whiteSpace: "nowrap", fontFamily: SANS }
const check: React.CSSProperties = { display: "inline-flex", alignItems: "center", gap: 6, cursor: "pointer" }
const box: React.CSSProperties = { width: 16, height: 16, accentColor: INK, margin: 0 }
const chip = (on: boolean): React.CSSProperties => ({ height: 36, padding: "0 14px", borderRadius: 999, border: `1px solid ${on ? INK : LINE}`, background: on ? INK : "#fff", color: on ? "#fff" : INK, fontFamily: SANS, fontSize: 13, cursor: "pointer" })

// ------------------------------------------------------------------ Démo (éditeur Framer)
function demoCall(ref: React.MutableRefObject<any>, path: string, init?: { method?: string; body?: any }) {
    if (!ref.current) ref.current = buildDemo()
    const db = ref.current
    const [p, qs] = path.split("?")
    const params = new URLSearchParams(qs || "")
    const method = init?.method || "GET"
    const body = init?.body || {}
    const today = parisToday()
    if (p === "/admin/stats") {
        const live = db.rdv.filter((a: any) => !["refuse", "annule"].includes(a.status))
        return Promise.resolve({
            a_confirmer: db.rdv.filter((a: any) => a.status === "en_attente").length,
            aujourd_hui: live.filter((a: any) => a.date === today).length,
            semaine: live.filter((a: any) => a.date >= today && a.date <= addDays(today, 6)).length,
            en_cours: db.rdv.filter((a: any) => a.status === "en_cours").length,
            prets: db.rdv.filter((a: any) => a.status === "pret").length,
            devis_nouveaux: db.devis.filter((q: any) => q.status === "nouveau").length,
            ca_mois_cents: 184250,
        })
    }
    if (p === "/admin/rendez-vous") {
        const st = (params.get("status") || "").split(",").filter(Boolean)
        const from = params.get("from"), to = params.get("to"), q = (params.get("q") || "").toLowerCase()
        const items = db.rdv
            .filter((a: any) => (!st.length || st.includes(a.status)) && (!from || a.date >= from) && (!to || a.date <= to) && (!q || (a.customer_name + a.ref + a.customer_email).toLowerCase().includes(q)))
            .sort((x: any, y: any) => (x.date + x.time).localeCompare(y.date + y.time))
        return Promise.resolve({ items })
    }
    const mr = p.match(/^\/admin\/rendez-vous\/(\d+)$/)
    if (mr && method === "PATCH") {
        const a = db.rdv.find((x: any) => x.id === +mr[1])
        const { notify, ...rest } = body
        if (rest.status && rest.status !== a.status) a.history = [...a.history, { at: new Date().toISOString(), status: rest.status, by: "admin" }]
        Object.assign(a, rest)
        return Promise.resolve({ ...a })
    }
    if (p === "/admin/devis") {
        const st = params.get("status")
        return Promise.resolve({ items: db.devis.filter((q: any) => !st || st.split(",").includes(q.status)) })
    }
    const md = p.match(/^\/admin\/devis\/(\d+)$/)
    if (md) {
        const q = db.devis.find((x: any) => x.id === +md[1])
        const { send, ...rest } = body
        Object.assign(q, rest)
        if (send) Object.assign(q, { status: q.status === "nouveau" ? "repondu" : q.status, replied_at: new Date().toISOString() })
        return Promise.resolve({ ...q })
    }
    if (p === "/admin/catalogue") {
        if (method === "POST") {
            const s = { ...body, id: Date.now(), position: db.cat.length + 1 }
            db.cat.push(s)
            return Promise.resolve(s)
        }
        return Promise.resolve({ items: db.cat })
    }
    const mc = p.match(/^\/admin\/catalogue\/(\d+)$/)
    if (mc) {
        const i = db.cat.findIndex((x: any) => x.id === +mc[1])
        if (method === "DELETE") db.cat.splice(i, 1)
        else Object.assign(db.cat[i], body)
        return Promise.resolve({ ok: true })
    }
    if (p === "/admin/reglages") return Promise.resolve(JSON.parse(JSON.stringify(db.settings)))
    const ms = p.match(/^\/admin\/reglages\/(\w+)$/)
    if (ms) {
        db.settings[ms[1]] = body
        return Promise.resolve(body)
    }
    return Promise.reject(new Error("Démo : route inconnue"))
}

function buildDemo() {
    const t = parisToday()
    const it = (name: string, qty: number, cents: number | null) => ({ service_id: 1, name, qty, unit_price_cents: cents, on_quote: cents == null, from_price: false })
    const mk = (id: number, d: number, time: string, name: string, status: string, items: any[], extra: any = {}) => {
        const est = items.reduce((s, x) => s + (x.unit_price_cents || 0) * x.qty, 0)
        return {
            id, ref: "PM-" + (482910 + id * 37).toString(36).toUpperCase().slice(0, 6), kind: "depot", date: addDays(t, d), time, weekday: "", status, items,
            estimated_cents: est, final_cents: null, express: false, message_client: "", ready_on: null, customer_name: name,
            customer_email: name.split(" ")[0].toLowerCase() + "@exemple.fr", customer_phone: "06 12 34 56 7" + id, address: "", notes: "",
            admin_note: "", ticket: "", paid: false, history: [{ at: new Date().toISOString(), status: "en_attente", by: "client" }], created_at: new Date().toISOString(), ...extra,
        }
    }
    return {
        rdv: [
            mk(1, 0, "09:00", "Camille Laurent", "confirme", [it("Chemise", 5, 450), it("Pantalon", 2, 900)]),
            mk(2, 0, "11:30", "Hugo Bernard", "en_attente", [it("Costume 2 pièces", 1, 1890)], { express: true, notes: "Pour un mariage samedi." }),
            mk(3, 0, "15:00", "Inès Moreau", "en_cours", [it("Robe longue", 1, 1600), it("Housse de couette", 1, 1450)], { ticket: "1043" }),
            mk(4, 1, "08:30", "Léa Petit", "en_attente", [it("Manteau laine", 1, 1950)], { kind: "collecte", address: "8 avenue du Parc, 75011 Paris" }),
            mk(5, 1, "17:30", "Nora Haddad", "en_attente", [it("Robe de mariée", 1, null)]),
            mk(6, 2, "10:00", "Paul Girard", "confirme", [it("Chemise", 10, 450)]),
            mk(7, 3, "18:00", "Sacha Robert", "confirme", [it("Rideaux (le m²)", 6, 800)]),
            mk(8, -2, "14:30", "Julie Fontaine", "pret", [it("Veste", 2, 1100)], { final_cents: 2200, ticket: "1038", ready_on: t }),
            mk(9, -3, "09:30", "Marc Lefèvre", "pret", [it("Couette", 1, 2400)], { final_cents: 2400, ticket: "1031" }),
            mk(10, -6, "16:00", "Emma Roux", "termine", [it("Chemise", 3, 450)], { final_cents: 1350, paid: true }),
        ],
        devis: [
            { id: 1, ref: "DV-K3P9QX", customer_name: "Nora Haddad", customer_email: "nora@exemple.fr", customer_phone: "06 98 76 54 32", category: "Spécial", description: "Robe de mariée en soie avec traîne, une petite tache de vin sur le bas. Possible avant le 20 ?", status: "nouveau", price_cents: null, reply: "", replied_at: null, created_at: new Date().toISOString() },
            { id: 2, ref: "DV-M8T2LA", customer_name: "Atelier Rive", customer_email: "contact@exemple.fr", customer_phone: "", category: "Linge de maison", description: "Nappes et serviettes pour un restaurant, environ 40 pièces par semaine.", status: "nouveau", price_cents: null, reply: "", replied_at: null, created_at: new Date().toISOString() },
            { id: 3, ref: "DV-B1R7ZE", customer_name: "Thomas Vidal", customer_email: "thomas@exemple.fr", customer_phone: "", category: "Cuir & daim", description: "Blouson en daim, col taché.", status: "repondu", price_cents: 4500, reply: "Bonjour, comptez 45 € et 10 jours.", replied_at: new Date().toISOString(), created_at: new Date().toISOString() },
        ],
        cat: [
            ["Chemises & hauts", "Chemise", 450], ["Chemises & hauts", "Pull", 750], ["Costumes & tailleurs", "Costume 2 pièces", 1890], ["Costumes & tailleurs", "Veste", 1100],
            ["Robes", "Robe simple", 1100], ["Robes", "Robe de mariée", null], ["Manteaux", "Manteau laine", 1950], ["Linge de maison", "Housse de couette", 1450],
        ].map(([c, n, p], i) => ({ id: i + 1, category: c, name: n, description: "", price_cents: p, from_price: c === "Robes", unit: "pièce", on_quote: p == null, delay: "48 h", position: i + 1, active: true })),
        settings: {
            boutique: { name: "Pressing Maria", tagline: "Le soin de vos vêtements, à la main.", description: "Pressing artisanal du quartier.", address: "12 rue de l’Exemple, 75000 Paris", phone: "01 23 45 67 89", email: "", maps_url: "", instagram: "" },
            horaires: { "0": [["08:30", "13:00"], ["14:30", "19:30"]], "1": [["08:30", "13:00"], ["14:30", "19:30"]], "2": [["08:30", "13:00"], ["14:30", "19:30"]], "3": [["08:30", "13:00"], ["14:30", "19:30"]], "4": [["08:30", "13:00"], ["14:30", "19:30"]], "5": [["09:00", "13:00"]], "6": [] },
            agenda: { slot_minutes: 30, capacity: { depot: 3, collecte: 1 }, collecte_enabled: true, collecte_fee_cents: 500, collecte_zone: "Paris et petite couronne", min_notice_minutes: 120, max_days_ahead: 30, closed_dates: [addDays(t, 20)], express_fee_percent: 50, auto_confirm: false },
        },
    }
}

PM_Admin.defaultProps = {
    apiUrl: "https://navire-app-api.onrender.com/pressing-maria",
    demo: false,
}

addPropertyControls(PM_Admin, {
    apiUrl: { type: ControlType.String, title: "API" },
    demo: { type: ControlType.Boolean, title: "Démo" },
})
