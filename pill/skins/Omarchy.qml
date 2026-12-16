import QtQuick
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Omarchy: drawn the way the shell draws its own popups (Ui/PopupCard.qml): the same surface, border, corners
// and motion. It grows out of the bar from just under full size as it fades in, and goes in two thirds of the time.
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
    id: showing
    NumberAnimation { duration: Style.duration(showing.targetValue > 0 ? 180 : 120); easing.type: Easing.Bezier; easing.bezierCurve: Style.easeOut }
  }
  readonly property real contentOpacity: progress
  readonly property real contentShift: 0
  readonly property bool drawsFace: false

  BorderSurface {
    x: skin.panel.x; y: skin.panel.y; width: skin.panel.width; height: skin.panel.height
    color: skin.fill
    borderSpec: skin.borderSpec || Border.none()
    radius: Style.cornerRadius
    opacity: skin.progress
    scale: 0.97 + 0.03 * skin.progress
    transformOrigin: skin.barPosition === "bottom" ? Item.Bottom : skin.barPosition === "left" ? Item.Left
                     : skin.barPosition === "right" ? Item.Right : Item.Top
  }
}
