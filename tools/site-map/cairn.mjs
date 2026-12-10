// The cairn: six stones, largest at the bottom. Every cairn on the page is built from these outlines
// (ids stone1 to stone6 in the page's <defs>); Fig. 1 adds shading, ground and grass.
import { rng, r1 } from './lib.mjs'

// width, height, centre x, centre y, tilt (degrees), seed. Glyph space: x 13 to 107, ground at y 169.
const STONES = [
  [94, 31, 60, 153.5, -1.5, 11],
  [76, 27, 56, 126.5, 3, 29],
  [63, 24, 63.5, 102.5, -4, 37],
  [49, 21, 58.5, 81.5, 2.5, 43],
  [35, 18, 62.5, 63.5, -5, 59],
  [22, 14.5, 59.5, 48.5, 5, 71],
]
// height above the ground of the top of a stack of 1 to 6 stones, in glyph units
export const STACK_TOP = [31, 56, 78.5, 98, 114.5, 127.75]

function outline([w, h, cx, cy, tilt, seed], n = 72) {
  const rand = rng(seed)
  const ph = [rand() * 6.28, rand() * 6.28, rand() * 6.28]
  const amp = [0.05 + rand() * 0.03, 0.035 + rand() * 0.02, 0.02]
  const pts = []
  const t = (tilt * Math.PI) / 180
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2
    const c = Math.cos(a), s = Math.sin(a)
    const e = 2.7 // squarish, like a river stone seen from the side
    const rx = Math.sign(c) * Math.abs(c) ** (2 / e)
    let ry = Math.sign(s) * Math.abs(s) ** (2 / e)
    const wob = 1 + amp[0] * Math.sin(2 * a + ph[0]) + amp[1] * Math.sin(3 * a + ph[1]) + amp[2] * Math.sin(5 * a + ph[2])
    if (s > 0) ry *= 0.9 // flatter underneath
    const x = (rx * w / 2) * wob, y = (ry * h / 2) * wob
    pts.push([cx + x * Math.cos(t) - y * Math.sin(t), cy + x * Math.sin(t) + y * Math.cos(t)])
  }
  return pts
}
// every third point as a control point of a closed quadratic chain
function smoothClosed(pts) {
  const P = pts.filter((_, i) => i % 3 === 0)
  const n = P.length
  const m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
  const f = p => `${r1(p[0])} ${r1(p[1])}`
  let d = `M${f(m(P[n - 1], P[0]))}`
  for (let i = 0; i < n; i++) d += `Q${f(P[i])} ${f(m(P[i], P[(i + 1) % n]))}`
  return d + 'Z'
}
// shading: fine arcs that follow the lower right edge, inside the stone; closer together near the edge
function shade(stone) {
  const [, h, cx, cy] = stone
  const pts = outline(stone, 96)
  const arcs = []
  const count = h > 26 ? 7 : h > 22 ? 6 : h > 19 ? 5 : h > 16 ? 4 : 3
  for (let idx = 0; idx < count; idx++) {
    const sc = 0.93 - idx * (0.5 / count) - idx * idx * 0.004
    const from = Math.round(1 + idx * 2.6), to = Math.round(40 - idx * 4.2) // sample indices: 0 is the right tip, 24 is the bottom
    if (to - from < 5) break
    const arc = []
    for (let i = from; i <= to; i++) { const p = pts[i]; arc.push([cx + (p[0] - cx) * sc + 0.8, cy + (p[1] - cy) * sc + 0.3]) }
    arcs.push('M' + arc.map(p => `${r1(p[0])} ${r1(p[1])}`).join('L'))
  }
  return arcs.join('')
}
// a small mark on the lit side: a short crack
function crack(stone) {
  const [w, h, cx, cy, , seed] = stone
  const rand = rng(seed * 7 + 3)
  const x = cx - w * (0.12 + rand() * 0.16), y = cy - h * (0.12 + rand() * 0.1)
  return `M${r1(x)} ${r1(y)}l${r1(w * 0.07)} ${r1(h * 0.1)}l${r1(w * 0.05)} ${r1(-h * 0.03)}`
}

const stones = STONES.map((s, i) => ({ outline: smoothClosed(outline(s)), shade: shade(s), crack: i < 4 ? crack(s) : '' }))

const GROUND = 'M1 170.6c12-1.2 22 .5 34-.3s24 .8 38 .2 30-.9 46 .1'
const GROUND_HATCH = 'M70 173.4h44M76 175.8h34M84 178.2h22M10 173.6h16M13 176h9'
const TUFTS = 'M7 170.4c-.2-3.6.3-6 1.3-8.4M9.6 170.4c.3-2.8 1.3-4.8 3-6.2M5 170.5c-.8-2.2-1.9-3.6-3.2-4.4M114.5 170.2c0-3-.4-5.2-1.4-7M111.6 170.3c-.2-2.3-1.1-4-2.5-5.2M116.6 170.3c.5-1.9 1.3-3.2 2.4-4'
const PEBBLES = 'M24.5 168.4q3.4-3.6 7.4-.6q1.6 2.2-.4 2.9q-4.6.9-7-.6q-.9-.8 0-1.7zM98 168.9q2.6-2.6 5.6-.4q1.2 1.6-.4 2q-3.3.5-5-.4q-.8-.6-.2-1.2z'

// <use> elements for a cairn of n stones
export const uses = n => stones.slice(0, n).map((_, i) => `<use href="#stone${i + 1}"/>`).join('')

export const blocks = {
  stones: stones.map((s, i) => `<path id="stone${i + 1}" d="${s.outline}"/>`).join('\n'),
  'fig-cairn': [
    `<path class="f-hatch" d="${GROUND_HATCH}"/>`,
    ...stones.map(s => `<path class="f-stone" d="${s.outline}"/><path class="f-shade" d="${s.shade}${s.crack}"/>`),
    `<path class="f-ground" d="${GROUND}"/><path class="f-tuft" d="${TUFTS}"/><path class="f-stone f-pebble" d="${PEBBLES}"/>`,
  ].join('\n'),
}
