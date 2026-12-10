// Helpers of the site's art generator: deterministic noise, contour tracing (marching squares),
// path smoothing. No dependencies.

export const clamp = (v, a, b) => Math.max(a, Math.min(b, v))
export const lerp = (a, b, t) => a + (b - a) * t
export const smoothstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t) }
export const r1 = v => { const s = (Math.round(v * 10) / 10).toString(); return s === '-0' ? '0' : s }

// mulberry32
export function rng(seed) {
  let s = seed >>> 0
  return () => {
    s = (s + 0x6D2B79F5) >>> 0
    let t = s
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export function hash2(i, j, seed) {
  let h = (Math.imul(i, 374761393) + Math.imul(j, 668265263) + Math.imul(seed, 1442695041)) | 0
  h = Math.imul(h ^ (h >>> 13), 1274126177)
  h ^= h >>> 16
  return (h >>> 0) / 4294967296
}

// 2D gradient noise, range about -1..1
export function perlin(x, y, seed) {
  const xi = Math.floor(x), yi = Math.floor(y)
  const xf = x - xi, yf = y - yi
  const fade = t => t * t * t * (t * (t * 6 - 15) + 10)
  const g = (i, j) => { const a = hash2(i, j, seed) * Math.PI * 2; return [Math.cos(a), Math.sin(a)] }
  const dot = (i, j, dx, dy) => { const [gx, gy] = g(i, j); return gx * dx + gy * dy }
  const u = fade(xf), v = fade(yf)
  const n00 = dot(xi, yi, xf, yf), n10 = dot(xi + 1, yi, xf - 1, yf)
  const n01 = dot(xi, yi + 1, xf, yf - 1), n11 = dot(xi + 1, yi + 1, xf - 1, yf - 1)
  return lerp(lerp(n00, n10, u), lerp(n01, n11, u), v) * 1.5
}

export function fbm(x, y, seed, octaves = 4) {
  let amp = 1, freq = 1, sum = 0, norm = 0
  for (let o = 0; o < octaves; o++) {
    sum += amp * perlin(x * freq, y * freq, seed + o * 17)
    norm += amp
    amp *= 0.5
    freq *= 2
  }
  return sum / norm
}

// Catmull-Rom spline through points, sampled as a polyline
export function spline(points, step = 6, tension = 0.5) {
  const out = []
  const P = i => points[clamp(i, 0, points.length - 1)]
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2)
    const d = Math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    const n = Math.max(2, Math.round(d / step))
    for (let k = 0; k < n; k++) {
      const t = k / n, t2 = t * t, t3 = t2 * t
      const f = j => {
        const m1 = (p2[j] - p0[j]) * tension, m2 = (p3[j] - p1[j]) * tension
        return (2 * t3 - 3 * t2 + 1) * p1[j] + (t3 - 2 * t2 + t) * m1 + (-2 * t3 + 3 * t2) * p2[j] + (t3 - t2) * m2
      }
      out.push([f(0), f(1)])
    }
  }
  out.push(points[points.length - 1].slice())
  return out
}

// Catmull-Rom through points, as an SVG cubic path
export function splinePath(points, tension = 0.5) {
  const P = i => points[clamp(i, 0, points.length - 1)]
  let d = `M${r1(points[0][0])} ${r1(points[0][1])}`
  for (let i = 0; i < points.length - 1; i++) {
    const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2)
    const k = tension / 1.5
    const c1 = [p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k]
    const c2 = [p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k]
    d += `C${r1(c1[0])} ${r1(c1[1])} ${r1(c2[0])} ${r1(c2[1])} ${r1(p2[0])} ${r1(p2[1])}`
  }
  return d
}

export function distToPolyline(x, y, poly) {
  let best = Infinity
  for (let i = 0; i < poly.length - 1; i++) {
    const [ax, ay] = poly[i], [bx, by] = poly[i + 1]
    const dx = bx - ax, dy = by - ay
    const t = clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1), 0, 1)
    const d = Math.hypot(x - ax - t * dx, y - ay - t * dy)
    if (d < best) best = d
  }
  return best
}

// Marching squares. field: Float64Array (nx*ny), node spacing g, origin (x0,y0). Returns polylines [{pts, closed}]
export function contours(field, nx, ny, g, x0, y0, level) {
  const segs = []
  const at = (i, j) => field[j * nx + i]
  const key = (kind, i, j) => (kind * 4000 + i) * 4000 + j // kind 0: horizontal edge from node (i,j) to (i+1,j); 1: vertical edge (i,j)-(i,j+1)
  const pt = (kind, i, j) => {
    if (kind === 0) { const a = at(i, j), b = at(i + 1, j); const t = (level - a) / (b - a); return [x0 + (i + t) * g, y0 + j * g] }
    const a = at(i, j), b = at(i, j + 1); const t = (level - a) / (b - a); return [x0 + i * g, y0 + (j + t) * g]
  }
  for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    const a = at(i, j) > level, b = at(i + 1, j) > level, c = at(i + 1, j + 1) > level, d = at(i, j + 1) > level
    const code = (a ? 8 : 0) | (b ? 4 : 0) | (c ? 2 : 0) | (d ? 1 : 0)
    if (code === 0 || code === 15) continue
    const T = [0, i, j], R = [1, i + 1, j], B = [0, i, j + 1], L = [1, i, j]
    const add = (e1, e2) => segs.push([key(...e1), key(...e2), e1, e2])
    switch (code) {
      case 1: case 14: add(L, B); break
      case 2: case 13: add(B, R); break
      case 3: case 12: add(L, R); break
      case 4: case 11: add(T, R); break
      case 6: case 9: add(T, B); break
      case 7: case 8: add(L, T); break
      case 5: case 10: {
        const centre = (at(i, j) + at(i + 1, j) + at(i + 1, j + 1) + at(i, j + 1)) / 4 > level
        if ((code === 5) === centre) { add(L, T); add(B, R) } else { add(L, B); add(T, R) }
        break
      }
    }
  }
  // link segments
  const byEdge = new Map()
  segs.forEach((s, idx) => { for (const k of [s[0], s[1]]) { if (!byEdge.has(k)) byEdge.set(k, []); byEdge.get(k).push(idx) } })
  const used = new Uint8Array(segs.length)
  const lines = []
  for (let s = 0; s < segs.length; s++) {
    if (used[s]) continue
    used[s] = 1
    const chain = [segs[s][2], segs[s][3]]
    const keys = [segs[s][0], segs[s][1]]
    let closed = false
    for (const dir of [1, 0]) { // extend the tail, then the head
      for (;;) {
        const endKey = dir ? keys[keys.length - 1] : keys[0]
        const next = (byEdge.get(endKey) || []).find(n => !used[n])
        if (next === undefined) break
        used[next] = 1
        const seg = segs[next]
        const other = seg[0] === endKey ? 1 : 0
        if (dir) { keys.push(seg[other]); chain.push(seg[2 + other]) } else { keys.unshift(seg[other]); chain.unshift(seg[2 + other]) }
        if (keys[0] === keys[keys.length - 1]) { closed = true; break }
      }
      if (closed) break
    }
    const pts = chain.map(e => pt(...e))
    if (closed) pts.pop()
    lines.push({ pts, closed })
  }
  return lines
}

// Ramer-Douglas-Peucker
export function simplify(pts, eps) {
  if (pts.length < 3) return pts.slice()
  const keep = new Uint8Array(pts.length)
  keep[0] = keep[pts.length - 1] = 1
  const stack = [[0, pts.length - 1]]
  while (stack.length) {
    const [a, b] = stack.pop()
    const [ax, ay] = pts[a], [bx, by] = pts[b]
    const dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy)
    let worst = -1, wd = eps
    for (let i = a + 1; i < b; i++) {
      // a closed line starts and ends on the same point: measure from that point instead of from a line
      const d = len < 1e-6 ? Math.hypot(pts[i][0] - ax, pts[i][1] - ay) : Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / len
      if (d > wd) { wd = d; worst = i }
    }
    if (worst > 0) { keep[worst] = 1; stack.push([a, worst], [worst, b]) }
  }
  return pts.filter((_, i) => keep[i])
}

// Smooth path through a polyline: its points become quadratic control points, the midpoints lie on the curve.
export function smoothPath(pts, closed) {
  const n = pts.length
  if (n < 2) return ''
  const m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
  const f = p => `${r1(p[0])} ${r1(p[1])}`
  if (closed && n > 2) {
    let d = `M${f(m(pts[n - 1], pts[0]))}`
    for (let i = 0; i < n; i++) d += `Q${f(pts[i])} ${f(m(pts[i], pts[(i + 1) % n]))}`
    return d + 'Z'
  }
  if (n === 2) return `M${f(pts[0])}L${f(pts[1])}`
  let d = `M${f(pts[0])}L${f(m(pts[0], pts[1]))}`
  for (let i = 1; i < n - 1; i++) d += `Q${f(pts[i])} ${f(m(pts[i], pts[i + 1]))}`
  return d + `L${f(pts[n - 1])}`
}

export function polylineLength(pts) {
  let L = 0
  for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])
  return L
}

// The same smoothing as smoothPath, written compactly: control points snapped to a grid of `q` units,
// relative coordinates, one command letter per line. For the long contour paths.
export function compactPath(pts, closed, q = 0.5) {
  const snap = v => Math.round(v / q) * q
  const P = []
  for (const p of pts) { const s = [snap(p[0]), snap(p[1])]; const l = P[P.length - 1]; if (!l || l[0] !== s[0] || l[1] !== s[1]) P.push(s) }
  if (closed && P.length > 1 && P[0][0] === P[P.length - 1][0] && P[0][1] === P[P.length - 1][1]) P.pop()
  const n = P.length
  if (n < 2) return ''
  const num = v => { let s = (Math.round(v * 100) / 100).toString(); if (s.startsWith('0.')) s = s.slice(1); else if (s.startsWith('-0.')) s = '-' + s.slice(2); return s }
  const join = arr => { let o = ''; for (const v of arr) { const t = num(v); o += (o && !t.startsWith('-') ? ' ' : '') + t } return o }
  const m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
  let cur, d
  const rel = []
  const q2 = (c, e) => { rel.push(c[0] - cur[0], c[1] - cur[1], e[0] - cur[0], e[1] - cur[1]); cur = e }
  if (closed && n > 2) {
    cur = m(P[n - 1], P[0]); d = 'M' + join(cur)
    for (let i = 0; i < n; i++) q2(P[i], m(P[i], P[(i + 1) % n]))
    return d + 'q' + join(rel) + 'z'
  }
  if (n === 2) return 'M' + join(P[0]) + 'l' + join([P[1][0] - P[0][0], P[1][1] - P[0][1]])
  cur = P[0]; d = 'M' + join(cur)
  const first = m(P[0], P[1])
  d += 'l' + join([first[0] - cur[0], first[1] - cur[1]]); cur = first
  for (let i = 1; i < n - 1; i++) q2(P[i], m(P[i], P[i + 1]))
  d += 'q' + join(rel)
  return d + 'l' + join([P[n - 1][0] - cur[0], P[n - 1][1] - cur[1]])
}
