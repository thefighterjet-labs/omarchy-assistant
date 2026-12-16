import QtQuick
import QtQuick.Effects
import QtQuick.Shapes
import qs.Commons
import ".."

// Glow: a card with a soft light around it, and a thin light along the edges of the screen while the panel is up, as some
// phone assistants do. The light blends the theme's accent, urgent and warning colours, turns slowly, and grows stronger
// while the assistant talks. See Template.qml for what a shape is given and gives back.
Item {
  id: shape

  property rect panel: Qt.rect(0, 0, 0, 0)
  property real shown: 0
  property bool speaking: false
  property real beat: 0
  property color fill: "black"
  property color accent: "white"
  property color urgent: "red"
  property color warning: "yellow"
  property real radius: 18

  readonly property real lively: speaking ? 0.75 + 0.25 * Math.abs(Math.sin(beat)) : 0.75
  property real turn: 0
  NumberAnimation on turn {
    running: shape.shown > 0 && Style.duration(1) > 0
    from: 0; to: 360; duration: 7000; loops: Animation.Infinite
  }

  component Colours: ConicalGradient {
    angle: shape.turn
    GradientStop { position: 0.0; color: shape.accent }
    GradientStop { position: 0.33; color: shape.urgent }
    GradientStop { position: 0.66; color: shape.warning }
    GradientStop { position: 1.0; color: shape.accent }
  }

  // the light around the card: a slightly larger card in the light's colours, blurred, under the real one
  readonly property real spread: Style.space(14)
  Item {
    id: halo
    visible: false
    layer.enabled: true
    x: shape.panel.x - shape.spread; y: shape.panel.y - shape.spread
    width: shape.panel.width + 2 * shape.spread; height: shape.panel.height + 2 * shape.spread
    Shape {
      anchors.fill: parent
      ShapePath {
        strokeColor: "transparent"
        fillGradient: Colours { centerX: halo.width / 2; centerY: halo.height / 2 }
        PathRectangle { x: 0; y: 0; width: halo.width; height: halo.height; radius: shape.radius + shape.spread }
      }
    }
  }
  MultiEffect {
    source: halo
    x: halo.x; y: halo.y; width: halo.width; height: halo.height
    autoPaddingEnabled: true
    blurEnabled: true; blur: 0.8; blurMax: 32
    opacity: shape.lively
  }

  G2Surface {
    x: shape.panel.x; y: shape.panel.y; width: shape.panel.width; height: shape.panel.height
    radius: shape.radius
    fill: shape.fill
    stroke: Qt.rgba(shape.accent.r, shape.accent.g, shape.accent.b, 0.6)
    strokeWidth: 1
  }

  // The light along the screen's edges: drawn by the panel around everything, so it doesn't move with the card.
  property Component ambient: Item {
    opacity: shape.shown * shape.lively
    Item {
      id: rim
      anchors.fill: parent
      visible: false
      layer.enabled: true
      Shape {
        anchors.fill: parent
        ShapePath {
          strokeColor: "transparent"
          fillRule: ShapePath.OddEvenFill
          fillGradient: Colours { centerX: rim.width / 2; centerY: rim.height / 2 }
          PathRectangle { x: 0; y: 0; width: rim.width; height: rim.height }
          PathRectangle { x: Style.space(7); y: Style.space(7); width: rim.width - Style.space(14); height: rim.height - Style.space(14); radius: Style.space(12) }
        }
      }
    }
    MultiEffect {
      source: rim
      anchors.fill: rim
      blurEnabled: true; blur: 0.5; blurMax: 24
    }
  }
}
