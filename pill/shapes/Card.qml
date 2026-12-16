import QtQuick
import ".."

// Card: a plain card with smooth (continuous-curvature) corners and the theme's border.
// See Template.qml for what a shape is given and gives back.
Item {
  id: shape

  property rect panel: Qt.rect(0, 0, 0, 0)
  property color fill: "black"
  property color stroke: "transparent"
  property real strokeWidth: 1
  property real radius: 18

  G2Surface {
    x: shape.panel.x; y: shape.panel.y; width: shape.panel.width; height: shape.panel.height
    radius: shape.radius
    fill: shape.fill
    stroke: shape.stroke
    strokeWidth: shape.strokeWidth
  }
}
