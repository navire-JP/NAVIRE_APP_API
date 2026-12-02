import {
    forwardRef,
    useEffect,
    useRef,
    useState,
    type ComponentType,
} from "react"
import { RenderTarget } from "framer"
import { DashboardVisibility, LandingVisibility } from "./Navire_auth.tsx"

// NAVIRE - header glass invite (Desktop).
// Composant : a placer dans Main, Sticky, Top 0, Z index 10, Fill x 70.
// withLoggedHeader : garde le header connecte a 1200 px centres et retire son espace vide en mode invite.

const LOGO =
    "https://framerusercontent.com/images/khdGlBYh828njCNDQNcq8EbauzY.png"
const LINKS = [
    { label: "AdJuris", href: "/subscribe" },
    { label: "Professeurs", href: "/professeurs" },
    { label: "Actus", href: "/actus" },
    { label: "Ambassadeur", href: "/ambassadeur" },
    { label: "Parrainage", href: "/parrainage" },
]

const CSS = `
[class*="-container"]:has(> .nhd-collapse) { display: none !important; }
.nhd {
  --nhd-fg: #FFFFFF;
  --nhd-muted: rgba(255,255,255,.6);
  --nhd-glow: 0 0 10px rgba(255,255,255,.55), 0 0 22px rgba(140,155,255,.45);
  --nhd-ghost: rgba(255,255,255,.06);
  --nhd-ghost-hover: rgba(255,255,255,.13);
  --nhd-line: rgba(255,255,255,.16);
  --nhd-shine: rgba(255,255,255,.14);
  --nhd-solid: #FFFFFF;
  --nhd-solid-fg: #090914;
  --nhd-chip: rgba(9,9,20,.09);
  --nhd-logo: none;
  position: relative;
  overflow: visible;
  font-family: Inter, sans-serif;
  color: var(--nhd-fg);
}
.nhd[data-tone="light"] {
  --nhd-fg: #090914;
  --nhd-muted: rgba(9,9,20,.6);
  --nhd-glow: 0 0 10px rgba(91,111,255,.35), 0 0 20px rgba(91,111,255,.25);
  --nhd-ghost: rgba(9,9,20,.04);
  --nhd-ghost-hover: rgba(9,9,20,.09);
  --nhd-line: rgba(9,9,20,.14);
  --nhd-shine: rgba(255,255,255,.7);
  --nhd-solid: #090914;
  --nhd-solid-fg: #FFFFFF;
  --nhd-chip: rgba(255,255,255,.16);
  --nhd-logo: invert(1);
}
.nhd-glass { position: absolute; top: 0; left: 0; right: 0; height: 120px; pointer-events: none; }
.nhd-glass i { position: absolute; inset: 0; display: block; }
.nhd-glass i:nth-child(1) { -webkit-backdrop-filter: blur(1px); backdrop-filter: blur(1px); -webkit-mask-image: linear-gradient(#000 45%, transparent 100%); mask-image: linear-gradient(#000 45%, transparent 100%); }
.nhd-glass i:nth-child(2) { -webkit-backdrop-filter: blur(3px); backdrop-filter: blur(3px); -webkit-mask-image: linear-gradient(#000 35%, transparent 80%); mask-image: linear-gradient(#000 35%, transparent 80%); }
.nhd-glass i:nth-child(3) { -webkit-backdrop-filter: blur(7px); backdrop-filter: blur(7px); -webkit-mask-image: linear-gradient(#000 25%, transparent 62%); mask-image: linear-gradient(#000 25%, transparent 62%); }
.nhd-glass i:nth-child(4) { -webkit-backdrop-filter: blur(22px); backdrop-filter: blur(22px); -webkit-mask-image: linear-gradient(#000 12%, transparent 46%); mask-image: linear-gradient(#000 12%, transparent 46%); }
.nhd-tint { position: absolute; inset: 0; transition: opacity .3s ease; }
.nhd-tint-dark { background: linear-gradient(rgba(9,9,20,.88), rgba(9,9,20,.55) 50%, rgba(9,9,20,0) 85%); opacity: 1; }
.nhd-tint-light { background: linear-gradient(rgba(255,255,255,.72), rgba(255,255,255,0) 72%); opacity: 0; }
.nhd[data-tone="light"] .nhd-tint-dark { opacity: 0; }
.nhd[data-tone="light"] .nhd-tint-light { opacity: 1; }
.nhd-inner { position: relative; z-index: 1; box-sizing: border-box; display: flex; align-items: center; justify-content: space-between; width: 100%; max-width: 1248px; height: 100%; margin: 0 auto; padding: 0 24px; transition: transform .35s cubic-bezier(.32,.72,0,1); }
.nhd[data-scrolled="true"] .nhd-inner { transform: translateY(-6px); }
.nhd-left, .nhd-right { display: flex; align-items: center; }
.nhd-left { gap: 36px; }
.nhd-right { gap: 8px; }
.nhd-nav { display: flex; align-items: center; gap: 20px; }
.nhd-logo { display: flex; align-items: center; gap: 9px; color: var(--nhd-fg); text-decoration: none; font-size: 18px; font-weight: 600; letter-spacing: -.04em; transition: color .25s ease; }
.nhd-logo img { width: 24px; height: 24px; display: block; filter: var(--nhd-logo); transition: filter .25s ease; }
.nhd-link { color: var(--nhd-muted); text-decoration: none; font-size: 13px; font-weight: 600; letter-spacing: -0.2px; transition: color .2s ease, text-shadow .25s ease; }
.nhd-link:hover { color: var(--nhd-fg); text-shadow: var(--nhd-glow); }
.nhd-btn { box-sizing: border-box; display: inline-flex; align-items: center; height: 34px; border-radius: 99px; text-decoration: none; font-size: 13px; font-weight: 600; white-space: nowrap; transition: background-color .25s ease, color .25s ease, box-shadow .25s ease, translate .22s cubic-bezier(.2,.8,.2,1); }
.nhd-btn:hover { translate: 0 -1px; }
.nhd-btn:active { translate: 0 0; }
.nhd-link:focus-visible, .nhd-logo:focus-visible, .nhd-btn:focus-visible { outline: 2px solid #5B6FFF; outline-offset: 3px; }
.nhd-ghost { padding: 0 14px; color: var(--nhd-fg); background: var(--nhd-ghost); box-shadow: 0 0 0 1px var(--nhd-line) inset, 0 1px 0 var(--nhd-shine) inset; }
.nhd-ghost:hover { background: var(--nhd-ghost-hover); }
.nhd-solid { gap: 10px; padding: 0 5px 0 14px; color: var(--nhd-solid-fg); background: var(--nhd-solid); box-shadow: 0 6px 18px rgba(9,9,20,.18); }
.nhd-solid:hover { box-shadow: 0 8px 24px rgba(91,111,255,.45); }
.nhd-chip { display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; border-radius: 99px; background: var(--nhd-chip); transition: background-color .25s ease, transform .22s cubic-bezier(.2,.8,.2,1); }
.nhd-solid:hover .nhd-chip { transform: translateX(2px); }
.nhd-chip svg { display: block; }
@media (prefers-reduced-motion: reduce) { .nhd *, .nhd-inner { transition: none !important; } }

@media (max-width: 1040px) { .nhd-nav { display: none; } }
/* Menu mobile : bouton deux traits + panneau vitré sous le header */
.nhd-burger { display: none; box-sizing: border-box; width: 34px; height: 34px; padding: 0; border: 0; border-radius: 99px; background: var(--nhd-ghost); box-shadow: 0 0 0 1px var(--nhd-line) inset, 0 1px 0 var(--nhd-shine) inset; color: var(--nhd-fg); cursor: pointer; align-items: center; justify-content: center; transition: background-color .25s ease; }
.nhd-burger:hover { background: var(--nhd-ghost-hover); }
.nhd-burger:focus-visible { outline: 2px solid #5B6FFF; outline-offset: 3px; }
.nhd-burger i { position: absolute; width: 14px; height: 1.6px; border-radius: 2px; background: currentColor; transition: transform .3s cubic-bezier(.32,.72,0,1); }
.nhd-burger i:first-child { transform: translateY(-3.5px); }
.nhd-burger i:last-child { transform: translateY(3.5px); }
.nhd-burger[aria-expanded="true"] i:first-child { transform: rotate(45deg); }
.nhd-burger[aria-expanded="true"] i:last-child { transform: rotate(-45deg); }
.nhd-burger span { position: relative; display: flex; align-items: center; justify-content: center; width: 14px; height: 14px; }
@media (max-width: 1040px) { .nhd-burger { display: inline-flex; } }
.nhd-menu { position: absolute; z-index: 2; top: calc(100% - 4px); left: 12px; right: 12px; box-sizing: border-box; padding: 8px; border-radius: 22px; background: rgba(12,14,30,.82); -webkit-backdrop-filter: blur(24px) saturate(160%); backdrop-filter: blur(24px) saturate(160%); box-shadow: 0 0 0 1px rgba(255,255,255,.1) inset, 0 24px 60px rgba(0,0,0,.45); opacity: 0; transform: translateY(-8px) scale(.98); transform-origin: top center; pointer-events: none; visibility: hidden; transition: opacity .25s ease, transform .35s cubic-bezier(.32,.72,0,1), visibility 0s .35s; }
.nhd-menu[data-open="true"] { opacity: 1; transform: none; pointer-events: auto; visibility: visible; transition: opacity .25s ease, transform .35s cubic-bezier(.32,.72,0,1); }
.nhd-menu a { display: flex; align-items: center; justify-content: space-between; height: 48px; padding: 0 14px; border-radius: 14px; color: #FFFFFF; text-decoration: none; font-size: 15px; font-weight: 600; letter-spacing: -.2px; transition: background-color .2s ease; }
.nhd-menu a:hover, .nhd-menu a:focus-visible { background: rgba(255,255,255,.08); outline: none; }
.nhd-menu a svg { opacity: .45; }
.nhd-menu a[data-new="true"] em { margin-left: 8px; padding: 2px 8px; border-radius: 99px; background: rgba(122,167,255,.16); color: #B5CDFF; font-style: normal; font-size: 11px; font-weight: 600; }
.nhd-menu-sep { height: 1px; margin: 6px 8px; background: rgba(255,255,255,.08); }
.nhd-menu-login { display: none !important; }
@media (min-width: 1041px) { .nhd-menu { display: none; } }
@media (max-width: 809px) {
  .nhd-inner { padding: 0 14px; }
  .nhd-logo { font-size: 18px; gap: 7px; }
  .nhd-logo img { width: 22px; height: 22px; }
  .nhd-right { gap: 6px; }
  .nhd-btn { height: 34px; font-size: 13px; }
  .nhd-ghost { padding: 0 13px; }
  .nhd-solid { gap: 7px; padding: 0 5px 0 13px; }
  .nhd-chip { width: 24px; height: 24px; }
}
@media (max-width: 420px) { .nhd-right .nhd-ghost { display: none; } .nhd-menu-login { display: flex !important; } }
.nhd-logged { position: relative; overflow: visible !important; background: transparent !important; }
.nhd-logged::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 120px;
  pointer-events: none;
  background: linear-gradient(rgba(9,9,20,.88), rgba(9,9,20,.55) 50%, rgba(9,9,20,0) 85%);
  -webkit-backdrop-filter: blur(22px);
  backdrop-filter: blur(22px);
  -webkit-mask-image: linear-gradient(#000 35%, transparent 100%);
  mask-image: linear-gradient(#000 35%, transparent 100%);
}
.nhd-logged > * { position: relative; z-index: 1; width: 100%; max-width: 1200px; margin-left: auto; margin-right: auto; background: transparent !important; }
.nhd-logged [data-framer-name="H1"], .nhd-logged [data-framer-name="H2"] { background: transparent !important; }
.nhd-logged .framer-text { transition: color .25s ease; }
.nhd-tone-light::before { background: linear-gradient(rgba(255,255,255,.72), rgba(255,255,255,0) 72%); }
.nhd-tone-light .framer-text { --framer-text-color: #090914 !important; color: #090914 !important; }
.nhd-tone-light a[href="./"] img, .nhd-tone-light a[href="/"] img, .nhd-tone-light a[href^="./?"] img, .nhd-tone-light a[href^="/?"] img, .nhd-tone-light [data-framer-name="Portrait"] img { filter: invert(1); }
/* Ton clair : le dégradé sombre posé par Navire_auth (navire-logged-header-glass) sur la variante du header passe lui aussi en blanc. */
html.nhd-light [data-framer-name^="Header_logged"]::before, html.nhd-light [data-framer-name^="Header_mobile_logged"]::before, .nhd-tone-light[data-framer-name^="Header_"]::before, .nhd-tone-light [data-framer-name^="Header_"]::before { background: linear-gradient(rgba(255,255,255,.72), rgba(255,255,255,0) 72%) !important; }
.nhd-glass { left: calc(50% - 50vw); right: auto; width: 100vw; }
/* Fond clair : les overlays passent en verre blanc */
.nhd[data-tone="light"] .nhd-menu { background: rgba(255,255,255,.8); box-shadow: 0 0 0 1px rgba(9,9,20,.08) inset, 0 24px 60px rgba(9,9,20,.16); }
.nhd[data-tone="light"] .nhd-menu a { color: #090914; }
.nhd[data-tone="light"] .nhd-menu a:hover, .nhd[data-tone="light"] .nhd-menu a:focus-visible { background: rgba(9,9,20,.05); }
.nhd[data-tone="light"] .nhd-menu a[data-new="true"] em { background: rgba(47,98,232,.1); color: #2F62E8; }
.nhd[data-tone="light"] .nhd-menu-sep { background: rgba(9,9,20,.08); }
html.nhd-light #navire-glass-menu { background: rgba(246,245,241,.6); }
html.nhd-light #navire-glass-menu .gx { color: #090914; }
html.nhd-light #navire-glass-menu .row { color: rgba(9,9,20,.55); }
html.nhd-light #navire-glass-menu .row:hover, html.nhd-light #navire-glass-menu .row.cur, html.nhd-light #navire-glass-menu .grp.open > .row { color: #090914; }
html.nhd-light #navire-glass-menu .row.cur, html.nhd-light #navire-glass-menu .sub a.cur { text-shadow: 0 0 14px rgba(91,111,255,.3); }
html.nhd-light #navire-glass-menu .sub > div { border-left-color: rgba(9,9,20,.12); }
html.nhd-light #navire-glass-menu .sub a { color: rgba(9,9,20,.5); }
html.nhd-light #navire-glass-menu .sub a:hover, html.nhd-light #navire-glass-menu .sub a.cur { color: #090914; }
html.nhd-light #navire-glass-menu .sub a.admin { color: #D23C3C; }
html.nhd-light #navire-glass-menu .sub em { background: rgba(47,98,232,.1); color: #2F62E8; }
`

function parseLum(value: string): { lum: number; alpha: number } | null {
    const i = value.indexOf("rgb")
    if (i < 0) return null
    const part = value.slice(i)
    const n = part.match(/[\d.]+/g)
    if (!n || n.length < 3) return null
    const alpha =
        part.startsWith("rgba") && n[3] !== undefined ? Number(n[3]) : 1
    const lum =
        (0.2126 * Number(n[0]) +
            0.7152 * Number(n[1]) +
            0.0722 * Number(n[2])) /
        255
    return { lum, alpha }
}

function toneAt(x: number, y: number, root: HTMLElement): "dark" | "light" {
    for (const el of document.elementsFromPoint(x, y)) {
        if (root.contains(el)) continue
        const c = getComputedStyle(el)
        if (c.opacity === "0" || c.visibility === "hidden") continue
        if (
            c.backgroundClip === "text" ||
            (c as any).webkitBackgroundClip === "text"
        )
            continue
        const tag = el.tagName
        if (tag === "IMG" || tag === "VIDEO" || tag === "CANVAS") return "dark"
        const bg = parseLum(c.backgroundColor)
        if (bg && bg.alpha >= 0.5) return bg.lum > 0.55 ? "light" : "dark"
        if (c.backgroundImage.includes("gradient")) {
            const g = parseLum(c.backgroundImage)
            if (g && g.alpha >= 0.5) return g.lum > 0.55 ? "light" : "dark"
        }
    }
    return "dark"
}

// L'embed /lib en lecture (cours, PDF) pose nv-host-light sur <html> : le
// header passe en ton clair même si la bande sous lui est encore sombre.
function hostLight(): boolean {
    const html = document.documentElement
    if (!html.classList.contains("nv-host-light")) return false
    const f = (window as any).__nvLightFrame
    if (f && !f.isConnected) {
        html.classList.remove("nv-host-light")
        return false
    }
    return true
}

// /console : tableau de bord sur fond blanc. Le header y reste en ton clair
// sur toutes les largeurs, téléphone compris, quoi qu'il y ait dessous.
function forcedLight(): boolean {
    if (typeof window === "undefined") return false
    const p = window.location.pathname.replace(/\/+$/, "")
    return p === "/console" || p.startsWith("/console/")
}

function watchHtml(request: () => void): () => void {
    if (typeof MutationObserver === "undefined") return () => {}
    const mo = new MutationObserver(request)
    mo.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] })
    return () => mo.disconnect()
}

const Chevron = () => (
    <svg
        width="12"
        height="12"
        viewBox="0 0 12 12"
        fill="none"
        aria-hidden="true"
    >
        <path
            d="M4.5 2.5 8 6l-3.5 3.5"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
        />
    </svg>
)

/**
 * @framerSupportedLayoutWidth any
 * @framerSupportedLayoutHeight fixed
 * @framerIntrinsicWidth 1200
 * @framerIntrinsicHeight 70
 */
export default function NavireGlassHeader(props: any) {
    const isCanvas = RenderTarget.current() === RenderTarget.canvas
    const visibility: any = LandingVisibility()
    const hidden = !isCanvas && visibility.style?.display === "none"
    const local = useRef<HTMLElement>(null)
    const [tone, setTone] = useState<"dark" | "light">("dark")
    const [scrolled, setScrolled] = useState(false)
    const [open, setOpen] = useState(false)

    useEffect(() => {
        if (!open) return
        const close = (e: Event) => {
            const root = local.current
            if (e.type === "keydown" && (e as KeyboardEvent).key !== "Escape") return
            if (e.type === "pointerdown" && root && root.contains(e.target as Node)) return
            setOpen(false)
        }
        document.addEventListener("pointerdown", close)
        document.addEventListener("keydown", close)
        window.addEventListener("scroll", close, { passive: true })
        return () => {
            document.removeEventListener("pointerdown", close)
            document.removeEventListener("keydown", close)
            window.removeEventListener("scroll", close)
        }
    }, [open])

    useEffect(() => {
        if (isCanvas) return
        let frame = 0
        const measure = () => {
            frame = 0
            const root = local.current
            if (!root || root.offsetParent === null) return
            const r = root.getBoundingClientRect()
            const y = Math.max(1, r.top + r.height / 2)
            const w = window.innerWidth
            const votes = [w * 0.06, w * 0.5, w * 0.94].map((x) =>
                toneAt(x, y, root)
            )
            const isLight =
                forcedLight() ||
                hostLight() ||
                votes.filter((t) => t === "light").length >= 2
            setTone(isLight ? "light" : "dark")
            document.documentElement.classList.toggle("nhd-light", isLight)
            setScrolled(window.scrollY > 12)
        }
        const request = () => {
            if (!frame) frame = requestAnimationFrame(measure)
        }
        request()
        const timer = window.setInterval(request, 1000)
        const unwatch = watchHtml(request)
        window.addEventListener("scroll", request, { passive: true })
        window.addEventListener("resize", request)
        return () => {
            if (frame) cancelAnimationFrame(frame)
            window.clearInterval(timer)
            unwatch()
            window.removeEventListener("scroll", request)
            window.removeEventListener("resize", request)
        }
    }, [isCanvas])

    return (
        <header
            ref={local as any}
            className={"nhd" + (hidden ? " nhd-collapse" : "")}
            style={{
                width: "100%",
                height: "100%",
                ...props.style,
                ...(hidden ? visibility.style : {}),
            }}
            data-tone={tone}
            data-scrolled={scrolled}
        >
            <style dangerouslySetInnerHTML={{ __html: CSS }} />
            <div className="nhd-glass" aria-hidden="true">
                <i />
                <i />
                <i />
                <i />
                <div className="nhd-tint nhd-tint-dark" />
                <div className="nhd-tint nhd-tint-light" />
            </div>
            <div className="nhd-inner">
                <div className="nhd-left">
                    <a
                        className="nhd-logo"
                        href="/"
                        aria-label="NAVIRE, accueil"
                    >
                        <img src={LOGO} alt="" />
                        NAVIRE
                    </a>
                    <nav className="nhd-nav" aria-label="Navigation principale">
                        {LINKS.map((l) => (
                            <a key={l.href} className="nhd-link" href={l.href}>
                                {l.label}
                            </a>
                        ))}
                    </nav>
                </div>
                <div className="nhd-right">
                    <a className="nhd-btn nhd-ghost" href="/login">
                        Connexion
                    </a>
                    <a className="nhd-btn nhd-solid" href="/register">
                        Commencer
                        <span className="nhd-chip">
                            <Chevron />
                        </span>
                    </a>
                    <button
                        type="button"
                        className="nhd-burger"
                        aria-label={open ? "Fermer le menu" : "Ouvrir le menu"}
                        aria-expanded={open}
                        aria-controls="nhd-menu"
                        onClick={() => setOpen((o) => !o)}
                    >
                        <span>
                            <i />
                            <i />
                        </span>
                    </button>
                </div>
            </div>
            <nav
                id="nhd-menu"
                className="nhd-menu"
                data-open={open}
                aria-label="Menu"
                aria-hidden={!open}
            >
                {LINKS.map((l) => (
                    <a
                        key={l.href}
                        href={l.href}
                        tabIndex={open ? 0 : -1}
                        data-new={l.href === "/ambassadeur" || l.href === "/parrainage"}
                        onClick={() => setOpen(false)}
                    >
                        <span>
                            {l.label}
                            {l.href === "/ambassadeur" || l.href === "/parrainage" ? <em>Nouveau</em> : null}
                        </span>
                        <Chevron />
                    </a>
                ))}
                <div className="nhd-menu-sep nhd-menu-login" />
                <a
                    className="nhd-menu-login"
                    href="/login"
                    tabIndex={open ? 0 : -1}
                >
                    <span>Connexion</span>
                    <Chevron />
                </a>
            </nav>
        </header>
    )
}

export function withLoggedHeader(Component): ComponentType {
    // Les embeds du header (profil) sont des iframes : la classe nhd-tone-light
    // ne les atteint pas. On y injecte une feuille de style et on bascule une
    // classe pour passer les textes blancs en sombre sur fond clair.
    const FRAME_CSS = `
html.nhd-frame-light .hp-name, html.nhd-frame-light .hp-rank-val { color: #090914 !important; }
html.nhd-frame-light .hp-rank-label { color: rgba(9,9,20,.45) !important; }
html.nhd-frame-light svg path { stroke: rgba(9,9,20,.7) !important; }
html.nhd-frame-light .nb { color: #090914 !important; }
`
    function syncFrameTone(root: HTMLElement, isLight: boolean) {
        root.querySelectorAll("iframe").forEach((f) => {
            try {
                const d = (f as HTMLIFrameElement).contentDocument
                if (!d || !d.documentElement) return
                if (!d.getElementById("nhd-frame-tone")) {
                    const s = d.createElement("style")
                    s.id = "nhd-frame-tone"
                    s.textContent = FRAME_CSS
                    ;(d.head || d.documentElement).appendChild(s)
                }
                d.documentElement.classList.toggle("nhd-frame-light", isLight)
            } catch (e) {}
        })
    }
    return forwardRef((props: any, ref) => {
        const visibility: any = DashboardVisibility()
        const style = visibility.style
        const hidden = style?.display === "none"
        const [light, setLight] = useState(false)

        useEffect(() => {
            let frame = 0
            const measure = () => {
                frame = 0
                const root = document.querySelector(
                    ".nhd-logged"
                ) as HTMLElement | null
                if (!root || root.offsetParent === null) return
                const r = root.getBoundingClientRect()
                const y = Math.max(1, r.top + r.height / 2)
                const w = window.innerWidth
                const votes = [w * 0.06, w * 0.5, w * 0.94].map((x) =>
                    toneAt(x, y, root)
                )
                const isLight =
                    forcedLight() ||
                    hostLight() ||
                    (w >= 810 && votes.filter((t) => t === "light").length >= 2)
                setLight(isLight)
                document.documentElement.classList.toggle("nhd-light", isLight)
                syncFrameTone(root, isLight)
            }
            const request = () => {
                if (!frame) frame = requestAnimationFrame(measure)
            }
            request()
            const timer = window.setInterval(request, 1000)
            const unwatch = watchHtml(request)
            window.addEventListener("scroll", request, { passive: true })
            window.addEventListener("resize", request)
            return () => {
                if (frame) cancelAnimationFrame(frame)
                window.clearInterval(timer)
                unwatch()
                window.removeEventListener("scroll", request)
                window.removeEventListener("resize", request)
            }
        }, [])

        return (
            <>
                <style dangerouslySetInnerHTML={{ __html: CSS }} />
                <Component
                    ref={ref}
                    {...props}
                    className={
                        (props.className ?? "") +
                        " nhd-logged" +
                        (light ? " nhd-tone-light" : "") +
                        (hidden ? " nhd-collapse" : "")
                    }
                    style={{ ...props.style, ...style }}
                />
            </>
        )
    })
}
