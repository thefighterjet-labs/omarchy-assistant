import QtQuick
import qs.Commons
import ".."

// Slide: a plain card that slides down out from under the bar, as a drawer does. It is cut off at the bar's edge,
// so it seems to come from behind it. With the bar elsewhere it slides a short way and fades.
Item {
  id: skin

  // ---- set by the panel (see Template.qml)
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
    id: sliding
    NumberAnimation { duration: Style.duration(sliding.targetValue > 0 ? 300 : 200); easing.type: sliding.targetValue > 0 ? Easing.OutCubic : Easing.InCubic }
  }
  readonly property real edge: joined ? pill.y + pill.height : 0   // where the card comes out
  readonly property real travel: joined ? panel.y + panel.height - edge : Style.space(24)
  readonly property real contentOpacity: Math.max(0, (progress - 0.6) / 0.4)   // the words come once the card is nearly out
  readonly property real contentShift: -travel * (1 - progress)
  readonly property bool drawsFace: false

  Item {
    x: 0; y: skin.edge; width: skin.width; height: Math.max(0, skin.height - skin.edge)
    clip: true
    G2Surface {
      x: skin.panel.x; y: skin.panel.y - skin.edge + skin.contentShift; width: skin.panel.width; height: skin.panel.height
      radius: skin.radius
      fill: skin.fill
      stroke: skin.stroke
      strokeWidth: skin.strokeWidth
      opacity: skin.joined ? 1 : skin.progress
    }
  }
}
