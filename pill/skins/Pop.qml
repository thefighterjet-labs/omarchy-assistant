import QtQuick
import qs.Commons
import ".."

// Pop: the card grows out of the pill with a small bounce, and shrinks back into it.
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
    id: popping
    NumberAnimation { duration: Style.duration(popping.targetValue > 0 ? 360 : 180); easing.type: popping.targetValue > 0 ? Easing.OutBack : Easing.InCubic; easing.overshoot: 1.4 }
  }
  readonly property real contentOpacity: Math.max(0, Math.min(1, (progress - 0.85) / 0.15))
  readonly property real contentShift: 0
  readonly property bool drawsFace: false

  G2Surface {
    x: skin.panel.x; y: skin.panel.y; width: skin.panel.width; height: skin.panel.height
    radius: skin.radius
    fill: skin.fill
    stroke: skin.stroke
    strokeWidth: skin.strokeWidth
    opacity: Math.max(0, Math.min(1, skin.progress * 3))
    transform: Scale {
      // from the middle of the pill, or the panel's own middle when the bar isn't above it
      origin.x: skin.joined ? skin.pill.x + skin.pill.width / 2 - skin.panel.x : skin.panel.width / 2
      origin.y: skin.joined ? skin.pill.y - skin.panel.y : skin.panel.height / 2
      xScale: 0.2 + 0.8 * skin.progress
      yScale: 0.2 + 0.8 * skin.progress
    }
  }
}
