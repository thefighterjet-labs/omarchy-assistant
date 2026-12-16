import QtQuick
import qs.Commons
import qs.Commons as Commons

// A drop-down that opens inside the card, not as a popup: the answer panel only takes clicks inside itself, so a list that
// hung below it couldn't be clicked. Click it, type to narrow the list, pick with a click or Enter.
Column {
  id: picker

  property var options: []          // [{value, label}]
  property string value: ""
  property bool enabled: true
  property int shown: 7             // rows visible before the list scrolls
  signal picked(string value)

  readonly property var current: options.find(o => o.value === value) || null
  readonly property var matches: filter.text.trim() === "" ? options
    : options.filter(o => String(o.label).toLowerCase().indexOf(filter.text.trim().toLowerCase()) >= 0)
  property bool open: false
  property int cursor: 0
  readonly property real rowH: Style.space(28)
  spacing: Style.space(4)

  function choose(o) { if (o) picker.picked(o.value); picker.open = false; filter.text = "" }
  onOpenChanged: if (open) { cursor = Math.max(0, matches.findIndex(o => o.value === value)); filter.forceActiveFocus() }

  Rectangle {   // the closed field
    width: picker.width; height: picker.rowH
    radius: Style.space(6)
    color: field.containsMouse && picker.enabled ? Qt.rgba(Commons.Color.accent.r, Commons.Color.accent.g, Commons.Color.accent.b, 0.12) : "transparent"
    border.width: 1
    border.color: picker.open ? Commons.Color.accent : Qt.rgba(Commons.Color.popups.text.r, Commons.Color.popups.text.g, Commons.Color.popups.text.b, 0.25)
    opacity: picker.enabled ? 1 : 0.5
    Text {
      anchors.left: parent.left; anchors.right: caret.left; anchors.leftMargin: Style.space(10); anchors.verticalCenter: parent.verticalCenter
      textFormat: Text.PlainText; elide: Text.ElideRight
      text: picker.current ? picker.current.label : ""
      color: Commons.Color.popups.text; font.family: Style.font.family; font.pixelSize: Style.font.body
    }
    Text {
      id: caret
      anchors.right: parent.right; anchors.rightMargin: Style.space(10); anchors.verticalCenter: parent.verticalCenter
      text: picker.open ? "▴" : "▾"; color: Commons.Color.popups.text; opacity: 0.6; font.pixelSize: Style.font.body
    }
    MouseArea { id: field; anchors.fill: parent; hoverEnabled: true; enabled: picker.enabled; cursorShape: Qt.PointingHandCursor; onClicked: picker.open = !picker.open }
  }

  Rectangle {   // the open list, with a search line on top
    visible: picker.open
    width: picker.width
    height: visible ? search.height + list.height + Style.space(10) : 0
    radius: Style.space(6)
    color: Qt.rgba(0, 0, 0, 0.18)
    border.width: 1; border.color: Commons.Color.accent
    Item {
      id: search
      x: Style.space(10); y: Style.space(4); width: parent.width - Style.space(20); height: picker.rowH
      TextInput {
        id: filter
        anchors.fill: parent; verticalAlignment: TextInput.AlignVCenter
        color: Commons.Color.popups.text; font.family: Style.font.family; font.pixelSize: Style.font.body
        selectionColor: Commons.Color.accent; clip: true
        onTextChanged: picker.cursor = 0
        Keys.onDownPressed: picker.cursor = Math.min(picker.matches.length - 1, picker.cursor + 1)
        Keys.onUpPressed: picker.cursor = Math.max(0, picker.cursor - 1)
        Keys.onReturnPressed: picker.choose(picker.matches[picker.cursor])
        Keys.onEnterPressed: picker.choose(picker.matches[picker.cursor])
        Keys.onEscapePressed: event => { picker.open = false; filter.text = ""; event.accepted = true }
      }
      Text {
        visible: filter.text === ""; anchors.verticalCenter: parent.verticalCenter
        text: "󰍉  type to find"; color: Commons.Color.popups.text; opacity: 0.45; font.family: Style.font.family; font.pixelSize: Style.font.body
      }
    }
    ListView {
      id: list
      x: Style.space(4); y: search.y + search.height + Style.space(2); width: parent.width - Style.space(8)
      height: Math.min(picker.matches.length, picker.shown) * picker.rowH
      clip: true; model: picker.matches; currentIndex: picker.cursor
      boundsBehavior: Flickable.StopAtBounds
      onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)
      delegate: Rectangle {
        required property var modelData
        required property int index
        width: list.width; height: picker.rowH; radius: Style.space(4)
        color: index === picker.cursor ? Qt.rgba(Commons.Color.accent.r, Commons.Color.accent.g, Commons.Color.accent.b, 0.35) : "transparent"
        Text {
          anchors.left: parent.left; anchors.leftMargin: Style.space(8); anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
          textFormat: Text.PlainText; elide: Text.ElideRight
          text: (modelData.value === picker.value ? "✓ " : "   ") + modelData.label
          color: Commons.Color.popups.text; font.family: Style.font.family; font.pixelSize: Style.font.body
        }
        MouseArea { anchors.fill: parent; hoverEnabled: true; onEntered: picker.cursor = index; onClicked: picker.choose(modelData) }
      }
    }
  }
}
