import QtQuick
import QtQuick.Shapes

// The pill, the neck and the panel as one outline, so they look like one liquid. `flow` takes it from just the pill (0)
// through a drop that swells out under the pill and sinks, to the full panel hanging from it (1).
// The neck is always centred under the pill; the panel is wherever `panel` says, and the neck lands on that part of its edge.
Shape {
  id: root

  property real flow: 0
  property rect pill: Qt.rect(0, 0, 0, 0)
  property rect panel: Qt.rect(0, 0, 0, 0)
  property real radius: 18            // of the panel's corners
  property real breath: 0             // -1 to 1: the neck swells and thins a little while speaking
  property color fill: "transparent"
  property color stroke: "transparent"
  property real strokeWidth: 2

  // Where the panel is right now, for what lies on top of it.
  readonly property var body: shapeAt(flow)

  preferredRendererType: Shape.CurveRenderer

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)) }
  function mix(a, b, t) { return a + (b - a) * t }
  function easeOut(t) { return 1 - Math.pow(1 - t, 3) }
  function easeBoth(t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2 }

  function shapeAt(f) {
    const sink = easeBoth(clamp(f / 0.5, 0, 1))           // the drop forms and goes down
    const spread = easeBoth(clamp((f - 0.34) / 0.66, 0, 1)) // and becomes the panel
    const px = pill.x + pill.width / 2, bottom = pill.y + pill.height
    const gap = panel.y - bottom
    const size = gap * 0.8 * sink
    const ax = mix(px, clamp(px, panel.x + 44, panel.x + panel.width - 44), spread)  // where the neck lands
    return {
      sink: sink, spread: spread, px: px, ax: ax, bottom: bottom, size: size,
      left: mix(px - size / 2, panel.x, spread), right: mix(px + size / 2, panel.x + panel.width, spread),
      top: bottom + gap * sink, height: mix(size, panel.height, spread)
    }
  }

  // Four cubic curves that together are the one given: so a teardrop's side and a panel's shoulder have the same number of points.
  function split(q, cuts) {
    const out = []
    let from = 0
    for (const cut of cuts.concat([1])) {
      const t = (cut - from) / (1 - from), at = (a, b) => [mix(a[0], b[0], t), mix(a[1], b[1], t)]
      const a = at(q[0], q[1]), b = at(q[1], q[2]), c = at(q[2], q[3]), d = at(a, b), e = at(b, c), g = at(d, e)
      out.push(a, d, g)
      q = [g, e, c, q[3]]
      from = cut
    }
    return out
  }

  // One side from the pill's underside to the bottom edge. side is 1 for the right, -1 for the left.
  function flank(b, side, edge) {
    const tall = b.top - b.bottom, low = b.top + b.height
    const round = 1 - easeBoth(clamp(b.spread * 2.2, 0, 1))                     // 1: a drop, 0: the panel
    const brow = Math.min(pill.width / 2 - pill.height / 2, 26) * b.sink        // how far it spreads under the pill
    const waist = Math.max(0, mix(b.size / 2 * mix(0.95, 0.2, b.sink), 4.5 + 1.2 * breath, b.spread))
    const wx = (b.px + b.ax) / 2, wy = b.bottom + tall * mix(0.62, 0.48, b.spread)
    const X = v => b.ax + side * v, W = [wx + side * waist, wy]
    const room = Math.max(0, side * (edge - b.ax))
    const foot = Math.min(34, room * 0.5), l = Math.min(1.55 * radius, room - foot, b.height / 2)
    const c1 = 0.69 * l, c2 = 0.378 * l, m = c2 / 2
    // the panel: along its top edge and round a G2 corner
    const flat = [X(room - l), b.top], land = [X(foot), b.top]
    const shoulder = [[W[0], b.top - tall * 0.12], [X(foot * 0.36), b.top], land,
                      land, flat, flat,
                      [X(room - c1), b.top], [X(room - c2), b.top], [X(room - m), b.top + m],
                      [X(room), b.top + c2], [X(room), b.top + c1], [X(room), b.top + l]]
    // the drop: from the neck straight into its side
    const belly = b.top + b.height * 0.5
    const tear = split([W, [W[0], wy + (belly - wy) * 0.5], [X(room), belly - b.height * 0.62], [X(room), belly]], [0.4, 0.6, 0.8])
    const upper = shoulder.map((q, n) => [mix(q[0], tear[n][0], round), mix(q[1], tear[n][1], round)])
    // below: G2 for the panel, a circle for the drop
    const bl = Math.min(1.55 * radius, room, b.height / 2)
    const both = (g, c) => mix(g, c, round) * bl
    const under = [[X(room), low - bl],
                   [X(room), low - both(0.69, 0.735)], [X(room - both(0, 0.105)), low - both(0.378, 0.48)], [X(room - both(0.189, 0.293)), low - both(0.189, 0.293)],
                   [X(room - both(0.378, 0.48)), low - both(0, 0.105)], [X(room - both(0.69, 0.735)), low], [X(room - bl), low]]
    return { start: [b.px + side * brow, b.bottom],
             points: [[b.px + side * brow * 0.4, b.bottom], [W[0], b.bottom + (wy - b.bottom) * 0.3], W].concat(upper),
             under: under }
  }

  function outline(b) {
    const n = q => q[0].toFixed(2) + " " + q[1].toFixed(2)
    const curves = list => { let out = ""; for (let i = 0; i < list.length; i += 3) out += "C" + n(list[i]) + " " + n(list[i + 1]) + " " + n(list[i + 2]); return out }
    const back = (first, list) => { const all = [first].concat(list).reverse(); return curves(all.slice(1)) }
    const p = pill, x0 = p.x, x1 = p.x + p.width, r = p.height / 2, k = 0.5523 * r
    const R = flank(b, 1, b.right), F = flank(b, -1, b.left)
    return "M" + n([x0 + r, p.y]) + "L" + n([x1 - r, p.y])
      + curves([[x1 - r + k, p.y], [x1, p.y + r - k], [x1, p.y + r], [x1, p.y + r + k], [x1 - r + k, b.bottom], [x1 - r, b.bottom]])
      + "L" + n(R.start) + curves(R.points) + "L" + n(R.under[0]) + curves(R.under.slice(1))
      + "L" + n(F.under[6]) + back(F.under[0], F.under.slice(1)) + "L" + n(F.points[F.points.length - 1]) + back(F.start, F.points)
      + "L" + n([x0 + r, b.bottom])
      + curves([[x0 + r - k, b.bottom], [x0, p.y + r + k], [x0, p.y + r], [x0, p.y + r - k], [x0 + r - k, p.y], [x0 + r, p.y]]) + "Z"
  }

  ShapePath {
    fillColor: root.fill
    strokeColor: root.stroke
    strokeWidth: root.strokeWidth
    joinStyle: ShapePath.RoundJoin
    PathSvg { path: root.pill.width > 0 ? root.outline(root.body) : "" }
  }
}
