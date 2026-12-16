import QtQuick
import qs.Commons
import ".."

// Liquid: the pill, a neck and the panel as one outline, so the answer melts down out of the pill (DropShape).
// With the bar at the side or bottom there is no neck: the panel fades in where it rests.
// Every skin takes the same inputs and gives the same outputs: see Template.qml.
Item {
  id: skin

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
  property var borderSpec: null

  // ---- read by the panel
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
    visible: skin.joined
    flow: skin.progress
    pill: skin.pill
    panel: skin.panel
    radius: skin.radius
    breath: skin.speaking ? Math.sin(skin.beat) : 0
    fill: skin.fill
    stroke: skin.stroke
    strokeWidth: skin.strokeWidth
    opacity: Math.min(1, skin.progress * 12)   // the pill fills with the panel's colour before anything drops
  }

  G2Surface {
    visible: !skin.joined
    x: skin.panel.x; y: skin.panel.y; width: skin.panel.width; height: skin.panel.height
    radius: skin.radius
    fill: skin.fill
    stroke: skin.stroke
    strokeWidth: skin.strokeWidth
    opacity: skin.progress
  }
}
