// Navire_Agenda.tsx
// Section « Agenda » de la console admin (Navire_ConsoleDashboard.tsx).
//
// Un seul calendrier pour les cours Prép'AdJuris et les événements de
// l'accueil élève :
//   - Cours (séances) : créer un cours ou une série hebdomadaire, déplacer,
//     changer la durée, le titre ou le lien, annuler / rétablir, supprimer ;
//     sur ce cours, les suivants ou toute la récurrence (option : toutes les
//     matières du niveau). Chaque écriture passe d'abord par un aperçu
//     (?simulation=true) : élèves concernés et effet sur leur échéancier.
//     Routes : /prepa/adjuris/admin/agenda (GET), /agenda/seances (POST),
//     /agenda/serie (POST), /agenda/seances/{id} (PATCH, DELETE),
//     /agenda/seances/{id}/annuler|retablir|recurrence (POST).
//   - Événements : ceux du calendrier de l'accueil (public, niveau, lien).
//     Routes : GET/POST /admin/home/evenements, PATCH/DELETE /admin/home/evenements/{id}.
//
// Vue mois (un clic sur un jour : la journée, + cours, + événement) ou liste,
// filtre par niveau, cours et événements affichables séparément.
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

// ── Types ──
interface Seance {
    id: number
    niveau: string
    matiere_key: string | null
    matiere_label: string
    titre: string
    date_debut: string
    date_initiale: string | null
    duree_minutes: number
    lien: string
    statut: "prevue" | "annulee"
}
interface Matiere {
    key: string
    label: string
    niveau: string
    inscrits: number
}
interface Creneau {
    jour_semaine: number
    heure: string
    duree_minutes: number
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
type Item =
    | { kind: "cours"; id: string; date: Date; s: Seance }
    | { kind: "event"; id: string; date: Date; e: Evenement }
type Panneau =
    | null
    | { mode: "cours"; s: Seance }
    | { mode: "event"; e: Evenement }
    | { mode: "new-cours"; jour?: string }
    | { mode: "new-serie" }
    | { mode: "new-event"; jour?: string }
    | { mode: "jour"; jour: string }

const NIVEAUX = ["L1", "L2", "L3", "M1"]
const JOURS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
const COUL_NIVEAU: Record<string, string> = { L1: "#7AA7FF", L2: "#5BE3A3", L3: "#FFD166", M1: "#FF8FA3" }
const COUL_EVENT = "#B89BFF"
const AUDIENCES: { id: string; label: string }[] = [
    { id: "tous", label: "Tout le monde" },
    { id: "prepa", label: "Inscrits Prépa" },
    { id: "non_prepa", label: "Non inscrits Prépa" },
]
const AUD_LABEL: Record<string, string> = { tous: "tous", prepa: "Prépa", non_prepa: "hors Prépa" }
const SELECT: React.CSSProperties = { ...INPUT, appearance: "none" as const, cursor: "pointer" }

// ── Dates ──
const p2 = (n: number) => String(n).padStart(2, "0")
function cle(d: Date): string {
    return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`
}
function heure(d: Date): string {
    return `${p2(d.getHours())}:${p2(d.getMinutes())}`
}
function euros(c: number): string {
    return (c / 100).toLocaleString("fr-FR", { style: "currency", currency: "EUR" })
}
// Les séances se saisissent en heure de Paris, sans fuseau : l'API les lit ainsi.
function versSaisie(iso: string | null): string {
    return toLocal(iso)
}
function couleurSeance(s: Seance): string {
    return s.matiere_key ? COUL_NIVEAU[s.niveau] || BLUE : "#B5CDFF"
}

// Aperçu de l'impact sur la facturation des élèves (réponse en simulation)
function Impact({ r }: { r: any }) {
    if (!r) return null
    const res = r.resume || {}
    const n = res.nb_eleves || 0
    const delta = res.delta_total_cents || 0
    const credits = res.credits_cents || 0
    const extra =
        r.crees != null
            ? `${r.crees} séance${r.crees > 1 ? "s" : ""} créée${r.crees > 1 ? "s" : ""}${r.ignores ? ` · ${r.ignores} déjà existante${r.ignores > 1 ? "s" : ""}` : ""}`
            : r.concernees != null
              ? `${r.concernees} séance${r.concernees > 1 ? "s" : ""} concernée${r.concernees > 1 ? "s" : ""}`
              : ""
    return (
        <div style={{ marginTop: 10, padding: "10px 12px", borderRadius: 12, background: "rgba(255,209,102,0.07)", border: "1px solid rgba(255,209,102,0.22)", fontFamily: mono, fontSize: 11.5, color: t0, lineHeight: 1.6 }}>
            <div style={{ fontWeight: 700, color: WARN, fontSize: 10.5, letterSpacing: 0.5, textTransform: "uppercase" as const, fontFamily: code }}>Aperçu avant de confirmer</div>
            {extra && <div>{extra}</div>}
            <div>
                {n ? `${n} élève${n > 1 ? "s" : ""} concerné${n > 1 ? "s" : ""}` : "Aucun élève concerné"}
                {delta ? ` · ${delta > 0 ? "+" : ""}${euros(delta)} sur les échéanciers` : ""}
                {credits ? ` · ${euros(credits)} de crédit` : ""}
            </div>
        </div>
    )
}

// ══════════════════════════════════════════════════════════
// Formulaires (panneau de droite)
// ══════════════════════════════════════════════════════════

// Écriture sur l'agenda des cours : un aperçu (simulation), puis la confirmation.
function useEcriture(onDone: (msg: string) => void, onErr: (m: string) => void) {
    const [apercu, setApercu] = React.useState<any>(null)
    const [busy, setBusy] = React.useState(false)
    const [enAttente, setEnAttente] = React.useState<null | { path: string; method: string; body?: any; ok: string }>(null)
    async function preparer(path: string, method: string, body: any, ok: string) {
        setBusy(true)
        try {
            const r = await api(`${path}${path.includes("?") ? "&" : "?"}simulation=true`, method, body)
            setApercu(r)
            setEnAttente({ path, method, body, ok })
        } catch (e: any) {
            onErr("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }
    async function confirmer() {
        if (!enAttente) return
        setBusy(true)
        try {
            await api(enAttente.path, enAttente.method, enAttente.body)
            setApercu(null)
            setEnAttente(null)
            onDone(enAttente.ok)
        } catch (e: any) {
            onErr("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }
    function abandonner() {
        setApercu(null)
        setEnAttente(null)
    }
    return { apercu, busy, preparer, confirmer, abandonner, enCours: !!enAttente }
}

function Confirmation({ w }: { w: ReturnType<typeof useEcriture> }) {
    if (!w.enCours) return null
    return (
        <div>
            <Impact r={w.apercu} />
            <div style={{ display: "flex", gap: 6, justifyContent: "flex-end", marginTop: 8 }}>
                <Btn onClick={w.abandonner}>Retour</Btn>
                <Btn primary disabled={w.busy} onClick={w.confirmer}>Confirmer</Btn>
            </div>
        </div>
    )
}

function Titre({ children, couleur }: any) {
    return (
        <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 12 }}>
            <span style={{ width: 10, height: 10, borderRadius: 3, background: couleur, flexShrink: 0 }} />
            <span style={{ fontSize: 14, fontFamily: mono, fontWeight: 700, color: t0 }}>{children}</span>
        </div>
    )
}

function Portee({ portee, setPortee, toutNiveau, setToutNiveau, commune }: any) {
    return (
        <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 4 }}>
            <Label>Appliquer à</Label>
            <div style={{ display: "flex", gap: 4, flexWrap: "wrap" as const }}>
                <MiniBtn actif={portee === "une"} onClick={() => setPortee("une")}>Ce cours</MiniBtn>
                <MiniBtn actif={portee === "suivantes"} onClick={() => setPortee("suivantes")}>Celui-ci et les suivants</MiniBtn>
                <MiniBtn actif={portee === "toutes"} onClick={() => setPortee("toutes")}>Toute la récurrence</MiniBtn>
            </div>
            {portee !== "une" && !commune && (
                <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 11.5, fontFamily: mono, color: t1, cursor: "pointer" }}>
                    <input type="checkbox" checked={toutNiveau} onChange={(e) => setToutNiveau(e.target.checked)} />
                    Toutes les matières du niveau sur ce créneau
                </label>
            )}
        </div>
    )
}

function CoursPanel({ s, onDone, onErr }: { s: Seance; onDone: (m: string) => void; onErr: (m: string) => void }) {
    const [titre, setTitre] = React.useState(s.titre || "")
    const [date, setDate] = React.useState(versSaisie(s.date_debut))
    const [duree, setDuree] = React.useState(String(s.duree_minutes))
    const [lien, setLien] = React.useState(s.lien || "")
    const [portee, setPortee] = React.useState<"une" | "suivantes" | "toutes">("une")
    const [toutNiveau, setToutNiveau] = React.useState(false)
    const w = useEcriture(onDone, onErr)
    const annulee = s.statut === "annulee"
    const base = `/prepa/adjuris/admin/agenda/seances/${s.id}`

    function enregistrer() {
        const dur = parseInt(duree || "0", 10) || s.duree_minutes
        if (portee === "une") {
            w.preparer(base, "PATCH", { titre, date_debut: date || null, duree_minutes: dur, lien }, "Cours modifié.")
        } else {
            w.preparer(`${base}/recurrence`, "POST", { action: "deplacer", portee, tout_le_niveau: toutNiveau, nouvelle_date: date, duree_minutes: dur }, "Cours déplacés.")
        }
    }
    function agir(action: "annuler" | "retablir" | "supprimer") {
        const ok = action === "annuler" ? "Cours annulé." : action === "retablir" ? "Cours rétabli." : "Cours supprimé."
        if (portee === "une") {
            if (action === "supprimer") w.preparer(base, "DELETE", undefined, ok)
            else w.preparer(`${base}/${action}`, "POST", undefined, ok)
        } else {
            w.preparer(`${base}/recurrence`, "POST", { action, portee, tout_le_niveau: toutNiveau }, ok)
        }
    }

    return (
        <div>
            <Titre couleur={couleurSeance(s)}>{s.matiere_label}</Titre>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" as const, marginBottom: 12 }}>
                <Tag color={COUL_NIVEAU[s.niveau] || BLUE}>{s.niveau}</Tag>
                {annulee && <Tag color={BAD}>annulé</Tag>}
                {s.date_initiale && <Tag color={WARN}>déplacé du {quand(s.date_initiale)}</Tag>}
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <Field label="Titre (facultatif)">
                    <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} placeholder={s.matiere_label} />
                </Field>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Date et heure (Paris)" min={150}>
                        <input type="datetime-local" value={date} onChange={(e) => setDate(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Durée (min)" min={80} flex={0}>
                        <TI value={duree} onChange={(e: any) => setDuree(e.target.value.replace(/\D/g, ""))} />
                    </Field>
                </div>
                <Field label="Lien de la séance">
                    <TI value={lien} onChange={(e: any) => setLien(e.target.value)} placeholder="https://discord.com/…" />
                </Field>
                <Portee portee={portee} setPortee={setPortee} toutNiveau={toutNiveau} setToutNiveau={setToutNiveau} commune={!s.matiere_key} />
            </div>
            {w.enCours ? (
                <Confirmation w={w} />
            ) : (
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap" as const, marginTop: 14 }}>
                    <Btn primary disabled={w.busy || !date} onClick={enregistrer}>Enregistrer</Btn>
                    {annulee ? (
                        <Btn disabled={w.busy} onClick={() => agir("retablir")}>Rétablir</Btn>
                    ) : (
                        <Btn disabled={w.busy} onClick={() => agir("annuler")}>Annuler le cours</Btn>
                    )}
                    <Btn danger disabled={w.busy} onClick={() => agir("supprimer")} title="Pour corriger une erreur : un cours qui n'a pas lieu s'annule plutôt">Supprimer</Btn>
                </div>
            )}
            <p style={{ margin: "12px 0 0", fontSize: 10.5, fontFamily: mono, color: t2, lineHeight: 1.5 }}>
                Chaque modification recalcule l'échéancier des élèves de la matière : un aperçu s'affiche avant de confirmer.
            </p>
        </div>
    )
}

function NouveauCours({ jour, matieres, creneaux, onDone, onErr }: any) {
    const [niveau, setNiveau] = React.useState("L1")
    const [matiere, setMatiere] = React.useState("")
    const cr: Creneau | undefined = creneaux?.[niveau]
    const [date, setDate] = React.useState(jour ? `${jour}T${cr?.heure?.padStart(5, "0") || "18:00"}` : "")
    const [duree, setDuree] = React.useState(String(cr?.duree_minutes || 60))
    const [titre, setTitre] = React.useState("")
    const [lien, setLien] = React.useState("")
    const w = useEcriture(onDone, onErr)
    const liste = (matieres as Matiere[]).filter((m) => m.niveau === niveau)

    return (
        <div>
            <Titre couleur={COUL_NIVEAU[niveau]}>Nouveau cours</Titre>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Niveau" min={80} flex={0}>
                        <select value={niveau} onChange={(e) => { setNiveau(e.target.value); setMatiere("") }} style={SELECT}>
                            {NIVEAUX.map((n) => <option key={n} value={n}>{n}</option>)}
                        </select>
                    </Field>
                    <Field label="Matière" min={150}>
                        <select value={matiere} onChange={(e) => setMatiere(e.target.value)} style={SELECT}>
                            <option value="">Séance commune (non facturée)</option>
                            {liste.map((m) => <option key={m.key} value={m.key}>{m.label} · {m.inscrits} inscrit{m.inscrits > 1 ? "s" : ""}</option>)}
                        </select>
                    </Field>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Date et heure (Paris)" min={150}>
                        <input type="datetime-local" value={date} onChange={(e) => setDate(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Durée (min)" min={80} flex={0}>
                        <TI value={duree} onChange={(e: any) => setDuree(e.target.value.replace(/\D/g, ""))} />
                    </Field>
                </div>
                <Field label="Titre (facultatif)">
                    <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} placeholder="ex. Séance de révision" />
                </Field>
                <Field label="Lien (facultatif)">
                    <TI value={lien} onChange={(e: any) => setLien(e.target.value)} placeholder="https://discord.com/…" />
                </Field>
            </div>
            {w.enCours ? (
                <Confirmation w={w} />
            ) : (
                <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 14 }}>
                    <Btn primary disabled={w.busy || !date}
                        onClick={() => w.preparer("/prepa/adjuris/admin/agenda/seances", "POST",
                            { niveau, matiere_key: matiere || null, date_debut: date, duree_minutes: parseInt(duree || "60", 10) || 60, titre, lien },
                            "Cours ajouté.")}>
                        Voir l'aperçu
                    </Btn>
                </div>
            )}
        </div>
    )
}

function NouvelleSerie({ matieres, creneaux, onDone, onErr }: any) {
    const [niveau, setNiveau] = React.useState("L1")
    const cr: Creneau | undefined = creneaux?.[niveau]
    const [choix, setChoix] = React.useState<string[]>([])
    const [jour, setJour] = React.useState(cr?.jour_semaine ?? 2)
    const [h, setH] = React.useState(cr?.heure || "18:00")
    const [duree, setDuree] = React.useState(String(cr?.duree_minutes || 60))
    const [du, setDu] = React.useState("")
    const [au, setAu] = React.useState("")
    const [sauf, setSauf] = React.useState("")
    const [titre, setTitre] = React.useState("")
    const [lien, setLien] = React.useState("")
    const w = useEcriture(onDone, onErr)
    const liste = (matieres as Matiere[]).filter((m) => m.niveau === niveau)

    function changerNiveau(n: string) {
        setNiveau(n)
        setChoix([])
        const c: Creneau | undefined = creneaux?.[n]
        if (c) {
            setJour(c.jour_semaine)
            setH(c.heure)
            setDuree(String(c.duree_minutes))
        }
    }
    const exclues = sauf.split(/[\s,;]+/).map((x) => x.trim()).filter((x) => /^\d{4}-\d{2}-\d{2}$/.test(x))

    return (
        <div>
            <Titre couleur={COUL_NIVEAU[niveau]}>Nouvelle série hebdomadaire</Titre>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <Field label="Niveau" min={80} flex={0}>
                    <div style={{ display: "flex", gap: 4 }}>
                        {NIVEAUX.map((n) => <MiniBtn key={n} actif={niveau === n} onClick={() => changerNiveau(n)}>{n}</MiniBtn>)}
                    </div>
                </Field>
                <Field label="Matières (aucune cochée : toutes celles du niveau)">
                    <div style={{ display: "flex", gap: 4, flexWrap: "wrap" as const }}>
                        {liste.map((m) => (
                            <MiniBtn key={m.key} actif={choix.includes(m.key)}
                                onClick={() => setChoix((c) => (c.includes(m.key) ? c.filter((x) => x !== m.key) : [...c, m.key]))}>
                                {m.label}
                            </MiniBtn>
                        ))}
                    </div>
                </Field>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Jour" min={96}>
                        <select value={jour} onChange={(e) => setJour(parseInt(e.target.value, 10))} style={SELECT}>
                            {JOURS.map((j, i) => <option key={j} value={i}>{j}</option>)}
                        </select>
                    </Field>
                    <Field label="Heure (Paris)" min={104} flex={0}>
                        <input type="time" value={h} onChange={(e) => setH(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Durée" min={64} flex={0}>
                        <TI value={duree} onChange={(e: any) => setDuree(e.target.value.replace(/\D/g, ""))} />
                    </Field>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Du" min={120}>
                        <input type="date" value={du} onChange={(e) => setDu(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Au" min={120}>
                        <input type="date" value={au} onChange={(e) => setAu(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                </div>
                <Field label="Sauf (dates AAAA-MM-JJ, séparées par une virgule)">
                    <TI value={sauf} onChange={(e: any) => setSauf(e.target.value)} placeholder="ex. 2026-12-23, 2026-12-30" />
                </Field>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Titre (facultatif)" min={120}>
                        <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} />
                    </Field>
                    <Field label="Lien (facultatif)" min={120}>
                        <TI value={lien} onChange={(e: any) => setLien(e.target.value)} placeholder="https://…" />
                    </Field>
                </div>
            </div>
            {w.enCours ? (
                <Confirmation w={w} />
            ) : (
                <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 14 }}>
                    <Btn primary disabled={w.busy || !du || !au}
                        onClick={() => w.preparer("/prepa/adjuris/admin/agenda/serie", "POST", {
                            niveau, matieres: choix.length ? choix : null, jour_semaine: jour, heure: h, du, au, sauf: exclues,
                            duree_minutes: parseInt(duree || "60", 10) || 60, titre, lien,
                        }, "Série ajoutée à l'agenda.")}>
                        Voir l'aperçu
                    </Btn>
                </div>
            )}
        </div>
    )
}

function EvenementPanel({ initial, jour, onDone, onErr }: { initial?: Evenement; jour?: string; onDone: (m: string) => void; onErr: (m: string) => void }) {
    const [titre, setTitre] = React.useState(initial?.titre || "")
    const [description, setDescription] = React.useState(initial?.description || "")
    const [date, setDate] = React.useState(initial ? toLocal(initial.date_debut) : jour ? `${jour}T18:00` : "")
    const [duree, setDuree] = React.useState(String(initial?.duree_minutes ?? 60))
    const [lien, setLien] = React.useState(initial?.lien || "")
    const [audience, setAudience] = React.useState<string>(initial?.audience || "tous")
    const [niveau, setNiveau] = React.useState(initial?.niveau || "")
    const [busy, setBusy] = React.useState(false)

    async function envoyer(path: string, method: string, body: any, ok: string) {
        setBusy(true)
        try {
            await api(path, method, body)
            onDone(ok)
        } catch (e: any) {
            onErr("ERR " + e.message)
        } finally {
            setBusy(false)
        }
    }
    const corps = () => ({
        titre, description, date_debut: fromLocal(date), duree_minutes: parseInt(duree || "0", 10) || 0, lien, audience, niveau,
    })

    return (
        <div>
            <Titre couleur={COUL_EVENT}>{initial ? "Événement" : "Nouvel événement"}</Titre>
            {initial && (
                <div style={{ display: "flex", gap: 6, marginBottom: 12 }}>
                    <Tag color={BLUE}>{AUD_LABEL[initial.audience]}</Tag>
                    {initial.niveau && <Tag>{initial.niveau}</Tag>}
                    {!initial.active && <Tag>masqué</Tag>}
                </div>
            )}
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                <Field label="Titre">
                    <TI value={titre} onChange={(e: any) => setTitre(e.target.value)} placeholder="ex. Live : méthode du cas pratique" />
                </Field>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Date et heure" min={150}>
                        <input type="datetime-local" value={date} onChange={(e) => setDate(e.target.value)} style={{ ...INPUT, colorScheme: "dark" }} />
                    </Field>
                    <Field label="Durée (min)" min={80} flex={0}>
                        <TI value={duree} onChange={(e: any) => setDuree(e.target.value.replace(/\D/g, ""))} />
                    </Field>
                </div>
                <Field label="Sous-titre (facultatif)">
                    <TI value={description} onChange={(e: any) => setDescription(e.target.value)} placeholder="ex. Sur Discord, salon Amphi" />
                </Field>
                <Field label="Lien (facultatif)">
                    <TI value={lien} onChange={(e: any) => setLien(e.target.value)} placeholder="https://…" />
                </Field>
                <div style={{ display: "flex", gap: 8 }}>
                    <Field label="Public" min={120}>
                        <select value={audience} onChange={(e) => setAudience(e.target.value)} style={SELECT}>
                            {AUDIENCES.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
                        </select>
                    </Field>
                    <Field label="Niveau" min={100}>
                        <select value={niveau} onChange={(e) => setNiveau(e.target.value)} style={SELECT}>
                            <option value="">Tous niveaux</option>
                            {NIVEAUX.map((n) => <option key={n} value={n}>{n}</option>)}
                        </select>
                    </Field>
                </div>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" as const, marginTop: 14 }}>
                {initial ? (
                    <>
                        <Btn primary disabled={busy || !titre.trim() || !date} onClick={() => envoyer(`/admin/home/evenements/${initial.id}`, "PATCH", corps(), "Événement modifié.")}>Enregistrer</Btn>
                        <Btn disabled={busy} onClick={() => envoyer(`/admin/home/evenements/${initial.id}`, "PATCH", { active: !initial.active }, initial.active ? "Événement masqué." : "Événement réaffiché.")}>
                            {initial.active ? "Masquer" : "Réafficher"}
                        </Btn>
                        <Btn danger disabled={busy} onClick={() => { if (window.confirm(`Supprimer « ${initial.titre} » ?`)) envoyer(`/admin/home/evenements/${initial.id}`, "DELETE", undefined, "Événement supprimé.") }}>Supprimer</Btn>
                    </>
                ) : (
                    <Btn primary disabled={busy || !titre.trim() || !date} onClick={() => envoyer("/admin/home/evenements", "POST", corps(), "Événement ajouté au calendrier de l'accueil.")}>Ajouter</Btn>
                )}
            </div>
        </div>
    )
}

// ══════════════════════════════════════════════════════════
// Section
// ══════════════════════════════════════════════════════════

export function AgendaSection() {
    const auj = new Date()
    const [mois, setMois] = React.useState(new Date(auj.getFullYear(), auj.getMonth(), 1))
    const [vue, setVue] = React.useState<"mois" | "liste">("mois")
    const [niveau, setNiveau] = React.useState("")
    const [voirCours, setVoirCours] = React.useState(true)
    const [voirEvents, setVoirEvents] = React.useState(true)
    const [seances, setSeances] = React.useState<Seance[]>([])
    const [events, setEvents] = React.useState<Evenement[]>([])
    const [matieres, setMatieres] = React.useState<Matiere[]>([])
    const [creneaux, setCreneaux] = React.useState<Record<string, Creneau>>({})
    const [loading, setLoading] = React.useState(true)
    const [msg, setMsg] = React.useState("")
    const [panneau, setPanneau] = React.useState<Panneau>(null)
    const [panKey, setPanKey] = React.useState(0)

    // Grille du mois : du lundi de la première semaine au dimanche de la dernière
    const debutGrille = new Date(mois)
    debutGrille.setDate(1 - ((mois.getDay() + 6) % 7))
    const finGrille = new Date(debutGrille)
    finGrille.setDate(debutGrille.getDate() + 42)

    function load() {
        setLoading(true)
        const q = `?debut=${encodeURIComponent(cle(debutGrille) + "T00:00")}&fin=${encodeURIComponent(cle(finGrille) + "T00:00")}`
        return Promise.all([api(`/prepa/adjuris/admin/agenda${q}`), api("/admin/home/evenements")])
            .then(([a, e]) => {
                setSeances(a?.items || [])
                setMatieres(a?.matieres || [])
                setCreneaux(a?.creneaux || {})
                setEvents(e?.items || [])
            })
            .catch((e) => setMsg("ERR " + e.message))
            .finally(() => setLoading(false))
    }
    React.useEffect(() => {
        load()
    }, [mois.getTime()])

    function ouvrir(p: Panneau) {
        setPanneau(p)
        setPanKey((k) => k + 1)
    }
    function fini(m: string) {
        setMsg(m)
        setPanneau(null)
        load()
    }

    const items: Item[] = []
    if (voirCours)
        seances.forEach((s) => {
            if (niveau && s.niveau !== niveau) return
            items.push({ kind: "cours", id: `s${s.id}`, date: new Date(s.date_debut), s })
        })
    if (voirEvents)
        events.forEach((e) => {
            if (niveau && e.niveau && e.niveau !== niveau) return
            items.push({ kind: "event", id: `e${e.id}`, date: new Date(e.date_debut), e })
        })
    items.sort((a, b) => a.date.getTime() - b.date.getTime())
    const parJour: Record<string, Item[]> = {}
    items.forEach((it) => {
        const k = cle(it.date)
        ;(parJour[k] = parJour[k] || []).push(it)
    })

    const nbCours = seances.filter((s) => s.statut !== "annulee" && new Date(s.date_debut).getMonth() === mois.getMonth()).length
    const nbEvents = events.filter((e) => new Date(e.date_debut).getMonth() === mois.getMonth() && new Date(e.date_debut).getFullYear() === mois.getFullYear()).length
    const libMois = mois.toLocaleDateString("fr-FR", { month: "long", year: "numeric" })

    function Puce({ it }: { it: Item }) {
        const coul = it.kind === "cours" ? couleurSeance(it.s) : COUL_EVENT
        const annule = it.kind === "cours" && it.s.statut === "annulee"
        const masque = it.kind === "event" && !it.e.active
        const label = it.kind === "cours" ? (it.s.titre || it.s.matiere_label) + (it.s.matiere_key ? "" : ` · ${it.s.niveau}`) : it.e.titre
        return (
            <button
                onClick={(ev) => { ev.stopPropagation(); ouvrir(it.kind === "cours" ? { mode: "cours", s: it.s } : { mode: "event", e: it.e }) }}
                title={`${heure(it.date)} · ${label}`}
                style={{
                    display: "flex", alignItems: "center", gap: 5, width: "100%", minWidth: 0, padding: "2px 6px", border: 0, borderRadius: 6,
                    background: `${coul}1F`, color: t0, fontSize: 10.5, fontFamily: mono, cursor: "pointer", textAlign: "left" as const,
                    opacity: annule || masque ? 0.45 : 1, textDecoration: annule ? "line-through" : "none",
                }}
            >
                <span style={{ width: 6, height: 6, borderRadius: 2, background: coul, flexShrink: 0 }} />
                <span style={{ color: t1, flexShrink: 0 }}>{heure(it.date)}</span>
                <span style={{ overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" as const }}>{label}</span>
            </button>
        )
    }

    const jours: Date[] = []
    for (let i = 0; i < 42; i++) {
        const d = new Date(debutGrille)
        d.setDate(debutGrille.getDate() + i)
        if (i >= 35 && d.getMonth() !== mois.getMonth()) break
        jours.push(d)
    }

    return (
        <div style={{ display: "flex", flexDirection: "column", height: "100%", maxHeight: "100%", color: t0 }}>
            {/* Barre du haut */}
            <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "10px 14px", borderBottom: `1px solid ${b0}`, flexShrink: 0, flexWrap: "wrap" as const }}>
                <Btn onClick={() => setMois(new Date(mois.getFullYear(), mois.getMonth() - 1, 1))}>‹</Btn>
                <span style={{ minWidth: 130, textAlign: "center" as const, fontSize: 13, fontFamily: mono, fontWeight: 700, textTransform: "capitalize" as const }}>{libMois}</span>
                <Btn onClick={() => setMois(new Date(mois.getFullYear(), mois.getMonth() + 1, 1))}>›</Btn>
                <Btn onClick={() => setMois(new Date(auj.getFullYear(), auj.getMonth(), 1))}>Aujourd'hui</Btn>
                <span style={{ width: 1, height: 18, background: b0, margin: "0 4px" }} />
                <MiniBtn actif={vue === "mois"} onClick={() => setVue("mois")}>Mois</MiniBtn>
                <MiniBtn actif={vue === "liste"} onClick={() => setVue("liste")}>Liste</MiniBtn>
                <span style={{ width: 1, height: 18, background: b0, margin: "0 4px" }} />
                <MiniBtn actif={niveau === ""} onClick={() => setNiveau("")}>Tous</MiniBtn>
                {NIVEAUX.map((n) => <MiniBtn key={n} actif={niveau === n} onClick={() => setNiveau(n)}>{n}</MiniBtn>)}
                <span style={{ width: 1, height: 18, background: b0, margin: "0 4px" }} />
                <MiniBtn actif={voirCours} onClick={() => setVoirCours((v) => !v)}>Cours · {nbCours}</MiniBtn>
                <MiniBtn actif={voirEvents} onClick={() => setVoirEvents((v) => !v)}>Événements · {nbEvents}</MiniBtn>
                <span style={{ marginLeft: "auto", display: "flex", gap: 6 }}>
                    <Btn onClick={() => load()}>↻</Btn>
                    <Btn onClick={() => ouvrir({ mode: "new-serie" })}>+ Série de cours</Btn>
                    <Btn onClick={() => ouvrir({ mode: "new-cours" })}>+ Cours</Btn>
                    <Btn primary onClick={() => ouvrir({ mode: "new-event" })}>+ Événement</Btn>
                </span>
            </div>
            <Msg text={msg} />

            <div style={{ flex: 1, minHeight: 0, display: "flex" }}>
                {/* Calendrier ou liste */}
                <div style={{ flex: 1, minWidth: 0, overflowY: "auto", padding: "10px 14px 14px" }}>
                    {loading && <div style={VIDE}>Chargement…</div>}
                    {!loading && vue === "mois" && (
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(7, minmax(0, 1fr))", gap: 4 }}>
                            {JOURS.map((j) => (
                                <div key={j} style={{ fontSize: 10, fontFamily: code, fontWeight: 600, letterSpacing: 0.6, color: t2, textTransform: "uppercase" as const, padding: "2px 6px" }}>{j.slice(0, 3)}</div>
                            ))}
                            {jours.map((d) => {
                                const k = cle(d)
                                const dehors = d.getMonth() !== mois.getMonth()
                                const today = k === cle(auj)
                                const liste = parJour[k] || []
                                return (
                                    <div key={k}
                                        onClick={() => ouvrir({ mode: "jour", jour: k })}
                                        title="Voir la journée, ajouter un cours ou un événement"
                                        style={{
                                            minHeight: 96, padding: 6, borderRadius: 10, border: `1px solid ${today ? BLUE : b0}`,
                                            background: today ? "rgba(122,167,255,0.06)" : s0, opacity: dehors ? 0.45 : 1, cursor: "pointer",
                                            display: "flex", flexDirection: "column", gap: 3, minWidth: 0,
                                        }}>
                                        <div style={{ fontSize: 11, fontFamily: mono, fontWeight: today ? 800 : 600, color: today ? BLUE : t1 }}>{d.getDate()}</div>
                                        {liste.slice(0, 4).map((it) => <Puce key={it.id} it={it} />)}
                                        {liste.length > 4 && (
                                            <button onClick={(ev) => { ev.stopPropagation(); setVue("liste") }}
                                                style={{ border: 0, background: "transparent", color: t2, fontSize: 10, fontFamily: mono, textAlign: "left" as const, cursor: "pointer", padding: "0 6px" }}>
                                                + {liste.length - 4} autres
                                            </button>
                                        )}
                                    </div>
                                )
                            })}
                        </div>
                    )}
                    {!loading && vue === "liste" && (
                        Object.keys(parJour).filter((k) => k.slice(0, 7) === cle(mois).slice(0, 7)).length === 0 ? (
                            <div style={VIDE}>Rien ce mois-ci. « + Cours » ou « + Événement » pour en ajouter.</div>
                        ) : (
                            Object.keys(parJour).filter((k) => k.slice(0, 7) === cle(mois).slice(0, 7)).sort().map((k) => (
                                <div key={k} style={{ marginBottom: 12 }}>
                                    <div style={{ fontSize: 10.5, fontFamily: code, fontWeight: 600, letterSpacing: 0.5, color: k === cle(auj) ? BLUE : t2, textTransform: "uppercase" as const, margin: "4px 0 6px" }}>
                                        {new Date(k + "T12:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })}
                                    </div>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                                        {parJour[k].map((it) => {
                                            const coul = it.kind === "cours" ? couleurSeance(it.s) : COUL_EVENT
                                            const annule = it.kind === "cours" && it.s.statut === "annulee"
                                            return (
                                                <button key={it.id}
                                                    onClick={() => ouvrir(it.kind === "cours" ? { mode: "cours", s: it.s } : { mode: "event", e: it.e })}
                                                    style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 10, border: `1px solid ${b0}`, background: s0, color: t0, cursor: "pointer", textAlign: "left" as const, fontFamily: mono, opacity: annule ? 0.5 : 1 }}>
                                                    <span style={{ width: 4, alignSelf: "stretch", borderRadius: 9, background: coul }} />
                                                    <span style={{ width: 44, fontSize: 12, fontWeight: 700 }}>{heure(it.date)}</span>
                                                    <span style={{ flex: 1, minWidth: 0 }}>
                                                        <span style={{ display: "block", fontSize: 12.5, fontWeight: 700, textDecoration: annule ? "line-through" : "none" }}>
                                                            {it.kind === "cours" ? it.s.titre || it.s.matiere_label : it.e.titre}
                                                        </span>
                                                        <span style={{ display: "block", fontSize: 11, color: t1 }}>
                                                            {it.kind === "cours"
                                                                ? `Cours · ${it.s.niveau}${it.s.matiere_key ? ` · ${it.s.matiere_label}` : " · séance commune"} · ${it.s.duree_minutes} min`
                                                                : `Événement · ${AUD_LABEL[it.e.audience]}${it.e.niveau ? ` · ${it.e.niveau}` : ""} · ${it.e.duree_minutes} min`}
                                                        </span>
                                                    </span>
                                                    {annule && <Tag color={BAD}>annulé</Tag>}
                                                    {it.kind === "event" && !it.e.active && <Tag>masqué</Tag>}
                                                </button>
                                            )
                                        })}
                                    </div>
                                </div>
                            ))
                        )
                    )}
                    {!loading && (
                        <div style={{ display: "flex", gap: 14, flexWrap: "wrap" as const, marginTop: 12, fontSize: 10.5, fontFamily: mono, color: t2 }}>
                            {NIVEAUX.map((n) => (
                                <span key={n} style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><span style={{ width: 8, height: 8, borderRadius: 2, background: COUL_NIVEAU[n] }} />Cours {n}</span>
                            ))}
                            <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><span style={{ width: 8, height: 8, borderRadius: 2, background: "#B5CDFF" }} />Séance commune</span>
                            <span style={{ display: "inline-flex", alignItems: "center", gap: 5 }}><span style={{ width: 8, height: 8, borderRadius: 2, background: COUL_EVENT }} />Événement</span>
                        </div>
                    )}
                </div>

                {/* Panneau de droite : détail, modification, création */}
                {panneau && (
                    <div style={{ width: 360, maxWidth: "45%", flexShrink: 0, borderLeft: `1px solid ${b0}`, overflowY: "auto", padding: 16, position: "relative" as const }}>
                        <button onClick={() => setPanneau(null)} aria-label="Fermer"
                            style={{ position: "absolute" as const, top: 12, right: 12, width: 26, height: 26, borderRadius: 8, border: `1px solid ${b0}`, background: s0, color: t1, cursor: "pointer" }}>×</button>
                        <div key={panKey}>
                            {panneau.mode === "jour" && (
                                <div>
                                    <Titre couleur={BLUE}>{new Date(panneau.jour + "T12:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" })}</Titre>
                                    <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                                        {(parJour[panneau.jour] || []).length === 0 && <div style={{ ...VIDE, padding: "14px 0" }}>Rien de prévu ce jour-là.</div>}
                                        {(parJour[panneau.jour] || []).map((it) => <Puce key={it.id} it={it} />)}
                                    </div>
                                    <div style={{ display: "flex", gap: 6, marginTop: 14 }}>
                                        <Btn onClick={() => ouvrir({ mode: "new-cours", jour: panneau.jour })}>+ Cours ce jour</Btn>
                                        <Btn primary onClick={() => ouvrir({ mode: "new-event", jour: panneau.jour })}>+ Événement ce jour</Btn>
                                    </div>
                                </div>
                            )}
                            {panneau.mode === "cours" && <CoursPanel s={panneau.s} onDone={fini} onErr={setMsg} />}
                            {panneau.mode === "event" && <EvenementPanel initial={panneau.e} onDone={fini} onErr={setMsg} />}
                            {panneau.mode === "new-event" && <EvenementPanel jour={panneau.jour} onDone={fini} onErr={setMsg} />}
                            {panneau.mode === "new-cours" && <NouveauCours jour={panneau.jour} matieres={matieres} creneaux={creneaux} onDone={fini} onErr={setMsg} />}
                            {panneau.mode === "new-serie" && <NouvelleSerie matieres={matieres} creneaux={creneaux} onDone={fini} onErr={setMsg} />}
                        </div>
                    </div>
                )}
            </div>
        </div>
    )
}
