// PRESSING MARIA — catalogue des prix + demande de prix « sur devis » (page /tarifs).
// ====================================================================
// Code File Framer « PM_Tarifs ». Largeur Fill, hauteur Fit content.
// Le catalogue est lu dans l'API (modifiable depuis la console admin, onglet
// Catalogue). Les articles « sur devis » ouvrent le formulaire de demande de
// prix, pré-rempli ; Maria répond par email depuis la console (onglet Devis).
// Dans l'éditeur Framer, et tant que l'API ne répond pas, le catalogue de départ
// (identique à celui posé par l'API au premier démarrage) s'affiche.

import * as React from "react"
import { useEffect, useRef, useState } from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const INK = "#0E0E0E"
const PAPER = "#F4F2ED"
const MUTED = "#6B6862"
const LINE = "rgba(14,14,14,0.12)"
const SERIF = '"Instrument Serif", "Times New Roman", serif'
const SANS = '"Inter", system-ui, sans-serif'

type Service = { id: number; category: string; name: string; description: string; price_cents: number | null; from_price: boolean; unit: string; on_quote: boolean; delay: string }
type Category = { name: string; services: Service[] }

interface Props {
    apiUrl: string
    bookingLink: string
    demo: boolean
    style?: React.CSSProperties
}

const euros = (c: number | null | undefined) => (c == null ? "" : (c / 100).toFixed(2).replace(".", ",") + " €")

async function api(base: string, path: string, init?: RequestInit) {
    const r = await fetch(base.replace(/\/$/, "") + path, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers || {}) } })
    const data = await r.json().catch(() => ({}))
    if (!r.ok) {
        const d = (data as any).detail
        throw new Error(typeof d === "string" ? d : Array.isArray(d) ? "Vérifiez les champs du formulaire." : "Une erreur est survenue.")
    }
    return data
}

/**
 * @framerSupportedLayoutWidth fixed
 * @framerSupportedLayoutHeight auto
 */
export default function PM_Tarifs(props: Props) {
    const { apiUrl, bookingLink, style } = props
    const demo = props.demo || RenderTarget.current() === RenderTarget.canvas
    const rootRef = useRef<HTMLDivElement>(null)
    const formRef = useRef<HTMLDivElement>(null)
    const [narrow, setNarrow] = useState(false)
    const [cats, setCats] = useState<Category[]>([])
    const [active, setActive] = useState("Tout")
    const [q, setQ] = useState("")
    const [form, setForm] = useState({ name: "", email: "", phone: "", category: "", service_id: null as number | null, description: "", website: "" })
    const [sending, setSending] = useState(false)
    const [sent, setSent] = useState<string>("")
    const [formError, setFormError] = useState("")

    useEffect(() => {
        const el = rootRef.current
        if (!el) return
        const ro = new ResizeObserver(() => setNarrow(el.getBoundingClientRect().width < 760))
        ro.observe(el)
        return () => ro.disconnect()
    }, [])

    useEffect(() => {
        if (demo) return setCats(DEFAULT_CATALOGUE)
        // Serveur en veille (réveil lent) : le catalogue de départ s'affiche en attendant.
        const wait = setTimeout(() => setCats((c) => (c.length ? c : DEFAULT_CATALOGUE)), 2500)
        api(apiUrl, "/catalogue")
            .then((r) => setCats(r.categories?.length ? r.categories : DEFAULT_CATALOGUE))
            .catch(() => setCats(DEFAULT_CATALOGUE))
            .finally(() => clearTimeout(wait))
        return () => clearTimeout(wait)
    }, [apiUrl, demo])

    const quoteFor = (s?: Service, cat?: string) => {
        setForm((f) => ({ ...f, category: cat || s?.category || f.category, service_id: s?.id ?? null, description: s ? `${s.name} : ` : f.description }))
        setSent("")
        formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" })
    }

    const submit = async (e: React.FormEvent) => {
        e.preventDefault()
        setFormError("")
        if (form.name.trim().length < 2) return setFormError("Indiquez votre nom.")
        if (!/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(form.email.trim())) return setFormError("Adresse email invalide.")
        if (form.description.trim().length < 10) return setFormError("Décrivez la pièce en quelques mots (tissu, taille, taches…).")
        if (demo) return setSent("DV-DEMO42")
        setSending(true)
        try {
            const payload = { ...form, service_id: form.service_id != null && form.service_id > 0 ? form.service_id : null }
            const r = await api(apiUrl, "/devis", { method: "POST", body: JSON.stringify(payload) })
            setSent(r.ref)
            setForm({ name: form.name, email: form.email, phone: form.phone, category: "", service_id: null, description: "", website: "" })
        } catch (err: any) {
            setFormError(err.message)
        } finally {
            setSending(false)
        }
    }

    const needle = q.trim().toLowerCase()
    const shown = cats
        .filter((c) => active === "Tout" || c.name === active)
        .map((c) => ({ ...c, services: c.services.filter((s) => !needle || `${s.name} ${s.description}`.toLowerCase().includes(needle)) }))
        .filter((c) => c.services.length)

    return (
        <div ref={rootRef} style={{ ...style, width: "100%", fontFamily: SANS, color: INK }}>
            <div style={{ display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap", marginBottom: 28 }}>
                <div style={{ display: "flex", gap: 8, flexWrap: narrow ? "nowrap" : "wrap", overflowX: narrow ? "auto" : "visible", flex: 1, minWidth: 0, paddingBottom: narrow ? 4 : 0 }}>
                    {["Tout", ...cats.map((c) => c.name)].map((n) => (
                        <button key={n} onClick={() => setActive(n)} style={{ ...chip, flex: "none", background: active === n ? INK : "transparent", color: active === n ? "#fff" : INK, borderColor: active === n ? INK : LINE }}>
                            {n}
                        </button>
                    ))}
                </div>
                <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Rechercher un article" aria-label="Rechercher un article" style={{ height: 40, borderRadius: 999, border: `1px solid ${LINE}`, padding: "0 16px", fontFamily: SANS, fontSize: 14, width: narrow ? "100%" : 240, boxSizing: "border-box", background: "#fff" }} />
            </div>

            {!narrow && shown.length > 0 && (
                <div style={{ display: "grid", gridTemplateColumns: "1fr 120px 160px", gap: 16, fontSize: 11, letterSpacing: "0.18em", textTransform: "uppercase", color: MUTED, paddingBottom: 12 }}>
                    <span>Article</span>
                    <span>Délai</span>
                    <span style={{ textAlign: "right" }}>Prix TTC</span>
                </div>
            )}
            <div style={{ display: "grid", gap: 40 }}>
                {shown.map((c) => (
                    <section key={c.name}>
                        <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", borderBottom: `1px solid ${INK}`, paddingBottom: 12 }}>
                            <h3 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: narrow ? 30 : 38, margin: 0 }}>{c.name}</h3>
                            <span style={{ fontSize: 13, color: MUTED }}>{c.services.length} article{c.services.length > 1 ? "s" : ""}</span>
                        </div>
                        {c.services.map((s) => {
                            const quote = s.on_quote || s.price_cents == null
                            return (
                                <div key={s.id} style={{ display: "grid", gridTemplateColumns: narrow ? "1fr auto" : "1fr 120px 160px", gap: 16, alignItems: "center", padding: "16px 0", borderBottom: `1px solid ${LINE}` }}>
                                    <div style={{ minWidth: 0 }}>
                                        <div style={{ fontSize: 16 }}>{s.name}</div>
                                        {(s.description || (narrow && s.delay)) && (
                                            <div style={{ fontSize: 13, color: MUTED, marginTop: 2 }}>
                                                {s.description}
                                                {narrow && s.delay ? `${s.description ? " · " : ""}${s.delay}` : ""}
                                            </div>
                                        )}
                                    </div>
                                    {!narrow && <div style={{ fontSize: 13, color: MUTED }}>{s.delay}</div>}
                                    <div style={{ textAlign: "right" }}>
                                        {quote ? (
                                            <button onClick={() => quoteFor(s)} style={{ ...chip, height: 34, borderColor: INK, background: "#fff" }}>Sur devis →</button>
                                        ) : (
                                            <span style={{ fontVariantNumeric: "tabular-nums", fontSize: 17 }}>
                                                {s.from_price && <span style={{ fontSize: 12, color: MUTED, marginRight: 6 }}>dès</span>}
                                                {euros(s.price_cents)}
                                                {s.unit && s.unit !== "pièce" && <span style={{ fontSize: 12, color: MUTED }}> / {s.unit}</span>}
                                            </span>
                                        )}
                                    </div>
                                </div>
                            )
                        })}
                    </section>
                ))}
                {cats.length > 0 && shown.length === 0 && <div style={{ color: MUTED }}>Aucun article ne correspond. Demandez-nous un prix ci-dessous.</div>}
            </div>

            <p style={{ fontSize: 13, color: MUTED, marginTop: 24, lineHeight: 1.6 }}>
                Prix TTC, à titre indicatif : le prix définitif est confirmé au dépôt, après examen de la pièce (matière, taches, ornements). Express 24 h : + 50 %.
            </p>

            <div ref={formRef} style={{ marginTop: 56, display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 1.3fr", gap: narrow ? 24 : 48, background: INK, color: "#fff", borderRadius: 28, padding: narrow ? 24 : 48, scrollMarginTop: 100 }}>
                <div>
                    <div style={{ fontSize: 12, letterSpacing: "0.2em", textTransform: "uppercase", opacity: 0.6 }}>Sur demande</div>
                    <h3 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: narrow ? 40 : 56, lineHeight: 1, margin: "12px 0 16px" }}>Une pièce particulière ?</h3>
                    <p style={{ opacity: 0.7, lineHeight: 1.6, margin: 0 }}>
                        Robe de mariée, cuir, daim, tapis, rideaux, retouche sur mesure : décrivez-la, Maria vous répond avec un prix par email sous 24 h ouvrées.
                    </p>
                    <a href={bookingLink} style={{ display: "inline-flex", marginTop: 24, color: "#fff", fontSize: 14, textUnderlineOffset: 4 }}>Ou prenez directement rendez-vous →</a>
                </div>
                {sent ? (
                    <div style={{ alignSelf: "center" }}>
                        <h4 style={{ fontFamily: SERIF, fontWeight: 400, fontSize: 36, margin: "0 0 8px" }}>Demande envoyée.</h4>
                        <p style={{ opacity: 0.7, lineHeight: 1.6 }}>Référence {sent}. Un email de confirmation vient de partir ; la réponse suit sous 24 h ouvrées.</p>
                        <button onClick={() => setSent("")} style={{ ...btnLight, marginTop: 12 }}>Nouvelle demande</button>
                    </div>
                ) : (
                    <form onSubmit={submit} style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "1fr 1fr", gap: 12 }}>
                        <DarkField label="Nom" value={form.name} onChange={(v) => setForm({ ...form, name: v })} />
                        <DarkField label="Téléphone (facultatif)" value={form.phone} onChange={(v) => setForm({ ...form, phone: v })} type="tel" />
                        <div style={{ gridColumn: narrow ? "auto" : "1 / -1" }}>
                            <DarkField label="Email" value={form.email} onChange={(v) => setForm({ ...form, email: v })} type="email" />
                        </div>
                        <label style={{ display: "grid", gap: 6, fontSize: 13, opacity: 0.85, gridColumn: narrow ? "auto" : "1 / -1" }}>
                            Catégorie
                            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value, service_id: null })} style={{ ...darkInput, height: 46 }}>
                                <option value="">Choisir…</option>
                                {cats.map((c) => <option key={c.name} value={c.name}>{c.name}</option>)}
                                <option value="Autre">Autre</option>
                            </select>
                        </label>
                        <div style={{ gridColumn: narrow ? "auto" : "1 / -1" }}>
                            <DarkField label="Votre demande" value={form.description} onChange={(v) => setForm({ ...form, description: v })} textarea placeholder="La pièce, la matière, les taches, la date souhaitée…" />
                        </div>
                        <input tabIndex={-1} autoComplete="off" aria-hidden name="website" value={form.website} onChange={(e) => setForm({ ...form, website: e.target.value })} style={{ position: "absolute", left: -9999, opacity: 0, width: 1, height: 1 }} />
                        {formError && <div role="alert" style={{ gridColumn: "1 / -1", fontSize: 14, padding: "10px 14px", border: "1px solid rgba(255,255,255,.4)", borderRadius: 12 }}>{formError}</div>}
                        <div style={{ gridColumn: "1 / -1" }}>
                            <button type="submit" disabled={sending} style={{ ...btnLight, opacity: sending ? 0.5 : 1 }}>{sending ? "Envoi…" : "Demander un prix"}</button>
                        </div>
                    </form>
                )}
            </div>
        </div>
    )
}

function DarkField({ label, value, onChange, type = "text", textarea, placeholder }: { label: string; value: string; onChange: (v: string) => void; type?: string; textarea?: boolean; placeholder?: string }) {
    return (
        <label style={{ display: "grid", gap: 6, fontSize: 13, opacity: 0.85 }}>
            {label}
            {textarea ? (
                <textarea rows={4} value={value} placeholder={placeholder} onChange={(e) => onChange(e.target.value)} style={{ ...darkInput, resize: "vertical", padding: "12px 14px" }} />
            ) : (
                <input type={type} value={value} onChange={(e) => onChange(e.target.value)} style={{ ...darkInput, height: 46 }} />
            )}
        </label>
    )
}

const chip: React.CSSProperties = { height: 38, padding: "0 16px", borderRadius: 999, border: `1px solid ${LINE}`, fontFamily: SANS, fontSize: 14, cursor: "pointer", color: INK, whiteSpace: "nowrap" }
const darkInput: React.CSSProperties = { width: "100%", boxSizing: "border-box", background: "rgba(255,255,255,0.06)", border: "1px solid rgba(255,255,255,0.22)", borderRadius: 12, padding: "0 14px", color: "#fff", fontFamily: SANS, fontSize: 15, outline: "none" }
const btnLight: React.CSSProperties = { height: 48, padding: "0 26px", borderRadius: 999, border: "none", background: PAPER, color: INK, fontFamily: SANS, fontSize: 15, fontWeight: 500, cursor: "pointer" }

// Catalogue de départ (copie de app/pressing_maria/defaults.py) : affiché dans l'éditeur
// et tant que l'API ne répond pas. Une fois l'API en ligne, c'est le catalogue de la console qui s'affiche.
const DEFAULT_CATALOGUE: Category[] = [
    { name: "Chemises & hauts", services: [
        {id: -1, category: "Chemises & hauts", name: "Chemise sur cintre", description: "Lavée, repassée, livrée sur cintre", price_cents: 390, from_price: false, unit: "pièce", on_quote: false, delay: "24 h"},
        {id: -2, category: "Chemises & hauts", name: "Chemise pliée", description: "Lavée, repassée et pliée sous film", price_cents: 450, from_price: false, unit: "pièce", on_quote: false, delay: "24 h"},
        {id: -3, category: "Chemises & hauts", name: "Polo / T-shirt", description: "", price_cents: 400, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -4, category: "Chemises & hauts", name: "Pull / gilet", description: "Nettoyage à sec, mise en forme", price_cents: 750, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -5, category: "Chemises & hauts", name: "Chemisier soie", description: "Traitement délicat", price_cents: 850, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
    ] },
    { name: "Costumes & tailleurs", services: [
        {id: -6, category: "Costumes & tailleurs", name: "Veste", description: "", price_cents: 990, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -7, category: "Costumes & tailleurs", name: "Pantalon", description: "Pli marqué sur demande", price_cents: 750, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -8, category: "Costumes & tailleurs", name: "Costume 2 pièces", description: "Veste + pantalon", price_cents: 1690, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -9, category: "Costumes & tailleurs", name: "Costume 3 pièces", description: "Veste + pantalon + gilet", price_cents: 2190, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -10, category: "Costumes & tailleurs", name: "Jupe", description: "", price_cents: 700, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -11, category: "Costumes & tailleurs", name: "Cravate", description: "", price_cents: 500, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
    ] },
    { name: "Robes", services: [
        {id: -12, category: "Robes", name: "Robe simple", description: "", price_cents: 1200, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -13, category: "Robes", name: "Robe de soirée", description: "Selon tissu et ornements", price_cents: 2200, from_price: true, unit: "pièce", on_quote: false, delay: "3 jours"},
        {id: -14, category: "Robes", name: "Robe de mariée", description: "Nettoyage et conditionnement en housse", price_cents: null, from_price: false, unit: "pièce", on_quote: true, delay: "Sur rendez-vous"},
    ] },
    { name: "Manteaux", services: [
        {id: -15, category: "Manteaux", name: "Manteau", description: "Laine, cachemire", price_cents: 1600, from_price: false, unit: "pièce", on_quote: false, delay: "3 jours"},
        {id: -16, category: "Manteaux", name: "Doudoune", description: "Plumes ou synthétique", price_cents: 1900, from_price: false, unit: "pièce", on_quote: false, delay: "3 jours"},
        {id: -17, category: "Manteaux", name: "Imperméable / trench", description: "", price_cents: 1700, from_price: false, unit: "pièce", on_quote: false, delay: "3 jours"},
        {id: -18, category: "Manteaux", name: "Cuir & daim", description: "Nettoyage et nourrissage du cuir", price_cents: null, from_price: false, unit: "pièce", on_quote: true, delay: "10 jours"},
    ] },
    { name: "Linge de maison", services: [
        {id: -19, category: "Linge de maison", name: "Drap / drap-housse", description: "", price_cents: 600, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -20, category: "Linge de maison", name: "Housse de couette", description: "", price_cents: 950, from_price: false, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -21, category: "Linge de maison", name: "Couette 1 place", description: "", price_cents: 1800, from_price: false, unit: "pièce", on_quote: false, delay: "4 jours"},
        {id: -22, category: "Linge de maison", name: "Couette 2 places", description: "", price_cents: 2500, from_price: false, unit: "pièce", on_quote: false, delay: "4 jours"},
        {id: -23, category: "Linge de maison", name: "Nappe", description: "Selon dimensions", price_cents: 800, from_price: true, unit: "pièce", on_quote: false, delay: "48 h"},
        {id: -24, category: "Linge de maison", name: "Rideaux & voilages", description: "Dépose et repose possibles", price_cents: null, from_price: false, unit: "m²", on_quote: true, delay: "Sur rendez-vous"},
    ] },
    { name: "Repassage", services: [
        {id: -25, category: "Repassage", name: "Repassage seul — chemise", description: "Vêtement déjà lavé", price_cents: 250, from_price: false, unit: "pièce", on_quote: false, delay: "24 h"},
        {id: -26, category: "Repassage", name: "Linge repassé au kilo", description: "Lavé, séché, repassé, plié", price_cents: 690, from_price: false, unit: "kg", on_quote: false, delay: "48 h"},
    ] },
    { name: "Retouches", services: [
        {id: -27, category: "Retouches", name: "Ourlet pantalon", description: "", price_cents: 1200, from_price: false, unit: "pièce", on_quote: false, delay: "4 jours"},
        {id: -28, category: "Retouches", name: "Changement de fermeture", description: "", price_cents: 1800, from_price: true, unit: "pièce", on_quote: false, delay: "4 jours"},
        {id: -29, category: "Retouches", name: "Retouche sur mesure", description: "Cintrage, reprise, ajustement", price_cents: null, from_price: false, unit: "pièce", on_quote: true, delay: "Sur devis"},
    ] },
    { name: "Spécial", services: [
        {id: -30, category: "Spécial", name: "Tapis", description: "Nettoyage en profondeur", price_cents: null, from_price: false, unit: "m²", on_quote: true, delay: "Sur devis"},
        {id: -31, category: "Spécial", name: "Ameublement & coussins", description: "", price_cents: null, from_price: false, unit: "pièce", on_quote: true, delay: "Sur devis"},
    ] },
]

PM_Tarifs.defaultProps = {
    apiUrl: "https://navire-app-api.onrender.com/pressing-maria",
    bookingLink: "/rendez-vous",
    demo: false,
}

addPropertyControls(PM_Tarifs, {
    apiUrl: { type: ControlType.String, title: "API" },
    bookingLink: { type: ControlType.Link, title: "Rendez-vous" },
    demo: { type: ControlType.Boolean, title: "Démo" },
})
