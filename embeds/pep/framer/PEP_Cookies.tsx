import { useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { RenderTarget, addPropertyControls, ControlType } from "framer"

// PROCHE & PRO - panneau de consentement aux cookies (RGPD, recommandations CNIL).
// Une instance par page : position Fixed, Left 0, Bottom 0, Width 1, Height 1, Z index 100.
// Le panneau s'ouvre en plein écran (portail dans <body>) tant que le visiteur n'a pas choisi.
// - Trois catégories : Nécessaires (toujours actifs), Statistiques, Marketing. Tout est refusé par défaut.
// - « Tout refuser » est aussi accessible que « Tout accepter ».
// - Choix conservé 6 mois (localStorage « pep-consent »), puis redemandé.
// - Google Consent Mode v2 : consentement « denied » par défaut, mis à jour selon le choix.
// - Google Analytics (ID G-…) et Meta Pixel ne sont chargés qu'après accord de la catégorie concernée.
//   Ne pas renseigner l'ID Google Analytics dans les réglages du site Framer : il serait chargé sans consentement.
// - Rouvrir le panneau : lien href="#cookies" n'importe où (footer, page mentions légales),
//   ou window.dispatchEvent(new Event("pep-cookies-open")).
// - Le choix est publié dans window.PEPConsent et l'événement « pep-consent » (detail = choix).

type Choice = { statistics: boolean; marketing: boolean }

const KEY = "pep-consent"
const VERSION = 1
const MAX_AGE = 1000 * 60 * 60 * 24 * 182
const OPEN_EVENT = "pep-cookies-open"

const DEFAULT_TEXT =
    "Nous utilisons des cookies et technologies similaires pour mesurer l’audience du site et, si vous l’acceptez, mesurer l’efficacité de nos publicités. Les cookies nécessaires au fonctionnement du site restent toujours actifs. Vous pouvez accepter, refuser ou choisir par catégorie, et modifier votre choix à tout moment."

const CATEGORIES = [
    { key: "necessary", label: "Nécessaires", text: "Indispensables au fonctionnement du site : mémorisation de votre choix, sécurité, accès à l’espace client. Toujours actifs, ils ne nécessitent pas de consentement." },
    { key: "statistics", label: "Statistiques", text: "Mesure d’audience pour comprendre comment le site est consulté et l’améliorer (par exemple Google Analytics)." },
    { key: "marketing", label: "Marketing", text: "Mesure de l’efficacité de nos publicités et affichage d’annonces adaptées à vos centres d’intérêt (par exemple Meta)." },
]

function readChoice(): (Choice & { date: number }) | null {
    try {
        const raw = window.localStorage.getItem(KEY)
        if (!raw) return null
        const c = JSON.parse(raw)
        if (!c || c.v !== VERSION || !c.date || Date.now() - c.date > MAX_AGE) return null
        return { statistics: !!c.statistics, marketing: !!c.marketing, date: c.date }
    } catch (e) {
        return null
    }
}

function saveChoice(c: Choice) {
    try {
        window.localStorage.setItem(KEY, JSON.stringify({ v: VERSION, date: Date.now(), statistics: c.statistics, marketing: c.marketing }))
    } catch (e) {}
}

function gtag(..._args: any[]) {
    const w = window as any
    w.dataLayer = w.dataLayer || []
    // gtag attend l'objet arguments, pas un tableau
    w.dataLayer.push(arguments)
}

function initDefaults() {
    const w = window as any
    if (w.__pepConsentInit) return
    w.__pepConsentInit = true
    gtag("consent", "default", {
        ad_storage: "denied",
        ad_user_data: "denied",
        ad_personalization: "denied",
        analytics_storage: "denied",
        wait_for_update: 500,
    })
}

function loadGA(id: string) {
    const w = window as any
    if (!id || w.__pepGA) return
    w.__pepGA = true
    const s = document.createElement("script")
    s.async = true
    s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(id)
    document.head.appendChild(s)
    gtag("js", new Date())
    gtag("config", id)
}

function loadPixel(id: string) {
    const w = window as any
    if (!id || w.__pepPixel) return
    w.__pepPixel = true
    if (!w.fbq) {
        const n: any = function () {
            n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments)
        }
        w.fbq = n
        if (!w._fbq) w._fbq = n
        n.push = n
        n.loaded = true
        n.version = "2.0"
        n.queue = []
        const s = document.createElement("script")
        s.async = true
        s.src = "https://connect.facebook.net/fr_FR/fbevents.js"
        document.head.appendChild(s)
    }
    w.fbq("init", id)
    w.fbq("track", "PageView")
}

function clearTrackerCookies() {
    const host = window.location.hostname
    const parts = host.split(".")
    const domains = ["", host, "." + host, parts.length > 1 ? "." + parts.slice(-2).join(".") : ""]
    document.cookie.split(";").forEach((c) => {
        const name = c.split("=")[0].trim()
        if (!/^(_ga|_gid|_gat|_gcl|_fbp|_fbc)/.test(name)) return
        domains.forEach((d) => {
            document.cookie = name + "=; Max-Age=0; path=/" + (d ? "; domain=" + d : "")
        })
    })
}

function apply(c: Choice, gaId: string, pixelId: string) {
    const w = window as any
    gtag("consent", "update", {
        analytics_storage: c.statistics ? "granted" : "denied",
        ad_storage: c.marketing ? "granted" : "denied",
        ad_user_data: c.marketing ? "granted" : "denied",
        ad_personalization: c.marketing ? "granted" : "denied",
    })
    if (c.statistics) loadGA((gaId || "").trim())
    if (c.marketing) loadPixel((pixelId || "").trim())
    w.PEPConsent = { statistics: c.statistics, marketing: c.marketing }
    try {
        window.dispatchEvent(new CustomEvent("pep-consent", { detail: w.PEPConsent }))
    } catch (e) {}
}

const CSS = [
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');",
    ".pck { position: fixed; inset: 0; z-index: 2147483000; display: flex; align-items: center; justify-content: center; padding: 20px; box-sizing: border-box; font-family: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif; color: #0a0a0a; -webkit-font-smoothing: antialiased; }",
    ".pck *, .pck *::before, .pck *::after { box-sizing: border-box; }",
    ".pck.inline { position: relative; inset: auto; width: 100%; height: 100%; z-index: auto; background: rgba(10,10,10,.45); }",
    ".pck-back { position: absolute; inset: 0; background: rgba(10,10,10,.45); -webkit-backdrop-filter: blur(2px); backdrop-filter: blur(2px); animation: pck-fade .25s ease; }",
    ".pck-card { position: relative; width: 100%; max-width: 620px; max-height: calc(100vh - 40px); overflow: auto; background: #fff; border-radius: 18px; padding: 28px 28px 20px; box-shadow: 0 24px 60px rgba(0,0,0,.18), 0 4px 12px rgba(0,0,0,.08); animation: pck-in .35s cubic-bezier(.2,.8,.2,1); outline: none; }",
    ".pck-brand { display: inline-flex; align-items: center; gap: 8px; margin: 0 0 18px; font-size: 20px; font-weight: 800; letter-spacing: -.035em; line-height: 1; white-space: nowrap; }",
    ".pck-brand i { font-style: normal; color: #c2361f; }",
    ".pck-logo { display: block; height: 30px; width: auto; }",
    ".pck h2 { margin: 0; font-size: 18px; font-weight: 600; letter-spacing: -.015em; line-height: 1.3; }",
    ".pck-txt { margin: 10px 0 0; font-size: 14px; line-height: 1.6; color: #3a3a3a; }",
    ".pck-links { display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 14px; font-size: 13px; }",
    ".pck-links a, .pck-links button { color: #0a0a0a; text-decoration: underline; text-underline-offset: 3px; text-decoration-color: rgba(10,10,10,.3); background: none; border: 0; padding: 0; font-family: inherit; font-size: inherit; cursor: pointer; }",
    ".pck-links a:hover, .pck-links button:hover { text-decoration-color: #0a0a0a; }",
    ".pck-sws { display: flex; flex-wrap: wrap; gap: 12px 24px; margin-top: 20px; }",
    ".pck-sw { display: inline-flex; align-items: center; gap: 10px; background: none; border: 0; padding: 0; color: inherit; font-family: inherit; font-size: 13.5px; font-weight: 500; cursor: pointer; }",
    ".pck-sw:disabled { cursor: default; color: #6b6b6b; }",
    ".pck-track { position: relative; flex-shrink: 0; width: 38px; height: 22px; border-radius: 99px; background: #d6d6d3; transition: background .2s; }",
    ".pck-track::after { content: ''; position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.2); transition: transform .2s; }",
    '.pck-sw[aria-checked="true"] .pck-track { background: #0a0a0a; }',
    '.pck-sw:disabled[aria-checked="true"] .pck-track { background: #a3a3a3; }',
    '.pck-sw[aria-checked="true"] .pck-track::after { transform: translateX(16px); }',
    ".pck-sw:focus-visible .pck-track { outline: 2px solid #c2361f; outline-offset: 2px; }",
    ".pck-det { display: grid; gap: 8px; margin-top: 18px; }",
    ".pck-det div { background: #f5f5f4; border-radius: 12px; padding: 12px 14px; font-size: 13px; line-height: 1.55; color: #3a3a3a; }",
    ".pck-det b { display: block; margin-bottom: 2px; color: #0a0a0a; font-weight: 600; }",
    ".pck-btns { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 10px; margin-top: 24px; }",
    ".pck-btn { display: inline-flex; align-items: center; justify-content: center; min-height: 46px; padding: 10px 16px; border-radius: 999px; border: 1px solid #0a0a0a; background: #0a0a0a; color: #fff; font-family: inherit; font-size: 14px; font-weight: 500; line-height: 1.2; text-align: center; cursor: pointer; transition: background .15s; }",
    ".pck-btn:hover { background: #2a2a2a; }",
    ".pck-btn.ghost { background: transparent; color: #0a0a0a; border-color: rgba(10,10,10,.22); }",
    ".pck-btn.ghost:hover { background: rgba(10,10,10,.05); }",
    ".pck-btn:focus-visible { outline: 2px solid #c2361f; outline-offset: 2px; }",
    ".pck-note { margin: 14px 0 0; font-size: 12px; line-height: 1.5; color: #6b6b6b; text-align: center; }",
    "@media (max-width: 600px) { .pck { align-items: flex-end; padding: 10px; } .pck-card { padding: 22px 18px 16px; max-height: calc(100vh - 20px); } .pck-brand { margin-bottom: 14px; font-size: 18px; } .pck-logo { height: 26px; } .pck-btns { grid-template-columns: 1fr; gap: 8px; } .pck-btns .pck-sel { order: 3; } }",
    "@keyframes pck-fade { from { opacity: 0; } to { opacity: 1; } }",
    "@keyframes pck-in { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }",
    "@media (prefers-reduced-motion: reduce) { .pck-back, .pck-card { animation: none; } .pck-track, .pck-track::after { transition: none; } }",
].join("\n")

function Switch(props: { label: string; checked: boolean; disabled?: boolean; onChange?: (v: boolean) => void }) {
    return (
        <button
            type="button"
            role="switch"
            className="pck-sw"
            aria-checked={props.checked ? "true" : "false"}
            disabled={props.disabled}
            onClick={() => props.onChange && props.onChange(!props.checked)}
        >
            <span className="pck-track" aria-hidden="true" />
            {props.label}
        </button>
    )
}

function Panel(props: {
    inline?: boolean
    logo?: any
    text: string
    stats: boolean
    mkt: boolean
    setStats: (v: boolean) => void
    setMkt: (v: boolean) => void
    onDecide: (c: Choice) => void
}) {
    const [details, setDetails] = useState(false)
    const cardRef = useRef<HTMLDivElement>(null)
    useEffect(() => {
        if (!props.inline && cardRef.current) cardRef.current.focus()
    }, [])
    const logoSrc = props.logo && props.logo.src
    return (
        <div className={"pck" + (props.inline ? " inline" : "")}>
            <style dangerouslySetInnerHTML={{ __html: CSS }} />
            {props.inline ? null : <div className="pck-back" />}
            <div className="pck-card" ref={cardRef} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="pck-title" aria-describedby="pck-text">
                <span className="pck-brand">
                    {logoSrc ? <img className="pck-logo" src={logoSrc} alt="" /> : null}
                    <span>Proche <i>&amp;</i> Pro</span>
                </span>
                <h2 id="pck-title">Paramètres de confidentialité</h2>
                <p className="pck-txt" id="pck-text">{props.text}</p>
                <div className="pck-links">
                    <a href="/mentions-legales" target="_top">Politique de confidentialité</a>
                    <a href="/cgu" target="_top">CGU</a>
                    <button type="button" aria-expanded={details ? "true" : "false"} onClick={() => setDetails(!details)}>
                        {details ? "Masquer le détail" : "En savoir plus"}
                    </button>
                </div>
                {details ? (
                    <div className="pck-det">
                        {CATEGORIES.map((c) => (
                            <div key={c.key}>
                                <b>{c.label}</b>
                                {c.text}
                            </div>
                        ))}
                    </div>
                ) : null}
                <div className="pck-sws">
                    <Switch label="Marketing" checked={props.mkt} onChange={props.setMkt} />
                    <Switch label="Statistiques" checked={props.stats} onChange={props.setStats} />
                    <Switch label="Nécessaires" checked disabled />
                </div>
                <div className="pck-btns">
                    <button type="button" className="pck-btn ghost pck-sel" onClick={() => props.onDecide({ statistics: props.stats, marketing: props.mkt })}>
                        Valider la sélection
                    </button>
                    <button type="button" className="pck-btn" onClick={() => props.onDecide({ statistics: false, marketing: false })}>
                        Tout refuser
                    </button>
                    <button type="button" className="pck-btn" onClick={() => props.onDecide({ statistics: true, marketing: true })}>
                        Tout accepter
                    </button>
                </div>
                <p className="pck-note">Votre choix est conservé 6 mois. Vous pouvez le modifier à tout moment via « Gestion des cookies » en bas de page.</p>
            </div>
        </div>
    )
}

/**
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight any
 * @framerIntrinsicWidth 1
 * @framerIntrinsicHeight 1
 */
export default function PEPCookies(props: any) {
    const isCanvas = RenderTarget.current() === RenderTarget.canvas
    const [mounted, setMounted] = useState(false)
    const [open, setOpen] = useState(false)
    const [stats, setStats] = useState(false)
    const [mkt, setMkt] = useState(false)
    const text = props.text || DEFAULT_TEXT

    useEffect(() => {
        if (isCanvas) return
        setMounted(true)
        initDefaults()
        const saved = readChoice()
        if (saved) apply(saved, props.gaId, props.pixelId)
        else setOpen(true)

        const show = () => {
            const c = readChoice()
            setStats(!!(c && c.statistics))
            setMkt(!!(c && c.marketing))
            setOpen(true)
        }
        const onHash = () => {
            if (window.location.hash !== "#cookies") return
            try { window.history.replaceState(null, "", window.location.pathname + window.location.search) } catch (e) {}
            show()
        }
        const onClick = (e: any) => {
            const a = e.target && e.target.closest ? e.target.closest('a[href="#cookies"]') : null
            if (!a) return
            e.preventDefault()
            show()
        }
        onHash()
        window.addEventListener(OPEN_EVENT, show)
        window.addEventListener("hashchange", onHash)
        document.addEventListener("click", onClick)
        return () => {
            window.removeEventListener(OPEN_EVENT, show)
            window.removeEventListener("hashchange", onHash)
            document.removeEventListener("click", onClick)
        }
    }, [])

    const decide = (c: Choice) => {
        const prev = readChoice()
        saveChoice(c)
        setOpen(false)
        apply(c, props.gaId, props.pixelId)
        const withdrew = !!prev && ((prev.statistics && !c.statistics) || (prev.marketing && !c.marketing))
        if (withdrew) {
            // Retrait du consentement : on efface les cookies de mesure et on recharge pour arrêter les scripts déjà chargés
            clearTrackerCookies()
            window.location.reload()
        }
    }

    if (isCanvas) {
        if (!props.preview) return <div style={{ ...props.style, pointerEvents: "none" }} />
        return (
            <div style={{ ...props.style, overflow: "hidden" }}>
                <Panel inline logo={props.logo} text={text} stats={stats} mkt={mkt} setStats={setStats} setMkt={setMkt} onDecide={() => {}} />
            </div>
        )
    }
    if (!mounted || !open) return null
    return createPortal(
        <Panel logo={props.logo} text={text} stats={stats} mkt={mkt} setStats={setStats} setMkt={setMkt} onDecide={decide} />,
        document.body
    )
}

addPropertyControls(PEPCookies, {
    logo: { type: ControlType.ResponsiveImage, title: "Logo" },
    text: {
        type: ControlType.String,
        title: "Texte",
        defaultValue: DEFAULT_TEXT,
        displayTextArea: true,
    },
    gaId: {
        type: ControlType.String,
        title: "Google Analytics",
        placeholder: "G-XXXXXXXXXX",
        description: "Chargé seulement si « Statistiques » est accepté. Laisser vide si non utilisé.",
    },
    pixelId: {
        type: ControlType.String,
        title: "Meta Pixel",
        placeholder: "123456789012345",
        description: "Chargé seulement si « Marketing » est accepté. Laisser vide si non utilisé.",
    },
    preview: {
        type: ControlType.Boolean,
        title: "Aperçu",
        description: "Affiche le panneau dans l'éditeur (agrandir le calque). Sans effet sur le site publié.",
        defaultValue: false,
    },
})
