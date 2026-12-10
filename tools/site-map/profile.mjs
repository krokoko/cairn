// Fig. 2: the six levels on Cairn's score scale, drawn as an elevation profile (viewBox 0 0 800 500).
// The profile is a scale, not a journey: at rest the route along it is dashed over its whole length and
// the six cairns are outlines. site.js moves a pen along it and fills the cairn of the level being read.
import { perlin, r1, simplify } from './lib.mjs'
import { uses, STACK_TOP } from './cairn.mjs'

// score 0 to 100 -> y. Each cairn stands at the lowest score of its level (the plugin's score-to-level table).
const Y0 = 446, PER = 3.82
const yOf = score => Y0 - score * PER
// stop: where the pen rests on the ledge. The cairn stands 32 units to its right: the ring keeps clear of it.
const LEVELS = [
  { id: 'L0', name: ['Human only'], score: 0, stop: 92 },
  { id: 'L1', name: ['Assisted'], score: 16, stop: 226 },
  { id: 'L2', name: ['Reviewed'], score: 36, stop: 360 },
  { id: 'L3', name: ['Bounded', 'iteration'], score: 56, stop: 492 },
  { id: 'L4', name: ['Verified', 'autonomy'], score: 76, stop: 612 },
  { id: 'L5', name: ['End-to-end', 'autonomous'], score: 91, stop: 718 },
]
for (const lv of LEVELS) { lv.x = lv.stop + 32; lv.a = lv.stop - 6; lv.b = lv.x + 22 } // cairn centre, ledge from a to b
const BASE = 472, LEFT = 70, RIGHT = 796
const VW = 800, VH = 500
const S = 0.36 // size of a cairn: glyph units to figure units

// the ground: a ledge at each level, a rough slope between two ledges. Past L5 it climbs on to a score of
// 100 and leaves the figure: the highest cairn does not stand on a top.
const ground = x => {
  const L = LEVELS
  if (x <= L[0].b) return yOf(0)
  for (let i = 0; i < L.length; i++) {
    if (x >= L[i].a && x <= L[i].b) return yOf(L[i].score)
    const next = i < L.length - 1 ? { a: L[i + 1].a, score: L[i + 1].score } : { a: RIGHT, score: 100 }
    if (x > L[i].b && x < next.a) {
      const t = (x - L[i].b) / (next.a - L[i].b)
      const ease = t * t * (3 - 2 * t)
      const rough = Math.sin(Math.PI * t) * (4.5 * perlin(x / 23, i * 3.1, 77) + 2 * perlin(x / 9, i * 1.7, 5))
      return yOf(L[i].score) + (yOf(next.score) - yOf(L[i].score)) * (0.25 * t + 0.75 * ease) + rough
    }
  }
  return yOf(100)
}
const pts = []
for (let x = LEFT; x <= RIGHT; x += 2) pts.push([x, ground(x)])
const line = 'M' + simplify(pts, 0.25).map(p => `${r1(p[0])} ${r1(p[1])}`).join('L')
// hatching under the ground: one hairline every 4 units
const hatch = pts.filter((_, i) => i % 2 === 0).map(([x, y]) => `M${x} ${BASE}V${r1(y + 1.5)}`).join('')

const cairn = (lv, i, cls) => `<g class="${cls}" transform="translate(${r1(lv.x - 60 * S)} ${r1(yOf(lv.score) - 169 * S)}) scale(${S})">${uses(i + 1)}</g>`
// score axis: a dotted leader from each threshold to its ledge
const leaders = LEVELS.map((lv, i) => `M62 ${r1(yOf(lv.score))}H${i === 0 ? LEFT : lv.a - 6}`).join('') + `M62 ${r1(yOf(100))}H${RIGHT - 8}`
// the pennant of the first target stands on the L3 ledge, right of the cairn
const L3 = LEVELS[3]
const pennant = `<use href="#pennant" x="${L3.b - 6}" y="${r1(yOf(L3.score) - 30)}" width="20" height="30"/>`

// Labels sit in a second svg with no viewBox, placed in percent of the figure, so their size is set in
// real pixels by the stylesheet and never drops under 11 px when the figure is small.
const pc = (v, of) => r1(v / of * 100) + '%'
const at = (x, y) => `x="${pc(x, VW)}" y="${pc(y, VH)}"`
// A level's name stands on one or two lines right above its cairn, the id above the name (--n is the
// number of name lines: where the stylesheet hides the names, the id comes down onto the cairn).
const labels = [
  `<text ${at(8, 30)}>Score</text>`,
  ...[...LEVELS.map(lv => lv.score), 100].map(s => `<text class="p-tick" ${at(54, yOf(s))} dy=".35em" text-anchor="end">${s}</text>`),
  ...LEVELS.map((lv, i) => {
    const x = pc(lv.x, VW), spot = at(lv.x, yOf(lv.score) - STACK_TOP[i] * S - 9)
    const name = lv.name.map((n, k) => `<tspan x="${x}" dy="${k ? 1.25 : -1.25 * (lv.name.length - 1)}em">${n}</tspan>`).join('')
    return `<text class="p-id" style="--n:${lv.name.length}" ${spot} text-anchor="middle">${lv.id}</text><text class="p-name" ${spot} text-anchor="middle">${name}</text>`
  }),
  // under the L3 ledge, from the foot of the cairn on. Its top is placed, not its baseline (dy), so that the
  // ring, which passes above it, clears it whatever the size of the lettering
  `<text class="p-first" ${at(L3.x - 17, yOf(L3.score) + 16)} dy=".95em">First target</text>`,
]

// y of the ground at even steps of x between the first and the last stop, read by site.js, which is told the step
const PEN_STEP = 4
const penYs = []
for (let x = LEVELS[0].stop; x <= LEVELS[5].stop; x += PEN_STEP) penYs.push(r1(ground(x)))

export const blocks = {
  'profile-art': [
    `<path class="p-hatch" d="${hatch}"/>`,
    `<path class="p-lead" d="${leaders}"/>`,
    `<path class="p-line" d="${line}"/>`,
    `<path class="p-base" d="M${LEFT - 14} ${BASE}H${RIGHT}M${RIGHT} ${BASE}V${r1(yOf(100))}"/>`,
    pennant,
    ...LEVELS.map((lv, i) => cairn(lv, i, 'p-cairn')),
    ...LEVELS.map((lv, i) => cairn(lv, i, 'p-cairn p-ink')),
  ].join('\n'),
  'profile-labels': labels.join('\n'),
  // the pen is the reader: it lies in a third svg, over the drawing and its lettering, so that the ring stays
  // whole on its way past a cairn, the pennant and the end of a name
  'profile-pen': `<g class="p-pen" id="profile-pen" data-stops="${LEVELS.map(lv => lv.stop).join(' ')}" data-step="${PEN_STEP}" data-ys="${penYs.join(' ')}"><circle r="9"/><circle class="p-pen-dot" r="4.5"/></g>`,
}
