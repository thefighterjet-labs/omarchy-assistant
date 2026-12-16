import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import qs.Ui

// Reads the assistant's state file and shows it. Never runs anything built
// from file content: the only commands are the fixed ones below.
BarWidget {
  id: root
  moduleName: "thefighterjet.assistant"
  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  readonly property string home: Quickshell.env("HOME") || ""
  readonly property string runDir: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/omarchy-assistant"
  // The assistant's own folder: this file is in its pill/ folder, wherever it was installed.
  function own(p) { return decodeURIComponent(Qt.resolvedUrl("../" + p).toString().replace(/^file:\/\//, "")) }
  readonly property string ctl: own("bin/asst-ctl")
  readonly property string folder: own("").replace(/\/$/, "")

  // How the panels under the pill are drawn and move: the shape and motion chosen under Settings > Look (asst/settings.py),
  // or one of the user's own shapes in ~/.config/omarchy-assistant/shapes/. Only a plain name is taken, so nothing outside
  // that folder is loaded.
  property string shapeName: "liquid"
  property string motionName: "fade"
  readonly property var builtInShapes: ({ liquid: "Liquid", omarchy: "Omarchy", card: "Card", notch: "Notch", glow: "Glow" })
  readonly property string ownShapes: home + "/.config/omarchy-assistant/shapes/"
  readonly property url shapeUrl: builtInShapes[shapeName] ? Qt.resolvedUrl("shapes/" + builtInShapes[shapeName] + ".qml")
    : "file://" + ownShapes + encodeURIComponent(shapeName) + ".qml?v=" + shapeEdits
  property int shapeEdits: 0   // a saved change to the user's own shape loads it again (a new address skips the engine's cache)
  function useLook(d) {
    shapeName = typeof d.shape === "string" && /^[A-Za-z0-9][A-Za-z0-9 _-]{0,40}$/.test(d.shape) ? d.shape : "liquid"
    motionName = ["fade", "slide", "pop"].indexOf(d.motion) >= 0 ? d.motion : "fade"
  }
  FileView {
    path: root.home + "/.config/omarchy-assistant/settings.json"
    watchChanges: true
    printErrors: false
    onLoaded: { try { root.useLook(JSON.parse(text())) } catch (e) { root.useLook({}) } }
    onLoadFailed: root.useLook({})
    onFileChanged: reload()
  }
  FileView {
    path: root.builtInShapes[root.shapeName] ? "" : root.ownShapes + root.shapeName + ".qml"
    watchChanges: true
    printErrors: false
    onFileChanged: shapeSaved.restart()
  }
  Timer { id: shapeSaved; interval: 400; onTriggered: root.shapeEdits++ }   // an editor's save comes in parts: load it once it is whole
  Connections {   // the settings file is replaced, not written in place, so take the card's fresh reading too
    target: settingsCard
    function onInfoChanged() { if (settingsCard.info) root.useLook(settingsCard.info) }
  }

  // Right-click: the settings card. An answer, a question or the emails take its place.
  property bool settingsOpen: false
  function toggleSettings() {
    if (settingsOpen) { settingsOpen = false; return }
    if (popupOpen) return                  // a question stays until Allow or Deny
    if (boxToken) closeBox()
    typing = false
    settingsOpen = true
    settingsCard.refresh()
  }

  // Right after `omarchy plugin add` only the pill is here. A click runs bin/install in a terminal: it asks first,
  // since it downloads the model and adds a service and a key. Nothing is set up without that click.
  property bool setUp: true
  readonly property string unit: home + "/.config/systemd/user/omarchy-assistant.service"
  Process {
    id: checkSetUp
    command: ["test", "-f", root.unit]
    running: true
    onExited: function(code) { root.setUp = code === 0 }
  }
  Timer { interval: 3000; repeat: true; running: !root.setUp; onTriggered: checkSetUp.running = true }
  Process { id: setup }
  function runSetup() {
    setup.command = ["omarchy-launch-floating-terminal-with-presentation", "'" + own("bin/install").replace(/'/g, "'\\''") + "'"]
    setup.running = true
  }

  property string phase: "idle"      // not "state": every Item already has one
  property string detail: ""
  property var question: null        // {token, action, detail}: only from the approval socket, never from the state file
  readonly property string action: question ? clip(question.action, 600) : ""
  property bool typing: false        // the text box is open
  property string boxToken: ""       // emails are on show; they come over the approval socket, never through a file
  readonly property bool boxOpen: boxToken !== "" && !popupOpen && !typing
  function boxAct(what, id) { if (boxToken) { approvals.write(JSON.stringify({ box: boxToken, act: what, id: id }) + "\n"); approvals.flush() } }
  function closeBox() { boxAct("closed", ""); boxToken = "" }
  readonly property bool canType: (phase === "idle" || phase === "working" || phase === "error") && !send.running
  readonly property bool popupOpen: question !== null || phase === "error" || detail.length > 0 && phase === "speaking" || previewing
  // Settings > Look > Preview: a made-up answer, to see the look, for a few seconds or until a click. Nothing is asked.
  property bool previewing: false
  Timer { id: previewEnd; interval: 6000; onTriggered: root.previewing = false }
  function previewLook() { settingsOpen = false; previewing = true; previewEnd.restart() }

  // What the panel says. Kept while it flows back into the pill, when the question or answer itself is already gone.
  property var shown: ({ text: "", more: "", asks: false })
  function hold() {
    if (popupOpen && previewing && question === null && phase !== "error" && phase !== "speaking") { shown = { text: strings.t("lookPreviewText"), more: "", asks: false }; return }
    if (popupOpen) shown = { text: question ? clip(question.action, 600) : detail,   // not `action`: that may still be the old one at this moment
                               more: question ? clip(question.detail, 240) : "", asks: question !== null }
  }
  onPopupOpenChanged: { hold(); if (popupOpen) { closeBox(); settingsOpen = false } }   // an answer or question takes the place of the emails and settings
  onQuestionChanged: hold()
  onDetailChanged: hold()

  onPhaseChanged: if (phase !== "idle" && phase !== "working") typing = false   // a question or answer needs the card

  readonly property bool busy: phase !== "idle"
  readonly property bool urgent: phase === "listening" || phase === "confirm" || phase === "error"
  readonly property bool wave: phase === "listening" || phase === "speaking"
  readonly property bool dots: phase === "starting" || phase === "thinking" || phase === "working"
  readonly property color foreground: bar ? bar.barForeground : Commons.Color.foreground
  readonly property color tint: urgent ? (bar ? bar.urgent : Commons.Color.urgent) : foreground

  // The bar's text goes dark or light with the wallpaper, but the drop has the panel's background. On it, use the panel's
  // own text colour, and the warning colour only where it can be read.
  readonly property color dropInk: urgent && contrast(tint, Commons.Color.popups.background) >= 3 ? tint : Commons.Color.popups.text
  function contrast(a, b) {
    const lin = v => v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4)
    const lum = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b)
    const x = lum(a), y = lum(b)
    return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05)
  }

  function close() {
    typing = false
    if (phase === "error") phase = "idle"
    if (phase !== "confirm") detail = ""
  }
  // One open panel per bar, as Omarchy's own do it: opening the calendar closes this, and the other way round. Only a question stays.
  readonly property bool anyOpen: typing || boxOpen || popupOpen
  onAnyOpenChanged: {
    if (!bar || typeof bar.requestPopout !== "function") return
    if (anyOpen) bar.requestPopout(root)
    else bar.releasePopout(root)
  }
  function closeForPopoutSwitch() {
    if (question !== null) return
    if (boxToken) closeBox()
    close()
  }

  // Esc closes an answer; the voice goes on. The answer never takes the keyboard, so Hyprland hands over this one key while it is
  // there, and the app in front doesn't get it. Never for a question. Hyprland takes the key back itself after two minutes.
  readonly property bool wantEsc: popupOpen && question === null
  onWantEscChanged: escKey.sync()
  Component.onCompleted: escKey.sync()
  GlobalShortcut { appid: "assistant"; name: "close"; description: "Close the assistant's answer"; onPressed: if (root.wantEsc) root.close() }
  Process {
    id: escKey
    property var given: null
    readonly property string drop: "if asst_esc then pcall(function() asst_esc:remove() end); asst_esc = nil end; "
    readonly property string take: drop + "asst_esc_n = (asst_esc_n or 0) + 1; local n = asst_esc_n; asst_esc = hl.bind('Escape', hl.dsp.global('assistant:close'), { description = 'Assistant: close the answer' }); "
      + "hl.timer(function() if asst_esc and asst_esc_n == n then pcall(function() asst_esc:remove() end); asst_esc = nil end end, { timeout = 120000, type = 'oneshot' })"
    function sync() {   // one at a time, so a quick open and close can't arrive the wrong way round
      if (running || given === root.wantEsc) return
      given = root.wantEsc
      command = ["hyprctl", "eval", given ? take : drop]
      running = true
    }
    onExited: sync()
  }

  function toggleTyping() {
    settingsOpen = false
    if (boxToken) closeBox()
    else if (typing) close()
    else if (canType) { close(); typing = true }
  }
  function submit() {
    const words = input.text.trim()
    if (!words || !canType) return
    send.command = [ctl, "text", words]   // an argument list: typed text never reaches a shell
    send.running = true
    input.clear()
    typing = false
  }

  readonly property string label: !setUp ? strings.t("setup") : boxOpen && phase === "idle" ? strings.tn("mails", mailBox.mails.length).arg(Commons.I18n.formatNumber(mailBox.mails.length)) : strings.t(phase)

  function clip(s, n) { s = String(s || ""); return s.length > n ? s.slice(0, n - 1) + "…" : s }

  function parse(txt) {
    try {
      const d = JSON.parse(txt)
      const ok = ["idle", "starting", "listening", "thinking", "speaking", "confirm", "error", "working"]
      phase = ok.indexOf(d.state) >= 0 ? d.state : "idle"
      detail = clip(d.text, 1200)
      approvals.connected = true   // the assistant writes this file when it starts and before it asks
    } catch (e) { phase = "idle"; detail = "" }
  }

  readonly property var glyphs: ({ idle: boxOpen ? "󰇮" : "󰍬", confirm: "󰀦", error: "󰅚" })

  Translations { id: strings; directory: Qt.resolvedUrl("i18n") }

  // A reboot empties the runtime folder and the bar starts before the assistant. FileView never
  // notices a file whose folder was missing when it started watching, so make the folder first.
  Process {
    id: makeDir
    property bool done: false
    command: ["mkdir", "-p", root.runDir]
    running: true
    onExited: done = true
  }

  FileView {
    path: makeDir.done ? root.runDir + "/state.json" : ""
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.parse(text())
    onLoadFailed: root.parse("{}")
  }

  // Questions arrive here with a one-use token. The assistant only talks to the process that draws the bar.
  Socket {
    id: approvals
    path: root.runDir + "/approve.sock"
    parser: SplitParser {
      onRead: data => {
        try {
          const d = JSON.parse(data)
          if (d.box) {
            root.typing = false
            mailBox.mails = d.mails; mailBox.current = d.open; mailBox.cursor = Math.max(0, d.open)
            root.boxToken = d.box
          } else root.question = d.token ? d : null
        } catch (e) { root.question = null }
      }
    }
    onConnectedChanged: if (!connected) { root.question = null; root.boxToken = "" }
  }
  function reply(answer) {
    if (!question) return
    approvals.write(JSON.stringify({ token: question.token, answer: answer }) + "\n")
    approvals.flush()
  }

  Process {
    id: send
    onExited: function(code) { if (code !== 0) { root.detail = strings.t("offline"); root.phase = "error" } }
  }

  // Whether you are typing or using the mouse, for the assistant's speaking up (asst/attention.py): it waits for a pause.
  // Only the change is sent, a few times a minute at most; nothing about what was typed.
  IdleMonitor {
    id: still
    timeout: 3
    respectInhibitors: false
    onIsIdleChanged: root.tellInput()
  }
  property string inputSent: ""
  function tellInput() {
    const now = still.isIdle ? "still" : "active"
    if (now === inputSent || tellingInput.running) return
    inputSent = now; tellingInput.command = [root.ctl, "input", now]; tellingInput.running = true
  }
  Process { id: tellingInput; onExited: root.tellInput() }   // a change while the last one was being sent goes next

  IpcHandler {
    target: root.moduleName
    function type(): void { root.toggleTyping() }
    function settings(): void { root.toggleSettings() }
    function preview(): void { root.previewLook() }   // shows a made-up answer with the chosen shape and motion
  }

  // One clock for every mark, running only while something moves. With animations
  // turned off, duration() is 0 and the marks stand still.
  property real beat: 0.15
  NumberAnimation on beat {
    running: (root.wave || root.dots || root.phase === "confirm") && Style.duration(1) > 0
    from: 0; to: 1; loops: Animation.Infinite
    duration: root.phase === "listening" ? 900 : 1400
  }

  Rectangle {
    id: capsule
    anchors.centerIn: parent
    width: parent.width - Style.space(2)
    height: Math.min(parent.height - Style.space(4), Style.space(22))
    radius: height / 2
    color: root.tint
    opacity: root.busy ? 0.18 : 0
    Behavior on opacity { NumberAnimation { duration: Style.duration(root.busy ? 180 : 120); easing.type: Easing.OutCubic } }
    Behavior on color { ColorAnimation { duration: Style.duration(160) } }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    labelVisible: false
    text: root.phase   // keeps the button visible; the row below is what is drawn
    fixedWidth: vertical ? -1 : content.implicitWidth + Style.space(22)
    tooltipText: drop.visible || typeDrop.visible || mailDrop.visible || settingsDrop.visible ? "" : strings.t(root.setUp ? "tooltip" : "setupTip")   // it would cover the neck
    onPressed: function(mouseButton) {
      if (!root.setUp) root.runSetup()
      else if (mouseButton === Qt.RightButton) root.toggleSettings()
      else root.toggleTyping()
    }
    Behavior on fixedWidth { NumberAnimation { duration: Style.duration(180); easing.type: Easing.Bezier; easing.bezierCurve: Style.easeOut } }
  }

  PillFace {
    id: content
    anchors.centerIn: parent
    pill: root
    fontFamily: button.fontFamily
    fontSize: button.fontSize
    labelled: !button.vertical
    opacity: drop.coversPill || typeDrop.coversPill || mailDrop.coversPill || settingsDrop.coversPill ? 0 : 1   // a shape that covers it draws it again, on top
  }

  // Typing has a drop of its own that takes the keyboard. The one for answers and approvals below never does.
  DropPanel {
    id: typeDrop
    pill: capsule
    bar: root.bar
    shape: root.shapeUrl
    motion: root.motionName
    open: root.typing
    keyboardFor: input
    contentHeight: input.implicitHeight
    onDismissed: root.close()
    onPressedInside: input.forceActiveFocus()

    face: PillFace {
      pill: root
      ink: root.dropInk
      fontFamily: button.fontFamily
      fontSize: button.fontSize
    }

    TextInput {
      id: input
      width: parent.width
      maximumLength: 1000
      clip: true
      color: Commons.Color.popups.text
      selectionColor: Commons.Color.popups.border
      selectByMouse: true
      font.family: Style.font.family
      font.pixelSize: Style.font.subtitle
      onAccepted: root.submit()
      Keys.onEscapePressed: root.close()

      Text {
        visible: input.text.length === 0
        textFormat: Text.PlainText
        text: strings.t("placeholder")
        color: input.color
        opacity: 0.5
        font: input.font
      }
    }
  }

  DropPanel {
    id: mailDrop
    pill: capsule
    bar: root.bar
    shape: root.shapeUrl
    motion: root.motionName
    open: root.boxOpen
    speaking: root.phase === "speaking"
    keyboardFor: mailBox
    contentWidth: Style.space(540)
    contentHeight: mailBox.implicitHeight
    onDismissed: root.closeBox()
    onPressedInside: mailBox.forceActiveFocus()

    face: PillFace {
      pill: root
      ink: root.dropInk
      fontFamily: button.fontFamily
      fontSize: button.fontSize
    }

    MailBox {
      id: mailBox
      width: parent.width
      height: implicitHeight
      maxHeight: mailDrop.screen ? mailDrop.screen.height * 0.6 : Style.space(520)
      speaking: root.phase === "speaking"
      words: key => strings.t(key)
      onAct: (what, id) => root.boxAct(what, id)
      onClosed: root.closeBox()
    }
  }

  DropPanel {
    id: drop
    pill: capsule
    bar: root.bar
    shape: root.shapeUrl
    motion: root.motionName
    open: root.popupOpen
    speaking: root.phase === "speaking"
    contentHeight: column.implicitHeight
    onDismissed: { root.previewing = false; if (root.question === null) root.close() }   // a question stays until Allow or Deny

    face: PillFace {
      pill: root
      ink: root.dropInk
      fontFamily: button.fontFamily
      fontSize: button.fontSize
    }

    Column {
      id: column
      width: parent.width
      spacing: Style.space(8)

      Text {
        width: parent.width
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        text: root.shown.text
        color: Commons.Color.popups.text
        font.family: Style.font.family
        font.pixelSize: Style.font.body
        font.bold: root.shown.asks
      }
      Text {
        visible: text.length > 0
        width: parent.width
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        text: root.shown.more
        color: Commons.Color.popups.text
        opacity: 0.7
        font.family: Style.font.family
        font.pixelSize: Style.font.body
      }
      Row {
        visible: root.shown.asks
        spacing: Style.space(8)
        Button { text: strings.t("allow"); bordered: true; onClicked: root.reply("yes") }
        Button { text: strings.t("deny"); bordered: true; onClicked: root.reply("no") }
      }
    }
  }

  DropPanel {
    id: settingsDrop
    pill: capsule
    bar: root.bar
    shape: root.shapeUrl
    motion: root.motionName
    open: root.settingsOpen
    keyboardFor: settingsCard
    contentWidth: Style.space(480)
    contentHeight: settingsCard.implicitHeight
    onDismissed: root.settingsOpen = false
    onPressedInside: settingsCard.forceActiveFocus()

    face: PillFace {
      pill: root
      ink: root.dropInk
      fontFamily: button.fontFamily
      fontSize: button.fontSize
    }

    SettingsCard {
      id: settingsCard
      width: parent.width
      folder: root.folder
      words: key => strings.t(key)
      onClosed: root.settingsOpen = false
      onPreview: root.previewLook()
    }
  }
}
