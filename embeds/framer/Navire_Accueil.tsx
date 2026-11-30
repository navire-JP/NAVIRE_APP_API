// Navire_Accueil.tsx
// Section « Accueil » de la console admin (Navire_AdminConsole.tsx).
//
// Réglages de l'accueil de l'élève (embeds/home.html) :
//   - Annonces : titre posé sur une image de fond, sous-titre facultatif,
//     bouton (texte + lien), public (tous / inscrits Prépa / non inscrits),
//     dates d'affichage facultatives, ordre du carrousel, masquer.
//     Routes : GET/POST /admin/home/annonces, PATCH/DELETE /admin/home/annonces/{id},
//     image : POST /admin/home/annonces/image (Cloudinary).
//   - Événements : ajoutés au calendrier de l'accueil (les séances
//     Prép'AdJuris et les épreuves y sont déjà). Routes : GET/POST
//     /admin/home/evenements, PATCH/DELETE /admin/home/evenements/{id}.
//
// Mêmes jeton, design tokens et primitives que la console : fichier autonome.

import * as React from "react"

const API_BASE = "https://navire-app-api.onrender.com"
const TOKEN_KEY = "navire_token"
const ADMIN_CODE = "THORKISHERE"

function getToken(): string {
    try {
        return localStorage.getItem(TOKEN_KEY) || ""
    } catch {
        return ""
    }
}

async function api(path: string, method = "GET", body?: any) {
    const token = getToken()
    if (!token) throw new Error("Non connecté.")
    const res = await fetch(`${API_BASE}${path}`, {
        method,
        headers: {
            Authorization: `Bearer ${token}`,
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
    if (!res.ok) {
        const d = data?.detail
        const msg =
            d?.message ||
            (Array.isArray(d) ? d.map((x: any) => x.msg).join(" · ") : d) ||
            raw ||
            `HTTP ${res.status}`
        throw new Error(String(msg))
    }
    return data
}

// ── Design tokens (charte NAVIRE AI, identiques à la console) ──
const mono = "'Inter', system-ui, sans-serif"
const code = "'IBM Plex Mono', monospace"
const b0 = "var(--nv-b0, rgba(var(--nv-ink, 255, 255, 255), 0.07))"
const b1 = "var(--nv-b1, rgba(var(--nv-ink, 255, 255, 255), 0.14))"
const b2 = "var(--nv-b2, rgba(var(--nv-ink, 255, 255, 255), 0.22))"
const t0 = "var(--nv-t0, #ffffff)"
const t1 = "var(--nv-t1, rgba(var(--nv-ink, 255, 255, 255), 0.55))"
const t2 = "var(--nv-t2, rgba(var(--nv-ink, 255, 255, 255), 0.32))"
const s0 = "var(--nv-s0, rgba(var(--nv-ink, 255, 255, 255), 0.035))"
const sH = "var(--nv-sh, rgba(var(--nv-ink, 255, 255, 255), 0.06))"
const sA = "var(--nv-sa, rgba(var(--nv-ink, 255, 255, 255), 0.10))"
const OK = "var(--nv-ok, #5BE3A3)"
const WARN = "var(--nv-warn, #FFD166)"
const BAD = "var(--nv-bad, #FF6B6B)"
const BLUE = "var(--nv-blue, #7AA7FF)"

// ── Primitives ──
const INPUT: React.CSSProperties = {
    width: "100%",
    height: 30,
    padding: "0 10px",
    background: s0,
    border: `1px solid ${b0}`,
    borderRadius: 10,
    color: t0,
    fontSize: 12,
    fontFamily: mono,
    outline: "none",
    boxSizing: "border-box",
}

function TI({ value, onChange, placeholder, style, onEnter }: any) {
    return (
        <input
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            onKeyDown={(e) => {
                if (e.key === "Enter" && onEnter) onEnter()
            }}
            style={{ ...INPUT, ...style }}
        />
    )
}

function Btn({ onClick, disabled, danger, primary, children, style, title }: any) {
    const [h, setH] = React.useState(false)
    let bg = s0,
        bgH = sH,
        clr = t0,
        bdr = b1
    if (primary) {
        bg = "rgb(var(--nv-ink, 255, 255, 255))"
        bgH = "var(--nv-ink-hover, #e8e8ee)"
        clr = "var(--nv-on-ink, #0a0a12)"
        bdr = "rgb(var(--nv-ink, 255, 255, 255))"
    } else if (danger) {
        bg = "rgba(255,107,107,0.08)"
        bgH = "rgba(255,107,107,0.14)"
        clr = BAD
        bdr = "rgba(255,107,107,0.3)"
    }
    return (
        <button
            onClick={onClick}
            disabled={disabled}
            title={title}
            onMouseEnter={() => setH(true)}
            onMouseLeave={() => setH(false)}
            style={{
                padding: "5px 11px",
                borderRadius: 99,
                border: `1px solid ${bdr}`,
                background: h ? bgH : bg,
                color: clr,
                fontSize: 11,
                fontFamily: mono,
                cursor: disabled ? "not-allowed" : "pointer",
                opacity: disabled ? 0.4 : 1,
                fontWeight: 600,
                whiteSpace: "nowrap" as const,
                transition: "background 0.1s",
                ...style,
            }}
        >
            {children}
        </button>
    )
}

function MiniBtn({ actif, onClick, children }: any) {
    return (
        <button
            onClick={onClick}
            style={{
                fontSize: 10.5,
                fontFamily: mono,
                padding: "3px 10px",
                borderRadius: 99,
                border: `1px solid ${actif ? b2 : b0}`,
                background: actif ? sA : "transparent",
                color: actif ? t0 : t1,
                cursor: "pointer",
                fontWeight: actif ? 700 : 400,
                whiteSpace: "nowrap" as const,
            }}
        >
            {children}
        </button>
    )
}

function Tag({ children, color = t1, border = b0 }: any) {
    return (
        <span
            style={{
                fontSize: 9.5,
                fontFamily: code,
                fontWeight: 600,
                letterSpacing: 0.4,
                padding: "2px 8px",
                borderRadius: 99,
                border: `1px solid ${border}`,
                color,
                whiteSpace: "nowrap" as const,
                flexShrink: 0,
            }}
        >
            {children}
        </span>
    )
}

function Msg({ text }: { text: string }) {
    if (!text) return null
    const err = text.startsWith("ERR")
    return (
        <div
            style={{
                margin: "8px 14px 0",
                fontSize: 11,
                fontFamily: mono,
                color: err ? BAD : OK,
                padding: "7px 11px",
                background: err ? "rgba(255,107,107,0.08)" : "rgba(91,227,163,0.08)",
                border: `1px solid ${err ? "rgba(255,107,107,0.2)" : "rgba(91,227,163,0.2)"}`,
                borderRadius: 10,
            }}
        >
            {text}
        </div>
    )
}

const VIDE: React.CSSProperties = {
    padding: "32px 14px",
    textAlign: "center",
    fontFamily: mono,
    fontSize: 12,
    color: t2,
}

// ── Types ──
interface Annonce {
    id: number
    titre: string
    sous_titre: string
    image_url: string | null
    bouton_label: string | null
    bouton_url: string | null
    audience: "tous" | "prepa" | "non_prepa"
    debut: string | null
    fin: string | null
    position: number
    active: boolean
}

interface Evenement {
    id: number
    titre: string
    description: string
    date_debut: string
    duree_minutes: number
    lien: string | null
    audience: "tous" | "prepa" | "non_prepa"
    niveau: string
    active: boolean
}

const AUDIENCES: { id: string; label: string }[] = [
    { id: "tous", label: "Tout le monde" },
    { id: "prepa", label: "Inscrits Prépa" },
    { id: "non_prepa", label: "Non inscrits Prépa" },
]
const AUD_LABEL: Record<string, string> = { tous: "tous", prepa: "Prépa", non_prepa: "hors Prépa" }

const SELECT: React.CSSProperties = { ...INPUT, appearance: "none" as const, cursor: "pointer" }

function Label({ children }: any) {
    return (
        <span style={{ fontSize: 10, fontFamily: code, fontWeight: 600, letterSpacing: 0.6, color: t2, textTransform: "uppercase" as const }}>
            {children}
        </span>
    )
}

function Field({ label, children, flex = 1, min = 160 }: any) {
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 5, flex, minWidth: min }}>
            <Label>{label}</Label>
            {children}
        </div>
    )
}

// ISO → valeur d'un <input type="datetime-local"> (heure locale), et retour.
function toLocal(iso: string | null): string {
    if (!iso) return ""
    const d = new Date(iso)
    if (isNaN(d.getTime())) return ""
    const p = (n: number) => String(n).padStart(2, "0")
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`
}
function fromLocal(v: string): string | null {
    if (!v) return null
    const d = new Date(v)
    return isNaN(d.getTime()) ? null : d.toISOString()
}
function quand(iso: string | null): string {
    if (!iso) return ""
    return new Date(iso).toLocaleString("fr-FR", { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })
}

async function uploadImage(file: File): Promise<string> {
    const token = getToken()
    if (!token) throw new Error("Non connecté.")
    const fd = new FormData()
    fd.append("file", file)
    const res = await fetch(`${API_BASE}/admin/home/annonces/image`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}`, "X-Admin-Code": ADMIN_CODE },
        body: fd,
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) throw new Error(data?.detail || `HTTP ${res.status}`)
    return data.url
}

// ── Aperçu d'une annonce (comme sur l'accueil) ──
function Apercu({ titre, sous_titre, image_url, bouton_label }: any) {
    return (
        <div
            style={{
                position: "relative",
                height: 150,
                borderRadius: 14,
                overflow: "hidden",
                background: image_url
                    ? `#0e1424 center / cover no-repeat url("${String(image_url).replace(/"/g, "%22")}")`
                    : "linear-gradient(135deg, #18234a, #2c4bb0)",
                display: "flex",
                flexDirection: "column",
                justifyContent: "flex-end",
                padding: 14,
            }}
        >
            <div style={{ position: "absolute", inset: 0, background: "linear-gradient(180deg, rgba(5,7,13,0) 20%, rgba(5,7,13,0.85))" }} />
            <div style={{ position: "relative", fontFamily: mono, fontSize: 17, fontWeight: 800, color: "#fff", letterSpacing: -0.4, lineHeight: 1.15 }}>
                {titre || "Titre de l'annonce"}
            </div>
            {sous_titre && (
                <div style={{ position: "relative", fontFamily: mono, fontSize: 11.5, color: "rgba(255,255,255,0.8)", marginTop: 4 }}>{sous_titre}</div>
            )}
            {bouton_label && (
                <span style={{ position: "relative", alignSelf: "flex-start", marginTop: 8, padding: "4px 12px", borderRadius: 99, background: "#fff", color: "#0a0a12", fontSize: 11, fontWeight: 700, fontFamily: mono }}>
                    {bouton_label} →
                </span>
            )}
        </div>
    )
}

// ── Formulaire annonce ──
function AnnonceForm({ initial, onSubmit, onCancel, busy, submitLabel }: {
    initial?: Annonce
    onSubmit: (body: any) => void
    onCancel?: () => void
    busy: boolean
    submitLabel: string
}) {
    const [titre, setTitre] = React.useState(initial?.titre || "")
    const [sousTitre, setSousTitre] = React.useState(initial?.sous_titre || "")
    const [image, setImage] = React.useState(initial?.image_url || "")
    const [btnLabel, setBtnLabel] = React.useState(initial?.bouton_label || "")
    const [btnUrl, setBtnUrl] = React.useState(initial?.bouton_url || "")
    const [audience, setAudience] = React.useState<string>(initial?.audience || "tous")
    const [debut, setDebut] = React.useState(toLocal(initial?.debut || null))
    const [fin, setFin] = React.useState(toLocal(initial?.fin || null))
    const [up, setUp] = React.useState("")
    const fileRef = React.useRef<HTMLInputElement>(null)

    async function onFile(f?: File | null) {
        if (!f) return
        setUp("Envoi…")
        try {
            setImage(await uploadImage(f))
            setUp("")
        } catch (e: any) {
            setUp("ERR " + e.message)
        }
    }

    const btnIncomplet = !!btnLabel.trim() !== !!btnUrl.trim()
    return (
        <div style={{ display: "flex", gap: 14, flexWrap: "wrap" as const }}>
            <div style={{ flex: 2, minWidth: 280, display: "flex", flexDirection: "column", gap: 8 }}>
                <Field label="Titre">
                    <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} placeholder="ex. Semaine des partiels : révisions en direct" />
                </Field>
                <Field label="Sous-titre (facultatif)">
                    <TI value={sousTitre} onChange={(e: any) => setSousTitre(e.target.value)} placeholder="Une phrase sous le titre" />
                </Field>
                <Field label="Image de fond">
                    <div style={{ display: "flex", gap: 6 }}>
                        <TI value={image} onChange={(e: any) => setImage(e.target.value)} placeholder="https://… (ou envoie une image)" />
                        <Btn onClick={() => fileRef.current?.click()}>Envoyer…</Btn>
                        <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp" hidden
                            onChange={(e) => { onFile(e.target.files?.[0]); e.target.value = "" }} />
                    </div>
                    {up && <span style={{ fontSize: 11, fontFamily: mono, color: up.startsWith("ERR") ? BAD : t1 }}>{up}</span>}
                </Field>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" as const }}>
                    <Field label="Texte du bouton" min={120}>
                        <TI value={btnLabel} onChange={(e: any) => setBtnLabel(e.target.value)} placeholder="ex. Je m'inscris" />
                    </Field>
                    <Field label="Lien du bouton" flex={2}>
                        <TI value={btnUrl} onChange={(e: any) => setBtnUrl(e.target.value)} placeholder="https://navire-ai.com/…" />
                    </Field>
                </div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" as const }}>
                    <Field label="Public" min={140}>
                        <select value={audience} onChange={(e) => setAudience(e.target.value)} style={SELECT}>
                            {AUDIENCES.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
                        </select>
                    </Field>
                    <Field label="Afficher à partir du" min={170}>
                        <input type="datetime-local" value={debut} onChange={(e) => setDebut(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Jusqu'au" min={170}>
                        <input type="datetime-local" value={fin} onChange={(e) => setFin(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                </div>
                <div style={{ display: "flex", gap: 6, alignItems: "center" }}>
                    <Btn primary disabled={busy || !titre.trim() || btnIncomplet}
                        onClick={() => onSubmit({
                            titre, sous_titre: sousTitre, image_url: image, bouton_label: btnLabel, bouton_url: btnUrl,
                            audience, debut: fromLocal(debut), fin: fromLocal(fin),
                        })}>
                        {submitLabel}
                    </Btn>
                    {onCancel && <Btn onClick={onCancel}>Annuler</Btn>}
                    {btnIncomplet && <span style={{ fontSize: 11, fontFamily: mono, color: WARN }}>Le bouton a besoin d'un texte et d'un lien.</span>}
                </div>
            </div>
            <div style={{ flex: 1, minWidth: 220, display: "flex", flexDirection: "column", gap: 5 }}>
                <Label>Aperçu</Label>
                <Apercu titre={titre} sous_titre={sousTitre} image_url={image} bouton_label={btnLabel} />
            </div>
        </div>
    )
}

const ARROW = (off: boolean): React.CSSProperties => ({
    width: 16, height: 11, lineHeight: "9px", fontSize: 7, padding: 0, border: "none",
    background: "transparent", color: off ? "transparent" : t2, cursor: off ? "default" : "pointer",
})

function AnnonceRow({ a, first, last, onMove, onSaved, onMsg }: {
    a: Annonce
    first: boolean
    last: boolean
    onMove: (dir: -1 | 1) => void
    onSaved: () => void
    onMsg: (m: string) => void
}) {
    const [edit, setEdit] = React.useState(false)
    const [busy, setBusy] = React.useState(false)
    const now = Date.now()
    const pasEncore = a.debut && new Date(a.debut).getTime() > now
    const finie = a.fin && new Date(a.fin).getTime() < now

    async function patch(body: any, ok?: string) {
        setBusy(true)
        try {
            await api(`/admin/home/annonces/${a.id}`, "PATCH", body)
            if (ok) onMsg(ok)
            setEdit(false)
            onSaved()
        } catch (e: any) {
            onMsg("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }
    async function remove() {
        if (!window.confirm(`Supprimer l'annonce « ${a.titre} » ?`)) return
        setBusy(true)
        try {
            await api(`/admin/home/annonces/${a.id}`, "DELETE")
            onMsg("Annonce supprimée.")
            onSaved()
        } catch (e: any) {
            onMsg("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }

    return (
        <div style={{ borderBottom: `1px solid ${b0}`, padding: "10px 14px", opacity: a.active && !finie ? 1 : 0.55 }}>
            {edit ? (
                <AnnonceForm initial={a} busy={busy} submitLabel="Enregistrer" onCancel={() => setEdit(false)}
                    onSubmit={(body) => patch(body, "Annonce modifiée.")} />
            ) : (
                <div style={{ display: "flex", gap: 10, alignItems: "flex-start" }}>
                    <span style={{ display: "flex", flexDirection: "column", gap: 1, paddingTop: 4 }}>
                        <button disabled={first || busy} onClick={() => onMove(-1)} style={ARROW(first)} title="Monter">▲</button>
                        <button disabled={last || busy} onClick={() => onMove(1)} style={ARROW(last)} title="Descendre">▼</button>
                    </span>
                    <span style={{
                        width: 96, height: 56, borderRadius: 10, flexShrink: 0,
                        background: a.image_url ? `#0e1424 center / cover no-repeat url("${a.image_url.replace(/"/g, "%22")}")` : "linear-gradient(135deg, #18234a, #2c4bb0)",
                    }} />
                    <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column", gap: 4 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" as const }}>
                            <span style={{ fontSize: 12.5, fontFamily: mono, fontWeight: 700, color: t0 }}>{a.titre}</span>
                            <Tag color={BLUE}>{AUD_LABEL[a.audience]}</Tag>
                            {!a.active && <Tag>masquée</Tag>}
                            {pasEncore && <Tag color={WARN}>dès {quand(a.debut)}</Tag>}
                            {finie && <Tag color={BAD}>terminée</Tag>}
                            {a.fin && !finie && <Tag>jusqu'au {quand(a.fin)}</Tag>}
                        </div>
                        {a.sous_titre && <div style={{ fontSize: 12, fontFamily: mono, color: t1 }}>{a.sous_titre}</div>}
                        {a.bouton_label && (
                            <div style={{ fontSize: 11, fontFamily: code, color: t2 }}>[{a.bouton_label}] → {a.bouton_url}</div>
                        )}
                        <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
                            <Btn disabled={busy} onClick={() => setEdit(true)}>Modifier</Btn>
                            <Btn disabled={busy} onClick={() => patch({ active: !a.active })}>{a.active ? "Masquer" : "Réafficher"}</Btn>
                            <Btn danger disabled={busy} onClick={remove}>Supprimer</Btn>
                        </div>
                    </div>
                </div>
            )}
        </div>
    )
}

// ── Formulaire événement ──
function EvenementForm({ initial, onSubmit, onCancel, busy, submitLabel }: {
    initial?: Evenement
    onSubmit: (body: any) => void
    onCancel?: () => void
    busy: boolean
    submitLabel: string
}) {
    const [titre, setTitre] = React.useState(initial?.titre || "")
    const [description, setDescription] = React.useState(initial?.description || "")
    const [date, setDate] = React.useState(toLocal(initial?.date_debut || null))
    const [duree, setDuree] = React.useState(String(initial?.duree_minutes ?? 60))
    const [lien, setLien] = React.useState(initial?.lien || "")
    const [audience, setAudience] = React.useState<string>(initial?.audience || "tous")
    const [niveau, setNiveau] = React.useState(initial?.niveau || "")

    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" as const }}>
                <Field label="Titre" flex={2}>
                    <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} placeholder="ex. Live : méthode du cas pratique" />
                </Field>
                <Field label="Date et heure" min={180}>
                    <input type="datetime-local" value={date} onChange={(e) => setDate(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                </Field>
                <Field label="Durée (min)" min={90} flex={0}>
                    <TI value={duree} onChange={(e: any) => setDuree(e.target.value.replace(/\D/g, ""))} />
                </Field>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" as const }}>
                <Field label="Sous-titre (facultatif)" flex={2}>
                    <TI value={description} onChange={(e: any) => setDescription(e.target.value)} placeholder="ex. Sur Discord, salon Amphi" />
                </Field>
                <Field label="Lien (facultatif)" flex={2}>
                    <TI value={lien} onChange={(e: any) => setLien(e.target.value)} placeholder="https://…" />
                </Field>
            </div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" as const, alignItems: "flex-end" }}>
                <Field label="Public" min={150} flex={0}>
                    <select value={audience} onChange={(e) => setAudience(e.target.value)} style={SELECT}>
                        {AUDIENCES.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
                    </select>
                </Field>
                <Field label="Niveau" min={120} flex={0}>
                    <select value={niveau} onChange={(e) => setNiveau(e.target.value)} style={SELECT}>
                        <option value="">Tous niveaux</option>
                        {["L1", "L2", "L3", "M1"].map((n) => <option key={n} value={n}>{n}</option>)}
                    </select>
                </Field>
                <span style={{ display: "flex", gap: 6, marginLeft: "auto" }}>
                    {onCancel && <Btn onClick={onCancel}>Annuler</Btn>}
                    <Btn primary disabled={busy || !titre.trim() || !date}
                        onClick={() => onSubmit({
                            titre, description, date_debut: fromLocal(date), duree_minutes: parseInt(duree || "0", 10) || 0,
                            lien, audience, niveau,
                        })}>
                        {submitLabel}
                    </Btn>
                </span>
            </div>
        </div>
    )
}

function EvenementRow({ e, onSaved, onMsg }: { e: Evenement; onSaved: () => void; onMsg: (m: string) => void }) {
    const [edit, setEdit] = React.useState(false)
    const [busy, setBusy] = React.useState(false)
    const passe = new Date(e.date_debut).getTime() + e.duree_minutes * 60000 < Date.now()

    async function patch(body: any, ok?: string) {
        setBusy(true)
        try {
            await api(`/admin/home/evenements/${e.id}`, "PATCH", body)
            if (ok) onMsg(ok)
            setEdit(false)
            onSaved()
        } catch (err: any) {
            onMsg("ERR " + err.message)
        } finally {
            setBusy(false)
        }
    }
    async function remove() {
        if (!window.confirm(`Supprimer l'événement « ${e.titre} » ?`)) return
        setBusy(true)
        try {
            await api(`/admin/home/evenements/${e.id}`, "DELETE")
            onMsg("Événement supprimé.")
            onSaved()
        } catch (err: any) {
            onMsg("ERR " + err.message)
        } finally {
            setBusy(false)
        }
    }

    return (
        <div style={{ borderBottom: `1px solid ${b0}`, padding: "10px 14px", opacity: e.active && !passe ? 1 : 0.5 }}>
            {edit ? (
                <EvenementForm initial={e} busy={busy} submitLabel="Enregistrer" onCancel={() => setEdit(false)}
                    onSubmit={(body) => patch(body, "Événement modifié.")} />
            ) : (
                <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" as const }}>
                    <span style={{ width: 4, alignSelf: "stretch", borderRadius: 9, background: "#B89BFF" }} />
                    <div style={{ flex: 1, minWidth: 200 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" as const }}>
                            <span style={{ fontSize: 12.5, fontFamily: mono, fontWeight: 700, color: t0 }}>{e.titre}</span>
                            <Tag color={BLUE}>{AUD_LABEL[e.audience]}</Tag>
                            {e.niveau && <Tag>{e.niveau}</Tag>}
                            {!e.active && <Tag>masqué</Tag>}
                            {passe && <Tag>passé</Tag>}
                        </div>
                        <div style={{ fontSize: 11.5, fontFamily: mono, color: t1, marginTop: 3 }}>
                            {quand(e.date_debut)} · {e.duree_minutes} min{e.description ? ` · ${e.description}` : ""}
                        </div>
                    </div>
                    <span style={{ display: "flex", gap: 6 }}>
                        <Btn disabled={busy} onClick={() => setEdit(true)}>Modifier</Btn>
                        <Btn disabled={busy} onClick={() => patch({ active: !e.active })}>{e.active ? "Masquer" : "Réafficher"}</Btn>
                        <Btn danger disabled={busy} onClick={remove}>Supprimer</Btn>
                    </span>
                </div>
            )}
        </div>
    )
}

// ══════════════════════════════════════════════════════════
// Section
// ══════════════════════════════════════════════════════════

export function AccueilSection() {
    const [onglet, setOnglet] = React.useState<"annonces" | "evenements">("annonces")
    const [annonces, setAnnonces] = React.useState<Annonce[]>([])
    const [evenements, setEvenements] = React.useState<Evenement[]>([])
    const [loading, setLoading] = React.useState(true)
    const [msg, setMsg] = React.useState("")
    const [adding, setAdding] = React.useState(false)
    const [busy, setBusy] = React.useState(false)
    const [formKey, setFormKey] = React.useState(0)

    function load() {
        return Promise.all([api("/admin/home/annonces"), api("/admin/home/evenements")])
            .then(([a, e]) => {
                setAnnonces(a?.items || [])
                setEvenements(e?.items || [])
            })
            .catch((e) => setMsg("ERR " + e.message))
            .finally(() => setLoading(false))
    }
    React.useEffect(() => {
        load()
    }, [])

    async function add(body: any) {
        setBusy(true)
        try {
            if (onglet === "annonces") {
                await api("/admin/home/annonces", "POST", body)
                setMsg("Annonce ajoutée : elle apparaît sur l'accueil des élèves.")
            } else {
                await api("/admin/home/evenements", "POST", body)
                setMsg("Événement ajouté au calendrier de l'accueil.")
            }
            setAdding(false)
            setFormKey((k) => k + 1)
            load()
        } catch (e: any) {
            setMsg("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }

    async function move(i: number, dir: -1 | 1) {
        const j = i + dir
        if (j < 0 || j >= annonces.length) return
        const ordre = annonces.map((a) => a.id)
        ;[ordre[i], ordre[j]] = [ordre[j], ordre[i]]
        try {
            await Promise.all(
                ordre.map((id, k) => {
                    const a = annonces.find((x) => x.id === id)!
                    return a.position === k + 1 ? null : api(`/admin/home/annonces/${id}`, "PATCH", { position: k + 1 })
                })
            )
        } catch (e: any) {
            setMsg("ERR " + e.message)
        }
        load()
    }

    const visibles = annonces.filter((a) => a.active && !(a.fin && new Date(a.fin).getTime() < Date.now())).length
    const aVenir = evenements.filter((e) => e.active && new Date(e.date_debut).getTime() > Date.now()).length

    return (
        <div style={{ display: "flex", flexDirection: "column", height: "100%", maxHeight: "100%", color: t0 }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "10px 14px", borderBottom: `1px solid ${b0}`, flexShrink: 0, flexWrap: "wrap" as const }}>
                <MiniBtn actif={onglet === "annonces"} onClick={() => { setOnglet("annonces"); setAdding(false) }}>
                    Annonces · {visibles}
                </MiniBtn>
                <MiniBtn actif={onglet === "evenements"} onClick={() => { setOnglet("evenements"); setAdding(false) }}>
                    Événements · {aVenir} à venir
                </MiniBtn>
                <span style={{ marginLeft: "auto", display: "flex", gap: 6 }}>
                    <Btn onClick={() => load()}>↻</Btn>
                    <Btn primary onClick={() => setAdding((v) => !v)}>
                        {adding ? "Fermer" : onglet === "annonces" ? "+ Ajouter une annonce" : "+ Ajouter un événement"}
                    </Btn>
                </span>
            </div>
            <Msg text={msg} />
            {adding && (
                <div style={{ padding: "12px 14px", borderBottom: `1px solid ${b0}`, flexShrink: 0 }}>
                    {onglet === "annonces" ? (
                        <AnnonceForm key={formKey} busy={busy} submitLabel="Ajouter" onSubmit={add} />
                    ) : (
                        <EvenementForm key={formKey} busy={busy} submitLabel="Ajouter" onSubmit={add} />
                    )}
                </div>
            )}
            <div style={{ flex: 1, overflowY: "auto", paddingBottom: 10 }}>
                {loading ? (
                    <div style={VIDE}>Chargement…</div>
                ) : onglet === "annonces" ? (
                    annonces.length === 0 ? (
                        <div style={VIDE}>Aucune annonce : l'encart Annonces de l'accueil est masqué.</div>
                    ) : (
                        annonces.map((a, i) => (
                            <AnnonceRow key={a.id} a={a} first={i === 0} last={i === annonces.length - 1}
                                onMove={(d) => move(i, d)} onSaved={load} onMsg={setMsg} />
                        ))
                    )
                ) : evenements.length === 0 ? (
                    <div style={VIDE}>Aucun événement. Les séances Prép'AdJuris et les épreuves apparaissent déjà dans le calendrier.</div>
                ) : (
                    evenements.map((e) => <EvenementRow key={e.id} e={e} onSaved={load} onMsg={setMsg} />)
                )}
            </div>
        </div>
    )
}
