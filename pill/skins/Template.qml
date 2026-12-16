import QtQuick
import qs.Commons
import qs.Commons as Commons

// A skin to copy: draws the answer panel. Copy this file to ~/.config/omarchy-assistant/skins/<Name>.qml, change the drawing
// at the bottom, and pick <Name> under Settings > Look. Every skin has exactly these inputs and outputs; the words,
// buttons and mail inside the panel are drawn by the assistant on top, whatever the skin.
//
// Colours: use `fill`, `stroke` and `borderSpec`, or Commons.Color.popups.* yourself. They come from the Omarchy
// theme, so the skin changes colour with the theme. A fixed colour such as "#ff0000" would not.
// Motion: wrap durations in Style.duration(), so the skin stands still when the user turns animations off.
// A skin that fails to load falls back to Liquid. A skin is code that runs in the shell: use only ones you wrote or read.
Item {
  id: skin

  // ---- set by the panel
  property bool open: false                      // should the panel be up?
  property rect pill: Qt.rect(0, 0, 0, 0)        // the pill in the bar, in this window's coordinates
  property rect panel: Qt.rect(0, 0, 0, 0)       // where the panel rests when fully open (its height follows the answer)
  property bool joined: true                     // the bar is at the top, right above the panel
  property string barPosition: "top"             // top, bottom, left or right
  property bool speaking: false                  // the assistant is talking
  property real beat: 0                          // 0 to 2π, over and over while it talks
  property color fill: "black"                   // the theme's popup background
  property color stroke: "transparent"           // the theme's popup border
  property real strokeWidth: 1
  property real radius: 18
  property var borderSpec: null                  // the theme's popup border as Omarchy describes it (for BorderSurface)

  // ---- read by the panel
  property real progress: open ? 1 : 0           // 0 closed, 1 open; the panel stays on screen while it is above 0
  Behavior on progress { NumberAnimation { duration: Style.duration(200); easing.type: Easing.OutCubic } }
  readonly property real contentOpacity: progress   // how much of the words to show
  readonly property real contentShift: 0            // move the words down (+) or up (-) with the drawing, in pixels
  readonly property bool drawsFace: false           // true if the drawing covers the pill, so its face is drawn again on top

  // ---- the drawing: here a plain card that fades in
  Rectangle {
    x: skin.panel.x; y: skin.panel.y + skin.contentShift; width: skin.panel.width; height: skin.panel.height
    radius: skin.radius
    color: skin.fill
    border.color: skin.stroke
    border.width: skin.strokeWidth
    opacity: skin.progress
  }
}
