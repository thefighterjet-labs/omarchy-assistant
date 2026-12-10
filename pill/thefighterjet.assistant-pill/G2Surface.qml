import QtQuick
import QtQuick.Shapes

// A filled, outlined box whose corners have continuous curvature (G2): the curve starts at zero where it leaves the
// straight edge and is tightest on the diagonal, where a plain rounded corner jumps straight from flat to round.
// Each corner is two mirrored cubic curves. The first three points of a curve lie on the edge (zero curvature there),
// and the mirror makes both curves meet with the same direction and curvature.
Shape {
  id: root

  property color fill: "transparent"
  property color stroke: "transparent"
  property real strokeWidth: 0
  property real radius: 16

  readonly property real i: strokeWidth / 2                                 // the outline is drawn inside the box
  readonly property real r: Math.min(radius, (Math.min(width, height) / 2 - i) / 1.55)
  readonly property real l: 1.55 * r                                        // where the corner starts on the edge
  readonly property real a: 1.07 * r
  readonly property real b: 0.586 * r                                       // the middle lies where a circle of radius r has it
  readonly property real w: width - i
  readonly property real h: height - i

  preferredRendererType: Shape.CurveRenderer                                // smooth edges without multisampling

  ShapePath {
    fillColor: root.fill
    strokeColor: root.strokeWidth > 0 ? root.stroke : "transparent"
    strokeWidth: root.strokeWidth
    startX: root.i + root.l; startY: root.i

    PathLine { x: root.w - root.l; y: root.i }
    PathCubic { control1X: root.w - root.a; control1Y: root.i; control2X: root.w - root.b; control2Y: root.i; x: root.w - root.b / 2; y: root.i + root.b / 2 }
    PathCubic { control1X: root.w; control1Y: root.i + root.b; control2X: root.w; control2Y: root.i + root.a; x: root.w; y: root.i + root.l }
    PathLine { x: root.w; y: root.h - root.l }
    PathCubic { control1X: root.w; control1Y: root.h - root.a; control2X: root.w; control2Y: root.h - root.b; x: root.w - root.b / 2; y: root.h - root.b / 2 }
    PathCubic { control1X: root.w - root.b; control1Y: root.h; control2X: root.w - root.a; control2Y: root.h; x: root.w - root.l; y: root.h }
    PathLine { x: root.i + root.l; y: root.h }
    PathCubic { control1X: root.i + root.a; control1Y: root.h; control2X: root.i + root.b; control2Y: root.h; x: root.i + root.b / 2; y: root.h - root.b / 2 }
    PathCubic { control1X: root.i; control1Y: root.h - root.b; control2X: root.i; control2Y: root.h - root.a; x: root.i; y: root.h - root.l }
    PathLine { x: root.i; y: root.i + root.l }
    PathCubic { control1X: root.i; control1Y: root.i + root.a; control2X: root.i; control2Y: root.i + root.b; x: root.i + root.b / 2; y: root.i + root.b / 2 }
    PathCubic { control1X: root.i + root.b; control1Y: root.i; control2X: root.i + root.a; control2Y: root.i; x: root.i + root.l; y: root.i }
  }
}
