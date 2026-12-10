// PRESSING MARIA — agenda public (page /agenda) : ouvert / fermé en ce moment,
// horaires de la semaine et disponibilités des 14 prochains jours.
// ====================================================================
// Code File Framer « PM_Agenda ». Largeur Fill, hauteur Fit content.
// Un clic sur un jour ouvre /rendez-vous?date=AAAA-MM-JJ (jour présélectionné).
// Horaires, jours de fermeture et capacité se règlent dans la console admin.

import * as React from "react"
import { useEffect, useRef, useState } from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const INK = "#0E0E0E"
const MUTED = "#6B6862"
const LINE = "rgba(14,14,14,0.12)"
const SOFT = "#EAE7E0"
const SERIF = '"Instrument Serif", "Times New Roman", serif'
const SANS = '"Inter", system-ui, sans-serif'
const MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

type Day = { date: string; weekday: string; open: boolean; slots: { time: string; available: boolean }[]; available: number }

interface Props {
    apiUrl: string
    bookingLink: string
    demo: boolean
    style?: React.CSSProperties
}

async function get(base: string, path: string) {
    const r = await fetch(base.replace(/\/$/, "") + path)
    if (!r.ok) throw new Error(String(r.status))
    return r.json()
}

// Heure de Paris, quel que soit le fuseau du visiteur.
function parisNow() {
    const parts = new Intl.DateTimeFormat("fr-FR", { timeZone: "Europe/Paris", weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date())
    const wd = parts.find((p) => p.type === "weekday")?.value || ""
    const h = parts.find((p) => p.type === "hour")?.value || "00"
    const m = parts.find((p) => p.type === "minute")?.value || "00"
    const idx = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."].indexOf(wd.toLowerCase())
    return { day: idx < 0 ? 0 : idx, hhmm: `${h.padStart(2, "0")}:${m}` }
}

/**
 * @framerSupportedLayoutWidth fixed
 * @framerSupportedLayoutHeight auto
 */
export default function PM_Agenda(props: Props) {
    const { apiUrl, bookingLink, style } = props
    const demo = props.demo || RenderTarget.current() === RenderTarget.canvas
    const rootRef = useRef<HTMLDivElement>(null)
    const [narrow, setNarrow] = useState(false)
    const [info, setInfo] = useState<any>(null)
    const [days, setDays] = useState<Day[]>([])
    const [kind, setKind] = useState<"depot" | "collecte">("depot")
    const [error, setError] = useState(false)
    const [now, setNow] = useState(parisNow())

    useEffect(() => {
        const el = rootRef.current
        if (!el) return
        const ro = new ResizeObserver(() => setNarrow(el.getBoundingClientRect().width < 760))
        ro.observe(el)
        const t = setInterval(() => setNow(parisNow()), 30000)
        return () => {
            ro.disconnect()
            clearInterval(t)
        }
    }, [])

    useEffect(() => {
        if (demo) {
            setInfo(DEMO_INFO)
            setDays(demoDays())
            return
        }
        get(apiUrl, "/info").then(setInfo).catch(() => setError(true))
    }, [apiUrl, demo])

    useEffect(() => {
        if (demo) return
        get(apiUrl, `/creneaux?kind=${kind}&days=14`).then((r) => setDays(r.days || [])).catch(() => setError(true))
    }, [apiUrl, demo, kind])

    const today = info?.horaires?.[now.day]?.ranges || []
    const openNow = today.some((r: string[]) => r[0] <= now.hhmm && now.hhmm < r[1])
    const nextChange = (() => {
        for (const r of today) {
            if (now.hhmm < r[0]) return `Ouvre à ${r[0].replace(":", " h ")}`
            if (now.hhmm < r[1]) return `Ferme à ${r[1].replace(":", " h ")}`
        }
        return "Fermé pour aujourd’hui"
    })()
    const max = Math.max(1, ...days.map((d) => d.slots.length))

    if (error && !info) {
        return <div ref={rootRef} style={{ ...style, fontFamily: SANS, color: MUTED }}>L’agenda est momentanément indisponible.</div>
    }

    return (
        <div ref={rootRef} style={{ ...style, width: "100%", fontFamily: SANS, color: INK }}>
            <div style={{ display: "grid", gridTemplateColumns: narrow ? "1fr" : "340px minmax(0,1fr)", gap: 24, alignItems: "start" }}>
                <div style={{ ...card, padding: 28 }}>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                        <span style={{ width: 10, height: 10, borderRadius: 99, background: openNow ? INK : "transparent", border: `1px solid ${INK}`, boxShadow: openNow ? "0 0 0 4px rgba(14,14,14,0.08)" : "none" }} />
                        <span style={{ fontSize: 13, letterSpacing: "0.16em", textTransform: "uppercase" }}>{!info ? "Horaires" : openNow ? "Ouvert" : "Fermé"}</span>
                    </div>
                    <div style={{ fontFamily: SERIF, fontSize: 40, lineHeight: 1.05, margin: "12px 0 24px" }}>{info ? nextChange : "Chargement…"}</div>
                    <div style={{ display: "grid" }}>
                        {(info?.horaires || []).map((h: any) => (
                            <div key={h.day} style={{ display: "flex", justifyContent: "space-between", padding: "10px 0", borderTop: `1px solid ${LINE}`, fontSize: 14, fontWeight: h.day === now.day ? 600 : 400 }}>
                                <span>{h.label}</span>
                                <span style={{ color: h.ranges.length ? INK : MUTED, fontVariantNumeric: "tabular-nums", textAlign: "right" }}>
                                    {h.ranges.length ? h.ranges.map((r: string[]) => `${r[0]}–${r[1]}`).join("  ·  ") : "Fermé"}
                                </span>
                            </div>
                        ))}
                    </div>
                    {info?.boutique?.address && (
                        <div style={{ borderTop: `1px solid ${LINE}`, paddingTop: 16, marginTop: 4, fontSize: 14, lineHeight: 1.6 }}>
                            <div>{info.boutique.address}</div>
                            {info.boutique.phone && <a href={`tel:${String(info.boutique.phone).replace(/\s/g, "")}`} style={{ color: INK }}>{info.boutique.phone}</a>}
                        </div>
                    )}
                </div>

                <div style={{ ...card, padding: narrow ? 20 : 28, minWidth: 0 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap", marginBottom: 20 }}>
                        <div>
                            <div style={{ fontFamily: SERIF, fontSize: 34, lineHeight: 1 }}>Disponibilités</div>
                            <div style={{ fontSize: 13, color: MUTED, marginTop: 6 }}>14 prochains jours · touchez un jour pour réserver</div>
                        </div>
                        {info?.collecte?.enabled && (
                            <div style={{ display: "flex", border: `1px solid ${LINE}`, borderRadius: 999, padding: 3 }}>
                                {(["depot", "collecte"] as const).map((k) => (
                                    <button key={k} onClick={() => setKind(k)} style={{ height: 32, padding: "0 14px", borderRadius: 999, border: "none", background: kind === k ? INK : "transparent", color: kind === k ? "#fff" : INK, fontFamily: SANS, fontSize: 13, cursor: "pointer" }}>
                                        {k === "depot" ? "Dépôt" : "Collecte"}
                                    </button>
                                ))}
                            </div>
                        )}
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: `repeat(${narrow ? 7 : 14}, minmax(0, 1fr))`, gap: narrow ? 6 : 8 }}>
                        {days.map((d) => {
                            const dt = new Date(d.date + "T12:00:00")
                            const ratio = d.slots.length ? d.available / max : 0
                            const ok = d.available > 0
                            return (
                                <a
                                    key={d.date}
                                    href={ok ? `${bookingLink}?date=${d.date}` : undefined}
                                    aria-label={`${d.weekday} ${dt.getDate()} : ${ok ? d.available + " créneaux libres" : "complet ou fermé"}`}
                                    style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8, padding: "12px 0", borderRadius: 14, border: `1px solid ${ok ? LINE : "transparent"}`, color: ok ? INK : "#BDBAB3", textDecoration: "none", cursor: ok ? "pointer" : "default", background: ok ? "#fff" : "transparent" }}
                                >
                                    <span style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: "0.08em" }}>{d.weekday.slice(0, 3)}</span>
                                    <span style={{ fontFamily: SERIF, fontSize: narrow ? 24 : 28, lineHeight: 1 }}>{dt.getDate()}</span>
                                    <span style={{ fontSize: 10, color: MUTED }}>{MOIS[dt.getMonth()]}</span>
                                    <span style={{ width: 6, height: 44, borderRadius: 99, background: SOFT, position: "relative", overflow: "hidden" }}>
                                        <span style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: `${Math.round(ratio * 100)}%`, background: INK, borderRadius: 99 }} />
                                    </span>
                                    <span style={{ fontSize: 11, fontVariantNumeric: "tabular-nums" }}>{d.open ? (ok ? d.available : "complet") : "fermé"}</span>
                                </a>
                            )
                        })}
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 20, gap: 12, flexWrap: "wrap" }}>
                        <span style={{ fontSize: 12, color: MUTED }}>La barre indique la part de créneaux encore libres.</span>
                        <a href={bookingLink} style={{ height: 44, padding: "0 22px", borderRadius: 999, background: INK, color: "#fff", display: "inline-flex", alignItems: "center", textDecoration: "none", fontSize: 14, fontWeight: 500 }}>Prendre rendez-vous</a>
                    </div>
                </div>
            </div>
        </div>
    )
}

const card: React.CSSProperties = { background: "#fff", border: `1px solid ${LINE}`, borderRadius: 24, boxSizing: "border-box" }

const R = (a: string, b: string) => [a, b]
const DEMO_INFO = {
    boutique: { address: "12 rue de l’Exemple, 75000 Paris", phone: "01 23 45 67 89" },
    collecte: { enabled: true },
    horaires: ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"].map((label, day) => ({
        day, label, ranges: day < 5 ? [R("08:30", "13:00"), R("14:30", "19:30")] : day === 5 ? [R("09:00", "13:00")] : [],
    })),
}
function demoDays(): Day[] {
    const names = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]
    return Array.from({ length: 14 }, (_, i) => {
        const d = new Date()
        d.setDate(d.getDate() + i)
        const open = d.getDay() !== 0
        const n = open ? (d.getDay() === 6 ? 8 : 18) : 0
        const slots = Array.from({ length: n }, (_, j) => ({ time: "", available: (i * 3 + j) % 5 !== 0 && j > i % 6 }))
        const date = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`
        return { date, weekday: names[d.getDay()], open, slots, available: slots.filter((s) => s.available).length }
    })
}

PM_Agenda.defaultProps = {
    apiUrl: "https://navire-app-api.onrender.com/pressing-maria",
    bookingLink: "/rendez-vous",
    demo: false,
}

addPropertyControls(PM_Agenda, {
    apiUrl: { type: ControlType.String, title: "API" },
    bookingLink: { type: ControlType.Link, title: "Rendez-vous" },
    demo: { type: ControlType.Boolean, title: "Démo" },
})
