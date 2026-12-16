import QtQuick
import QtQuick.Shapes

// Notch: the bar itself grows down into the panel, as a phone's island or a laptop's notch does. It is the bar's own
// colour and meets the bar with curved shoulders, so the two read as one. Best with the Slide motion, which brings it out
// from under the bar. With the bar elsewhere it is a plain card in the bar's colour.
// See Template.qml for what a shape is given and gives back.
Item {
  id: shape

  property rect panel: Qt.rect(0, 0, 0, 0)
  property real barEdge: 0
  property bool joined: true
  property bool speaking: false
  property real beat: 0
  property color barFill: "black"
  property color accent: "white"
  property real radius: 18

  readonly property real yTop: joined ? barEdge - 1 : panel.y   // a pixel into the bar, so no seam shows
  readonly property real xLeft: panel.x
  readonly property real xRight: panel.x + panel.width
  readonly property real yBottom: panel.y + panel.height
  readonly property real shoulder: joined ? radius * 0.8 : 0
  readonly property real corner: Math.min(radius * 1.4, (yBottom - yTop) / 2)

  Shape {
    anchors.fill: parent
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
      fillColor: shape.barFill
      strokeColor: "transparent"
      startX: shape.xLeft - shape.shoulder; startY: shape.yTop
      // the left shoulder curves down out of the bar
      PathArc { x: shape.xLeft; y: shape.yTop + shape.shoulder; radiusX: shape.shoulder; radiusY: shape.shoulder; direction: PathArc.Clockwise }
      PathLine { x: shape.xLeft; y: shape.yBottom - shape.corner }
      PathArc { x: shape.xLeft + shape.corner; y: shape.yBottom; radiusX: shape.corner; radiusY: shape.corner; direction: PathArc.Counterclockwise }
      PathLine { x: shape.xRight - shape.corner; y: shape.yBottom }
      PathArc { x: shape.xRight; y: shape.yBottom - shape.corner; radiusX: shape.corner; radiusY: shape.corner; direction: PathArc.Counterclockwise }
      PathLine { x: shape.xRight; y: shape.yTop + shape.shoulder }
      PathArc { x: shape.xRight + shape.shoulder; y: shape.yTop; radiusX: shape.shoulder; radiusY: shape.shoulder; direction: PathArc.Clockwise }
      PathLine { x: shape.xLeft - shape.shoulder; y: shape.yTop }
    }
  }

  // While it talks, a thin line of the theme's accent breathes along the bottom edge.
  Rectangle {
    visible: shape.speaking
    x: shape.xLeft + shape.corner; y: shape.yBottom - height - 3
    width: shape.xRight - shape.xLeft - 2 * shape.corner; height: 2
    radius: 1
    color: shape.accent
    opacity: 0.35 + 0.45 * Math.abs(Math.sin(shape.beat))
  }
}
