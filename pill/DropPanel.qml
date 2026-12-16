import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons

// The answer panel: centred on the screen, hanging from the pill by a neck of the same liquid (DropShape).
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
  // The window's own height changes at most twice per resize: at once when the panel grows, once it has finished shrinking.
  // Resized on every frame of the animation, the compositor showed the panel jumping.
  property real roomHeight: panelHeight
  onPanelHeightChanged: {
    if (panelHeight >= roomHeight) { shrunk.stop(); roomHeight = panelHeight }
    else shrunk.restart()
  }
  Timer { id: shrunk; interval: Style.duration(320) + 60; onTriggered: root.roomHeight = root.panelHeight }

  property real flow: open ? 1 : 0
  Behavior on flow {
    id: flowing
    NumberAnimation { duration: Style.duration(flowing.targetValue > 0 ? 560 : 340) }   // linear: the shape eases each part itself
  }

  screen: barWindow ? barWindow.screen : null
  visible: open || flow > 0
  color: "transparent"
  anchors { top: true; left: true; right: true }
  implicitHeight: Math.ceil(shape.rest.y + Math.max(roomHeight, shownHeight) + Style.space(6))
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

  DropShape {
    id: shape
    anchors.fill: parent
    readonly property rect rest: Qt.rect(Math.round((root.width - root.panelWidth) / 2), root.spot.y + root.spot.height + Style.space(22), root.panelWidth, root.shownHeight)
    visible: root.joined
    flow: root.flow
    pill: root.spot
    panel: rest
    radius: Style.space(18)
    breath: root.speaking ? Math.sin(root.beat) : 0
    fill: Commons.Color.popups.background
    stroke: Commons.Color.popups.border
    strokeWidth: Math.max(1, Style.space(2))
    opacity: Math.min(1, root.flow * 12)   // the pill fills with the panel's colour before anything drops
  }

  G2Surface {
    visible: !root.joined
    x: shape.rest.x; y: shape.rest.y; width: shape.rest.width; height: shape.rest.height
    radius: shape.radius
    fill: shape.fill
    stroke: shape.stroke
    strokeWidth: shape.strokeWidth
    opacity: root.flow
  }

  Item {
    visible: root.joined
    x: root.spot.x; y: root.spot.y; width: root.spot.width; height: root.spot.height
    Loader { anchors.centerIn: parent; sourceComponent: root.face }
  }

  MouseArea {
    id: hit
    x: shape.rest.x; y: shape.rest.y; width: shape.rest.width; height: shape.rest.height
    enabled: root.open
    onClicked: root.keyboardFor ? root.pressedInside() : root.dismissed()
  }

  Item {
    id: holder
    x: shape.rest.x + root.padding
    y: shape.rest.y + root.padding
    width: shape.rest.width - 2 * root.padding
    height: shape.rest.height - 2 * root.padding
    enabled: root.open && root.flow > 0.9
    clip: root.flow > 0.99   // while it resizes, what is inside never shows outside the drop
    onEnabledChanged: if (enabled && root.keyboardFor) root.keyboardFor.forceActiveFocus()   // an item can't keep the keyboard while it is disabled
    opacity: Math.max(0, (root.flow - 0.88) / 0.12)   // the words come once the panel has its size
    LayoutMirroring.enabled: Commons.I18n.rightToLeft
    LayoutMirroring.childrenInherit: true
  }
}
