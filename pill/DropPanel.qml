import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons

// The answer panel: centred on the screen under the pill. How it is drawn and how it comes and goes is the skin's
// (pill/skins/, or the user's own); this keeps its place, its size, the words and the clicks, whatever the skin.
// A see-through strip over the top of the screen; only the panel itself takes clicks. It takes the keyboard only if
// `keyboardFor` is set. Answers and approvals leave it out, so no stray key can press Allow and typing elsewhere goes on.
PanelWindow {
  id: root

  required property Item pill             // the capsule in the bar that the drop grows from
  required property QtObject bar
  property bool open: false
  property bool speaking: false
  property real contentWidth: Style.space(360)
  property real contentHeight: 0
  property Component face: null           // what the pill shows, drawn again on top of the drop
  default property alias contentItem: holder.data
  property Item keyboardFor: null         // the text field, for a panel to type in
  property url skin: Qt.resolvedUrl("skins/Liquid.qml")
  signal dismissed()
  signal pressedInside()

  readonly property var barWindow: pill.QsWindow.window
  readonly property bool joined: !bar || bar.position === "top"   // with the bar elsewhere, the panel opens without a neck
  readonly property real padding: Style.spacing.popupPadding + Style.space(4)
  // Wide enough to reach under the middle of the pill, so the neck falls straight although the panel is centred on the screen.
  readonly property real reach: joined ? 2 * (Math.abs(spot.x + spot.width / 2 - width / 2) + Style.space(54)) : 0
  readonly property real panelWidth: Math.round(Math.min(Math.max(contentWidth + 2 * padding, reach), Style.space(900), width - 2 * Style.gapsOut))
  readonly property real panelHeight: contentHeight + 2 * padding
  property real shownHeight: panelHeight
  Behavior on shownHeight {
    enabled: root.flow > 0.99
    NumberAnimation { duration: Style.duration(320); easing.type: Easing.InOutCubic }
  }

  // How far open the skin is drawn, 0 to 1. Without a skin (none loaded yet) the panel is simply there or not.
  readonly property real flow: drawing.item ? drawing.item.progress : (open ? 1 : 0)
  readonly property real contentOpacity: drawing.item ? drawing.item.contentOpacity : flow
  readonly property real contentShift: drawing.item ? drawing.item.contentShift : 0
  readonly property bool coversPill: visible && joined && !!drawing.item && drawing.item.drawsFace   // then the pill in the bar hides: the skin draws it

  screen: barWindow ? barWindow.screen : null
  visible: open || flow > 0
  color: "transparent"
  anchors { top: true; left: true; right: true }
  // As tall as the screen, and never resized while it is up: a resized layer surface showed a frame of the old size (a flicker),
  // and resizing it with the animation made the panel jump. It is see-through, the mask keeps clicks to the panel, and the blur
  // rule ignores see-through parts.
  implicitHeight: screen ? screen.height : Math.ceil(rest.y + Math.max(panelHeight, shownHeight) + Style.space(6))
  exclusionMode: ExclusionMode.Ignore
  WlrLayershell.layer: WlrLayer.Top
  // Exclusive for a moment, because only that brings the keyboard here without a click; then on demand, as Omarchy's own panels do.
  property bool grabbing: false
  WlrLayershell.keyboardFocus: !keyboardFor || !open ? WlrKeyboardFocus.None : grabbing ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.OnDemand
  Timer { id: grabbed; interval: 150; onTriggered: root.grabbing = false }
  onBackingWindowVisibleChanged: if (grabbing) grabbed.restart()   // count from when it is really on screen
  HyprlandFocusGrab {                     // a click anywhere else closes the typing panel
    active: root.keyboardFor !== null && root.open && !root.grabbing
    windows: root.barWindow ? [root, root.barWindow] : [root]
    onCleared: root.dismissed()
  }
  WlrLayershell.namespace: "omarchy-keyboard-panel"   // Omarchy's rule for this name: no fade or slide by Hyprland on top of ours
  mask: Region { item: root.open ? hit : null }

  // The pill's place in the bar. It moves and changes width with its words, so look again on every frame while the drop is there.
  property rect spot: Qt.rect(0, 0, 0, 0)
  function look() {
    if (!barWindow) return
    const p = pill.mapToItem(barWindow.contentItem, 0, 0)
    const now = Qt.rect(p.x, p.y, pill.width, pill.height)
    if (now.x !== spot.x || now.y !== spot.y || now.width !== spot.width || now.height !== spot.height) spot = now
  }
  onOpenChanged: {
    look()
    if (!open || !keyboardFor) return
    grabbing = true
    grabbed.restart()
    Qt.callLater(() => { if (root.open) root.keyboardFor.forceActiveFocus() })
  }
  FrameAnimation { running: root.visible; onTriggered: root.look() }

  property real beat: 0
  NumberAnimation on beat {
    running: root.visible && root.speaking && Style.duration(1) > 0
    from: 0; to: 2 * Math.PI; duration: 1600; loops: Animation.Infinite
  }

  // Where the panel rests when open.
  readonly property rect rest: Qt.rect(Math.round((root.width - root.panelWidth) / 2), root.spot.y + root.spot.height + Style.space(22), root.panelWidth, root.shownHeight)

  // The skin. Its colours are the theme's popup colours, so every skin follows the Omarchy theme. One that fails to load,
  // or lacks an input, is replaced by Liquid, so a broken skin never leaves the user without answers.
  readonly property url liquid: Qt.resolvedUrl("skins/Liquid.qml")
  property bool skinFailed: false
  onSkinChanged: skinFailed = false
  Loader {
    id: drawing
    anchors.fill: parent
    source: root.skinFailed ? root.liquid : root.skin
    function fallBack(why) {   // later: a Loader ignores a new source given while it is still reporting on the old one
      if (root.skinFailed) return
      console.warn("assistant: skin " + why + ", using Liquid:", root.skin)
      Qt.callLater(() => { root.skinFailed = true })
    }
    onStatusChanged: if (status === Loader.Error && !root.skinFailed) fallBack("failed")
    onLoaded: {
      try {
        const it = item
        it.open = Qt.binding(() => root.open)
        it.pill = Qt.binding(() => root.spot)
        it.panel = Qt.binding(() => root.rest)
        it.joined = Qt.binding(() => root.joined)
        it.barPosition = Qt.binding(() => root.bar ? String(root.bar.position) : "top")
        it.speaking = Qt.binding(() => root.speaking)
        it.beat = Qt.binding(() => root.beat)
        it.fill = Qt.binding(() => Commons.Color.popups.background)
        it.stroke = Qt.binding(() => Commons.Color.popups.border)
        it.strokeWidth = Qt.binding(() => Math.max(1, Style.space(2)))
        it.radius = Qt.binding(() => Style.space(18))
        it.borderSpec = Qt.binding(() => Border.localOrSurfaceSpec("popups", "border", Commons.Color.popups.border, Commons.Color.popups.border, Math.max(1, Style.space(2))))
        for (const k of ["progress", "contentOpacity", "contentShift", "drawsFace"])
          if (it[k] === undefined) throw new Error("no " + k)
      } catch (e) {
        if (!root.skinFailed) fallBack("unusable (" + e + ")")
      }
    }
  }

  Item {
    visible: !!drawing.item && drawing.item.drawsFace
    x: root.spot.x; y: root.spot.y; width: root.spot.width; height: root.spot.height
    Loader { anchors.centerIn: parent; sourceComponent: root.face }
  }

  MouseArea {
    id: hit
    x: root.rest.x; y: root.rest.y; width: root.rest.width; height: root.rest.height
    enabled: root.open
    onClicked: root.keyboardFor ? root.pressedInside() : root.dismissed()
  }

  Item {
    id: holder
    x: root.rest.x + root.padding
    y: root.rest.y + root.padding + root.contentShift
    width: root.rest.width - 2 * root.padding
    height: root.rest.height - 2 * root.padding
    enabled: root.open && root.flow > 0.9
    clip: root.flow > 0.99   // while it resizes, what is inside never shows outside the drop
    onEnabledChanged: if (enabled && root.keyboardFor) root.keyboardFor.forceActiveFocus()   // an item can't keep the keyboard while it is disabled
    opacity: root.contentOpacity   // the skin says when the words come
    LayoutMirroring.enabled: Commons.I18n.rightToLeft
    LayoutMirroring.childrenInherit: true
  }
}
