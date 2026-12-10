// The map under the first three sections: one sheet of 1440 x 3960 map units.
//    0 to  550  hero: the hill, the road, the trailhead. The headline stands on a plain (no contours).
//  550 to  850  the hero panorama lies over the map here on wide screens. Below 1100 px the panorama stands
//               above the map, and a band of blank paper between two neat lines (600 to 800) parts the
//               trailhead from sheet 01. The ground ends under the plate and under that band.
//  850 to 1620  sheet 01: the valley of the stream. Then the survey stops.
//       to 2860 unsurveyed ground: blank paper, a dotted route, side paths that end in crosses.
// 2860 to 3960  sheet 02: the survey begins again on a ruled line at the first cairn. The flank of a
//               mountain: a wood, a tarn and its beck, a crag with scree under it, a saddle.
// Seeds and settings live in this file. The page places its text in the same units (the --x, --y and --w
// of each block in site/index.html), so a change here is followed by a look at the page.
import {
  clamp, smoothstep, r1, rng, hash2, fbm, perlin, spline, splinePath, distToPolyline, contours, simplify,
  smoothPath, compactPath, polylineLength,
} from './lib.mjs'
import { uses } from './cairn.mjs'

const W = 1440, H = 3960
const HERO_END = 640, SHEET1_START = 752 // no ground is drawn between these two
const BAND = [600, 800]                  // the blank band of narrow screens: it hides both ends of the ground, however the relief drifts
const SURVEY_END = 1560                  // where the contours of sheet 01 thin out and stop
const TRAILHEAD = [780, 450]
const CAIRN1 = [720, 2860]               // where the route meets the survey line
// the first cairn stands beside the route, so the pen passes it and does not cover it: 44 units, because the
// pen keeps its size where a narrow window makes the map small
const CAIRN_FOOT = [CAIRN1[0] - 44, CAIRN1[1]]
const LEADER = [[CAIRN_FOOT[0] - 24, CAIRN_FOOT[1] - 20], [408, CAIRN1[1] + 108]] // from the first cairn to Fig. 1
// survey marks of sheet 02: three stations sighted from the first cairn. They stand on slopes, not on tops
const TRIG = [[1394, 2912], [58, 2996], [58, 3566]]
// The route always moves down the sheet and stays inside x 560 to 880 until its last turn, so that the
// middle strip a phone shows keeps it. It ends in the left margin (x 44), where the strip map takes over.
const ROUTE = [
  TRAILHEAD, [781, 520], [786, 610], [792, 720], [795, 800], [797, 940], [790, 1000], [778, 1048], [742, 1150],
  [700, 1250], [672, 1380], [662, 1520], [668, 1680], [690, 1820], [708, 1960], [706, 2080], [672, 2200],
  [600, 2300], [575, 2420], [590, 2540], [680, 2640], [716, 2760], CAIRN1,
  [726, 2928], [856, 3028], [612, 3138], [858, 3248], [606, 3368], [846, 3488], [730, 3608], [704, 3730],
  // the last turn: a round corner, then a straight run that falls 46 units on its way to the margin, so that
  // the pen crosses the page at an even pace. The points stand closer where the route bends: after a long
  // step a short one would make the curve overshoot
  [692, 3786], [685, 3820], [680, 3841], [674, 3858], [662, 3873], [646, 3883], [627, 3888], [598, 3891], [549, 3895],
  [460, 3904], [365, 3912], [270, 3921], [175, 3930], [100, 3937], [72, 3939], [56, 3941], [47, 3945], [44, 3954], [44, H],
]
const STREAM_IN = [[1500, 932], [1320, 952], [1150, 928], [1010, 952], [900, 1012], [778, 1048], [650, 1092], [510, 1102], [392, 1112]]
const STREAM_OUT = [[270, 1126], [170, 1100], [60, 1078], [-40, 1070]]
const TARN = { cx: 330, cy: 1118, rx: 66, ry: 30 }
// the road comes down between the headline and the two cards of the hero and ends at the trailhead
const ROAD = [[742, -200], [744, -60], [752, 70], [774, 180], [768, 280], [786, 362], [800, 424]]
const HUT = 'M780 401h8.5v8.5H780zM769 409h6v6h-6z' // on the side of the road away from the cards
// sheet 02: a hollow in the flank that holds a tarn, the beck that leaves it, a crag on the left
const HOLLOW = [1112, 3484]
const BECK = [[1150, 3462], [1200, 3446], [1268, 3420], [1338, 3406], [1410, 3368], [1500, 3346]]
const CRAG = [118, 524]                  // from x to x
const cragY = x => 3612 + 12 * Math.sin(x / 64) + 6 * Math.sin(x / 23 + 1)

const streamIn = spline(STREAM_IN, 8)
const streamOut = spline(STREAM_OUT, 8)
const beck = spline(BECK, 8)
const routeLine = spline(ROUTE, 3, 1) // the curve that splinePath draws: the pen stands on the route
// x of the route at a height y (the route never turns back up)
const routeX = y => {
  const i = routeLine.findIndex(p => p[1] >= y)
  if (i <= 0) return routeLine[Math.max(0, i)][0]
  const a = routeLine[i - 1], b = routeLine[i]
  return a[0] + (b[0] - a[0]) * ((y - a[1]) / (b[1] - a[1] || 1))
}

// ---------------------------------------------------------------- terrain
const G2 = (x, y, cx, cy, sx, sy) => Math.exp(-(((x - cx) ** 2) / (2 * sx * sx) + ((y - cy) ** 2) / (2 * sy * sy)))
const ridged = (x, y, seed) => {
  let sum = 0, amp = 1, freq = 1, norm = 0
  for (let o = 0; o < 3; o++) { const n = 1 - Math.abs(perlin(x * freq, y * freq, seed + o * 31)); sum += amp * n * n; norm += amp; amp *= 0.5; freq *= 2.1 }
  return sum / norm - 0.42
}
// The hero and sheet 01 were drawn as one piece of ground. The panorama pushed them 300 units apart, so
// sheet 01 reads the same ground at its old height: g is the height on that piece.
const pieceY = y => y < HERO_END + 30 ? y : y - 300
// right edge of the plain under the headline: flat ground has no contours, so the words stand clear
const plainEdge = y => 700 + 22 * clamp(perlin(y / 180, 0.7, 31), -1, 1)
function height1(x, y) {
  const g = pieceY(y)
  let h = 400 + 0.045 * (x - 720) * (1 - smoothstep(900, 1300, g)) // the valley falls to the west
  const A = G2(x, g, 1105, 318, 205, 178)
  h += 520 * A                                       // the hill of the hero, upper right
  h += 90 * G2(x, g, 1345, 110, 120, 100)            // its north-east shoulder
  const E = G2(x, g, 1040, 850, 150, 104)
  h += 210 * E                                       // the hill south of the stream, right
  const D = G2(x, g, 235, 1010, 230, 150)
  h += 230 * D                                       // the hill on the left, runs into the unsurveyed ground
  h += (Math.min(1, A * 1.6) + E + D) * 62 * ridged(x / 210, g / 210, 91) // spurs on the hills
  const ds = Math.min(distToPolyline(x, y, streamIn), distToPolyline(x, y, streamOut), Math.hypot((x - TARN.cx) / 1.6, y - TARN.cy))
  const depth = 44 + 0.1 * (1400 - clamp(x, -60, 1400)) // the valley floor falls to the west, so the stream runs downhill
  h -= depth * Math.exp(-(ds * ds) / (2 * 62 * 62))
  h += 40 * fbm(x / 540, g / 540, 7, 4) + 10 * fbm(x / 150, g / 150, 23, 3)
  const plain = y < HERO_END + 30 ? 1 - smoothstep(plainEdge(y), plainEdge(y) + 100, x) : 0
  return h + (410 - h) * plain
}
// Sheet 02. The ground rises down the page, from the first cairn (500) to a shoulder (about 1000): gentle
// by the cairn, steep in the middle, easing off. The lines stand close on the steep ground and far apart
// on the gentle ground, so the sheet is not one even texture. The route climbs a spur in the middle and
// leaves over a saddle at the lower left, between a knoll and the main ridge. The highest ground is
// outside the sheet: no top is drawn as a goal.
const cragMask = x => smoothstep(CRAG[0] - 80, CRAG[0] + 40, x) * (1 - smoothstep(CRAG[1] - 70, CRAG[1] + 90, x))
function height2(x, y) {
  const t = y - CAIRN1[1]
  // on the left a part of the climb is taken by the crag: the ground under it lies lower than the spur
  const w = cragMask(x)
  const face = smoothstep(cragY(x) - 22, cragY(x) + 24, y)
  let h = 496 + 40 * smoothstep(-80, 170, t) + 110 * smoothstep(690, 1300, t)
  h += (1 - w) * 350 * smoothstep(110, 760, t) + w * (252 * smoothstep(110, 700, t) + 98 * face + 8 * ridged(x / 80, y / 80, 73) * face)
  h += 16 * G2(x, y, CAIRN1[0], CAIRN1[1] + 6, 90, 60)                       // the rise the first cairn stands on
  h += 52 * Math.exp(-(((x - 742) / 185) ** 2) / 2) * smoothstep(80, 430, t)  // the spur of the route
  h -= 112 * G2(x, y, HOLLOW[0], HOLLOW[1], 150, 96)                         // the hollow of the tarn
  const db = distToPolyline(x, y, beck)
  h -= 34 * Math.exp(-(db * db) / (2 * 34 * 34)) * smoothstep(HOLLOW[0], HOLLOW[0] + 70, x) // the gully of the beck
  // the saddle: a knoll to the north-west of it, the main ridge to the south-east, a fall to the south-west
  const K = G2(x, y, 150, 3796, 132, 92)
  h += 88 * K + 26 * K * ridged(x / 120, y / 120, 79)
  h += 0.17 * Math.max(0, x - 420) * smoothstep(3760, 4120, y)
  h -= 0.52 * Math.max(0, 310 - x) * smoothstep(3830, 3990, y)
  h += 17 * fbm(x / 430, y / 430, 61, 3) + 5 * fbm(x / 140, y / 140, 67, 2)
  return h
}
// the rock of the crag is drawn in strokes: the contours stop at it
const onCrag = (x, y) => x > CRAG[0] + 4 && x < CRAG[1] - 4 && Math.abs(y - cragY(x) - 1) < 21
const height = (x, y) => y < CAIRN1[1] - 100 ? height1(x, y) : height2(x, y)

// 1 = surveyed, 0 = blank. Between the two the contours are dashed ("approximate").
const surveyEdge = x => SURVEY_END + 70 * perlin(x / 300, 0.3, 5) + 30 * perlin(x / 90, 1.7, 9)
function survey(x, y) {
  if (y >= CAIRN1[1]) return 1
  if (y < HERO_END) return 1
  if (y < SHEET1_START) return 0
  return 1 - smoothstep(surveyEdge(x) - 40, surveyEdge(x) + 190, y)
}

// ---------------------------------------------------------------- contours
// Two plates: A is the hero and sheet 01, B is sheet 02. B is drawn from a little above the survey line
// and the page clips it on that line, so every contour of sheet 02 begins exactly on it.
const INTERVAL = 20, STEP = 8
const EPS = 0.9, SNAP = 1 // simplification and rounding of the contour points: hairlines need no decimals
function relief(yTop, yBottom, heightAt, surveyAt, anchors) {
  const x0 = -64
  const nx = Math.round((W + 128) / STEP) + 1, ny = Math.round((yBottom - yTop) / STEP) + 1
  const field = new Float64Array(nx * ny)
  let hmin = Infinity, hmax = -Infinity
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const v = heightAt(x0 + i * STEP, yTop + j * STEP)
    field[j * nx + i] = v
    if (v < hmin) hmin = v
    if (v > hmax) hmax = v
  }
  const solid = [], index = [], dashed = [], indexRuns = []
  for (let level = Math.ceil(hmin / INTERVAL) * INTERVAL; level < hmax; level += INTERVAL) {
    const isIndex = level % 100 === 0
    const jitter = (hash2(level, 3, 41) - 0.5) * 0.34
    for (const line of contours(field, nx, ny, STEP, x0, yTop, level + 0.01)) {
      const pts = line.pts
      if (polylineLength(pts) < (line.closed ? 170 : 46)) continue // no specks
      // classify the points, then cut the line where the class changes
      const cls = pts.map(([x, y]) => { const s = surveyAt(x, y) + jitter; return s > 0.7 ? 2 : s > 0.24 ? 1 : 0 })
      let seq = pts, c = cls
      if (line.closed) {
        // start a closed line at a change of class, or anywhere if it has none
        let s = 0
        while (s < c.length && c[s] === c[(s + c.length - 1) % c.length]) s++
        s %= c.length
        seq = pts.slice(s).concat(pts.slice(0, s + 1))
        c = cls.slice(s).concat(cls.slice(0, s + 1))
      }
      let start = 0
      for (let i = 1; i <= seq.length; i++) {
        if (i < seq.length && c[i] === c[start]) continue
        const run = seq.slice(start, Math.min(seq.length, i + 1))
        const whole = start === 0 && i === seq.length
        if (c[start] > 0 && (whole || polylineLength(run) > 26)) {
          const closed = whole && line.closed
          const simp = simplify(run, EPS)
          if (closed) simp.pop()
          ;(c[start] === 1 ? dashed : isIndex ? index : solid).push(compactPath(simp, closed, SNAP))
          if (isIndex && c[start] === 2) indexRuns.push({ level, pts: run })
        }
        start = i
      }
    }
  }
  // labels on index lines: the anchors are picked by eye, the label snaps to the nearest index line
  const labels = []
  for (const [ax, ay] of anchors) {
    let best = null
    for (const run of indexRuns) {
      for (let i = 1; i < run.pts.length - 1; i++) {
        const [px, py] = run.pts[i]
        const d = Math.hypot(px - ax, py - ay)
        if (d < 70 && (!best || d < best.d)) {
          const [qx, qy] = run.pts[i + 1], [ox, oy] = run.pts[i - 1]
          best = { d, x: px, y: py, a: Math.atan2(qy - oy, qx - ox), level: run.level }
        }
      }
    }
    if (!best) { console.warn('no index contour near', ax, ay); continue }
    let deg = best.a * 180 / Math.PI
    if (deg > 90) deg -= 180
    if (deg < -90) deg += 180
    labels.push(`<text transform="translate(${r1(best.x)} ${r1(best.y)}) rotate(${r1(deg)})" dy=".35em">${best.level}</text>`)
  }
  return [
    `<path class="c" d="${solid.join('')}"/>`, `<path class="c ci" d="${index.join('')}"/>`,
    dashed.length ? `<path class="c cd" d="${dashed.join('')}"/>` : '',
    `<g class="c-labels">\n${labels.join('\n')}\n</g>`,
  ].filter(Boolean).join('\n')
}
// 176 units of margin above and below the sheet: the relief plates drift against the page
const reliefA = relief(-176, SURVEY_END + 240, height1, survey, [[112, 1186]])
const reliefB = relief(CAIRN1[1] - 48, H + 176, height2, (x, y) => onCrag(x, y) ? 0 : 1, [[130, 3230], [470, 3250], [1396, 3640], [880, 3800]])

const rand = rng(20261209)
const slopeAt = (x, y) => Math.hypot(height(x + 3, y) - height(x - 3, y), height(x, y + 3) - height(x, y - 3)) / 6

// ---------------------------------------------------------------- trees (open circles): the valley floor, the wood by the first cairn
// two groups: the trees of sheet 02 appear with its survey
const trees = [[], []]
const treeSpots = []
const tryTree = (x, y) => {
  if (survey(x, y) < 0.9) return
  if (slopeAt(x, y) > 0.55) return
  if (distToPolyline(x, y, streamIn) < 13 || distToPolyline(x, y, streamOut) < 13) return
  if (distToPolyline(x, y, routeLine) < 20) return
  if (Math.hypot((x - TARN.cx) / 2.2, y - TARN.cy) < 38) return
  if (y > CAIRN1[1] - 30 && y < CAIRN1[1] + 14) return // the survey line stays clear
  if ([LEADER, ...TRIG.map(t => [CAIRN_FOOT, t])].some(line => distToPolyline(x, y, line) < 9)) return // and the lines from the first cairn
  if (treeSpots.some(([tx, ty]) => Math.hypot(tx - x, ty - y) < 13)) return
  treeSpots.push([x, y])
  const r = 3.2 + rand() * 1.5
  trees[y < CAIRN1[1] ? 0 : 1].push(`M${r1(x - r)} ${r1(y)}a${r1(r)} ${r1(r)} 0 1 0 ${r1(2 * r)} 0a${r1(r)} ${r1(r)} 0 1 0 ${r1(-2 * r)} 0`)
}
// centre x, centre y, spread x, spread y, number of trees
const GROVES = [
  [560, 1168, 130, 46, 60], [690, 1205, 60, 40, 16], [430, 1060, 60, 24, 14], [225, 1180, 80, 30, 22],
  [585, 2940, 64, 34, 13], [850, 2925, 40, 34, 9], [500, 3075, 56, 60, 17],
]
for (const [cx, cy, sx, sy, n] of GROVES) for (let i = 0, tries = 0; i < n && tries < n * 40; tries++) {
  const before = treeSpots.length
  const a = rand() * Math.PI * 2, rr = Math.sqrt(rand())
  tryTree(cx + Math.cos(a) * rr * sx * 1.6, cy + Math.sin(a) * rr * sy * 1.6)
  if (treeSpots.length > before) i++
}

// ---------------------------------------------------------------- water, road, bridge
const streamD = smoothPath(simplify(streamIn, 0.4), false) + smoothPath(simplify(streamOut, 0.4), false)
// a tarn: its shore and a few lines of water. shore is a closed polyline
function tarn(shore) {
  const lines = []
  const ys = shore.map(p => p[1]), top = Math.min(...ys), bottom = Math.max(...ys)
  for (let y = top + 7; y < bottom - 2; y += 6.5) {
    const xs = []
    for (let i = 0; i < shore.length; i++) {
      const a = shore[i], b = shore[(i + 1) % shore.length]
      if ((a[1] > y) !== (b[1] > y)) xs.push(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
    }
    xs.sort((a, b) => a - b)
    if (xs.length < 2 || xs[xs.length - 1] - xs[0] < 22) continue
    lines.push(`M${r1(xs[0] + 7 + 3 * Math.sin(y))} ${r1(y)}H${r1(xs[xs.length - 1] - 7)}`)
  }
  return `<path class="m-tarn" d="${smoothPath(shore, true)}"/>\n<path class="m-tarn-lines" d="${lines.join('')}"/>`
}
// the tarn of sheet 01: an oval with a wavy edge
const tarnPts = []
for (let k = 0; k < 14; k++) {
  const a = (k / 14) * Math.PI * 2
  const rr = 1 + 0.13 * Math.sin(a * 3 + 0.7) + 0.08 * Math.sin(a * 5 + 2.1)
  tarnPts.push([TARN.cx + Math.cos(a) * TARN.rx * rr, TARN.cy + Math.sin(a) * TARN.ry * rr])
}
// the tarn of sheet 02 fills its hollow to the lip, where the beck leaves: its shore is a contour
const tarn2 = (() => {
  const g = 4, x0 = HOLLOW[0] - 200, y0 = HOLLOW[1] - 140, nx = 101, ny = 71
  const field = new Float64Array(nx * ny)
  let low = Infinity, li = 0
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
    const v = height2(x0 + i * g, y0 + j * g)
    field[j * nx + i] = v
    if (v < low && i > 20 && i < nx - 20 && j > 20 && j < ny - 20) { low = v; li = j * nx + i }
  }
  // the water rises until it would run out of the box: flood from the lowest point
  const inside = level => {
    const seen = new Uint8Array(nx * ny), stack = [li]
    seen[li] = 1
    while (stack.length) {
      const k = stack.pop(), i = k % nx, j = (k - i) / nx
      if (i === 0 || j === 0 || i === nx - 1 || j === ny - 1) return false
      for (const n of [k - 1, k + 1, k - nx, k + nx]) if (!seen[n] && field[n] < level) { seen[n] = 1; stack.push(n) }
    }
    return true
  }
  let a = low, b = low + 80
  for (let k = 0; k < 20; k++) { const m = (a + b) / 2; if (inside(m)) a = m; else b = m }
  const cx = x0 + (li % nx) * g, cy = y0 + Math.floor(li / nx) * g
  const shore = contours(field, nx, ny, g, x0, y0, a - 1.5).filter(l => l.closed)
    .sort((p, q) => Math.min(...p.pts.map(([x, y]) => Math.hypot(x - cx, y - cy))) - Math.min(...q.pts.map(([x, y]) => Math.hypot(x - cx, y - cy))))[0]
  return simplify(shore.pts, 0.8)
})()
const roadD = splinePath(ROAD)
// the bridge stands where the route crosses the stream
let bridge = null
for (const [i, p] of routeLine.entries()) {
  const d = distToPolyline(p[0], p[1], streamIn)
  if (!bridge || d < bridge.d) bridge = { d, i, x: p[0], y: p[1] }
}
{
  const a = routeLine[Math.max(0, bridge.i - 6)], b = routeLine[Math.min(routeLine.length - 1, bridge.i + 6)]
  bridge.deg = Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI - 90
}

// ---------------------------------------------------------------- the crag of sheet 02 and the scree under it
// The rock edge is one line; short strokes hang from it down the face. Lower ground is up the page, so the
// scree lies above the face: dots that thin out away from it.
const cragRand = rng(3612)
const cragEdge = []
const cragTicks = []
for (let x = CRAG[0] + 8; x <= CRAG[1] - 8; x += 3) cragEdge.push([x, cragY(x) + 19 + 2.5 * perlin(x / 9, 0.5, 83)])
for (let x = CRAG[0] + 12; x < CRAG[1] - 12; x += 3.5 + 6 * cragRand()) {
  const fade = Math.min(1, (x - CRAG[0]) / 60, (CRAG[1] - x) / 60)
  const y = cragY(x) + 19 + 2.5 * perlin(x / 9, 0.5, 83)
  const len = (9 + 27 * cragRand() ** 2) * (0.45 + 0.55 * fade)
  cragTicks.push(`M${r1(x)} ${r1(y - 1)}l${r1(5 * cragRand() - 2.5)} ${r1(-len)}`)
}
const scree = []
for (let i = 0; i < 2400 && scree.length < 130; i++) {
  const x = CRAG[0] + 30 + cragRand() * (CRAG[1] - CRAG[0] - 60)
  const d = 6 + cragRand() * 84 // distance above the foot of the face
  if (cragRand() > (1 - d / 92) ** 1.5) continue
  const y = cragY(x) - 20 - d
  if (scree.some(([sx, sy]) => Math.hypot(sx - x, sy - y) < 6.5)) continue
  scree.push([x, y])
}

// ---------------------------------------------------------------- side paths that end in a blocker
// Two sets. Wide screens show the whole sheet: the paths run far out and the label stands beside the
// cross. A phone shows the middle 360 units: the paths are short and the label stands under the cross,
// on two lines. Each path starts on the route at height y. Three stand above the sentence that is set
// alone on this ground and two below it: none stands beside it.
const BLOCKERS_WIDE = [
  { y: 1850, via: [[800, 1822], [905, 1832]], cross: [1010, 1806], label: 'No test on a critical path' },
  { y: 1930, via: [[590, 1934], [450, 1958]], cross: [330, 1982], label: 'Failed tests retried' },
  { y: 1985, via: [[810, 1968], [930, 1990]], cross: [1040, 1976], label: 'Type checks bypassed' },
  { y: 2560, via: [[500, 2590], [430, 2624]], cross: [360, 2644], label: 'No design records' },
  { y: 2676, via: [[800, 2700], [930, 2686]], cross: [1040, 2674], label: 'Error returned as empty list' },
]
const BLOCKERS_NARROW = [
  { y: 2060, via: [[670, 2064]], cross: [615, 2078], label: ['Failed tests', 'retried'] },
  { y: 2130, via: [[750, 2128]], cross: [815, 2150], label: ['No test on a', 'critical path'] },
  { y: 2215, via: [[740, 2218]], cross: [820, 2245], label: ['Type checks', 'bypassed'] },
  { y: 2575, via: [[700, 2572]], cross: [800, 2600], label: ['No design', 'records'] },
  { y: 2690, via: [[650, 2692]], cross: [598, 2707], label: ['Error returned', 'as empty list'], at: 626 },
]
const blockers = (list, cls) => {
  const paths = list.map(b => splinePath([[Math.round(routeX(b.y)), b.y], ...b.via, b.cross])).join('')
  const crosses = list.map(({ cross: [x, y] }) => `M${x - 5} ${y - 5}l10 10M${x + 5} ${y - 5}l-10 10`).join('')
  const labels = list.map(b => {
    const [x, y] = b.cross
    if (Array.isArray(b.label)) return `<text x="${b.at || x}" y="${y + 11}" text-anchor="middle">${b.label.map(line => `<tspan x="${b.at || x}" dy="1.25em">${line}</tspan>`).join('')}</text>`
    return x < W / 2 ? `<text x="${x - 14}" y="${y}" dy=".35em" text-anchor="end">${b.label}</text>` : `<text x="${x + 14}" y="${y}" dy=".35em">${b.label}</text>`
  }).join('\n')
  return `<g class="${cls}">\n<path class="r-stray" d="${paths}"/>\n<path class="r-cross" d="${crosses}"/>\n<g class="r-label">\n${labels}\n</g>\n</g>`
}

// ---------------------------------------------------------------- grid (every 240 units) and edge rulers
const gridLines = []
for (let x = 240; x < W; x += 240) gridLines.push(`M${x} -200V${H + 200}`)
for (let y = 0; y <= H + 240; y += 240) gridLines.push(`M0 ${y}H${W}`)
const ticks = []
for (let y = -180; y <= H + 240; y += 30) {
  const len = y % 240 === 0 ? 14 : y % 120 === 0 ? 9 : 5
  ticks.push(`M22 ${y}h${len}M${W - 22} ${y}h${-len}`)
}

// ---------------------------------------------------------------- the route and the marks on it
const routeD = splinePath(ROUTE)
// the planned route is dashed on surveyed ground and a row of sparse dots where nobody has been
const DOTS_FROM = SURVEY_END + 60
const cairn1 = cls => `<g class="${cls}" transform="translate(${CAIRN_FOOT.join(' ')}) scale(.44) translate(-60 -169)">${uses(4)}</g>`
const trailhead = cls => `<g class="${cls}" transform="translate(${TRAILHEAD.join(' ')})"><circle r="7.5"/><circle class="r-dot" r="2.4"/></g>`
// x of the pen at even steps of y, read by site.js, which is told the step
const PEN_STEP = 8
const penXs = []
for (let y = TRAILHEAD[1]; y <= H; y += PEN_STEP) penXs.push(r1(routeX(y)))

export const blocks = {
  'plate-grid': `<path class="g-grid" d="${gridLines.join('')}"/>\n<path class="g-ticks" d="${ticks.join('')}"/>`,
  'relief-a': reliefA,
  // the ground of sheet 02 and what lies on it travel together: the tarn stays in its hollow, the strokes on the crag
  'relief-b': [
    reliefB,
    `<path class="m-water" d="${smoothPath(simplify(beck, 0.4), false)}"/>`, tarn(tarn2),
    `<path class="m-crag" d="${smoothPath(cragEdge, false)}"/>`, `<path class="m-crag-ticks" d="${cragTicks.join('')}"/>`,
    `<path class="m-scree" d="${scree.map(([x, y]) => `M${r1(x)} ${r1(y)}h.1`).join('')}"/>`,
  ].join('\n'),
  // water, road, trees and the bridge travel with the route (same plate), so the bridge always sits on both
  culture: [
    `<path class="m-road" d="${roadD}"/>`, `<path class="m-road-in" d="${roadD}"/>`, `<path class="m-hut" d="${HUT}"/>`,
    `<path class="m-water" d="${streamD}"/>`, tarn(tarnPts),
    `<g transform="translate(${r1(bridge.x)} ${r1(bridge.y)}) rotate(${r1(bridge.deg)})"><path class="m-knock" d="M-5-10h10v20h-10z"/><path class="m-bridge" d="M-5-10v20M5-10v20M-5-10l-3.5-3.5M5-10l3.5-3.5M-5 10l-3.5 3.5M5 10l3.5 3.5"/></g>`,
    `<path class="m-trees" d="${trees[0].join('')}"/>`,
  ].join('\n'),
  'route-planned': [
    `<clipPath id="clip-a"><rect width="${W}" height="${DOTS_FROM}"/></clipPath>`,
    `<clipPath id="clip-b"><rect y="${DOTS_FROM}" width="${W}" height="${CAIRN1[1] - DOTS_FROM}"/></clipPath>`,
    `<clipPath id="clip-c"><rect y="${CAIRN1[1]}" width="${W}" height="${H - CAIRN1[1]}"/></clipPath>`,
    `<path class="m-band x-narrow" d="M-60 ${BAND[0]}H${W + 60}V${BAND[1]}H-60z"/>`,
    // one path in three pieces: dashed on the two sheets, dotted between them
    `<g class="r-route"><path class="r-plan" clip-path="url(#clip-a)" d="${routeD}"/>`,
    `<path class="r-plan r-guess" clip-path="url(#clip-b)" d="${routeD}"/>`,
    `<path class="r-plan" clip-path="url(#clip-c)" d="${routeD}"/></g>`,
    blockers(BLOCKERS_WIDE, 'x-wide'), blockers(BLOCKERS_NARROW, 'x-narrow'),
    `<text class="r-ghost x-wide" x="720" y="2136">Unsurveyed</text>`,
    `<text class="r-ghost x-narrow" x="727" y="2318">Unsurveyed</text>`,
    // what appears with the survey of sheet 02 and stays with the first cairn: the line it starts on, the wood, the stations
    `<g class="r-survey">`,
    `<path class="c-edge" d="M0 ${CAIRN1[1]}H${W}"/>`,
    `<path class="m-trees" d="${trees[1].join('')}"/>`,
    `<path class="r-trig-line" d="${TRIG.map(([x, y]) => `M${CAIRN_FOOT.join(' ')}L${x} ${y}`).join('')}"/>`,
    ...TRIG.map(([x, y]) => `<g class="r-trig" transform="translate(${x} ${y})"><path d="M0-8L7 4.5h-14z"/><circle r="1.2"/></g>`),
    `</g>`,
    `<path class="r-leader x-wide" d="M${LEADER[0].join(' ')}L${LEADER[1].join(' ')}"/>`,
    trailhead('r-trailhead'),
    `<g class="r-label"><text x="${TRAILHEAD[0] - 17}" y="${TRAILHEAD[1] - 4}" text-anchor="end">Trailhead</text><text class="r-sub" x="${TRAILHEAD[0] - 17}" y="${TRAILHEAD[1] - 4}" dy="1.25em" text-anchor="end">You are here</text><text x="${CAIRN1[0] + 26}" y="${CAIRN1[1] - 12}">First cairn</text></g>`,
    cairn1('r-cairn'),
  ].join('\n'),
  // the red copies: the route, the trailhead ring and the first cairn, shown down to the pen
  'route-walked': `<path class="r-walked" d="${routeD}"/>\n${trailhead('r-trailhead r-on')}\n${cairn1('r-cairn r-on r-reach')}`,
  'route-data': `<i id="route-xs" hidden data-y0="${TRAILHEAD[1]}" data-cairn="${CAIRN1[1]}" data-step="${PEN_STEP}" data-xs="${penXs.join(' ')}"></i>`,
}
