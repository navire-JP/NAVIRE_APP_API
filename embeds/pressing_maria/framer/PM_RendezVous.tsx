// PRESSING MARIA — prise de rendez-vous (page /rendez-vous).
// ====================================================================
// Code File Framer « PM_RendezVous ». Largeur Fill, hauteur Fit content.
// Parcours : articles (facultatif) → dépôt ou collecte → date et heure →
// coordonnées → confirmation (référence + lien de suivi). Les créneaux et le
// catalogue viennent de l'API (/pressing-maria/*) ; le créneau est revérifié au
// moment de réserver.
// - /rendez-vous?date=AAAA-MM-JJ : jour présélectionné (depuis l'Agenda).
// - /rendez-vous?ref=PM-XXXXXX&t=… : suivi d'un rendez-vous (lien de l'email),
//   avec annulation tant qu'il n'est pas traité.
// Dans l'éditeur Framer, des données de démonstration s'affichent.

import * as React from "react"
import { useEffect, useMemo, useState } from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const INK = "#0E0E0E"
const PAPER = "#F4F2ED"
const MUTED = "#6B6862"
const LINE = "rgba(14,14,14,0.12)"
const SOFT = "#EAE7E0"
const SERIF = '"Instrument Serif", "Times New Roman", serif'
const SANS = '"Inter", system-ui, sans-serif'

type Service = { id: number; category: string; name: string; description: string; price_cents: number | null; from_price: boolean; unit: string; on_quote: boolean; delay: string }
type Category = { name: string; services: Service[] }
type Slot = { time: string; remaining: number; available: boolean }
type Day = { date: string; weekday: string; open: boolean; slots: Slot[]; available: number }
type Info = { boutique: any; horaires: any[]; collecte: { enabled: boolean; fee_cents: number; zone: string }; express_fee_percent: number; auto_confirm: boolean }

interface Props {
    apiUrl: string
    phone: string
    demo: boolean
    style?: React.CSSProperties
}

const euros = (c: number | null | undefined) => (c == null ? "Sur devis" : (c / 100).toFixed(2).replace(".", ",") + " €")
const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
const JOURS_COURTS = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
const parseIso = (s: string) => {
    const [y, m, d] = s.split("-").map(Number)
    return new Date(y, m - 1, d)
}
const longDate = (s: string) => {
    const d = parseIso(s)
    return `${["dimanche", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi"][d.getDay()]} ${d.getDate()} ${MOIS[d.getMonth()]}`
}
const unitLabel = (u: string) => (u && u !== "pièce" ? ` / ${u}` : "")

async function api(base: string, path: string, init?: RequestInit) {
    const r = await fetch(base.replace(/\/$/, "") + path, {
        ...init,
        headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) {
        const d = (data as any).detail
        throw new Error(typeof d === "string" ? d : Array.isArray(d) ? d.map((x: any) => x.msg).join(" · ") : "Une erreur est survenue.")
    }
    return data
}

/**
 * @framerSupportedLayoutWidth fixed
 * @framerSupportedLayoutHeight auto
 */
export default function PM_RendezVous(props: Props) {
    const { apiUrl, phone, style } = props
    const demo = props.demo || RenderTarget.current() === RenderTarget.canvas
    const [narrow, setNarrow] = useState(false)
    const rootRef = React.useRef<HTMLDivElement>(null)

    const [info, setInfo] = useState<Info | null>(null)
    const [cats, setCats] = useState<Category[]>([])
    const [loadError, setLoadError] = useState("")
    const [step, setStep] = useState(0)
    const [cart, setCart] = useState<Record<number, number>>({})
    const [openCat, setOpenCat] = useState<string>("")
    const [kind, setKind] = useState<"depot" | "collecte">("depot")
    const [express, setExpress] = useState(false)
    const [days, setDays] = useState<Day[]>([])
    const [daysLoading, setDaysLoading] = useState(false)
    const [month, setMonth] = useState(() => {
        const d = new Date()
        return new Date(d.getFullYear(), d.getMonth(), 1)
    })
    const [date, setDate] = useState("")
    const [time, setTime] = useState("")
    const [form, setForm] = useState({ name: "", email: "", phone: "", address: "", notes: "", website: "" })
    const [sending, setSending] = useState(false)
    const [error, setError] = useState("")
    const [done, setDone] = useState<any>(null)
    const [tracking, setTracking] = useState<any>(null)
    const [track, setTrack] = useState<{ ref: string; t: string } | null>(null)

    // Largeur réelle de l'embed (et non de l'écran).
    useEffect(() => {
        const el = rootRef.current
        if (!el) return
        const ro = new ResizeObserver(() => setNarrow(el.getBoundingClientRect().width < 820))
        ro.observe(el)
        return () => ro.disconnect()
    }, [])

    useEffect(() => {
        if (demo) {
            setInfo(DEMO_INFO)
            setCats(DEMO_CATS)
            setOpenCat(DEMO_CATS[0].name)
            setDays(demoDays())
            return
        }
        const q = new URLSearchParams(window.location.search)
        const ref = q.get("ref"), t = q.get("t")
        if (ref && t) {
            setTrack({ ref, t })
            api(apiUrl, `/rendez-vous/${encodeURIComponent(ref)}?t=${encodeURIComponent(t)}`)
                .then(setTracking)
                .catch((e) => setLoadError(e.message))
            return
        }
        const d = q.get("date")
        if (d && /^\d{4}-\d{2}-\d{2}$/.test(d)) {
            setDate(d)
            const p = parseIso(d)
            setMonth(new Date(p.getFullYear(), p.getMonth(), 1))
        }
        Promise.all([api(apiUrl, "/info"), api(apiUrl, "/catalogue")])
            .then(([i, c]) => {
                setInfo(i)
                setCats(c.categories || [])
                setOpenCat(c.categories?.[0]?.name || "")
            })
            .catch(() => setLoadError("La réservation en ligne est momentanément indisponible."))
    }, [apiUrl, demo])

    // Créneaux du mois affiché (et des jours suivants pour le mois en cours).
    useEffect(() => {
        if (demo || track) return
        const today = new Date()
        const start = month < new Date(today.getFullYear(), today.getMonth(), 1) ? today : month
        const from = start < today ? today : start
        setDaysLoading(true)
        api(apiUrl, `/creneaux?kind=${kind}&from=${iso(from)}&days=42`)
            .then((r) => setDays(r.days || []))
            .catch(() => setDays([]))
            .finally(() => setDaysLoading(false))
    }, [apiUrl, demo, kind, month, track])

    const services = useMemo(() => {
        const m: Record<number, Service> = {}
        cats.forEach((c) => c.services.forEach((s) => (m[s.id] = s)))
        return m
    }, [cats])

    const lines = Object.entries(cart)
        .filter(([, q]) => q > 0)
        .map(([id, qty]) => ({ s: services[Number(id)], qty }))
        .filter((l) => l.s)
    const subtotal = lines.reduce((a, l) => a + (l.s.on_quote || l.s.price_cents == null ? 0 : l.s.price_cents * l.qty), 0)
    const hasQuote = lines.some((l) => l.s.on_quote || l.s.price_cents == null)
    const expressFee = express ? Math.round((subtotal * (info?.express_fee_percent || 0)) / 100) : 0
    const collecteFee = kind === "collecte" ? info?.collecte.fee_cents || 0 : 0
    const total = subtotal + expressFee + collecteFee
    const dayMap = useMemo(() => Object.fromEntries(days.map((d) => [d.date, d])), [days])
    const selectedDay = date ? dayMap[date] : undefined

    const setQty = (id: number, d: number) => setCart((c) => ({ ...c, [id]: Math.max(0, Math.min(50, (c[id] || 0) + d)) }))

    const submit = async () => {
        setError("")
        if (form.name.trim().length < 2) return setError("Indiquez votre nom.")
        if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(form.email.trim())) return setError("Adresse email invalide.")
        if (form.phone.replace(/\D/g, "").length < 6) return setError("Indiquez un numéro de téléphone.")
        if (kind === "collecte" && form.address.trim().length < 8) return setError("Indiquez l'adresse de collecte.")
        if (demo) {
            setDone({ ref: "PM-DEMO42", date, time, kind, status: "en_attente", estimated_cents: total, token: "" })
            setStep(4)
            return
        }
        setSending(true)
        try {
            const r = await api(apiUrl, "/rendez-vous", {
                method: "POST",
                body: JSON.stringify({
                    kind, date, time, express, ...form,
                    items: lines.map((l) => ({ service_id: l.s.id, qty: l.qty })),
                }),
            })
            setDone(r)
            setStep(4)
            try {
                localStorage.setItem("pm_last_rdv", JSON.stringify({ ref: r.ref, t: r.token }))
            } catch {}
            rootRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
        } catch (e: any) {
            setError(e.message)
            if (/créneau/i.test(e.message)) {
                setTime("")
                setStep(2)
            }
        } finally {
            setSending(false)
        }
    }

    const cancel = async () => {
        if (!track) return
        if (!window.confirm("Annuler ce rendez-vous ?")) return
        try {
            setTracking(await api(apiUrl, `/rendez-vous/${encodeURIComponent(track.ref)}/annuler?t=${encodeURIComponent(track.t)}`, { method: "POST" }))
        } catch (e: any) {
            setLoadError(e.message)
        }
    }

    const wrap: React.CSSProperties = { ...style, width: "100%", fontFamily: SANS, color: INK, boxSizing: "border-box" }

    // ---------------- Suivi d'un rendez-vous ----------------
    if (track) {
        return (
            <div ref={rootRef} style={wrap}>
                <div style={{ ...card, maxWidth: 640, margin: "0 auto", padding: narrow ? 24 : 40 }}>
                    <Eyebrow>Suivi de rendez-vous</Eyebrow>
                    {loadError && <Notice>{loadError}</Notice>}
                    {!tracking && !loadError && <p style={{ color: MUTED }}>Chargement…</p>}
                    {tracking && (
                        <>
                            <h2 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 44, margin: "6px 0 4px" }}>{STATUS[tracking.status]?.label || tracking.status}</h2>
                            <p style={{ color: MUTED, margin: "0 0 24px" }}>{STATUS[tracking.status]?.text}</p>
                            <Pipeline status={tracking.status} />
                            <div style={{ borderTop: `1px solid ${LINE}`, marginTop: 24, paddingTop: 20, display: "grid", gap: 10 }}>
                                <Row k="Référence" v={tracking.ref} />
                                <Row k={tracking.kind === "collecte" ? "Collecte" : "Dépôt"} v={`${longDate(tracking.date)} à ${tracking.time}`} />
                                {tracking.address && <Row k="Adresse" v={tracking.address} />}
                                {tracking.ready_on && <Row k="Prêt le" v={longDate(tracking.ready_on)} />}
                                <Row k={tracking.final_cents != null ? "Montant" : "Estimation"} v={euros(tracking.final_cents ?? tracking.estimated_cents)} />
                            </div>
                            {tracking.message_client && <div style={{ marginTop: 20, padding: 16, background: PAPER, borderRadius: 12, lineHeight: 1.5 }}>« {tracking.message_client} » — Maria</div>}
                            {tracking.can_cancel && (
                                <button onClick={cancel} style={{ ...btnGhost, marginTop: 24 }}>Annuler le rendez-vous</button>
                            )}
                        </>
                    )}
                </div>
            </div>
        )
    }

    if (loadError) {
        return (
            <div ref={rootRef} style={wrap}>
                <div style={{ ...card, maxWidth: 640, margin: "0 auto", padding: 32 }}>
                    <h3 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 32, margin: "0 0 8px" }}>Oups.</h3>
                    <p style={{ color: MUTED, lineHeight: 1.6, margin: 0 }}>
                        {loadError} Appelez-nous au <a href={`tel:${phone.replace(/\s/g, "")}`} style={{ color: INK }}>{phone}</a>, on vous trouve un créneau.
                    </p>
                </div>
            </div>
        )
    }

    const STEPS = ["Articles", "Mode", "Créneau", "Coordonnées"]
    const canNext = [true, true, !!(date && time), true][step]

    // ---------------- Parcours ----------------
    return (
        <div ref={rootRef} style={wrap}>
            {step < 4 && (
                <div style={{ display: "flex", gap: narrow ? 6 : 10, marginBottom: 28, flexWrap: "wrap" }}>
                    {STEPS.map((s, i) => (
                        <button
                            key={s}
                            onClick={() => i < step && setStep(i)}
                            style={{
                                ...chip, cursor: i < step ? "pointer" : "default",
                                background: i === step ? INK : "transparent",
                                color: i === step ? "#fff" : i < step ? INK : MUTED,
                                borderColor: i <= step ? INK : LINE,
                            }}
                        >
                            <span style={{ opacity: 0.6, marginRight: 6 }}>{i + 1}</span>
                            {s}
                        </button>
                    ))}
                </div>
            )}

            <div style={{ display: "grid", gridTemplateColumns: narrow || step === 4 ? "1fr" : "minmax(0,1fr) 340px", gap: 24, alignItems: "start" }}>
                <div style={{ ...card, padding: narrow ? 20 : 32, minWidth: 0 }}>
                    {step === 0 && (
                        <>
                            <H>Qu’apportez-vous ?</H>
                            <Sub>Facultatif : cela nous aide à préparer votre passage et donne une estimation. Vous pouvez aussi passer directement à la suite.</Sub>
                            <div style={{ display: "grid", gap: 8, marginTop: 20 }}>
                                {cats.map((c) => {
                                    const open = openCat === c.name
                                    const count = c.services.reduce((a, s) => a + (cart[s.id] || 0), 0)
                                    return (
                                        <div key={c.name} style={{ border: `1px solid ${open ? INK : LINE}`, borderRadius: 14, overflow: "hidden" }}>
                                            <button onClick={() => setOpenCat(open ? "" : c.name)} style={{ ...rowBtn }}>
                                                <span style={{ fontWeight: 500 }}>{c.name}</span>
                                                <span style={{ display: "flex", alignItems: "center", gap: 10, color: MUTED, fontSize: 13 }}>
                                                    {count > 0 && <span style={{ background: INK, color: "#fff", borderRadius: 999, padding: "2px 8px", fontSize: 12 }}>{count}</span>}
                                                    <Chevron open={open} />
                                                </span>
                                            </button>
                                            {open && (
                                                <div style={{ borderTop: `1px solid ${LINE}` }}>
                                                    {c.services.map((s) => (
                                                        <div key={s.id} style={{ display: "flex", alignItems: "center", gap: 12, padding: "12px 16px", borderBottom: `1px solid ${LINE}` }}>
                                                            <div style={{ flex: 1, minWidth: 0 }}>
                                                                <div style={{ fontSize: 15 }}>{s.name}</div>
                                                                <div style={{ fontSize: 13, color: MUTED }}>
                                                                    {s.on_quote || s.price_cents == null ? "Sur devis" : `${s.from_price ? "dès " : ""}${euros(s.price_cents)}${unitLabel(s.unit)}`}
                                                                    {s.delay ? ` · ${s.delay}` : ""}
                                                                </div>
                                                            </div>
                                                            <Stepper value={cart[s.id] || 0} onMinus={() => setQty(s.id, -1)} onPlus={() => setQty(s.id, 1)} />
                                                        </div>
                                                    ))}
                                                </div>
                                            )}
                                        </div>
                                    )
                                })}
                            </div>
                        </>
                    )}

                    {step === 1 && (
                        <>
                            <H>Dépôt ou collecte ?</H>
                            <Sub>Passez au pressing à l’heure choisie, ou on vient chercher vos vêtements chez vous.</Sub>
                            <div style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 1fr", gap: 12, marginTop: 20 }}>
                                <Choice active={kind === "depot"} onClick={() => { setKind("depot"); setTime("") }} title="Dépôt en boutique" text={info?.boutique?.address || "Au pressing"} badge="Gratuit" icon={<HangerIcon />} />
                                <Choice
                                    active={kind === "collecte"}
                                    disabled={!info?.collecte.enabled}
                                    onClick={() => { if (info?.collecte.enabled) { setKind("collecte"); setTime("") } }}
                                    title="Collecte à domicile"
                                    text={info?.collecte.enabled ? info.collecte.zone || "À votre porte" : "Bientôt disponible"}
                                    badge={info?.collecte.enabled ? `+ ${euros(info.collecte.fee_cents)}` : ""}
                                    icon={<BagIcon />}
                                />
                            </div>
                            {!!info?.express_fee_percent && (
                                <label style={{ display: "flex", alignItems: "center", gap: 14, marginTop: 16, padding: 16, border: `1px solid ${express ? INK : LINE}`, borderRadius: 14, cursor: "pointer" }}>
                                    <Toggle on={express} onChange={setExpress} />
                                    <span style={{ flex: 1 }}>
                                        <span style={{ display: "block", fontWeight: 500 }}>Express 24 h</span>
                                        <span style={{ fontSize: 13, color: MUTED }}>Prêt le lendemain · + {info.express_fee_percent} % sur les articles</span>
                                    </span>
                                </label>
                            )}
                        </>
                    )}

                    {step === 2 && (
                        <>
                            <H>Quel jour, quelle heure ?</H>
                            <Sub>{kind === "collecte" ? "Heure de passage du coursier." : "Heure à laquelle vous passez déposer vos vêtements."}</Sub>
                            <Calendar month={month} setMonth={setMonth} dayMap={dayMap} value={date} loading={daysLoading} onPick={(d) => { setDate(d); setTime("") }} />
                            {date && (
                                <div style={{ marginTop: 24 }}>
                                    <div style={{ fontSize: 13, color: MUTED, marginBottom: 10, textTransform: "none" }}>{longDate(date).replace(/^./, (c) => c.toUpperCase())}</div>
                                    {!selectedDay || !selectedDay.slots.some((s) => s.available) ? (
                                        <div style={{ color: MUTED, fontSize: 14 }}>Aucun créneau libre ce jour-là.</div>
                                    ) : (
                                        <div style={{ display: "grid", gridTemplateColumns: `repeat(auto-fill, minmax(${narrow ? 72 : 84}px, 1fr))`, gap: 8 }}>
                                            {selectedDay.slots.map((s) => (
                                                <button
                                                    key={s.time}
                                                    disabled={!s.available}
                                                    onClick={() => setTime(s.time)}
                                                    style={{
                                                        height: 44, borderRadius: 10, fontFamily: SANS, fontSize: 14, cursor: s.available ? "pointer" : "not-allowed",
                                                        border: `1px solid ${time === s.time ? INK : LINE}`,
                                                        background: time === s.time ? INK : "#fff",
                                                        color: time === s.time ? "#fff" : s.available ? INK : "#BDBAB3",
                                                        textDecoration: s.available ? "none" : "line-through",
                                                        fontVariantNumeric: "tabular-nums",
                                                    }}
                                                >
                                                    {s.time}
                                                </button>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            )}
                        </>
                    )}

                    {step === 3 && (
                        <>
                            <H>Vos coordonnées</H>
                            <Sub>Pour vous confirmer le rendez-vous et vous prévenir quand c’est prêt. Rien d’autre.</Sub>
                            <div style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 1fr", gap: 12, marginTop: 20 }}>
                                <Field label="Nom" value={form.name} onChange={(v) => setForm({ ...form, name: v })} autoComplete="name" />
                                <Field label="Téléphone" value={form.phone} onChange={(v) => setForm({ ...form, phone: v })} type="tel" autoComplete="tel" />
                                <div style={{ gridColumn: narrow ? "auto" : "1 / -1" }}>
                                    <Field label="Email" value={form.email} onChange={(v) => setForm({ ...form, email: v })} type="email" autoComplete="email" />
                                </div>
                                {kind === "collecte" && (
                                    <div style={{ gridColumn: narrow ? "auto" : "1 / -1" }}>
                                        <Field label="Adresse de collecte" value={form.address} onChange={(v) => setForm({ ...form, address: v })} autoComplete="street-address" placeholder="N°, rue, code postal, ville — étage, digicode" />
                                    </div>
                                )}
                                <div style={{ gridColumn: narrow ? "auto" : "1 / -1" }}>
                                    <Field label="Précisions (facultatif)" value={form.notes} onChange={(v) => setForm({ ...form, notes: v })} textarea placeholder="Taches, tissu délicat, pli de pantalon, ourlet…" />
                                </div>
                            </div>
                            <input tabIndex={-1} autoComplete="off" aria-hidden value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} style={{ position: "absolute", left: -9999, width: 1, height: 1, opacity: 0 }} name="website" />
                        </>
                    )}

                    {step === 4 && done && (
                        <div style={{ textAlign: "center", padding: narrow ? "8px 0" : "24px 0" }}>
                            <div style={{ display: "inline-flex", width: 72, height: 72, borderRadius: 999, border: `1px solid ${INK}`, alignItems: "center", justifyContent: "center", marginBottom: 20 }}>
                                <HangerIcon size={34} />
                            </div>
                            <h2 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: narrow ? 40 : 56, margin: "0 0 8px", lineHeight: 1 }}>
                                {done.status === "confirme" ? "C’est réservé." : "Demande envoyée."}
                            </h2>
                            <p style={{ color: MUTED, margin: "0 auto 28px", maxWidth: 440, lineHeight: 1.6 }}>
                                {done.status === "confirme"
                                    ? "Votre rendez-vous est confirmé. Un email récapitulatif vient de partir."
                                    : "Maria confirme votre rendez-vous très vite. Vous recevez un email à chaque étape."}
                            </p>
                            <div style={{ display: "inline-grid", gap: 10, textAlign: "left", padding: 24, border: `1px dashed ${INK}`, borderRadius: 16, minWidth: narrow ? 0 : 360 }}>
                                <Row k="Référence" v={<b style={{ letterSpacing: "0.06em" }}>{done.ref}</b>} />
                                <Row k={done.kind === "collecte" ? "Collecte" : "Dépôt"} v={`${longDate(done.date)} · ${done.time}`} />
                                <Row k="Estimation" v={hasQuote ? `${euros(done.estimated_cents)} + devis` : euros(done.estimated_cents)} />
                            </div>
                            <div style={{ display: "flex", gap: 10, justifyContent: "center", marginTop: 28, flexWrap: "wrap" }}>
                                {done.token && <a href={`?ref=${done.ref}&t=${done.token}`} style={btnPrimary}>Suivre mon rendez-vous</a>}
                                <a href="/" style={btnGhost}>Retour à l’accueil</a>
                            </div>
                        </div>
                    )}

                    {error && <Notice>{error}</Notice>}

                    {step < 4 && (
                        <div style={{ display: "flex", justifyContent: "space-between", marginTop: 28, gap: 12 }}>
                            {step > 0 ? <button onClick={() => setStep(step - 1)} style={btnGhost}>Retour</button> : <span />}
                            {step < 3 ? (
                                <button disabled={!canNext} onClick={() => { setError(""); setStep(step + 1) }} style={{ ...btnPrimary, opacity: canNext ? 1 : 0.35, cursor: canNext ? "pointer" : "not-allowed" }}>
                                    {step === 0 && lines.length === 0 ? "Passer cette étape" : "Continuer"}
                                </button>
                            ) : (
                                <button disabled={sending} onClick={submit} style={{ ...btnPrimary, opacity: sending ? 0.5 : 1 }}>
                                    {sending ? "Envoi…" : info?.auto_confirm ? "Réserver" : "Envoyer la demande"}
                                </button>
                            )}
                        </div>
                    )}
                </div>

                {step < 4 && (
                    <aside style={{ ...card, padding: 24, position: narrow ? "static" : "sticky", top: 96, background: INK, color: "#fff", borderColor: INK }}>
                        <div style={{ fontSize: 12, letterSpacing: "0.2em", textTransform: "uppercase", opacity: 0.6, marginBottom: 14 }}>Récapitulatif</div>
                        <div style={{ display: "grid", gap: 10, fontSize: 14 }}>
                            {lines.length === 0 && <div style={{ opacity: 0.6 }}>Aucun article choisi : estimation faite au comptoir.</div>}
                            {lines.map((l) => (
                                <div key={l.s.id} style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                                    <span>{l.qty} × {l.s.name}</span>
                                    <span style={{ opacity: 0.8, whiteSpace: "nowrap", fontVariantNumeric: "tabular-nums" }}>{l.s.on_quote || l.s.price_cents == null ? "devis" : euros(l.s.price_cents * l.qty)}</span>
                                </div>
                            ))}
                            {express && expressFee > 0 && <SumRow k="Express 24 h" v={euros(expressFee)} />}
                            {kind === "collecte" && <SumRow k="Collecte à domicile" v={euros(collecteFee)} />}
                        </div>
                        <div style={{ borderTop: "1px solid rgba(255,255,255,0.2)", marginTop: 16, paddingTop: 16, display: "grid", gap: 8, fontSize: 14 }}>
                            <SumRow k="Mode" v={kind === "collecte" ? "Collecte" : "Dépôt en boutique"} />
                            <SumRow k="Créneau" v={date ? `${longDate(date)}${time ? " · " + time : ""}` : "—"} />
                        </div>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginTop: 18 }}>
                            <span style={{ opacity: 0.7, fontSize: 14 }}>Estimation</span>
                            <span style={{ fontFamily: SERIF, fontSize: 36, fontVariantNumeric: "tabular-nums" }}>{euros(total)}</span>
                        </div>
                        {hasQuote && <div style={{ fontSize: 12, opacity: 0.6, marginTop: 4 }}>+ articles sur devis, chiffrés au dépôt.</div>}
                        <div style={{ fontSize: 12, opacity: 0.5, marginTop: 12, lineHeight: 1.5 }}>Règlement au pressing, à la récupération. Prix définitif après examen des pièces.</div>
                    </aside>
                )}
            </div>
        </div>
    )
}

// ------------------------------------------------------------
// Sous-composants
// ------------------------------------------------------------
const STATUS: Record<string, { label: string; text: string }> = {
    en_attente: { label: "En attente", text: "Maria va confirmer votre créneau." },
    confirme: { label: "Confirmé", text: "Votre rendez-vous est confirmé. À bientôt !" },
    en_cours: { label: "En soin", text: "Vos vêtements sont entre de bonnes mains." },
    pret: { label: "Prêt", text: "Vos vêtements vous attendent au pressing." },
    termine: { label: "Récupéré", text: "Merci, à la prochaine !" },
    refuse: { label: "Indisponible", text: "Ce créneau n’a pas pu être assuré : réservez-en un autre." },
    annule: { label: "Annulé", text: "Ce rendez-vous est annulé." },
}

function Pipeline({ status }: { status: string }) {
    const order = ["en_attente", "confirme", "en_cours", "pret", "termine"]
    const idx = order.indexOf(status)
    const labels = ["Demande", "Confirmé", "En soin", "Prêt", "Récupéré"]
    if (idx < 0) return null
    return (
        <div style={{ display: "flex", alignItems: "center" }}>
            {labels.map((l, i) => (
                <React.Fragment key={l}>
                    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 6, minWidth: 0 }}>
                        <span style={{ width: 12, height: 12, borderRadius: 99, border: `1px solid ${INK}`, background: i <= idx ? INK : "#fff" }} />
                        <span style={{ fontSize: 11, color: i <= idx ? INK : MUTED, whiteSpace: "nowrap" }}>{l}</span>
                    </div>
                    {i < labels.length - 1 && <span style={{ flex: 1, height: 1, background: i < idx ? INK : LINE, margin: "0 4px 18px" }} />}
                </React.Fragment>
            ))}
        </div>
    )
}

function Calendar({ month, setMonth, dayMap, value, onPick, loading }: { month: Date; setMonth: (d: Date) => void; dayMap: Record<string, Day>; value: string; onPick: (d: string) => void; loading: boolean }) {
    const first = new Date(month.getFullYear(), month.getMonth(), 1)
    const offset = (first.getDay() + 6) % 7
    const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate()
    const today = new Date()
    const thisMonth = new Date(today.getFullYear(), today.getMonth(), 1)
    const cells: (Date | null)[] = [...Array(offset).fill(null), ...Array.from({ length: count }, (_, i) => new Date(month.getFullYear(), month.getMonth(), i + 1))]
    return (
        <div style={{ marginTop: 20 }}>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                <button aria-label="Mois précédent" disabled={month <= thisMonth} onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() - 1, 1))} style={{ ...iconBtn, opacity: month <= thisMonth ? 0.3 : 1 }}>‹</button>
                <div style={{ fontFamily: SERIF, fontSize: 26, textTransform: "capitalize" }}>{MOIS[month.getMonth()]} {month.getFullYear()}</div>
                <button aria-label="Mois suivant" onClick={() => setMonth(new Date(month.getFullYear(), month.getMonth() + 1, 1))} style={iconBtn}>›</button>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(7, 1fr)", gap: 4, opacity: loading ? 0.5 : 1, transition: "opacity .2s" }}>
                {JOURS_COURTS.map((j) => (
                    <div key={j} style={{ textAlign: "center", fontSize: 12, color: MUTED, padding: "4px 0 8px" }}>{j}</div>
                ))}
                {cells.map((d, i) => {
                    if (!d) return <span key={i} />
                    const k = iso(d)
                    const info = dayMap[k]
                    const free = info ? info.available : 0
                    const ok = free > 0
                    const sel = value === k
                    return (
                        <button
                            key={k}
                            disabled={!ok}
                            onClick={() => onPick(k)}
                            style={{
                                height: 56, borderRadius: 12, border: `1px solid ${sel ? INK : ok ? LINE : "transparent"}`,
                                background: sel ? INK : ok ? "#fff" : "transparent", color: sel ? "#fff" : ok ? INK : "#C4C1BA",
                                fontFamily: SANS, fontSize: 15, cursor: ok ? "pointer" : "default", position: "relative", fontVariantNumeric: "tabular-nums",
                            }}
                        >
                            {d.getDate()}
                            {ok && <span style={{ position: "absolute", left: "50%", bottom: 6, width: 4, height: 4, marginLeft: -2, borderRadius: 9, background: sel ? "#fff" : free < 4 ? "#BDBAB3" : INK }} />}
                        </button>
                    )
                })}
            </div>
            <div style={{ display: "flex", gap: 16, fontSize: 12, color: MUTED, marginTop: 12 }}>
                <span style={{ display: "flex", alignItems: "center", gap: 6 }}><Dot c={INK} /> Disponible</span>
                <span style={{ display: "flex", alignItems: "center", gap: 6 }}><Dot c="#BDBAB3" /> Presque complet</span>
            </div>
        </div>
    )
}

const Dot = ({ c }: { c: string }) => <span style={{ width: 6, height: 6, borderRadius: 9, background: c, display: "inline-block" }} />

function Choice({ active, onClick, title, text, badge, icon, disabled }: { active: boolean; onClick: () => void; title: string; text: string; badge: string; icon: React.ReactNode; disabled?: boolean }) {
    return (
        <button
            onClick={onClick}
            disabled={disabled}
            style={{
                textAlign: "left", padding: 20, borderRadius: 16, border: `1px solid ${active ? INK : LINE}`, background: active ? INK : "#fff",
                color: active ? "#fff" : INK, cursor: disabled ? "not-allowed" : "pointer", opacity: disabled ? 0.45 : 1, fontFamily: SANS, display: "grid", gap: 14,
            }}
        >
            <span style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                <span style={{ color: active ? "#fff" : INK }}>{icon}</span>
                {badge && <span style={{ fontSize: 12, border: `1px solid ${active ? "rgba(255,255,255,.4)" : LINE}`, borderRadius: 99, padding: "3px 10px" }}>{badge}</span>}
            </span>
            <span>
                <span style={{ display: "block", fontSize: 17, fontWeight: 500 }}>{title}</span>
                <span style={{ display: "block", fontSize: 13, opacity: 0.65, marginTop: 4 }}>{text}</span>
            </span>
        </button>
    )
}

function Stepper({ value, onMinus, onPlus }: { value: number; onMinus: () => void; onPlus: () => void }) {
    return (
        <div style={{ display: "flex", alignItems: "center", border: `1px solid ${value ? INK : LINE}`, borderRadius: 999, height: 36 }}>
            <button aria-label="Retirer" onClick={onMinus} disabled={!value} style={{ ...stepBtn, opacity: value ? 1 : 0.3 }}>−</button>
            <span style={{ minWidth: 20, textAlign: "center", fontSize: 14, fontVariantNumeric: "tabular-nums" }}>{value}</span>
            <button aria-label="Ajouter" onClick={onPlus} style={stepBtn}>+</button>
        </div>
    )
}

function Toggle({ on, onChange }: { on: boolean; onChange: (v: boolean) => void }) {
    return (
        <span role="switch" aria-checked={on} onClick={(e) => { e.preventDefault(); onChange(!on) }} style={{ width: 44, height: 26, borderRadius: 99, background: on ? INK : SOFT, position: "relative", flex: "none", transition: "background .2s" }}>
            <span style={{ position: "absolute", top: 3, left: on ? 21 : 3, width: 20, height: 20, borderRadius: 99, background: "#fff", transition: "left .2s", boxShadow: "0 1px 2px rgba(0,0,0,.2)" }} />
        </span>
    )
}

function Field({ label, value, onChange, type = "text", textarea, placeholder, autoComplete }: { label: string; value: string; onChange: (v: string) => void; type?: string; textarea?: boolean; placeholder?: string; autoComplete?: string }) {
    const st: React.CSSProperties = { width: "100%", boxSizing: "border-box", border: `1px solid ${LINE}`, borderRadius: 12, padding: "12px 14px", fontFamily: SANS, fontSize: 15, color: INK, background: "#fff", outline: "none" }
    return (
        <label style={{ display: "grid", gap: 6, fontSize: 13, color: MUTED }}>
            {label}
            {textarea ? (
                <textarea value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} rows={3} style={{ ...st, resize: "vertical" }} />
            ) : (
                <input value={value} type={type} placeholder={placeholder} autoComplete={autoComplete} onChange={(e) => onChange(e.target.value)} style={{ ...st, height: 46 }} />
            )}
        </label>
    )
}

const H = ({ children }: { children: React.ReactNode }) => <h2 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 40, lineHeight: 1.05, margin: 0 }}>{children}</h2>
const Sub = ({ children }: { children: React.ReactNode }) => <p style={{ color: MUTED, fontSize: 15, lineHeight: 1.6, margin: "10px 0 0", maxWidth: 520 }}>{children}</p>
const Eyebrow = ({ children }: { children: React.ReactNode }) => <div style={{ fontSize: 12, letterSpacing: "0.2em", textTransform: "uppercase", color: MUTED }}>{children}</div>
const Notice = ({ children }: { children: React.ReactNode }) => <div role="alert" style={{ marginTop: 20, padding: "12px 16px", borderRadius: 12, border: `1px solid ${INK}`, background: PAPER, fontSize: 14 }}>{children}</div>
const Row = ({ k, v }: { k: string; v: React.ReactNode }) => (
    <div style={{ display: "flex", justifyContent: "space-between", gap: 24, fontSize: 14 }}>
        <span style={{ color: MUTED }}>{k}</span>
        <span style={{ textAlign: "right", textTransform: "none" }}>{v}</span>
    </div>
)
const SumRow = ({ k, v }: { k: string; v: string }) => (
    <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
        <span style={{ opacity: 0.65 }}>{k}</span>
        <span style={{ textAlign: "right" }}>{v}</span>
    </div>
)
const Chevron = ({ open }: { open: boolean }) => (
    <svg width="14" height="14" viewBox="0 0 14 14" style={{ transform: open ? "rotate(180deg)" : "none", transition: "transform .2s" }}>
        <path d="M3 5l4 4 4-4" fill="none" stroke={INK} strokeWidth="1.5" strokeLinecap="round" />
    </svg>
)
const HangerIcon = ({ size = 28 }: { size?: number }) => (
    <svg width={size} height={size} viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
        <path d="M13 9.5a3 3 0 1 1 4.6 2.5L5.8 19.6A2 2 0 0 0 6.9 23.3h18.2a2 2 0 0 0 1.1-3.7l-8.1-5" />
    </svg>
)
const BagIcon = () => (
    <svg width="28" height="28" viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
        <path d="M7 11h18l-1.4 15H8.4L7 11z" />
        <path d="M12 11V9a4 4 0 0 1 8 0v2" />
    </svg>
)

const card: React.CSSProperties = { background: "#fff", border: `1px solid ${LINE}`, borderRadius: 24, boxSizing: "border-box" }
const chip: React.CSSProperties = { height: 36, padding: "0 16px", borderRadius: 999, border: `1px solid ${LINE}`, fontFamily: SANS, fontSize: 13, display: "inline-flex", alignItems: "center" }
const btnPrimary: React.CSSProperties = { height: 48, padding: "0 26px", borderRadius: 999, border: `1px solid ${INK}`, background: INK, color: "#fff", fontFamily: SANS, fontSize: 15, fontWeight: 500, cursor: "pointer", textDecoration: "none", display: "inline-flex", alignItems: "center", justifyContent: "center" }
const btnGhost: React.CSSProperties = { ...btnPrimary, background: "transparent", color: INK }
const rowBtn: React.CSSProperties = { width: "100%", display: "flex", justifyContent: "space-between", alignItems: "center", padding: "16px", background: "#fff", border: "none", fontFamily: SANS, fontSize: 15, color: INK, cursor: "pointer" }
const iconBtn: React.CSSProperties = { width: 40, height: 40, borderRadius: 999, border: `1px solid ${LINE}`, background: "#fff", fontSize: 20, cursor: "pointer", color: INK }
const stepBtn: React.CSSProperties = { width: 34, height: 34, border: "none", background: "transparent", fontSize: 18, cursor: "pointer", color: INK }

// ------------------------------------------------------------
// Démonstration (éditeur Framer)
// ------------------------------------------------------------
const DEMO_INFO: Info = {
    boutique: { name: "Pressing Maria", address: "12 rue de l’Exemple, 75000 Paris", phone: "01 23 45 67 89" },
    horaires: [],
    collecte: { enabled: true, fee_cents: 500, zone: "Paris et petite couronne" },
    express_fee_percent: 50,
    auto_confirm: false,
}
const DEMO_CATS: Category[] = [
    { name: "Chemises & hauts", services: [
        { id: 1, category: "", name: "Chemise sur cintre", description: "", price_cents: 390, from_price: false, unit: "pièce", on_quote: false, delay: "24 h" },
        { id: 2, category: "", name: "Pull / gilet", description: "", price_cents: 750, from_price: false, unit: "pièce", on_quote: false, delay: "48 h" },
    ] },
    { name: "Costumes & tailleurs", services: [
        { id: 3, category: "", name: "Costume 2 pièces", description: "", price_cents: 1690, from_price: false, unit: "pièce", on_quote: false, delay: "48 h" },
    ] },
    { name: "Robes", services: [
        { id: 4, category: "", name: "Robe de mariée", description: "", price_cents: null, from_price: false, unit: "pièce", on_quote: true, delay: "Sur rendez-vous" },
    ] },
    { name: "Linge de maison", services: [] },
]
function demoDays(): Day[] {
    const out: Day[] = []
    const d = new Date()
    for (let i = 0; i < 42; i++) {
        const x = new Date(d.getFullYear(), d.getMonth(), d.getDate() + i)
        const open = x.getDay() !== 0
        const slots = open ? ["09:00", "09:30", "10:00", "10:30", "11:00", "14:30", "15:00", "17:30", "18:00"].map((t, j) => ({ time: t, remaining: (i + j) % 4, available: (i + j) % 4 !== 0 })) : []
        out.push({ date: iso(x), weekday: "", open, slots, available: slots.filter((s) => s.available).length })
    }
    return out
}

PM_RendezVous.defaultProps = {
    apiUrl: "https://navire-app-api.onrender.com/pressing-maria",
    phone: "01 23 45 67 89",
    demo: false,
}

addPropertyControls(PM_RendezVous, {
    apiUrl: { type: ControlType.String, title: "API" },
    phone: { type: ControlType.String, title: "Téléphone" },
    demo: { type: ControlType.Boolean, title: "Démo", description: "Données fictives (aussi dans l’éditeur)" },
})
