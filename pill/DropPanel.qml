import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons

// The answer panel: centred on the screen under the pill. A shape draws it (pill/shapes/, or the user's own) and a motion
// brings it in and out (fade, slide or pop); a shape may move itself instead, as Liquid does. This keeps its place, its size,
// the words and the clicks, whatever the shape.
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
  property url shape: Qt.resolvedUrl("shapes/Liquid.qml")
  property string motion: "fade"         // fade, slide or pop; a shape that moves itself ignores it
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

  // How the panel comes and goes. Each motion: how long and with what easing in and out, and when the words show.
  readonly property var motions: ({
    fade: { inMs: 180, outMs: 120, ease: Easing.OutCubic, back: Easing.InCubic },    // as Omarchy's own popups
    slide: { inMs: 300, outMs: 200, ease: Easing.OutCubic, back: Easing.InCubic },   // out from under the bar
    pop: { inMs: 360, outMs: 180, ease: Easing.OutBack, back: Easing.InCubic }       // out of the pill, with a bounce
  })
  readonly property var how: motions[motion] || motions.fade
  readonly property bool shapeMoves: !!drawing.item && drawing.item.ownsMotion === true
  property real moved: open ? 1 : 0
  Behavior on moved {
    id: moving
    enabled: !root.shapeMoves
    NumberAnimation {
      duration: Style.duration(moving.targetValue > 0 ? root.how.inMs : root.how.outMs)
      easing.type: moving.targetValue > 0 ? root.how.ease : root.how.back
      easing.overshoot: 1.4
    }
  }
  // How far open, 0 to 1. Without a shape (none loaded yet) the panel is simply there or not.
  readonly property real flow: shapeMoves ? drawing.item.progress : moved
  readonly property real contentOpacity: shapeMoves ? drawing.item.contentOpacity
    : motion === "slide" ? Math.max(0, (moved - 0.6) / 0.4) : motion === "pop" ? Math.max(0, Math.min(1, (moved - 0.85) / 0.15)) : moved
  readonly property real contentShift: shapeMoves && drawing.item.contentShift !== undefined ? drawing.item.contentShift : 0
  readonly property bool coversPill: visible && joined && shapeMoves && drawing.item.drawsFace === true   // then the pill in the bar hides: the shape draws it
  // Where the bar ends on this screen: slide comes out from under it, and a shape such as Notch grows from it.
  readonly property real barEdge: !joined || !bar ? 0
    : typeof bar.barSizeFor === "function" && screen ? bar.barSizeFor(screen.name) : (bar.barSize || spot.y + spot.height)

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

  readonly property url liquid: Qt.resolvedUrl("shapes/Liquid.qml")
  property bool shapeFailed: false
  onShapeChanged: shapeFailed = false

  // The shape and the words, moved together by the motion. Slide cuts them off at the bar's edge, so they come from behind it.
  readonly property real travel: rest.y + rest.height - barEdge
  Item {
    id: cut
    z: 1   // above the click catcher below, which comes later in this file: the buttons inside must get their clicks
    y: root.shapeMoves || root.motion !== "slide" ? 0 : root.barEdge
    width: root.width; height: root.height - y
    clip: y > 0
    Item {
      id: stage
      y: -cut.y
      width: root.width; height: root.height
      opacity: root.shapeMoves || root.motion === "slide" ? 1 : root.motion === "pop" ? Math.min(1, root.moved * 3) : root.moved
      transform: [
        Translate { y: root.shapeMoves || root.motion !== "slide" ? 0 : -root.travel * (1 - root.moved) },
        Scale {
          readonly property bool fromPill: root.motion === "pop" && root.joined
          origin.x: fromPill ? root.spot.x + root.spot.width / 2 : root.rest.x + root.rest.width / 2
          origin.y: fromPill ? root.spot.y + root.spot.height / 2 : root.motion === "pop" ? root.rest.y + root.rest.height / 2 : root.rest.y
          xScale: root.shapeMoves ? 1 : root.motion === "pop" ? 0.2 + 0.8 * root.moved : root.motion === "fade" ? 0.97 + 0.03 * root.moved : 1
          yScale: xScale
        }
      ]

      // The shape. Its colours are the theme's, so every shape follows the Omarchy theme. One that fails to load is replaced by
      // Liquid, so a broken shape never leaves the user without answers.
      Loader {
        id: drawing
        anchors.fill: parent
        source: root.shapeFailed ? root.liquid : root.shape
        function fallBack(why) {   // later: a Loader ignores a new source given while it is still reporting on the old one
          if (root.shapeFailed) return
          console.warn("assistant: shape " + why + ", using Liquid:", root.shape)
          Qt.callLater(() => { root.shapeFailed = true })
        }
        onStatusChanged: if (status === Loader.Error && !root.shapeFailed) fallBack("failed")
        onLoaded: {
          try {
            const it = item, give = (k, f) => { if (k in it) it[k] = Qt.binding(f) }   // a shape takes only what it declares
            give("open", () => root.open)
            give("shown", () => root.moved)
            give("pill", () => root.spot)
            give("panel", () => root.rest)
            give("barEdge", () => root.barEdge)
            give("joined", () => root.joined)
            give("barPosition", () => root.bar ? String(root.bar.position) : "top")
            give("speaking", () => root.speaking)
            give("beat", () => root.beat)
            give("fill", () => Commons.Color.popups.background)
            give("stroke", () => Commons.Color.popups.border)
            give("barFill", () => Commons.Color.bar.background)
            give("ink", () => Commons.Color.popups.text)
            give("accent", () => Commons.Color.accent)
            give("urgent", () => Commons.Color.urgent)
            give("warning", () => Commons.Color.warning)
            give("strokeWidth", () => Math.max(1, Style.space(2)))
            give("radius", () => Style.space(18))
            give("borderSpec", () => Border.localOrSurfaceSpec("popups", "border", Commons.Color.popups.border, Commons.Color.popups.border, Math.max(1, Style.space(2))))
            if (it.ownsMotion === true)
              for (const k of ["progress", "contentOpacity"])
                if (it[k] === undefined) throw new Error("a shape that moves itself needs " + k)
          } catch (e) {
            if (!root.shapeFailed) fallBack("unusable (" + e + ")")
          }
        }
      }

      Item {
        id: holder
        x: root.rest.x + root.padding
        y: root.rest.y + root.padding + root.contentShift
        width: root.rest.width - 2 * root.padding
        height: root.rest.height - 2 * root.padding
        enabled: root.open && root.flow > 0.9
        clip: root.flow > 0.99   // while it resizes, what is inside never shows outside the panel
        onEnabledChanged: if (enabled && root.keyboardFor) root.keyboardFor.forceActiveFocus()   // an item can't keep the keyboard while it is disabled
        opacity: root.contentOpacity
        LayoutMirroring.enabled: Commons.I18n.rightToLeft
        LayoutMirroring.childrenInherit: true
      }
    }
  }

  // What a shape draws around the panel, such as a light along the screen's edges: it fades with the panel but doesn't move.
  Loader {
    anchors.fill: parent
    z: -1
    sourceComponent: drawing.item && drawing.item.ambient !== undefined ? drawing.item.ambient : null
  }

  Item {
    visible: root.coversPill
    z: 2   // over the shape, which fills the pill with the panel's colour
    x: root.spot.x; y: root.spot.y; width: root.spot.width; height: root.spot.height
    Loader { anchors.centerIn: parent; sourceComponent: root.face }
  }

  MouseArea {
    id: hit
    x: root.rest.x; y: root.rest.y; width: root.rest.width; height: root.rest.height
    enabled: root.open
    onClicked: root.keyboardFor ? root.pressedInside() : root.dismissed()
  }
}
