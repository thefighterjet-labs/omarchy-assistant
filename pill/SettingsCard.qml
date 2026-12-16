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
  signal preview()                         // Look > Preview: the pill shows a made-up answer with the chosen look

  property var info: null                 // what `bin/asst-settings show` printed
  property string status: ""
  property bool busy: change.running
  property int voiceAt: 0                 // the voice being looked at; saved only with Use
  property string tab: "voice"            // which part of the settings is open
  property string group: "screen"         // which group of features the Features tab shows
  property real pitchAt: 0                // the pitch being tried, in semitones; saved only with Use
  property real speedAt: 1                // and so on: none of these is saved before Use
  property int blendAt: -1                // a second voice mixed in, or -1 for none
  property real mixAt: 0.3
  property int langAt: 0
  readonly property real pitchMax: info ? info.pitchMax : 4
  readonly property color ink: Commons.Color.popups.text
  readonly property var voices: info ? info.voices : []
  readonly property var groups: ["screen", "computer", "everyday", "accounts", "you", "agents"]
  readonly property real speedMin: info ? info.speedMin : 0.7
  readonly property real speedMax: info ? info.speedMax : 1.5
  readonly property var languages: info ? info.languages : []
  readonly property var language: languages.length ? languages[Math.max(0, Math.min(langAt, languages.length - 1))] : null
  readonly property var blendWith: blendAt >= 0 && blendAt < voices.length ? voices[blendAt] : null
  // What Use saves and Hear plays, as the words bin/asst-settings takes.
  readonly property var tuning: [String(pitchAt), String(speedAt), blendWith ? blendWith.value : "-", blendWith ? String(mixAt) : "0", language ? language.value : "en-us"]
  readonly property bool unchanged: !!info && !!looking && looking.value === info.voice && pitchAt === info.pitch && speedAt === info.speed
                                    && (blendWith ? blendWith.value : "") === info.blend && (blendWith ? mixAt : 0) === info.blendMix && !!language && language.value === info.language
  function tenth(v) { return Math.round(v * 10) / 10 }
  function pickLanguage(v) {   // the voice follows, to one of that language, unless it already is one
    langAt = Math.max(0, languages.findIndex(l => l.value === v))
    if (looking && looking.lang === language.value) return
    const i = voices.findIndex(x => x.lang === language.value)
    if (i >= 0) voiceAt = i
  }
  function stepLanguage(by) {
    langAt = (langAt + by + languages.length) % languages.length
    if (looking && looking.lang === language.value) return
    const i = voices.findIndex(v => v.lang === language.value)
    if (i >= 0) voiceAt = i
  }
  readonly property var shapes: info ? info.shapes : []
  readonly property var shapeNow: info ? shapes.find(k => k.value === info.shape) || null : null
  function stepLook(what, list, by) {   // used at once: the card itself is drawn with it
    if (!list.length) return
    const i = Math.max(0, list.findIndex(k => k.value === info[what]))
    run(["set", what, list[(i + by + list.length) % list.length].value])
  }
  readonly property var looking: voices.length ? voices[Math.max(0, Math.min(voiceAt, voices.length - 1))] : null

  implicitHeight: layout.implicitHeight
  focus: true
  Keys.onEscapePressed: card.closed()

  function refresh() { show.running = true }
  function at(t) { return !!info && tab === t }
  onTabChanged: scroller.contentY = 0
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
          card.speedAt = d.speed || 1
          card.blendAt = d.blend ? d.voices.findIndex(v => v.value === d.blend) : -1
          card.mixAt = d.blend ? d.blendMix : 0.3
          card.langAt = Math.max(0, d.languages.findIndex(l => l.value === d.language))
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

  component RowLabel: Line { width: Style.space(80); height: parent.height; verticalAlignment: Text.AlignVCenter }
  component Middle: Line { height: parent.height; verticalAlignment: Text.AlignVCenter; horizontalAlignment: Text.AlignHCenter }
  component Step: Button { bordered: true }

  // Layout B: the sections down the left, the open one on the right.
  readonly property var sections: [
    { value: "voice", icon: "󰕾", label: words("tabVoice") }, { value: "model", icon: "󰧑", label: words("tabModel") },
    { value: "features", icon: "󰒓", label: words("tabFeatures") }, { value: "speaking", icon: "󰍡", label: words("tabSpeaking") },
    { value: "look", icon: "󰏘", label: words("tabLook") },
    { value: "connections", icon: "󰌘", label: words("tabConnections") }]
  readonly property color line: Qt.rgba(ink.r, ink.g, ink.b, 0.18)

  Row {
    id: layout
    width: parent.width
    spacing: Style.space(16)

    Column {
      id: nav
      width: Style.space(150)
      spacing: Style.space(3)
      Text {
        bottomPadding: Style.space(8)
        textFormat: Text.PlainText
        text: card.words("settingsShort")
        color: card.ink
        font.family: Style.font.family
        font.pixelSize: Style.font.subtitle
        font.bold: true
      }
      Repeater {
        model: card.info ? card.sections : []
        delegate: Rectangle {
          required property var modelData
          width: nav.width; height: Style.space(30); radius: Style.space(6)
          color: card.tab === modelData.value ? Qt.rgba(Commons.Color.accent.r, Commons.Color.accent.g, Commons.Color.accent.b, 0.35)
                 : hover.containsMouse ? Qt.rgba(Commons.Color.accent.r, Commons.Color.accent.g, Commons.Color.accent.b, 0.12) : "transparent"
          Row {
            anchors.verticalCenter: parent.verticalCenter; x: Style.space(10); spacing: Style.space(10)
            Text { text: modelData.icon; color: card.ink; opacity: card.tab === modelData.value ? 1 : 0.6; font.family: Style.font.family; font.pixelSize: Style.font.body }
            Text { textFormat: Text.PlainText; text: modelData.label; color: card.ink; font.family: Style.font.family; font.pixelSize: Style.font.body; font.bold: card.tab === modelData.value }
          }
          MouseArea { id: hover; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: card.tab = modelData.value }
        }
      }
    }

    Rectangle { width: 1; height: Math.max(nav.height, side.height); color: card.line }

    Column {
      id: side
      width: layout.width - nav.width - 1 - 2 * layout.spacing
      spacing: Style.space(10)
      Flickable {   // a long page (features) scrolls; the status line below stays in view
        id: scroller
        width: side.width
        height: Math.min(column.implicitHeight, Style.space(560))
        contentWidth: width; contentHeight: column.implicitHeight
        clip: true; boundsBehavior: Flickable.StopAtBounds; interactive: contentHeight > height
    Column {
      id: column
      width: side.width
      spacing: Style.space(10)

      Line { visible: !card.info; text: card.words("loading"); opacity: 0.7 }
      Text {
        visible: !!card.info
        textFormat: Text.PlainText
        text: (card.sections.find(x => x.value === card.tab) || { label: "" }).label
        color: card.ink
        font.family: Style.font.family
        font.pixelSize: Style.font.subtitle
        font.bold: true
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

    // any other Ollama model, by name: bin/asst-settings checks the name, downloads it and uses it only if it can hear and use tools
    Row {
      visible: card.at("model")
      spacing: Style.space(6)
      TextField {
        id: otherModel
        width: column.width - getOther.width - Style.space(6)
        placeholderText: card.words("otherModel")
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        onAccepted: if (text.trim()) card.run(["pull", text.trim()])
      }
      Button { id: getOther; text: card.words("getModel"); bordered: true; enabled: !card.busy && otherModel.text.trim().length > 0; onClicked: card.run(["pull", otherModel.text.trim()]) }
    }

    // ---- who words answers that need no tool (asst/brain.py)
    Heading { visible: card.at("model"); text: card.words("brain") }
    ButtonGroup {
      visible: card.at("model")
      enabled: !card.busy
      options: card.info ? card.info.brains.map(b => ({ value: b.value, label: b.label, tooltip: b.found ? "" : card.words("brainMissing") })) : []
      value: card.info ? card.info.brain : ""
      onChanged: v => card.run(["set", "brain", v])
    }
    ButtonGroup {
      visible: card.at("model") && card.info.brain === "claude"
      enabled: !card.busy
      options: card.info ? card.info.brainModels.map(m => ({ value: m, label: m.charAt(0).toUpperCase() + m.slice(1) })) : []
      value: card.info ? card.info.brainModel : ""
      onChanged: v => card.run(["set", "brain-model", v])
    }
    Item {
      visible: card.at("model") && card.info.brain !== "local"
      width: column.width
      height: screenFlag.implicitHeight
      Line { anchors.left: parent.left; anchors.right: screenFlag.left; anchors.verticalCenter: parent.verticalCenter; text: card.words("screenCloud") }
      ToggleSwitch {
        id: screenFlag
        anchors.right: parent.right
        checked: !!card.info && card.info.screenCloud
        busy: card.busy
        onToggled: card.run(["set", "screen-cloud", checked ? "off" : "on"])
      }
    }
    Line {
      visible: card.at("model")
      width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7
      text: card.info && card.info.brain !== "local" ? card.words("brainNote") : card.words("brainLocalNote")
    }

    // ---- the look: a shape draws the panels under the pill, in the theme's colours
    Heading { visible: card.at("look"); text: card.words("look") }
    Row {
      visible: card.at("look") && card.shapes.length > 0
      spacing: Style.space(6)
      RowLabel { text: card.words("shape"); height: Style.space(28) }
      Picker {
        width: column.width - Style.space(86); enabled: !card.busy
        options: card.shapes.map(k => ({ value: k.value, label: k.label + (k.own ? " " + card.words("lookOwn") : "") })); value: card.info ? card.info.shape : ""
        onPicked: v => card.run(["set", "shape", v])
      }
    }
    Line {
      visible: card.at("look")
      width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7
      text: card.shapeNow ? card.words("shapeAbout_" + (card.shapeNow.own ? "own" : card.shapeNow.value)) : ""
    }
    Row {
      visible: card.at("look")
      spacing: Style.space(6)
      Button { text: card.words("lookPreview"); bordered: true; enabled: !card.busy; onClicked: card.preview() }
      Button { text: card.words("lookMake"); bordered: true; enabled: !card.busy; onClicked: card.run(["new-shape"]) }
    }
    Line {
      visible: card.at("look")
      width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7
      text: card.words("lookNote").arg(card.info ? card.info.shapeDir : "")
    }

    // ---- the voice: everything here is tried with Hear it and saved together with Use

    Heading { visible: card.at("voice"); text: card.words("voice") }
    Row {
      visible: card.at("voice") && card.languages.length > 0
      spacing: Style.space(6)
      RowLabel { text: card.words("language"); height: Style.space(28) }
      Picker {
        width: column.width - Style.space(86); enabled: !card.busy
        options: card.languages; value: card.language ? card.language.value : ""
        onPicked: v => card.pickLanguage(v)
      }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(6)
      RowLabel { text: card.words("voiceName"); height: Style.space(28) }
      Picker {
        width: column.width - Style.space(86); enabled: !card.busy
        options: card.voices; value: card.looking ? card.looking.value : ""
        onPicked: v => card.voiceAt = Math.max(0, card.voices.findIndex(x => x.value === v))
      }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(10)
      height: Style.space(28)
      RowLabel { text: card.words("pitch") }
      PanelSlider {
        anchors.verticalCenter: parent.verticalCenter
        width: column.width - Style.space(200); height: Style.space(24)
        minimum: -card.pitchMax; maximum: card.pitchMax; step: 0.5; value: card.pitchAt
        enabled: !card.busy
        trackColor: Qt.rgba(card.ink.r, card.ink.g, card.ink.b, 0.18); fillColor: Commons.Color.accent; knobColor: card.ink
        onMoved: v => card.pitchAt = Math.round(v * 2) / 2
      }
      Middle { width: Style.space(100); horizontalAlignment: Text.AlignRight; opacity: 0.8
        text: card.pitchAt === 0 ? card.words("pitchNormal") : card.words(card.pitchAt > 0 ? "pitchUp" : "pitchDown").arg(Math.abs(card.pitchAt)) }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(10)
      height: Style.space(28)
      RowLabel { text: card.words("speed") }
      PanelSlider {
        anchors.verticalCenter: parent.verticalCenter
        width: column.width - Style.space(200); height: Style.space(24)
        minimum: card.speedMin; maximum: card.speedMax; step: 0.1; value: card.speedAt
        enabled: !card.busy
        trackColor: Qt.rgba(card.ink.r, card.ink.g, card.ink.b, 0.18); fillColor: Commons.Color.accent; knobColor: card.ink
        onMoved: v => card.speedAt = card.tenth(v)
      }
      Middle { width: Style.space(100); horizontalAlignment: Text.AlignRight; opacity: 0.8
        text: card.speedAt === 1 ? card.words("pitchNormal") : card.words("times").arg(Commons.I18n.formatNumber(card.speedAt, 1)) }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(6)
      RowLabel { text: card.words("blend"); height: Style.space(28) }
      Picker {
        width: column.width - Style.space(86); enabled: !card.busy
        options: [{ value: "-", label: card.words("blendNone") }].concat(card.voices); value: card.blendWith ? card.blendWith.value : "-"
        onPicked: v => card.blendAt = v === "-" ? -1 : card.voices.findIndex(x => x.value === v)
      }
    }
    Row {
      visible: card.at("voice") && !!card.blendWith
      spacing: Style.space(10)
      height: Style.space(28)
      RowLabel { text: card.words("blendMix") }
      PanelSlider {
        anchors.verticalCenter: parent.verticalCenter
        width: column.width - Style.space(200); height: Style.space(24)
        minimum: 0.1; maximum: 0.9; step: 0.1; value: card.mixAt
        enabled: !card.busy
        trackColor: Qt.rgba(card.ink.r, card.ink.g, card.ink.b, 0.18); fillColor: Commons.Color.accent; knobColor: card.ink
        onMoved: v => card.mixAt = card.tenth(v)
      }
      Middle { width: Style.space(100); horizontalAlignment: Text.AlignRight; opacity: 0.8; text: Math.round(card.mixAt * 100) + "%" }
    }
    Row {
      visible: card.at("voice") && card.voices.length > 0
      spacing: Style.space(6)
      Button { text: card.words("hear"); bordered: true; enabled: !card.busy && !!card.looking; onClicked: card.run(["hear", card.looking.value].concat(card.tuning)) }
      Button {
        text: card.unchanged ? card.words("inUse") : card.words("use")
        bordered: true
        enabled: !card.busy && !!card.looking && !card.unchanged
        onClicked: card.run(["use-voice", card.looking.value].concat(card.tuning))
      }
      Button {
        text: card.words("reset")
        bordered: true
        enabled: !card.busy && (card.pitchAt !== 0 || card.speedAt !== 1 || card.blendAt >= 0)
        onClicked: { card.pitchAt = 0; card.speedAt = 1; card.blendAt = -1 }
      }
    }

    Item {
      visible: card.at("voice")
      width: column.width
      height: teluguFlag.implicitHeight
      Line { anchors.left: parent.left; anchors.right: teluguFlag.left; anchors.verticalCenter: parent.verticalCenter; text: card.words("telugu") }
      ToggleSwitch {
        id: teluguFlag
        anchors.right: parent.right
        checked: !!card.info && card.info.telugu
        busy: card.busy
        onToggled: card.run(["set", "telugu", checked ? "off" : "on"])
      }
    }
    Line {
      visible: card.at("voice") && card.info.telugu && !card.info.teluguVoice
      width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7
      text: card.words("teluguVoiceMissing")
    }

    // ---- features: one switch each, by group
    Line { visible: card.at("features"); width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7; text: card.words("featuresNote") }
    ButtonGroup {
      visible: card.at("features")
      options: card.groups.map(g => ({ value: g, label: card.words("group" + g.charAt(0).toUpperCase() + g.slice(1)) }))
      value: card.group
      onChanged: v => card.group = v
    }
    Repeater {
      model: card.at("features") ? [card.group] : []
      delegate: Column {
        required property string modelData
        width: column.width
        spacing: Style.space(4)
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
    Line { visible: card.at("features") && card.group === "agents" && card.flag("research"); text: card.words("researchBy") }
    ButtonGroup {
      visible: card.at("features") && card.group === "agents" && card.flag("research")
      enabled: !card.busy
      options: card.info ? card.info.agents.map(a => ({ value: a.value, label: a.label, tooltip: a.found ? "" : card.words("notInstalled") })) : []
      value: card.info ? card.info.research : ""
      onChanged: v => card.run(["set", "research", v])
    }

    // ---- speaking up on its own (asst/attention.py): saved at once, no restart
    Item {
      visible: card.at("speaking")
      width: column.width
      height: speakUp.implicitHeight
      Line { anchors.left: parent.left; anchors.right: speakUp.left; anchors.verticalCenter: parent.verticalCenter; text: card.words("speakUp") }
      ToggleSwitch {
        id: speakUp
        anchors.right: parent.right
        checked: !!card.info && card.info.speakUp
        busy: card.busy
        onToggled: card.run(["set", "speak-up", checked ? "off" : "on"])
      }
    }
    Line { visible: card.at("speaking") && card.info.speakUp; width: column.width; wrapMode: Text.Wrap; elide: Text.ElideNone; opacity: 0.7; text: card.words("speakUpNote") }
    Row {
      visible: card.at("speaking") && card.info.speakUp
      spacing: Style.space(6)
      RowLabel { width: Style.space(120); text: card.words("perHour") }
      Step { text: "−"; enabled: !card.busy && !!card.info && card.info.perHour > 0; onClicked: card.run(["set", "per-hour", String(card.info.perHour - 1)]) }
      Middle { width: Style.space(50); text: card.info ? String(card.info.perHour) : "" }
      Step { text: "+"; enabled: !card.busy && !!card.info && card.info.perHour < 20; onClicked: card.run(["set", "per-hour", String(card.info.perHour + 1)]) }
    }
    Item {
      visible: card.at("speaking") && card.flag("agents") && card.info.speakUp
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

    }
      }
    Line {
      visible: text.length > 0
      width: side.width
      wrapMode: Text.Wrap
      elide: Text.ElideNone
      text: card.status
      opacity: 0.8
    }
    }
  }
}
