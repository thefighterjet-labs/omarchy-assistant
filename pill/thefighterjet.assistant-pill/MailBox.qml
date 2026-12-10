import QtQuick
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Emails under the pill: a list, or one of them. Strangers write these, so nothing of their HTML gets here: only text, and how it should look. No pictures, no links to click.
// Up and Down move or scroll, Enter opens, Esc goes back and then closes.
Item {
  id: box

  property var mails: []
  property int current: -1            // the open one, -1 for the list
  property int cursor: 0
  property bool speaking: false
  property real maxHeight: Style.space(520)
  property var words: key => key      // the widget's translations
  signal act(string what, string id)
  signal closed()

  readonly property var mail: current >= 0 && current < mails.length ? mails[current] : null
  readonly property color ink: Commons.Color.popups.text
  implicitHeight: mail ? one.implicitHeight : list.height

  function show(i) {
    current = i
    if (i >= 0) cursor = i
    scroll.contentY = 0
    act("seen", mail ? mail.id : "")
  }
  function back() { if (mail && mails.length > 1) show(-1); else closed() }
  function move(by) {
    if (mail) scroll.contentY = Math.max(0, Math.min(scroll.contentHeight - scroll.height, scroll.contentY + by * Style.space(60)))
    else { cursor = Math.max(0, Math.min(mails.length - 1, cursor + by)); list.positionViewAtIndex(cursor, ListView.Contain) }
  }

  // [[text, look]] to the few tags Text knows. Escaping first means nothing a sender wrote can become a tag.
  function styled(runs) {
    const tags = { b: "b", i: "i", u: "u", s: "s" }
    return runs.map(r => {
      let t = String(r[0]).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/ {2,}/g, m => "&nbsp;".repeat(m.length))
      for (const k in tags) if (r[1].indexOf(k) >= 0) t = "<" + tags[k] + ">" + t + "</" + tags[k] + ">"
      return r[1].indexOf("a") >= 0 ? "<u><font color=\"" + link + "\">" + t + "</font></u>" : t
    }).join("")
  }
  readonly property string link: String(Qt.tint(Commons.Color.popups.border, Qt.alpha(ink, 0.45)))   // the theme's accent, nearer to the text so it stays readable

  Keys.onEscapePressed: back()
  Keys.onUpPressed: move(-1)
  Keys.onDownPressed: move(1)
  Keys.onReturnPressed: if (!mail) show(cursor)
  Keys.onEnterPressed: if (!mail) show(cursor)

  component Line: Text {
    textFormat: Text.PlainText
    color: box.ink
    font.family: Style.font.family
    font.pixelSize: Style.font.body
    elide: Text.ElideRight
  }

  ListView {
    id: list
    visible: !box.mail
    width: parent.width
    height: Math.min(contentHeight, box.maxHeight)
    clip: true
    spacing: Style.space(4)
    boundsBehavior: Flickable.StopAtBounds
    model: box.mails
    delegate: Rectangle {
      id: row
      required property var modelData
      required property int index
      width: list.width
      height: name.implicitHeight + about.implicitHeight + Style.space(24)
      radius: Style.space(12)
      color: Qt.alpha(box.ink, box.cursor === index ? 0.09 : 0)
      Rectangle {
        visible: row.modelData.unread
        anchors { left: parent.left; leftMargin: Style.space(10); verticalCenter: name.verticalCenter }
        width: Style.space(7); height: width; radius: width / 2
        color: Commons.Color.popups.border
      }
      Line {
        id: name
        anchors { left: parent.left; leftMargin: Style.space(28); right: when.left; rightMargin: Style.space(10); top: parent.top; topMargin: Style.space(9) }
        text: row.modelData.name
        font.bold: row.modelData.unread
      }
      Line {
        id: when
        anchors { right: parent.right; rightMargin: Style.space(12); verticalCenter: name.verticalCenter }
        text: row.modelData.when
        opacity: 0.6
      }
      Line {
        id: about
        anchors { left: name.left; right: when.right; top: name.bottom; topMargin: Style.space(6) }
        text: row.modelData.subject + (row.modelData.begins ? "  ·  " + row.modelData.begins : "")
        maximumLineCount: 1
        opacity: 0.75
      }
      MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onPositionChanged: box.cursor = row.index
        onClicked: box.show(row.index)
      }
    }
  }

  Column {
    id: one
    visible: box.mail !== null
    width: parent.width
    spacing: Style.space(10)

    Item {
      width: parent.width
      height: date.implicitHeight
      Line {
        visible: box.mails.length > 1
        anchors.left: parent.left
        text: (Commons.I18n.rightToLeft ? "󰁔  " : "󰁍  ") + box.words("back")
        opacity: backArea.containsMouse ? 1 : 0.7
        MouseArea { id: backArea; anchors { fill: parent; margins: -Style.space(6) } hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: box.show(-1) }
      }
      Line { id: date; anchors.right: parent.right; text: box.mail ? box.mail.when : ""; opacity: 0.6 }
    }
    Line {
      width: parent.width
      wrapMode: Text.Wrap
      maximumLineCount: 3
      text: box.mail ? box.mail.subject : ""
      font.bold: true
      font.pixelSize: Style.font.subtitle
    }
    Line { width: parent.width; text: box.mail ? box.mail.name + (box.mail.address ? "  ·  " + box.mail.address : "") : ""; opacity: 0.7 }
    Rectangle { width: parent.width; height: 1; color: box.ink; opacity: 0.15 }
    Flickable {
      id: scroll
      width: parent.width
      height: Math.min(contentHeight, box.maxHeight - Style.space(170) - (box.mail ? Math.min(5, box.mail.files.length) * Style.space(18) : 0))
      contentHeight: body.implicitHeight
      clip: true
      boundsBehavior: Flickable.StopAtBounds
      Column {
        id: body
        width: scroll.width - Style.space(10)
        Line { visible: !box.mail || box.mail.blocks.length === 0; text: box.words("empty"); opacity: 0.7 }
        Repeater {
          model: box.mail ? box.mail.blocks : []
          delegate: Item {
            id: block
            required property var modelData
            readonly property string kind: modelData.kind
            readonly property bool marker: kind === "picture" || kind === "note"
            readonly property real above: modelData.gap * Style.space(12) + (kind === "head" && modelData.gap ? Style.space(4) : 0)
            readonly property real inset: modelData.indent * Style.space(18)
            width: body.width
            height: above + (kind === "line" ? 1 : words.implicitHeight + (kind === "picture" ? Style.space(12) : Style.space(3)))
            Rectangle { visible: block.kind === "line"; y: block.above; width: parent.width; height: 1; color: box.ink; opacity: 0.15 }
            Rectangle {
              visible: block.kind === "picture"
              x: words.x - Style.space(8); y: block.above
              width: words.width + Style.space(16); height: words.implicitHeight + Style.space(8)
              radius: Style.space(6); color: Qt.alpha(box.ink, 0.07)
            }
            Line { visible: text.length > 0; x: block.inset - implicitWidth - Style.space(6); y: block.above; text: block.modelData.mark }
            Text {
              id: words
              visible: block.kind !== "line"
              x: block.kind === "picture" ? (block.modelData.centre ? (parent.width - width) / 2 : Style.space(8)) : block.inset
              y: block.above + (block.kind === "picture" ? Style.space(4) : 0)
              width: block.kind === "picture" ? Math.min(implicitWidth, parent.width - Style.space(16)) : parent.width - x
              wrapMode: Text.Wrap
              horizontalAlignment: block.modelData.centre ? Text.AlignHCenter : Text.AlignLeft
              lineHeight: 1.25
              textFormat: Text.StyledText   // only the tags that styled() adds: the mail's own text is escaped there
              text: (block.kind === "picture" ? "󰋩  " : "") + box.styled(block.modelData.runs)
              color: box.ink
              opacity: block.marker ? 0.7 : 1
              font.family: Style.font.family
              font.pixelSize: block.kind === "head" ? Style.font.subtitle : Style.font.body
              font.bold: block.kind === "head"
              font.italic: block.kind === "note"
            }
          }
        }
      }
      Rectangle {   // how far down the mail you are
        visible: scroll.contentHeight > scroll.height
        x: scroll.width - width
        y: scroll.contentY + scroll.visibleArea.yPosition * scroll.height
        width: Style.space(3); height: scroll.visibleArea.heightRatio * scroll.height; radius: width / 2
        color: box.ink; opacity: 0.3
      }
    }
    Column {
      visible: box.mail !== null && box.mail.files.length > 0
      width: parent.width
      spacing: Style.space(3)
      Repeater {
        model: box.mail ? box.mail.files.slice(0, 4) : []
        Line { required property string modelData; width: parent.width; text: "󰁦  " + modelData; opacity: 0.75 }
      }
      Line { visible: box.mail !== null && box.mail.files.length > 4; text: "󰁦  +" + (box.mail ? box.mail.files.length - 4 : 0); opacity: 0.75 }
    }
    Row {
      spacing: Style.space(8)
      Button { text: box.words(box.speaking ? "stop" : "read"); foreground: box.ink; bordered: true; onClicked: box.act(box.speaking ? "stop" : "read", box.mail.id) }
      Button { text: box.words("gmail"); foreground: box.ink; bordered: true; onClicked: { box.act("gmail", box.mail.id); box.closed() } }
    }
  }
}
