import QtQuick
import qs.Commons

// What the pill shows: the moving mark and the word beside it.
Row {
  id: face

  required property var pill          // the bar widget
  property string fontFamily: ""
  property real fontSize: 12
  property bool labelled: true
  property color ink: pill.tint       // in the bar, the bar's own colour; on the drop, one that shows on the panel

  spacing: Style.space(8)

  Item {
    width: Style.space(18)
    height: Style.space(16)
    anchors.verticalCenter: parent.verticalCenter

    Text {
      visible: !face.pill.wave && !face.pill.dots
      anchors.centerIn: parent
      textFormat: Text.PlainText
      text: face.pill.glyphs[face.pill.phase] || ""
      color: face.ink
      opacity: face.pill.phase === "confirm" ? 0.7 + 0.3 * Math.cos(2 * Math.PI * face.pill.beat) : 1
      font.family: face.fontFamily
      font.pixelSize: face.fontSize
    }

    Row {
      visible: face.pill.wave
      anchors.centerIn: parent
      spacing: Style.space(2)
      Repeater {
        model: 4
        Rectangle {
          required property int index
          anchors.verticalCenter: parent.verticalCenter
          width: Style.space(3)
          height: Style.space(4) + Style.space(10) * Math.abs(Math.sin(Math.PI * (face.pill.beat * (1 + index % 2) + index * 0.3)))
          radius: width / 2
          color: face.ink
        }
      }
    }

    Row {
      visible: face.pill.dots
      anchors.centerIn: parent
      spacing: Style.space(3)
      Repeater {
        model: 3
        Rectangle {
          required property int index
          width: Style.space(4)
          height: width
          radius: width / 2
          color: face.ink
          opacity: 0.3 + 0.7 * Math.pow(Math.cos(Math.PI * (face.pill.beat - index * 0.22)), 2)
        }
      }
    }
  }

  Text {
    visible: face.labelled
    anchors.verticalCenter: parent.verticalCenter
    textFormat: Text.PlainText
    text: face.pill.question ? face.pill.clip(face.pill.action, 40) : face.pill.label
    color: face.ink
    font.family: face.fontFamily
    font.pixelSize: face.fontSize
  }
}
