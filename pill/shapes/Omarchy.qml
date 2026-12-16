import QtQuick
import qs.Commons
import qs.Ui

// Omarchy: drawn the way the shell draws its own popups (Ui/PopupCard.qml): the same surface, border and corners.
// With the Fade motion it also comes and goes as they do. See Template.qml for what a shape is given and gives back.
Item {
  id: shape

  property rect panel: Qt.rect(0, 0, 0, 0)
  property color fill: "black"
  property var borderSpec: null

  BorderSurface {
    x: shape.panel.x; y: shape.panel.y; width: shape.panel.width; height: shape.panel.height
    color: shape.fill
    borderSpec: shape.borderSpec || Border.none()
    radius: Style.cornerRadius
  }
}
