import { useEffect, useRef, useState } from "react"
import { RenderTarget, addPropertyControls, ControlType } from "framer"

// PROCHE & PRO - header et footer du site (un seul composant, prop Bloc).
// Copie du header Kitly (meme glass, memes boutons, memes tailles) avec la marque Proche & Pro.
// Header : position Fixed, Top 0, Left 0, Width 100 %, Height 70, Z index 20.
// Footer : en bas de la page, Bloc = Footer, Width 100 %, Height Fit.
// Ton adaptatif (prop Ton = Auto) : header clair sur fond clair, sombre sur fond fonce.
// Les sections indiquent leur ton dans data-framer-name : « [sombre] » ou « [clair] ».

type NavLink = { label: string; href: string }

const CONTACT_EMAIL = "contact@procheetpro.fr"

const LINKS = {
    home: { label: "Accueil", href: "/" },
    work: { label: "Réalisations", href: "/nos-etudes-de-cas" },
    offers: { label: "Formules", href: "/#formules" },
    space: { label: "Votre espace", href: "/#espace" },
    steps: { label: "Le déroulé", href: "/#deroule" },
    faq: { label: "FAQ", href: "/#faq" },
    contact: { label: "Nous écrire", href: "mailto:" + CONTACT_EMAIL },
    login: { label: "Connexion", href: "/#espace" },
    project: { label: "Mon projet", href: "/#contact" },
    legal: { label: "Mentions légales", href: "/mentions-legales" },
    cgu: { label: "CGU", href: "/cgu" },
    cgv: { label: "CGV", href: "/cgv" },
}

const NAV: NavLink[] = [LINKS.home, LINKS.work, LINKS.offers, LINKS.space]

const FOOTER_COLS: { title: string; links: NavLink[] }[] = [
    { title: "Explorer", links: [LINKS.work, LINKS.offers, LINKS.contact] },
    {
        title: "Votre espace",
        links: [
            LINKS.login,
            { label: "Parler de mon projet", href: LINKS.project.href },
            LINKS.space,
        ],
    },
    { title: "Le projet", links: [LINKS.steps, LINKS.faq, LINKS.legal] },
]

const FONTS =
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=Instrument+Serif:ital@0;1&display=swap');"

const TOKENS = [
    "--k-ink: #0a0a0a;",
    "--k-paper: #ffffff;",
    "--k-grey: #f5f5f4;",
    "--k-line: #e4e4e2;",
    "--k-mut: #6f6f6c;",
    "--k-red: #c2361f;",
    "--k-serif: 'Instrument Serif', Georgia, serif;",
    "--k-sans: 'Inter', -apple-system, 'Segoe UI', Arial, sans-serif;",
].join(" ")

const HEADER_CSS = [
    FONTS,
    ".khd { " + TOKENS + " position: relative; overflow: visible; box-sizing: border-box; font-family: var(--k-sans); color: var(--k-ink); -webkit-font-smoothing: antialiased; container-type: inline-size; }",
    ".khd *, .khd *::before, .khd *::after { box-sizing: border-box; }",
    ".khd-glass { position: absolute; top: 0; left: 0; right: 0; height: 120px; pointer-events: none; }",
    ".khd-glass i { position: absolute; inset: 0; display: block; }",
    ".khd-glass i:nth-child(1) { -webkit-backdrop-filter: blur(1px); backdrop-filter: blur(1px); -webkit-mask-image: linear-gradient(to bottom, #000 45%, transparent 100%); mask-image: linear-gradient(to bottom, #000 45%, transparent 100%); }",
    ".khd-glass i:nth-child(2) { -webkit-backdrop-filter: blur(3px); backdrop-filter: blur(3px); -webkit-mask-image: linear-gradient(to bottom, #000 30%, transparent 75%); mask-image: linear-gradient(to bottom, #000 30%, transparent 75%); }",
    ".khd-glass i:nth-child(3) { -webkit-backdrop-filter: blur(7px); backdrop-filter: blur(7px); -webkit-mask-image: linear-gradient(to bottom, #000 15%, transparent 55%); mask-image: linear-gradient(to bottom, #000 15%, transparent 55%); }",
    ".khd-glass i:nth-child(4) { -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); -webkit-mask-image: linear-gradient(to bottom, #000 0%, transparent 35%); mask-image: linear-gradient(to bottom, #000 0%, transparent 35%); }",
    ".khd-inner { position: relative; z-index: 1; height: 100%; max-width: 1160px; margin: 0 auto; padding: 0 20px; display: flex; align-items: center; justify-content: space-between; gap: 24px; transition: transform .3s ease; }",
    '.khd[data-scrolled="true"] .khd-inner { transform: translateY(-6px); }',
    ".khd-left, .khd-right { display: flex; align-items: center; }",
    ".khd-left { gap: 36px; }",
    ".khd-right { gap: 8px; }",
    ".khd-logo { color: var(--k-ink); text-decoration: none; font-size: 22px; font-weight: 900; letter-spacing: -.04em; line-height: 1; white-space: nowrap; }",
    ".khd-logo-m { display: inline-flex; align-items: center; gap: 8px; }",
    ".khd-mark { display: block; width: 22px; height: 22px; color: var(--k-red); }",
    ".khd-logo-img { display: block; height: 32px; width: auto; }",
    "@container (max-width: 809px) { .khd-logo-img { height: 28px; } }",
    ".khd-logo i, .kft-logo i { font-style: normal; font-family: var(--k-serif); font-weight: 400; color: var(--k-red); }",
    ".khd-nav { display: flex; align-items: center; gap: 22px; }",
    ".khd-link { color: rgba(10,10,10,.6); text-decoration: none; font-size: 14px; font-weight: 600; transition: color .2s ease; }",
    '.khd-link:hover, .khd-link[aria-current="page"] { color: var(--k-ink); }',
    ".khd-btn { display: inline-flex; align-items: center; height: 38px; border-radius: 999px; font-size: 13.5px; font-weight: 700; text-decoration: none; white-space: nowrap; border: 1px solid var(--k-ink); transition: background .15s ease, translate .2s ease; }",
    ".khd-btn:hover { translate: 0 -1px; }",
    ".khd-ghost { padding: 0 16px; color: var(--k-ink); background: transparent; border-color: rgba(10,10,10,.18); }",
    ".khd-ghost:hover { background: rgba(10,10,10,.05); }",
    ".khd-solid { gap: 10px; padding: 0 5px 0 16px; color: var(--k-paper); background: var(--k-ink); }",
    ".khd-solid:hover { background: #2a2a2a; }",
    ".khd-chip { display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px; border-radius: 999px; background: rgba(255,255,255,.16); transition: transform .2s ease; }",
    ".khd-solid:hover .khd-chip { transform: translateX(2px); }",
    ".khd-chip svg { display: block; }",
    ".khd-burger { display: none; width: 38px; height: 38px; border-radius: 999px; border: 1px solid rgba(10,10,10,.18); background: transparent; color: var(--k-ink); align-items: center; justify-content: center; cursor: pointer; padding: 0; }",
    ".khd-cart { position: relative; display: inline-flex; flex-shrink: 0; width: 38px; height: 38px; border-radius: 999px; border: 1px solid rgba(10,10,10,.18); background: transparent; color: var(--k-ink); align-items: center; justify-content: center; text-decoration: none; transition: background .15s ease, translate .2s ease; }",
    ".khd-cart:hover { background: rgba(10,10,10,.05); translate: 0 -1px; }",
    ".khd-menu { position: absolute; z-index: 2; top: calc(100% - 4px); left: 12px; right: 12px; background: var(--k-paper); border: 1px solid var(--k-line); border-radius: 18px; padding: 8px; box-shadow: 0 16px 40px rgba(10,10,10,.08); display: flex; flex-direction: column; }",
    ".khd-menu a { padding: 12px 14px; border-radius: 12px; color: var(--k-ink); text-decoration: none; font-size: 15px; font-weight: 600; }",
    ".khd-menu a:hover { background: var(--k-grey); }",
    ".khd a:focus-visible, .khd button:focus-visible { outline: 2px solid var(--k-ink); outline-offset: 3px; }",
    "@media (prefers-reduced-motion: reduce) { .khd *, .khd-inner { transition: none !important; } }",
    "@container (max-width: 1040px) { .khd-nav { display: none; } .khd-burger { display: inline-flex; } }",
    "@container (max-width: 809px) { .khd-inner { padding: 0 14px; } .khd-logo { font-size: 20px; } .khd-right { gap: 6px; } .khd-ghost { display: none; } .khd-solid { padding: 0 5px 0 14px; } }",
    "@container (max-width: 520px) { .khd-cart { display: none; } .khd-logo { font-size: 18px; } .khd-left { gap: 16px; } .khd-solid { font-size: 13px; } }",
    "@container (max-width: 340px) { .khd-logo-m span { display: none; } }",
    "@container (max-width: 1040px) { .khd-menu a { padding: 14px 16px; font-size: 16px; } }",
].join("\n")

const TONE_CSS = [
    // Chaque element du header (logo, liens, boutons) prend son propre ton selon le fond juste en dessous.
    ".khd-logo, .khd-link { transition: color .3s ease; }",
    ".khd-logo i, .khd-mark { transition: color .3s ease; }",
    ".khd-btn, .khd-cart, .khd-burger { transition: background .3s ease, color .3s ease, border-color .3s ease, translate .2s ease; }",
    '.khd-logo[data-t="dark"] { color: var(--k-paper); }',
    '.khd-logo[data-t="dark"] i, .khd-logo[data-t="dark"] .khd-mark { color: #ffc2ad; }',
    '.khd-link[data-t="dark"] { color: rgba(255,255,255,.78); }',
    '.khd-logo[data-t="dark"], .khd-link[data-t="dark"] { text-shadow: 0 1px 10px rgba(0,0,0,.28); }',
    '.khd-link[data-t="dark"]:hover, .khd-link[data-t="dark"][aria-current="page"] { color: var(--k-paper); }',
    '.khd-ghost[data-t="dark"], .khd-burger[data-t="dark"], .khd-cart[data-t="dark"] { color: var(--k-paper); background: transparent; border-color: rgba(255,255,255,.34); }',
    '.khd-ghost[data-t="dark"]:hover, .khd-burger[data-t="dark"]:hover, .khd-cart[data-t="dark"]:hover { background: rgba(255,255,255,.1); }',
    '.khd-solid[data-t="dark"] { color: var(--k-ink); background: var(--k-paper); border-color: var(--k-paper); }',
    '.khd-solid[data-t="dark"]:hover { background: #e9e9e7; }',
    '.khd-solid[data-t="dark"] .khd-chip { background: rgba(10,10,10,.08); }',
    '.khd-inner [data-t="dark"]:focus-visible { outline-color: var(--k-paper); }',
    "@media (prefers-reduced-motion: reduce) { .khd-logo, .khd-link, .khd-btn, .khd-cart, .khd-burger { transition: none !important; } }",
].join("\n")

const FOOTER_CSS = [
    FONTS,
    ".kft { " + TOKENS + " width: 100%; box-sizing: border-box; background: var(--k-paper); color: var(--k-ink); font-family: var(--k-sans); -webkit-font-smoothing: antialiased; border-top: 1px solid var(--k-line); container-type: inline-size; }",
    ".kft *, .kft *::before, .kft *::after { box-sizing: border-box; }",
    ".kft-inner { max-width: 1160px; margin: 0 auto; padding: 56px 20px 28px; }",
    ".kft-top { display: flex; justify-content: space-between; gap: 48px; }",
    ".kft-brand { display: flex; flex-direction: column; gap: 12px; max-width: 320px; }",
    ".kft-logo { color: var(--k-ink); text-decoration: none; font-size: 24px; font-weight: 900; letter-spacing: -.04em; line-height: 1; display: inline-flex; align-items: center; gap: 8px; }",
    ".kft-logo .khd-mark { width: 22px; height: 22px; color: var(--k-red); }",
    ".kft-logo .khd-logo-img { height: 34px; }",
    ".kft-tagline { margin: 0; color: var(--k-mut); font-size: 14px; line-height: 1.5; }",
    ".kft-tagline em { font-family: var(--k-serif); font-style: italic; color: var(--k-ink); font-size: 16px; }",
    ".kft-cols { display: flex; gap: 64px; }",
    ".kft-col { display: flex; flex-direction: column; gap: 10px; min-width: 120px; }",
    ".kft-title { margin: 0 0 4px; font-size: 12px; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; color: var(--k-mut); }",
    ".kft-link { color: var(--k-ink); text-decoration: none; font-size: 14px; font-weight: 500; }",
    ".kft-link:hover { text-decoration: underline; text-underline-offset: 3px; }",
    ".kft a:focus-visible { outline: 2px solid var(--k-ink); outline-offset: 3px; }",
    ".kft-bottom { margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--k-line); display: flex; justify-content: space-between; gap: 16px; color: var(--k-mut); font-size: 12.5px; }",
    ".kft-top-link { color: var(--k-ink); text-decoration: none; font-weight: 600; }",
    ".kft-legal { display: flex; flex-wrap: wrap; gap: 6px 18px; }",
    ".kft-legal a { color: var(--k-mut); text-decoration: none; }",
    ".kft-legal a:hover { color: var(--k-ink); text-decoration: underline; text-underline-offset: 3px; }",
    "@container (max-width: 809px) { .kft-inner { padding: 40px 16px 24px; } .kft-top { flex-direction: column; gap: 32px; } .kft-cols { flex-wrap: wrap; gap: 32px 40px; } .kft-bottom { flex-direction: column; margin-top: 32px; } }",
].join("\n")

function isActive(path: string, href: string): boolean {
    if (!path || href.indexOf("#") !== -1 || href.indexOf(":") !== -1) return false
    if (href === "/") return path === "/"
    return path === href || path.startsWith(href + "/")
}

function Chevron() {
    return (
        <svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true">
            <path d="M4.5 3L7.5 6L4.5 9" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
}

function Burger({ open }: { open: boolean }) {
    return (
        <svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">
            {open ? (
                <path d="M4 4L12 12M12 4L4 12" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            ) : (
                <path d="M2.5 5H13.5M2.5 11H13.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            )}
        </svg>
    )
}

function Mark() {
    // Etoile Proche & Pro (meme dessin que dans les embeds).
    return (
        <svg className="khd-mark" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M12 1.5l2.1 7.1 6.6-3.3-3.3 6.6 7.1 2.1-7.1 2.1 3.3 6.6-6.6-3.3L12 22.5l-2.1-7.1-6.6 3.3 3.3-6.6L-.5 12l7.1-2.1L3.3 3.3l6.6 3.3z" transform="scale(.92) translate(1 1)" />
        </svg>
    )
}

function logoSrc(logo: any): string {
    if (!logo) return ""
    if (typeof logo === "string") return logo
    return logo.src || ""
}

function Logo({ className, logo }: { className: string; logo?: any }) {
    const src = logoSrc(logo)
    return (
        <a className={className + " khd-logo-m"} href="/" target="_top" aria-label="Proche & Pro, accueil">
            {src ? <img className="khd-logo-img" src={src} alt="" /> : <Mark />}
            <span>
                Proche <i>&amp;</i> Pro
            </span>
        </a>
    )
}

function CartLink() {
    return (
        <a className="khd-cart" href={LINKS.offers.href} target="_top" aria-label="Formules" title="Formules">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d="M5 7h14l-1 13H6z" />
                <path d="M9 7a3 3 0 0 1 6 0" />
            </svg>
        </a>
    )
}

// ---------------------------------------------------------------------------
// TON ADAPTATIF (prop Ton = Auto), meme principe que le header Navire/Kitly :
// on lit le fond qui passe sous le header (couleur, degrade, image, y compris
// dans les embeds en iframe). Ici chaque element (logo, chaque lien, chaque
// bouton) est mesure sous son propre centre : sur un fond mi-clair mi-sombre,
// la partie au-dessus du clair reste noire et celle au-dessus du sombre passe en blanc.
// Image, video ou shader illisible : [sombre] ou [clair] dans le nom du calque.
// ---------------------------------------------------------------------------
type Tone = "light" | "dark"
const HINT_DARK = /\[(sombre|dark)\]/i
const HINT_LIGHT = /\[(clair|light)\]/i
const DARK_BELOW = 0.17
const LIGHT_ABOVE = 0.24
const ZONES = ".khd-logo, .khd-link, .khd-btn, .khd-cart, .khd-burger"
const imageLumCache: Record<string, number | null> = {}

function srgbLum(r: number, g: number, b: number): number {
    const f = (v: number) => {
        const c = v / 255
        return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
    }
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
}

function readColors(s: string): number[][] {
    const out: number[][] = []
    if (!s) return out
    const re = /rgba?\(([^)]+)\)/g
    let m: RegExpExecArray | null
    while ((m = re.exec(s))) {
        const p = m[1].split(/[\s,\/]+/).filter(Boolean)
        if (p.length < 3) continue
        let a = p.length > 3 ? parseFloat(p[3]) : 1
        if (p.length > 3 && p[3].indexOf("%") > 0) a = a / 100
        out.push([parseFloat(p[0]), parseFloat(p[1]), parseFloat(p[2]), isNaN(a) ? 1 : a])
    }
    return out
}

// Luminance moyenne d'une image (chargee a part en CORS) ; null tant qu'elle n'est pas lue.
function imageLum(src: string): number | null {
    if (!src || src.indexOf("data:image/svg") === 0) return null
    if (src in imageLumCache) return imageLumCache[src]
    imageLumCache[src] = null
    try {
        const im = new Image()
        im.crossOrigin = "anonymous"
        im.onload = () => {
            try {
                const c = document.createElement("canvas")
                c.width = 16
                c.height = 16
                const ctx = c.getContext("2d")
                if (!ctx) return
                ctx.drawImage(im, 0, 0, 16, 16)
                const d = ctx.getImageData(0, 0, 16, 16).data
                let sum = 0
                let w = 0
                for (let i = 0; i < d.length; i += 4) {
                    const a = d[i + 3] / 255
                    sum += srgbLum(d[i], d[i + 1], d[i + 2]) * a
                    w += a
                }
                if (w > 8) {
                    imageLumCache[src] = sum / w
                    window.dispatchEvent(new Event("khd-tone-check"))
                }
            } catch (e) {}
        }
        im.src = src
    } catch (e) {}
    return null
}

// Luminance du fond visible au point (x, y) d'un document, sous le header.
// Les voiles semi-transparents rencontres sont composes par-dessus le fond trouve.
function lumAt(doc: Document, x: number, y: number, root: HTMLElement | null, depth: number): number | null {
    let els: Element[] = []
    try {
        els = doc.elementsFromPoint(x, y)
    } catch (e) {
        return null
    }
    const view = doc.defaultView || window
    const veils: number[][] = []
    const finish = (base: number) => {
        let l = base
        for (let i = veils.length - 1; i >= 0; i--) l = l * (1 - veils[i][1]) + veils[i][0] * veils[i][1]
        return l
    }
    for (let i = 0; i < els.length; i++) {
        const el = els[i] as HTMLElement
        if (root && (el === root || root.contains(el))) continue
        const name = (el.getAttribute && el.getAttribute("data-framer-name")) || ""
        if (name) {
            if (HINT_DARK.test(name)) return finish(0)
            if (HINT_LIGHT.test(name)) return finish(1)
        }
        const tag = (el.tagName || "").toUpperCase()
        if (tag === "IFRAME") {
            if (depth < 2) {
                try {
                    const d = (el as HTMLIFrameElement).contentDocument
                    if (d) {
                        const r = el.getBoundingClientRect()
                        const l = lumAt(d, x - r.left, y - r.top, null, depth + 1)
                        if (l !== null) return finish(l)
                    }
                } catch (e) {}
            }
            continue
        }
        if (tag === "IMG") {
            const im = el as HTMLImageElement
            const l = imageLum(im.currentSrc || im.src)
            if (l !== null) return finish(l)
            continue
        }
        if (tag === "VIDEO" || tag === "CANVAS") continue
        let cs: CSSStyleDeclaration
        try {
            cs = view.getComputedStyle(el)
        } catch (e) {
            continue
        }
        const bg = readColors(cs.backgroundColor)[0]
        if (bg && bg[3] >= 0.85) return finish(srgbLum(bg[0], bg[1], bg[2]))
        if (bg && bg[3] > 0.05) veils.push([srgbLum(bg[0], bg[1], bg[2]), bg[3]])
        const bi = cs.backgroundImage
        if (bi && bi !== "none") {
            const u = /url\(["']?([^"')]+)["']?\)/.exec(bi)
            if (u) {
                const l = imageLum(u[1])
                if (l !== null) return finish(l)
            } else {
                const cols = readColors(bi).filter((c) => c[3] >= 0.5)
                if (cols.length) {
                    let s = 0
                    for (let k = 0; k < cols.length; k++) s += srgbLum(cols[k][0], cols[k][1], cols[k][2])
                    return finish(s / cols.length)
                }
            }
        }
    }
    return null
}

function useAdaptiveTone(ref: { current: HTMLElement | null }, forced: string | undefined, isCanvas: boolean) {
    const fixed: Tone | null = forced === "dark" ? "dark" : forced === "light" ? "light" : null
    useEffect(() => {
        const root = ref.current
        if (!root) return
        const apply = (el: Element, t: Tone) => {
            if (el.getAttribute("data-t") !== t) el.setAttribute("data-t", t)
        }
        if (fixed || isCanvas || typeof window === "undefined") {
            root.querySelectorAll(ZONES).forEach((el) => apply(el, fixed || "light"))
            return
        }
        let raf = 0
        const measure = () => {
            raf = 0
            const vh = window.innerHeight || document.documentElement.clientHeight
            const hr = root.getBoundingClientRect()
            const y = Math.max(1, Math.min(vh - 1, hr.top + Math.min(hr.height || 70, 70) / 2))
            root.querySelectorAll(ZONES).forEach((el) => {
                const r = el.getBoundingClientRect()
                if (!r.width) return
                const xs = r.width > 60 ? [0.15, 0.5, 0.85] : [0.5]
                const dy = [-8, 0, 8]
                let sum = 0
                let n = 0
                for (const fx of xs) {
                    for (const d of dy) {
                        const l = lumAt(document, r.left + r.width * fx, y + d, root, 0)
                        if (l !== null) {
                            sum += l
                            n++
                        }
                    }
                }
                const avg = n ? sum / n : 1
                const cur = (el.getAttribute("data-t") as Tone) || "light"
                let next: Tone = cur
                if (avg < DARK_BELOW) next = "dark"
                else if (avg > LIGHT_ABOVE) next = "light"
                apply(el, next)
            })
        }
        const schedule = () => {
            if (!raf) raf = window.requestAnimationFrame(measure)
        }
        schedule()
        const timer = window.setInterval(schedule, 600)
        window.addEventListener("scroll", schedule, { passive: true, capture: true } as any)
        window.addEventListener("resize", schedule)
        window.addEventListener("load", schedule)
        window.addEventListener("hashchange", schedule)
        window.addEventListener("khd-tone-check", schedule)
        return () => {
            if (raf) window.cancelAnimationFrame(raf)
            window.clearInterval(timer)
            window.removeEventListener("scroll", schedule, true)
            window.removeEventListener("resize", schedule)
            window.removeEventListener("load", schedule)
            window.removeEventListener("hashchange", schedule)
            window.removeEventListener("khd-tone-check", schedule)
        }
    }, [fixed, isCanvas])
}

function HeaderView(props: { style?: any; tone?: string; logo?: any }) {
    const isCanvas = RenderTarget.current() === RenderTarget.canvas
    const rootRef = useRef<HTMLElement>(null)
    useAdaptiveTone(rootRef, props.tone, isCanvas)
    const [path, setPath] = useState("")
    const [scrolled, setScrolled] = useState(false)
    const [open, setOpen] = useState(false)

    useEffect(() => {
        if (isCanvas) return
        try {
            setPath(window.location.pathname)
        } catch (e) {
            setPath("")
        }
        const onScroll = () => setScrolled(window.scrollY > 12)
        onScroll()
        window.addEventListener("scroll", onScroll, { passive: true })
        return () => window.removeEventListener("scroll", onScroll)
    }, [isCanvas])

    return (
        <header ref={rootRef} className="khd" data-scrolled={scrolled} style={{ width: "100%", height: "100%", ...props.style }}>
            <style dangerouslySetInnerHTML={{ __html: HEADER_CSS + "\n" + TONE_CSS }} />
            <div className="khd-glass" aria-hidden="true">
                <i />
                <i />
                <i />
                <i />
            </div>
            <div className="khd-inner">
                <div className="khd-left">
                    <Logo className="khd-logo" logo={props.logo} />
                    <nav className="khd-nav" aria-label="Navigation principale">
                        {NAV.map((l) => (
                            <a key={l.href} className="khd-link" href={l.href} target="_top" aria-current={isActive(path, l.href) ? "page" : undefined}>
                                {l.label}
                            </a>
                        ))}
                    </nav>
                </div>
                <div className="khd-right">
                    <a className="khd-btn khd-ghost" href={LINKS.login.href} target="_top">
                        {LINKS.login.label}
                    </a>
                    <a className="khd-btn khd-solid" href={LINKS.project.href} target="_top">
                        {LINKS.project.label}
                        <span className="khd-chip">
                            <Chevron />
                        </span>
                    </a>
                    <CartLink />
                    <button type="button" className="khd-burger" aria-label={open ? "Fermer le menu" : "Ouvrir le menu"} aria-expanded={open} onClick={() => setOpen(!open)}>
                        <Burger open={open} />
                    </button>
                </div>
            </div>
            {open ? (
                <nav className="khd-menu" aria-label="Menu">
                    {NAV.concat([LINKS.login, LINKS.project]).map((l) => (
                        <a key={l.label} href={l.href} target="_top" onClick={() => setOpen(false)}>
                            {l.label}
                        </a>
                    ))}
                </nav>
            ) : null}
        </header>
    )
}

function FooterView(props: { tagline?: string; style?: any; logo?: any }) {
    const year = new Date().getFullYear()
    const tag = props.tagline || ""
    const cut = tag.indexOf("|")
    return (
        <footer className="kft" style={{ ...props.style }}>
            <style dangerouslySetInnerHTML={{ __html: FOOTER_CSS }} />
            <div className="kft-inner">
                <div className="kft-top">
                    <div className="kft-brand">
                        <Logo className="kft-logo" logo={props.logo} />
                        {tag ? (
                            <p className="kft-tagline">
                                {cut === -1 ? tag : tag.slice(0, cut)}
                                {cut === -1 ? null : <em>{tag.slice(cut + 1)}</em>}
                            </p>
                        ) : null}
                    </div>
                    <nav className="kft-cols" aria-label="Pied de page">
                        {FOOTER_COLS.map((c) => (
                            <div className="kft-col" key={c.title}>
                                <p className="kft-title">{c.title}</p>
                                {c.links.map((l) => (
                                    <a key={l.label} className="kft-link" href={l.href} target="_top">
                                        {l.label}
                                    </a>
                                ))}
                            </div>
                        ))}
                    </nav>
                </div>
                <div className="kft-bottom">
                    <span>© {year} Proche &amp; Pro — Le web à votre image.</span>
                    <nav className="kft-legal" aria-label="Informations légales">
                        {[LINKS.legal, LINKS.cgu, LINKS.cgv].map((l) => (
                            <a key={l.href} href={l.href} target="_top">
                                {l.label}
                            </a>
                        ))}
                        <a href="#cookies" onClick={(e) => { e.preventDefault(); window.dispatchEvent(new Event("pep-cookies-open")) }}>
                            Gestion des cookies
                        </a>
                    </nav>
                    <a className="kft-top-link" href="#" onClick={(e) => { e.preventDefault(); window.scrollTo({ top: 0, behavior: "smooth" }) }}>
                        Haut de page ↑
                    </a>
                </div>
            </div>
        </footer>
    )
}

/**
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight any
 * @framerIntrinsicWidth 1200
 * @framerIntrinsicHeight 70
 */
export default function PEPHeader(props: any) {
    if (props.bloc === "footer") return <FooterView tagline={props.tagline} style={props.style} logo={props.logo} />
    return <HeaderView style={props.style} tone={props.tone} logo={props.logo} />
}

addPropertyControls(PEPHeader, {
    bloc: {
        type: ControlType.Enum,
        title: "Bloc",
        options: ["header", "footer"],
        optionTitles: ["Header", "Footer"],
        defaultValue: "header",
        displaySegmentedControl: true,
    },
    logo: {
        type: ControlType.ResponsiveImage,
        title: "Logo",
    },
    tone: {
        type: ControlType.Enum,
        title: "Ton",
        options: ["auto", "light", "dark"],
        optionTitles: ["Auto", "Clair", "Sombre"],
        defaultValue: "auto",
        displaySegmentedControl: true,
        hidden: (p: any) => p.bloc === "footer",
    },
    tagline: {
        type: ControlType.String,
        title: "Accroche",
        description: "La partie après | s'affiche en italique.",
        defaultValue: "Votre commerce a une histoire. |Donnons-lui une adresse en ligne.",
        displayTextArea: true,
        hidden: (p: any) => p.bloc !== "footer",
    },
})
