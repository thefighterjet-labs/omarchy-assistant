import QtQuick
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// The assistant's settings, under the pill. Everything is read and changed through bin/asst-settings, which checks
// every value; this only passes fixed words and names it was given by that same command, as arguments, never to a shell.
Item {
  id: card

  required property string folder         // the assistant's folder, for bin/asst-settings and the terminal jobs
  property var words: key => key          // the widget's translations
  signal closed()

  property var info: null                 // what `bin/asst-settings show` printed
  property string status: ""
  property bool busy: change.running
  property int voiceAt: 0                 // the voice being looked at; saved only with Use
  property string tab: "voice"            // which part of the settings is open
  property real pitchAt: 0                // the pitch being tried, in semitones; saved only with Use
  readonly property real pitchMax: info ? info.pitchMax : 4
  readonly property color ink: Commons.Color.popups.text
  readonly property var voices: info ? info.voices : []
  readonly property var groups: ["screen", "computer", "everyday", "accounts", "you", "agents"]
  readonly property var looking: voices.length ? voices[Math.max(0, Math.min(voiceAt, voices.length - 1))] : null

  implicitHeight: column.implicitHeight
  focus: true
  Keys.onEscapePressed: card.closed()

  function refresh() { show.running = true }
  function at(t) { return !!info && tab === t }
  function flag(id) { const f = info ? info.features.find(x => x.id === id) : null; return !f || f.on }
  function run(args) {
    if (change.running) return
    status = ""
    change.command = [folder + "/bin/asst-settings"].concat(args)
    change.running = true
  }
  function terminal(script) {   // a fixed script of this folder, in Omarchy's floating terminal
    term.command = ["omarchy-launch-floating-terminal-with-presentation", "'" + (folder + "/bin/" + script).replace(/'/g, "'\\''") + "'"]
    term.running = true
  }
  function clip(s, n) { s = String(s || ""); return s.length > n ? s.slice(0, n - 1) + "…" : s }

  Process {
    id: show
    command: [card.folder + "/bin/asst-settings", "show"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        try {
          const d = JSON.parse(text)
          card.info = d
          const i = d.voices.findIndex(v => v.value === d.voice)
          card.voiceAt = i >= 0 ? i : 0
          card.pitchAt = d.pitch || 0
        } catch (e) { card.status = card.words("settingsUnreadable") }
      }
    }
  }
  Process {
    id: change
    stdout: SplitParser {
      onRead: line => { try { const d = JSON.parse(line); if (d.say) card.status = card.clip(d.say, 200) } catch (e) {} }
    }
    onExited: card.refresh()
  }
  Process { id: term }

  component Heading: Text {
    textFormat: Text.PlainText
    color: card.ink
    opacity: 0.7
    font.family: Style.font.family
    font.pixelSize: Style.font.caption
    font.bold: true
  }
  component Line: Text {
    textFormat: Text.PlainText
    color: card.ink
    font.family: Style.font.family
    font.pixelSize: Style.font.body
    elide: Text.ElideRight
  }

  Column {
    id: column
    width: parent.width
    spacing: Style.space(10)

    Text {
      textFormat: Text.PlainText
      text: card.words("settings")
      color: card.ink
      font.family: Style.font.family
      font.pixelSize: Style.font.subtitle
      font.bold: true
    }

    Line { visible: !card.info; text: card.words("loading"); opacity: 0.7 }

    ButtonGroup {
      visible: !!card.info
      options: [{ value: "voice", label: card.words("tabVoice") }, { value: "model", label: card.words("tabModel") },
                { value: "features", label: card.words("tabFeatures") }, { value: "connections", label: card.words("tabConnections") }]
      value: card.tab
      onChanged: v => card.tab = v
    }

    // ---- the model
    Heading { visible: card.at("model"); text: card.words("model") }
    Line { visible: card.at("model") && card.info.modelsProblem !== ""; text: card.info ? card.info.modelsProblem : "" }
    Repeater {
      model: card.at("model") ? card.info.models : []
      delegate: Item {
        required property var modelData
        width: column.width
        height: Math.max(pick.implicitHeight, Style.space(30))
        Button {
          id: pick
          anchors.left: parent.left
          anchors.right: parent.right
          leftAlign: true
          bordered: true
          selected: modelData.inUse
          enabled: !card.busy && !modelData.inUse
          text: card.clip(modelData.name, 40) + "  ·  " + (modelData.inUse ? card.words("inUse")
                : modelData.installed ? card.words("use") : card.words("download").arg(Commons.I18n.formatNumber(modelData.size_gb, 1)))
          tooltipText: card.clip(modelData.note, 160)
          onClicked: card.run(modelData.installed ? ["set", "model", modelData.base] : ["pull", modelData.base])
        }
      }
    }

    // ---- the voice
    Heading { visible: card.at("voice"); text: card.words("voice") }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(6)
      Button { text: "‹"; bordered: true; enabled: !card.busy; onClicked: card.voiceAt = (card.voiceAt + card.voices.length - 1) % card.voices.length }
      Line {
        width: Style.space(190)
        height: parent.height
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
        text: card.looking ? card.looking.label : ""
      }
      Button { text: "›"; bordered: true; enabled: !card.busy; onClicked: card.voiceAt = (card.voiceAt + 1) % card.voices.length }
      Button { text: card.words("hear"); bordered: true; enabled: !card.busy && !!card.looking; onClicked: card.run(["hear", card.looking.value, String(card.pitchAt)]) }
      Button {
        readonly property bool same: !!card.looking && !!card.info && card.looking.value === card.info.voice && card.pitchAt === card.info.pitch
        text: same ? card.words("inUse") : card.words("use")
        bordered: true
        enabled: !card.busy && !!card.looking && !same
        onClicked: card.run(["use-voice", card.looking.value, String(card.pitchAt)])
      }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(6)
      Line { width: Style.space(60); height: parent.height; verticalAlignment: Text.AlignVCenter; text: card.words("pitch") }
      Button { text: "−"; bordered: true; enabled: !card.busy && card.pitchAt > -card.pitchMax; onClicked: card.pitchAt -= 1 }
      Line {
        width: Style.space(110)
        height: parent.height
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: Text.AlignHCenter
        text: card.pitchAt === 0 ? card.words("pitchNormal") : card.words(card.pitchAt > 0 ? "pitchUp" : "pitchDown").arg(Math.abs(card.pitchAt))
      }
      Button { text: "+"; bordered: true; enabled: !card.busy && card.pitchAt < card.pitchMax; onClicked: card.pitchAt += 1 }
      Button { text: card.words("reset"); bordered: true; enabled: !card.busy && card.pitchAt !== 0; onClicked: card.pitchAt = 0 }
    }

    // ---- features: one switch each, by group
    Line { visible: card.at("features"); width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7; text: card.words("featuresNote") }
    Repeater {
      model: card.at("features") ? card.groups : []
      delegate: Column {
        required property string modelData
        width: column.width
        spacing: Style.space(4)
        Heading { text: card.words("group" + modelData.charAt(0).toUpperCase() + modelData.slice(1)) }
        Grid {
          columns: 2
          columnSpacing: Style.space(16)
          rowSpacing: Style.space(2)
          Repeater {
            model: card.info.features.filter(f => f.group === modelData)
            delegate: Item {
              required property var modelData
              width: (column.width - Style.space(16)) / 2
              height: Math.max(flag.implicitHeight, Style.space(28))
              Line {
                anchors.left: parent.left
                anchors.right: flag.left
                anchors.verticalCenter: parent.verticalCenter
                text: modelData.label
                opacity: modelData.on ? 1 : 0.6
              }
              ToggleSwitch {
                id: flag
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                checked: modelData.on
                busy: card.busy
                onToggled: card.run(["set", "feature", modelData.id, checked ? "off" : "on"])
              }
            }
          }
        }
      }
    }
    Item {
      visible: card.at("features") && card.flag("agents")
      width: column.width
      height: news.implicitHeight
      Line {
        anchors.left: parent.left
        anchors.right: news.left
        anchors.verticalCenter: parent.verticalCenter
        text: card.words("news")
      }
      ToggleSwitch {
        id: news
        anchors.right: parent.right
        checked: !!card.info && card.info.news
        busy: card.busy
        onToggled: card.run(["set", "news", checked ? "off" : "on"])
      }
    }
    Line { visible: card.at("features") && card.flag("research"); text: card.words("researchBy") }
    ButtonGroup {
      visible: card.at("features") && card.flag("research")
      enabled: !card.busy
      options: card.info ? card.info.agents.map(a => ({ value: a.value, label: a.label, tooltip: a.found ? "" : card.words("notInstalled") })) : []
      value: card.info ? card.info.research : ""
      onChanged: v => card.run(["set", "research", v])
    }

    // ---- connections, read only
    Heading { visible: card.at("connections"); text: card.words("connections") }
    Repeater {
      model: card.at("connections") ? [{ name: "Google Calendar", on: card.info.calendar, script: "connect-calendar" },
                          { name: "Gmail", on: card.info.gmail, script: "connect-gmail" }] : []
      delegate: Item {
        required property var modelData
        width: column.width
        height: Math.max(link.implicitHeight, Style.space(30))
        Line {
          anchors.left: parent.left
          anchors.right: link.left
          anchors.verticalCenter: parent.verticalCenter
          text: modelData.name + "  ·  " + (modelData.on ? card.words("connected") : card.words("notConnected"))
        }
        Button {
          id: link
          anchors.right: parent.right
          bordered: true
          text: modelData.on ? card.words("reconnect") : card.words("connect")
          onClicked: card.terminal(modelData.script)
        }
      }
    }

    Row {
      visible: card.at("connections")
      spacing: Style.space(8)
      Button { text: card.words("check"); bordered: true; onClicked: card.terminal("doctor") }
    }

    Line {
      visible: text.length > 0
      width: column.width
      wrapMode: Text.Wrap
      elide: Text.ElideNone
      text: card.status
      opacity: 0.8
    }
  }
}
