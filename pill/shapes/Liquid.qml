import QtQuick
import qs.Commons
import ".."

// Liquid: the pill, a neck and the panel as one outline, so the answer melts down out of the pill (DropShape).
// Its shape is its motion, so it moves itself and the Motion setting doesn't apply. With the bar at the side or bottom
// there is no neck: the panel fades in where it rests. See Template.qml for what a shape is given and gives back.
Item {
  id: shape

  // ---- set by the panel
  property bool open: false
  property rect pill: Qt.rect(0, 0, 0, 0)
  property rect panel: Qt.rect(0, 0, 0, 0)
  property bool joined: true
  property string barPosition: "top"
  property bool speaking: false
  property real beat: 0
  property color fill: "black"
  property color stroke: "transparent"
  property real strokeWidth: 1
  property real radius: 18

  // ---- read by the panel
  readonly property bool ownsMotion: true
  property real progress: open ? 1 : 0
  Behavior on progress {
    id: flowing
    NumberAnimation { duration: Style.duration(flowing.targetValue > 0 ? 560 : 340) }   // linear: the shape eases each part itself
  }
  readonly property real contentOpacity: Math.max(0, (progress - 0.88) / 0.12)   // the words come once the panel has its size
  readonly property real contentShift: 0
  readonly property bool drawsFace: joined   // the pill fills with the panel's colour, so its face is drawn again on top

  DropShape {
    anchors.fill: parent
    visible: shape.joined
    flow: shape.progress
    pill: shape.pill
    panel: shape.panel
    radius: shape.radius
    breath: shape.speaking ? Math.sin(shape.beat) : 0
    fill: shape.fill
    stroke: shape.stroke
    strokeWidth: shape.strokeWidth
    opacity: Math.min(1, shape.progress * 12)   // the pill fills with the panel's colour before anything drops
  }

  G2Surface {
    visible: !shape.joined
    x: shape.panel.x; y: shape.panel.y; width: shape.panel.width; height: shape.panel.height
    radius: shape.radius
    fill: shape.fill
    stroke: shape.stroke
    strokeWidth: shape.strokeWidth
    opacity: shape.progress
  }
}
