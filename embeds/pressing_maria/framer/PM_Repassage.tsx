// PRESSING MARIA — scène 3D de la page d'accueil : une chemise froissée se fait
// repasser pendant que l'on fait défiler la page.
// ====================================================================
// Code File Framer « PM_Repassage ». Poser le composant en haut de la Home,
// largeur Fill, hauteur fixe 400vh (ou 4000 px) : la scène reste collée à
// l'écran (sticky) pendant toute la hauteur et la progression du défilement
// pilote le fer. Tout est procédural (aucune image, aucun modèle 3D à charger) :
// three.js est importé à la volée depuis esm.sh, côté navigateur seulement.
//
// - La chemise est un maillage dense dont chaque point garde la « date » à
//   laquelle le fer le recouvre : le repassage est donc réversible (remonter la
//   page la refroisse) et identique d'une visite à l'autre.
// - Le fer suit des passes aller-retour sans pivoter, comme à la main, puis les
//   manches ; vapeur, ombre douce, cordon qui suit le fer.
// - Repli sans WebGL : textes et boutons restent affichés, sur fond uni.

import * as React from "react"
import { useEffect, useRef, useState } from "react"
import { addPropertyControls, ControlType, RenderTarget } from "framer"

const THREE_URL = "https://esm.sh/three@0.169.0"
const ROOM_URL = "https://esm.sh/three@0.169.0/examples/jsm/environments/RoomEnvironment.js"

type Step = { title: string; text: string }

interface Props {
    eyebrow: string
    steps: Step[]
    ctaLabel: string
    ctaLink: string
    secondaryLabel: string
    secondaryLink: string
    background: string
    ink: string
    headingFont: any
    bodyFont: any
    previewProgress: number
    style?: React.CSSProperties
}

// ------------------------------------------------------------
// Petits outils
// ------------------------------------------------------------
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x))
const smooth = (a: number, b: number, x: number) => {
    const t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)
}
const mix = (a: number, b: number, t: number) => a + (b - a) * t
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)

function hash(x: number, y: number) {
    const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return s - Math.floor(s)
}
function vnoise(x: number, y: number) {
    const xi = Math.floor(x), yi = Math.floor(y)
    const xf = x - xi, yf = y - yi
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf)
    const a = hash(xi, yi), b = hash(xi + 1, yi), c = hash(xi, yi + 1), d = hash(xi + 1, yi + 1)
    return mix(mix(a, b, u), mix(c, d, u), v)
}
function fbm(x: number, y: number) {
    let s = 0, a = 0.5, f = 1
    for (let i = 0; i < 4; i++) {
        s += a * vnoise(x * f, y * f)
        f *= 2.03
        a *= 0.5
    }
    return s
}

// Dimensions (mètres) : chemise posée à plat sur une table à repasser.
const SW = 1.12
const SH = 0.84
const SEG_X = 168
const SEG_Y = 126

// Silhouette de la chemise, coordonnées « toile » (x → droite, y → bas, 0..1).
function shirtPath(ctx: CanvasRenderingContext2D, W: number, H: number) {
    const P = (x: number, y: number): [number, number] => [x * W, y * H]
    ctx.beginPath()
    ctx.moveTo(...P(0.42, 0.075))
    ctx.lineTo(...P(0.3, 0.115))
    ctx.quadraticCurveTo(...P(0.2, 0.2), ...P(0.07, 0.4))
    ctx.lineTo(...P(0.145, 0.488))
    ctx.quadraticCurveTo(...P(0.25, 0.38), ...P(0.318, 0.33))
    ctx.quadraticCurveTo(...P(0.31, 0.62), ...P(0.312, 0.875))
    ctx.quadraticCurveTo(...P(0.4, 0.95), ...P(0.5, 0.958))
    ctx.quadraticCurveTo(...P(0.6, 0.95), ...P(0.688, 0.875))
    ctx.quadraticCurveTo(...P(0.69, 0.62), ...P(0.682, 0.33))
    ctx.quadraticCurveTo(...P(0.75, 0.38), ...P(0.855, 0.488))
    ctx.lineTo(...P(0.93, 0.4))
    ctx.quadraticCurveTo(...P(0.8, 0.2), ...P(0.7, 0.115))
    ctx.lineTo(...P(0.58, 0.075))
    ctx.quadraticCurveTo(...P(0.5, 0.125), ...P(0.42, 0.075))
    ctx.closePath()
}

function makeShirtTextures(THREE: any) {
    const W = 1536, H = Math.round((1536 * SH) / SW)
    const c = document.createElement("canvas")
    c.width = W
    c.height = H
    const ctx = c.getContext("2d")!
    const P = (x: number, y: number): [number, number] => [x * W, y * H]

    ctx.clearRect(0, 0, W, H)
    ctx.save()
    shirtPath(ctx, W, H)
    ctx.clip()
    // Coton blanc, armure toile très fine.
    ctx.fillStyle = "#f5f5f2"
    ctx.fillRect(0, 0, W, H)
    for (let y = 0; y < H; y += 3) {
        ctx.fillStyle = `rgba(0,0,0,${0.018 + 0.02 * hash(y, 3)})`
        ctx.fillRect(0, y, W, 1)
    }
    for (let x = 0; x < W; x += 3) {
        ctx.fillStyle = `rgba(0,0,0,${0.012 + 0.015 * hash(x, 9)})`
        ctx.fillRect(x, 0, 1, H)
    }
    // Ombre douce le long des bords (épaisseur du tissu).
    ctx.lineWidth = 26
    ctx.strokeStyle = "rgba(0,0,0,0.05)"
    shirtPath(ctx, W, H)
    ctx.stroke()

    const stitch = (pts: [number, number][], alpha = 0.22) => {
        ctx.save()
        ctx.setLineDash([7, 6])
        ctx.lineWidth = 2
        ctx.strokeStyle = `rgba(30,30,30,${alpha})`
        ctx.beginPath()
        ctx.moveTo(...P(pts[0][0], pts[0][1]))
        for (const p of pts.slice(1)) ctx.lineTo(...P(p[0], p[1]))
        ctx.stroke()
        ctx.restore()
    }
    const seam = (pts: [number, number][], alpha = 0.16, w = 3) => {
        ctx.save()
        ctx.lineWidth = w
        ctx.strokeStyle = `rgba(0,0,0,${alpha})`
        ctx.beginPath()
        ctx.moveTo(...P(pts[0][0], pts[0][1]))
        for (const p of pts.slice(1)) ctx.lineTo(...P(p[0], p[1]))
        ctx.stroke()
        ctx.restore()
    }
    // Empiècement, emmanchures, poignets.
    seam([[0.31, 0.16], [0.5, 0.18], [0.69, 0.16]])
    stitch([[0.31, 0.172], [0.5, 0.192], [0.69, 0.172]])
    seam([[0.3, 0.12], [0.318, 0.33]])
    seam([[0.7, 0.12], [0.682, 0.33]])
    seam([[0.1, 0.43], [0.175, 0.505]], 0.2)
    seam([[0.9, 0.43], [0.825, 0.505]], 0.2)
    stitch([[0.115, 0.415], [0.19, 0.49]])
    stitch([[0.885, 0.415], [0.81, 0.49]])
    // Patte de boutonnage.
    ctx.fillStyle = "rgba(0,0,0,0.035)"
    ctx.fillRect(...P(0.482, 0.12), 0.036 * W, 0.84 * H)
    stitch([[0.483, 0.13], [0.483, 0.95]])
    stitch([[0.517, 0.13], [0.517, 0.95]])
    for (let i = 0; i < 7; i++) {
        const [bx, by] = P(0.5, 0.2 + i * 0.112)
        const r = 0.0085 * W
        const g = ctx.createRadialGradient(bx - r * 0.3, by - r * 0.3, r * 0.1, bx, by, r)
        g.addColorStop(0, "#ffffff")
        g.addColorStop(0.7, "#e4e2dc")
        g.addColorStop(1, "#b9b6ae")
        ctx.fillStyle = g
        ctx.beginPath()
        ctx.arc(bx, by, r, 0, Math.PI * 2)
        ctx.fill()
        ctx.fillStyle = "rgba(0,0,0,0.35)"
        for (const [dx, dy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
            ctx.beginPath()
            ctx.arc(bx + dx * r * 0.28, by + dy * r * 0.28, r * 0.11, 0, Math.PI * 2)
            ctx.fill()
        }
    }
    // Poche poitrine.
    seam([[0.36, 0.25], [0.44, 0.25], [0.44, 0.34], [0.4, 0.355], [0.36, 0.34], [0.36, 0.25]], 0.13, 2.5)
    stitch([[0.36, 0.262], [0.44, 0.262]])
    // Ourlet.
    ctx.lineWidth = 2
    ctx.setLineDash([7, 6])
    ctx.strokeStyle = "rgba(30,30,30,0.18)"
    ctx.beginPath()
    ctx.moveTo(...P(0.318, 0.86))
    ctx.quadraticCurveTo(...P(0.4, 0.932), ...P(0.5, 0.94))
    ctx.quadraticCurveTo(...P(0.6, 0.932), ...P(0.682, 0.86))
    ctx.stroke()
    ctx.setLineDash([])
    // Col : pied de col et pointes.
    ctx.fillStyle = "#fbfbf9"
    ctx.strokeStyle = "rgba(0,0,0,0.2)"
    ctx.lineWidth = 3
    for (const s of [-1, 1]) {
        ctx.beginPath()
        ctx.moveTo(...P(0.5, 0.11))
        ctx.lineTo(...P(0.5 + s * 0.085, 0.07))
        ctx.quadraticCurveTo(...P(0.5 + s * 0.1, 0.12), ...P(0.5 + s * 0.06, 0.2))
        ctx.closePath()
        ctx.fill()
        ctx.stroke()
        ctx.save()
        ctx.shadowColor = "rgba(0,0,0,0.18)"
        ctx.shadowBlur = 18
        ctx.shadowOffsetY = 6
        ctx.stroke()
        ctx.restore()
    }
    ctx.restore()

    const map = new THREE.CanvasTexture(c)
    map.colorSpace = THREE.SRGBColorSpace
    map.anisotropy = 8

    // Relief de la trame (bump).
    const b = document.createElement("canvas")
    b.width = 512
    b.height = 512
    const bctx = b.getContext("2d")!
    const img = bctx.createImageData(512, 512)
    for (let y = 0; y < 512; y++)
        for (let x = 0; x < 512; x++) {
            const w = ((x >> 1) + (y >> 1)) % 2 ? 150 : 110
            const n = w + (hash(x, y) - 0.5) * 30
            const i = (y * 512 + x) * 4
            img.data[i] = img.data[i + 1] = img.data[i + 2] = n
            img.data[i + 3] = 255
        }
    bctx.putImageData(img, 0, 0)
    const bump = new THREE.CanvasTexture(b)
    bump.wrapS = bump.wrapT = THREE.RepeatWrapping
    bump.repeat.set(26, 20)
    return { map, bump }
}

function makeCoverTexture(THREE: any) {
    const c = document.createElement("canvas")
    c.width = c.height = 512
    const ctx = c.getContext("2d")!
    ctx.fillStyle = "#3a3935"
    ctx.fillRect(0, 0, 512, 512)
    // Chevrons discrets, comme une housse de table de presse.
    ctx.strokeStyle = "rgba(255,255,255,0.045)"
    ctx.lineWidth = 2
    for (let i = -512; i < 1024; i += 16) {
        for (let j = 0; j < 512; j += 32) {
            ctx.beginPath()
            ctx.moveTo(i + j * 0.5, j)
            ctx.lineTo(i + j * 0.5 + 8, j + 16)
            ctx.lineTo(i + j * 0.5, j + 32)
            ctx.stroke()
        }
    }
    const img = ctx.getImageData(0, 0, 512, 512)
    for (let k = 0; k < img.data.length; k += 4) {
        const n = (Math.random() - 0.5) * 10
        img.data[k] += n
        img.data[k + 1] += n
        img.data[k + 2] += n
    }
    ctx.putImageData(img, 0, 0)
    const t = new THREE.CanvasTexture(c)
    t.colorSpace = THREE.SRGBColorSpace
    t.wrapS = t.wrapT = THREE.RepeatWrapping
    t.repeat.set(3, 1.4)
    return t
}

function makePuffTexture(THREE: any) {
    const c = document.createElement("canvas")
    c.width = c.height = 128
    const ctx = c.getContext("2d")!
    const g = ctx.createRadialGradient(64, 64, 4, 64, 64, 62)
    g.addColorStop(0, "rgba(255,255,255,0.85)")
    g.addColorStop(0.5, "rgba(255,255,255,0.32)")
    g.addColorStop(1, "rgba(255,255,255,0)")
    ctx.fillStyle = g
    ctx.fillRect(0, 0, 128, 128)
    const t = new THREE.CanvasTexture(c)
    t.colorSpace = THREE.SRGBColorSpace
    return t
}

// ------------------------------------------------------------
// Trajet du fer (coordonnées toile, angle en radians autour de l'axe vertical)
// ------------------------------------------------------------
type Key = [number, number, number]
const SLEEVE_L = Math.atan2(0.45 - 0.3, -(0.1 - 0.31)) // vers la gauche et le bas
const SLEEVE_R = -SLEEVE_L
const KEYS: Key[] = [
    [0.3, 0.2, 0], [0.7, 0.2, 0],
    [0.7, 0.33, 0], [0.3, 0.33, 0],
    [0.3, 0.47, 0], [0.7, 0.47, 0],
    [0.7, 0.61, 0], [0.3, 0.61, 0],
    [0.3, 0.75, 0], [0.7, 0.75, 0],
    [0.7, 0.87, 0], [0.32, 0.87, 0],
    [0.3, 0.31, SLEEVE_L], [0.11, 0.45, SLEEVE_L],
    [0.3, 0.32, SLEEVE_L], [0.7, 0.32, SLEEVE_R], [0.89, 0.45, SLEEVE_R],
]
const SEG_LEN = KEYS.slice(1).map((k, i) => Math.hypot((k[0] - KEYS[i][0]) * SW, (k[1] - KEYS[i][1]) * SH) + 0.04)
const TOTAL = SEG_LEN.reduce((a, b) => a + b, 0)

function pathAt(s: number): Key {
    let d = clamp(s) * TOTAL
    for (let i = 0; i < SEG_LEN.length; i++) {
        if (d <= SEG_LEN[i] || i === SEG_LEN.length - 1) {
            const t = ease(clamp(d / SEG_LEN[i]))
            const a = KEYS[i], b = KEYS[i + 1]
            return [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]
        }
        d -= SEG_LEN[i]
    }
    return KEYS[KEYS.length - 1]
}

// Coordonnées toile → monde (chemise centrée, col vers le fond).
const toWorld = (cx: number, cy: number) => [(cx - 0.5) * SW, (cy - 0.5) * SH] as const

// ------------------------------------------------------------
// Construction de la scène
// ------------------------------------------------------------
async function buildScene(canvas: HTMLCanvasElement) {
    const THREE: any = await import(/* @vite-ignore */ THREE_URL)
    const { RoomEnvironment }: any = await import(/* @vite-ignore */ ROOM_URL)

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" })
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 0.95
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    renderer.setClearColor(0x000000, 0)

    const scene = new THREE.Scene()
    const pmrem = new THREE.PMREMGenerator(renderer)
    const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
    scene.environment = env

    const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 40)

    scene.add(new THREE.HemisphereLight(0xffffff, 0xcfcac0, 0.45))
    // Lumière rasante : c'est elle qui fait lire le relief des plis.
    const key = new THREE.DirectionalLight(0xffffff, 2.7)
    key.position.set(2.6, 1.7, 0.7)
    key.castShadow = true
    key.shadow.mapSize.set(2048, 2048)
    key.shadow.camera.left = -1.4
    key.shadow.camera.right = 1.4
    key.shadow.camera.top = 1.2
    key.shadow.camera.bottom = -1.2
    key.shadow.camera.near = 0.5
    key.shadow.camera.far = 8
    key.shadow.bias = -0.0004
    key.shadow.normalBias = 0.015
    key.shadow.radius = 5
    scene.add(key)
    const rim = new THREE.DirectionalLight(0xffffff, 0.6)
    rim.position.set(-2, 1.5, -2)
    scene.add(rim)

    // Table à repasser (plateau à nez pointu, housse, pieds en X).
    const BL = 2.5, BW = 1.02
    const shape = new THREE.Shape()
    const hw = BW / 2
    shape.moveTo(BL / 2 - 0.08, -hw)
    shape.lineTo(-BL / 2 + 0.7, -hw)
    shape.quadraticCurveTo(-BL / 2 + 0.05, -hw * 0.82, -BL / 2, 0)
    shape.quadraticCurveTo(-BL / 2 + 0.05, hw * 0.82, -BL / 2 + 0.7, hw)
    shape.lineTo(BL / 2 - 0.08, hw)
    shape.quadraticCurveTo(BL / 2, hw, BL / 2, hw - 0.08)
    shape.lineTo(BL / 2, -hw + 0.08)
    shape.quadraticCurveTo(BL / 2, -hw, BL / 2 - 0.08, -hw)
    const boardGeo = new THREE.ExtrudeGeometry(shape, {
        depth: 0.035, bevelEnabled: true, bevelThickness: 0.018, bevelSize: 0.018, bevelSegments: 6, curveSegments: 48,
    })
    boardGeo.rotateX(-Math.PI / 2)
    boardGeo.translate(0.28, -0.053, 0)
    const cover = makeCoverTexture(THREE)
    const board = new THREE.Mesh(
        boardGeo,
        new THREE.MeshStandardMaterial({ map: cover, roughness: 0.96, metalness: 0, color: 0xffffff }),
    )
    board.receiveShadow = true
    board.castShadow = true
    scene.add(board)

    const legMat = new THREE.MeshStandardMaterial({ color: 0x2a2a2a, metalness: 0.85, roughness: 0.35 })
    for (const s of [-1, 1]) {
        const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, 1.25, 16), legMat)
        leg.position.set(0.3, -0.62, 0)
        leg.rotation.z = s * 0.62
        leg.castShadow = true
        scene.add(leg)
    }
    const ground = new THREE.Mesh(new THREE.PlaneGeometry(12, 12), new THREE.ShadowMaterial({ opacity: 0.07 }))
    ground.rotation.x = -Math.PI / 2
    ground.position.y = -1.12
    ground.receiveShadow = true
    scene.add(ground)

    // Chemise.
    const { map, bump } = makeShirtTextures(THREE)
    const geo = new THREE.PlaneGeometry(SW, SH, SEG_X, SEG_Y)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position
    const uv = geo.attributes.uv
    const n = pos.count
    const wrinkle = new Float32Array(n)
    const coverT = new Float32Array(n)
    const baseX = new Float32Array(n)
    const baseZ = new Float32Array(n)
    for (let i = 0; i < n; i++) {
        const u = uv.getX(i), v = uv.getY(i)
        const cx = u, cy = 1 - v
        baseX[i] = pos.getX(i)
        baseZ[i] = pos.getZ(i)
        // Plis : bruit en crêtes + grands plis obliques (comme un vêtement sorti du sac).
        const r = 1 - Math.abs(2 * fbm(cx * 7, cy * 7) - 1)
        const diag = Math.sin((cx * 0.85 + cy * 1.25) * 11 + 5 * fbm(cx * 2.5, cy * 2.5))
        const diag2 = Math.sin((cx * -1.1 + cy * 0.7) * 8 + 4 * fbm(cx * 3 + 5, cy * 3))
        const folds = Math.pow(1 - Math.abs(diag), 3) * 0.6 + Math.pow(1 - Math.abs(diag2), 4) * 0.45
        const fine = fbm(cx * 22, cy * 22)
        wrinkle[i] = Math.pow(r, 2.4) * 0.55 + folds * 0.55 + fine * 0.18
    }
    // Moment où le fer recouvre chaque point (empreinte elliptique de la semelle).
    coverT.fill(2)
    const STEPS = 720
    const A = 0.15, B = 0.085
    for (let k = 0; k <= STEPS; k++) {
        const s = k / STEPS
        const [cx, cy, ang] = pathAt(s)
        const [wx, wz] = toWorld(cx, cy)
        const ca = Math.cos(ang), sa = Math.sin(ang)
        for (let i = 0; i < n; i++) {
            if (coverT[i] <= s) continue
            const dx = baseX[i] - wx, dz = baseZ[i] - wz
            if (Math.abs(dx) > A || Math.abs(dz) > A) continue
            const lx = dx * ca - dz * sa, lz = dx * sa + dz * ca
            if ((lx * lx) / (A * A) + (lz * lz) / (B * B) <= 1) coverT[i] = s
        }
    }

    const shirtMat = new THREE.MeshPhysicalMaterial({
        map, bumpMap: bump, bumpScale: 0.35, alphaTest: 0.5, side: THREE.DoubleSide,
        roughness: 0.82, metalness: 0, sheen: 0.6, sheenRoughness: 0.7, sheenColor: new THREE.Color(0xffffff),
    })
    const shirt = new THREE.Mesh(geo, shirtMat)
    shirt.castShadow = true
    shirt.receiveShadow = true
    shirt.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.5 })
    shirt.position.y = 0.004
    scene.add(shirt)

    // Fer à repasser : semelle chromée, coque noire laquée, poignée, molette.
    const iron = new THREE.Group()
    const ironShape = (sc: number) => {
        const s = new THREE.Shape()
        const L = 0.145 * sc, R = -0.135 * sc, Hh = 0.078 * sc
        s.moveTo(R + 0.015 * sc, -Hh)
        s.lineTo(0.02 * sc, -Hh)
        s.quadraticCurveTo(0.12 * sc, -Hh * 0.8, L, 0)
        s.quadraticCurveTo(0.12 * sc, Hh * 0.8, 0.02 * sc, Hh)
        s.lineTo(R + 0.015 * sc, Hh)
        s.quadraticCurveTo(R, Hh, R, Hh - 0.015 * sc)
        s.lineTo(R, -Hh + 0.015 * sc)
        s.quadraticCurveTo(R, -Hh, R + 0.015 * sc, -Hh)
        return s
    }
    const chrome = new THREE.MeshPhysicalMaterial({ color: 0xdcdde0, metalness: 1, roughness: 0.16, envMapIntensity: 1.3 })
    const lacquer = new THREE.MeshPhysicalMaterial({ color: 0x0e0e0e, metalness: 0.1, roughness: 0.28, clearcoat: 1, clearcoatRoughness: 0.12 })
    const satin = new THREE.MeshPhysicalMaterial({ color: 0x1a1a1a, metalness: 0, roughness: 0.55 })
    const flat = (geom: any) => {
        geom.rotateX(-Math.PI / 2)
        return geom
    }
    const sole = new THREE.Mesh(flat(new THREE.ExtrudeGeometry(ironShape(1), {
        depth: 0.01, bevelEnabled: true, bevelThickness: 0.003, bevelSize: 0.003, bevelSegments: 3, curveSegments: 40,
    })), chrome)
    sole.position.y = 0.003
    iron.add(sole)
    // Coque un peu en retrait : la semelle chromée dépasse en liseré.
    const body = new THREE.Mesh(flat(new THREE.ExtrudeGeometry(ironShape(0.88), {
        depth: 0.04, bevelEnabled: true, bevelThickness: 0.022, bevelSize: 0.012, bevelSegments: 10, curveSegments: 48,
    })), lacquer)
    body.position.set(-0.006, 0.036, 0)
    iron.add(body)
    const handleCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(-0.112, 0.098, 0),
        new THREE.Vector3(-0.108, 0.175, 0),
        new THREE.Vector3(-0.04, 0.205, 0),
        new THREE.Vector3(0.045, 0.19, 0),
        new THREE.Vector3(0.08, 0.1, 0),
    ])
    const handle = new THREE.Mesh(new THREE.TubeGeometry(handleCurve, 64, 0.018, 20, false), lacquer)
    iron.add(handle)
    for (const p of [handleCurve.points[0], handleCurve.points[4]]) {
        const cap = new THREE.Mesh(new THREE.SphereGeometry(0.0185, 20, 14), lacquer)
        cap.position.copy(p)
        iron.add(cap)
    }
    const grip = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(handleCurve.points.slice(1, 4)), 32, 0.0205, 20, false), satin)
    iron.add(grip)
    const dial = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.024, 0.012, 40), chrome)
    dial.position.set(0.035, 0.103, 0)
    iron.add(dial)
    const dialTop = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.017, 0.004, 40), satin)
    dialTop.position.set(0.035, 0.11, 0)
    iron.add(dialTop)
    const tail = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.016, 0.04, 20), satin)
    tail.rotation.z = Math.PI / 2 - 0.5
    tail.position.set(-0.14, 0.085, 0)
    iron.add(tail)
    iron.traverse((o: any) => {
        if (o.isMesh) {
            o.castShadow = true
            o.receiveShadow = true
        }
    })
    scene.add(iron)

    // Cordon : recalculé à chaque image entre l'arrière du fer et le bout de la table.
    const cordMat = new THREE.MeshStandardMaterial({ color: 0x1b1b1b, roughness: 0.6 })
    let cord: any = null
    const anchor = new THREE.Vector3(1.55, -0.02, -0.42)
    const updateCord = () => {
        const start = new THREE.Vector3(-0.155, 0.085, 0).applyMatrix4(iron.matrixWorld)
        const mid1 = start.clone().add(new THREE.Vector3(-0.05, 0.05, -0.05).applyQuaternion(iron.quaternion))
        const mid = start.clone().lerp(anchor, 0.55)
        mid.y = Math.max(0.03, Math.min(start.y, anchor.y) + 0.06)
        const curve = new THREE.CatmullRomCurve3([start, mid1, mid, anchor, anchor.clone().add(new THREE.Vector3(0.3, -0.6, 0))])
        const g = new THREE.TubeGeometry(curve, 80, 0.0055, 8, false)
        if (cord) {
            cord.geometry.dispose()
            cord.geometry = g
        } else {
            cord = new THREE.Mesh(g, cordMat)
            cord.castShadow = true
            scene.add(cord)
        }
    }

    // Vapeur.
    const puffTex = makePuffTexture(THREE)
    type Puff = { sprite: any; life: number; max: number; vel: any; grow: number }
    const puffs: Puff[] = []
    for (let i = 0; i < 90; i++) {
        const m = new THREE.SpriteMaterial({ map: puffTex, transparent: true, depthWrite: false, opacity: 0, color: 0xffffff })
        const sp = new THREE.Sprite(m)
        sp.visible = false
        scene.add(sp)
        puffs.push({ sprite: sp, life: 0, max: 1, vel: new THREE.Vector3(), grow: 1 })
    }
    let spawnAcc = 0
    const spawn = (rate: number, dt: number) => {
        spawnAcc += rate * dt
        while (spawnAcc >= 1) {
            spawnAcc -= 1
            const p = puffs.find((q) => q.life <= 0)
            if (!p) return
            const side = Math.random() < 0.5 ? -1 : 1
            const local = new THREE.Vector3(0.06 + Math.random() * 0.08, 0.01, side * 0.075)
            const w = local.applyMatrix4(iron.matrixWorld)
            p.sprite.position.copy(w)
            p.vel.set((Math.random() - 0.5) * 0.06, 0.12 + Math.random() * 0.12, 0).add(
                new THREE.Vector3(0, 0, side * (0.08 + Math.random() * 0.06)).applyQuaternion(iron.quaternion),
            )
            p.max = 0.8 + Math.random() * 0.7
            p.life = p.max
            p.grow = 0.08 + Math.random() * 0.1
            p.sprite.scale.setScalar(0.03)
            p.sprite.visible = true
        }
    }
    const updatePuffs = (dt: number) => {
        for (const p of puffs) {
            if (p.life <= 0) continue
            p.life -= dt
            const k = 1 - p.life / p.max
            p.sprite.position.addScaledVector(p.vel, dt)
            p.vel.multiplyScalar(1 - 0.9 * dt)
            p.vel.y += 0.03 * dt
            p.sprite.scale.setScalar(0.03 + p.grow * k * 1.6)
            p.sprite.material.opacity = Math.sin(Math.PI * clamp(k)) * 0.36
            p.sprite.material.rotation += dt * 0.3
            if (p.life <= 0) p.sprite.visible = false
        }
    }

    // Déformation de la chemise pour une progression de repassage donnée.
    let lastT = -1
    const applyPress = (t: number, ironX: number, ironZ: number, ironDown: number) => {
        if (Math.abs(t - lastT) < 1e-5 && ironDown < 0.01) return
        lastT = t
        const AMP = 0.032
        for (let i = 0; i < n; i++) {
            const pressed = smooth(coverT[i], coverT[i] + 0.012, t)
            let h = wrinkle[i] * AMP * (1 - pressed) + 0.0015 * (1 - pressed)
            // Sous la semelle, le tissu est écrasé contre la table.
            if (ironDown > 0) {
                const d = Math.hypot(baseX[i] - ironX, baseZ[i] - ironZ)
                h *= 1 - ironDown * (1 - smooth(0.1, 0.2, d))
            }
            pos.setY(i, h)
            // Le froissé rétrécit légèrement le vêtement ; repassé, il reprend sa taille.
            const shrink = 1 - 0.012 * (1 - pressed)
            pos.setX(i, baseX[i] * shrink)
            pos.setZ(i, baseZ[i] * shrink)
        }
        pos.needsUpdate = true
        geo.computeVertexNormals()
    }

    const resize = (w: number, h: number) => {
        renderer.setSize(w, h, false)
        camera.aspect = w / Math.max(1, h)
        camera.updateProjectionMatrix()
    }

    const camPos = new THREE.Vector3()
    const camTarget = new THREE.Vector3()
    let ironVisual = new THREE.Vector3(0, 0.3, 0)
    let prevIron = new THREE.Vector3()

    const frame = (p: number, dt: number) => {
        // Phases : 0–0.12 le fer descend · 0.12–0.8 repassage · 0.8–0.92 le fer s'en va.
        const t = clamp((p - 0.12) / 0.68)
        const [cx, cy, ang] = pathAt(t)
        const [wx, wz] = toWorld(cx, cy)
        const lower = smooth(0.02, 0.12, p)
        const leave = smooth(0.8, 0.93, p)
        const target = new THREE.Vector3(
            mix(wx, 0.95, leave),
            mix(0.2, 0, lower) + leave * 0.28 + 0.002,
            mix(wz, -0.15, leave),
        )
        ironVisual.lerp(target, 1)
        iron.position.copy(ironVisual)
        // Nez du fer vers la gauche (vers le nez de la table) ; légère inclinaison au départ / à l'arrivée.
        iron.rotation.set(0, Math.PI + ang + leave * 0.5, (1 - lower) * 0.18 + leave * 0.25)
        iron.updateMatrixWorld(true)
        updateCord()

        const down = lower * (1 - leave)
        applyPress(t, wx, wz, down * smooth(0.0, 0.02, t))

        // Vapeur : plus forte quand le fer avance.
        const speed = prevIron.distanceTo(iron.position) / Math.max(dt, 1e-3)
        prevIron.copy(iron.position)
        const steaming = smooth(0.06, 0.14, p) * (1 - smooth(0.82, 0.9, p))
        spawn(steaming * (6 + Math.min(30, speed * 70)), dt)
        updatePuffs(dt)

        // Caméra : vue d'ensemble → suit le fer → vue de dessus du résultat.
        const aspect = camera.aspect
        const fit = aspect < 0.9 ? Math.max(1, 0.95 / Math.max(0.35, aspect)) : Math.max(1, 1.35 / aspect)
        const a = smooth(0, 0.3, p), b = smooth(0.78, 1, p)
        camPos.set(
            mix(mix(0.0, wx * 0.35, a), 0, b),
            mix(mix(1.75, 1.35, a), 2.15, b) * fit,
            mix(mix(1.55, 1.2, a), 0.5, b) * fit,
        )
        camTarget.set(mix(mix(0, wx * 0.45, a), 0, b), 0, mix(mix(0.05, wz * 0.4, a), 0.02, b))
        // Le texte occupe la gauche (ordinateur) ou le bas (téléphone) : on décale le cadrage.
        const shiftX = aspect > 1.1 ? -0.42 * fit : 0
        const shiftZ = aspect < 0.9 ? 0.32 * fit : 0
        camPos.x += shiftX
        camTarget.x += shiftX
        camPos.z += shiftZ
        camTarget.z += shiftZ
        camera.position.copy(camPos)
        camera.lookAt(camTarget)
        renderer.render(scene, camera)
    }

    const dispose = () => {
        scene.traverse((o: any) => {
            if (o.geometry) o.geometry.dispose()
            if (o.material) {
                const ms = Array.isArray(o.material) ? o.material : [o.material]
                ms.forEach((m: any) => {
                    Object.values(m).forEach((v: any) => v && v.isTexture && v.dispose())
                    m.dispose()
                })
            }
        })
        env.dispose()
        pmrem.dispose()
        renderer.dispose()
    }

    return { frame, resize, dispose }
}

// ------------------------------------------------------------
// Composant
// ------------------------------------------------------------

/**
 * @framerSupportedLayoutWidth fixed
 * @framerSupportedLayoutHeight fixed
 */
export default function PM_Repassage(props: Props) {
    const {
        eyebrow, steps, ctaLabel, ctaLink, secondaryLabel, secondaryLink,
        background, ink, headingFont, bodyFont, previewProgress, style,
    } = props
    const rootRef = useRef<HTMLDivElement>(null)
    const canvasRef = useRef<HTMLCanvasElement>(null)
    const stepRefs = useRef<(HTMLDivElement | null)[]>([])
    const barRef = useRef<HTMLDivElement>(null)
    const hintRef = useRef<HTMLDivElement>(null)
    const [failed, setFailed] = useState(false)
    const [narrow, setNarrow] = useState(false)
    const isCanvas = RenderTarget.current() === RenderTarget.canvas
    const list = steps && steps.length ? steps : DEFAULT_STEPS

    useEffect(() => {
        const root = rootRef.current
        const canvas = canvasRef.current
        if (!root || !canvas) return
        let stopped = false
        let raf = 0
        let scene: any = null
        let shown = isCanvas ? previewProgress : 0
        let last = performance.now()

        const target = () => {
            if (isCanvas) return previewProgress
            const r = root.getBoundingClientRect()
            const span = Math.max(1, r.height - window.innerHeight)
            return clamp(-r.top / span)
        }
        const paintOverlay = (p: number) => {
            const k = list.length
            stepRefs.current.forEach((el, i) => {
                if (!el) return
                // Chaque étape occupe une part du défilement ; la dernière reste affichée.
                const a = i / k, b = (i + 1) / k
                // Fondu sans chevauchement : l'étape sort avant que la suivante n'entre.
                const fadeIn = i === 0 ? 1 : smooth(a, a + 0.05, p)
                const fadeOut = i === k - 1 ? 1 : 1 - smooth(b - 0.055, b - 0.005, p)
                const o = fadeIn * fadeOut
                el.style.opacity = String(o)
                el.style.transform = `translateY(${(1 - fadeIn) * 24 - (1 - fadeOut) * 24}px)`
                el.style.pointerEvents = o > 0.5 ? "auto" : "none"
            })
            if (barRef.current) barRef.current.style.transform = `scaleY(${p})`
            if (hintRef.current) hintRef.current.style.opacity = String(1 - smooth(0.0, 0.06, p))
        }
        const resize = () => {
            const r = canvas.getBoundingClientRect()
            setNarrow(r.width < 760)
            scene && scene.resize(Math.max(1, r.width), Math.max(1, r.height))
        }
        const loop = (now: number) => {
            if (stopped) return
            const dt = Math.min(0.05, (now - last) / 1000)
            last = now
            const goal = target()
            shown += (goal - shown) * (isCanvas ? 1 : 1 - Math.pow(0.0008, dt))
            paintOverlay(shown)
            if (scene) scene.frame(shown, dt)
            raf = requestAnimationFrame(loop)
        }

        paintOverlay(shown)
        buildScene(canvas)
            .then((s) => {
                if (stopped) return s.dispose()
                scene = s
                resize()
            })
            .catch((e) => {
                console.warn("[PM_Repassage] 3D indisponible :", e)
                if (!stopped) setFailed(true)
            })
        const ro = new ResizeObserver(resize)
        ro.observe(canvas)
        raf = requestAnimationFrame(loop)
        return () => {
            stopped = true
            cancelAnimationFrame(raf)
            ro.disconnect()
            scene && scene.dispose()
        }
    }, [isCanvas, previewProgress, list.length])

    const heading: React.CSSProperties = {
        fontFamily: '"Instrument Serif", "Times New Roman", serif',
        fontWeight: 400,
        ...(headingFont || {}),
    }
    const body: React.CSSProperties = { fontFamily: '"Inter", system-ui, sans-serif', ...(bodyFont || {}) }

    return (
        <div ref={rootRef} style={{ ...style, position: "relative", width: "100%", height: "100%", background, color: ink }}>
            <div style={{ position: "sticky", top: 0, height: "100vh", width: "100%", overflow: "hidden" }}>
                <canvas
                    ref={canvasRef}
                    aria-hidden
                    style={{ position: "absolute", inset: 0, width: "100%", height: "100%", display: failed ? "none" : "block" }}
                />
                {failed && <Fallback ink={ink} />}

                {/* Dégradé pour la lisibilité du texte posé sur la scène. */}
                <div
                    style={{
                        position: "absolute", inset: 0, pointerEvents: "none",
                        background: narrow
                            ? `linear-gradient(0deg, ${background} 0%, ${hexA(background, 0.85)} 38%, ${hexA(background, 0)} 58%)`
                            : `linear-gradient(90deg, ${background} 0%, ${hexA(background, 0.55)} 22%, ${hexA(background, 0)} 40%)`,
                    }}
                />

                <div style={{ position: "absolute", inset: 0, padding: "clamp(24px, 5vw, 72px)", paddingBottom: "calc(clamp(24px, 5vw, 72px) + 64px)", display: "flex", flexDirection: "column", justifyContent: "flex-end", pointerEvents: "none" }}>
                    <div style={{ ...body, fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", marginBottom: 18, opacity: 0.7 }}>
                        {eyebrow}
                    </div>
                    <div style={{ position: "relative", minHeight: "clamp(220px, 34vh, 360px)", maxWidth: 620 }}>
                        {list.map((s, i) => (
                            <div
                                key={i}
                                ref={(el) => { stepRefs.current[i] = el }}
                                style={{ position: "absolute", left: 0, bottom: 0, width: "100%", opacity: i === 0 ? 1 : 0, transition: "none" }}
                            >
                                <h2 style={{ ...heading, margin: 0, fontSize: "clamp(56px, 9vw, 132px)", lineHeight: 0.92, letterSpacing: "-0.02em" }}>
                                    {s.title}
                                </h2>
                                <p style={{ ...body, margin: "20px 0 0", fontSize: "clamp(15px, 1.3vw, 18px)", lineHeight: 1.55, maxWidth: 440, opacity: 0.78 }}>
                                    {s.text}
                                </p>
                                {i === list.length - 1 && (
                                    <div style={{ display: "flex", gap: 12, marginTop: 28, flexWrap: "wrap" }}>
                                        <a href={ctaLink} style={{ ...body, ...btn, background: ink, color: background }}>{ctaLabel}</a>
                                        <a href={secondaryLink} style={{ ...body, ...btn, border: `1px solid ${ink}`, color: ink }}>{secondaryLabel}</a>
                                    </div>
                                )}
                            </div>
                        ))}
                    </div>
                </div>

                {/* Progression : un fil vertical, comme une couture. */}
                <div style={{ display: narrow ? "none" : "block", position: "absolute", right: "clamp(16px, 3vw, 40px)", top: "50%", height: 160, marginTop: -80, width: 1, background: hexA(ink, 0.15) }}>
                    <div ref={barRef} style={{ position: "absolute", inset: 0, background: ink, transformOrigin: "top", transform: "scaleY(0)" }} />
                </div>
                <div ref={hintRef} style={{ ...body, position: "absolute", left: "50%", bottom: 22, visibility: narrow ? "hidden" : "visible", transform: "translateX(-50%)", fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", display: "flex", flexDirection: "column", alignItems: "center", gap: 8, opacity: 0.6 }}>
                    Faites défiler
                    <span style={{ width: 1, height: 28, background: ink, display: "block" }} />
                </div>
            </div>
        </div>
    )
}

const btn: React.CSSProperties = {
    display: "inline-flex", alignItems: "center", justifyContent: "center", height: 48, padding: "0 24px",
    borderRadius: 999, fontSize: 15, fontWeight: 500, textDecoration: "none", whiteSpace: "nowrap",
}

// Couleur + transparence. Framer passe les couleurs en « rgb(...) », en hex ou en
// variable CSS (token) : chaque forme est gérée, sinon color-mix() prend le relais.
function hexA(color: string, a: number) {
    const c = (color || "").trim()
    const hex = /^#?([0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i.exec(c)
    if (hex) {
        let h = hex[1]
        if (h.length === 3) h = h.split("").map((x) => x + x).join("")
        const v = parseInt(h.slice(0, 6), 16)
        return `rgba(${(v >> 16) & 255},${(v >> 8) & 255},${v & 255},${a})`
    }
    const rgb = /^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/i.exec(c)
    if (rgb) return `rgba(${rgb[1]},${rgb[2]},${rgb[3]},${a})`
    return `color-mix(in srgb, ${c} ${Math.round(a * 100)}%, transparent)`
}

function Fallback({ ink }: { ink: string }) {
    return (
        <svg viewBox="0 0 240 160" style={{ position: "absolute", right: "8%", top: "50%", width: "40%", maxWidth: 520, transform: "translateY(-50%)" }} aria-hidden>
            <path d="M104 42a16 16 0 1 1 26 12.5L44 104a12 12 0 0 0 6 22h140a12 12 0 0 0 6-22l-62-36" fill="none" stroke={ink} strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
    )
}

const DEFAULT_STEPS: Step[] = [
    { title: "Froissé ?", text: "Déposez-le chez Maria. Faites défiler : on s’en occupe." },
    { title: "Vapeur.", text: "Détachage, nettoyage à sec ou à l’eau, puis vapeur douce, adaptée à chaque fibre." },
    { title: "Pli par pli.", text: "Chaque pièce est repassée à la main, contrôlée, puis rendue sur cintre ou pliée." },
    { title: "Impeccable.", text: "Réservez un créneau de dépôt ou une collecte à domicile, en moins d’une minute." },
]

PM_Repassage.defaultProps = {
    eyebrow: "Pressing Maria — artisan pressing",
    steps: DEFAULT_STEPS,
    ctaLabel: "Prendre rendez-vous",
    ctaLink: "/rendez-vous",
    secondaryLabel: "Voir les tarifs",
    secondaryLink: "/tarifs",
    background: "#F4F2ED",
    ink: "#0E0E0E",
    previewProgress: 0.55,
}

addPropertyControls(PM_Repassage, {
    eyebrow: { type: ControlType.String, title: "Surtitre" },
    steps: {
        type: ControlType.Array,
        title: "Étapes",
        control: {
            type: ControlType.Object,
            controls: {
                title: { type: ControlType.String, title: "Titre" },
                text: { type: ControlType.String, title: "Texte", displayTextArea: true },
            },
        },
    },
    ctaLabel: { type: ControlType.String, title: "Bouton" },
    ctaLink: { type: ControlType.Link, title: "Lien" },
    secondaryLabel: { type: ControlType.String, title: "Bouton 2" },
    secondaryLink: { type: ControlType.Link, title: "Lien 2" },
    background: { type: ControlType.Color, title: "Fond" },
    ink: { type: ControlType.Color, title: "Encre" },
    headingFont: { type: ControlType.Font, title: "Titres", controls: "extended" },
    bodyFont: { type: ControlType.Font, title: "Texte", controls: "extended" },
    previewProgress: { type: ControlType.Number, title: "Aperçu", min: 0, max: 1, step: 0.01, description: "Progression affichée dans l’éditeur" },
})
