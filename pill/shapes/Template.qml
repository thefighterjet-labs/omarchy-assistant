import QtQuick
import qs.Commons
import qs.Commons as Commons

// A shape to copy: it draws the answer panel. Copy this file to ~/.config/omarchy-assistant/shapes/<Name>.qml, change
// the drawing at the bottom, and pick <Name> under Settings > Look. It reloads each time you save. The words, buttons and
// mail inside the panel are drawn by the assistant on top, whatever the shape. How the panel comes and goes is the Motion
// setting's: the assistant fades, slides or pops this whole drawing, so a shape only says where things are.
//
// Declare only the inputs you use; the assistant gives each one it finds here, kept up to date:
//   panel        rect     where the panel is (its height follows the answer)
//   pill         rect     the pill in the bar, in this window's coordinates
//   barEdge      real     where the bar ends (0 when the bar isn't at the top)
//   joined       bool     the bar is at the top, right above the panel
//   barPosition  string   top, bottom, left or right
//   open         bool     should the panel be up?
//   shown        real     how far the motion has brought it in, 0 to 1
//   speaking     bool     the assistant is talking;  beat: real, 0 to 2π over and over while it talks
//   fill, stroke, ink     colour   the theme's popup background, border and text
//   barFill               colour   the theme's bar background
//   accent, urgent, warning colour the theme's own colours
//   strokeWidth, radius   real;    borderSpec: the theme's popup border as Omarchy describes it (for Ui/BorderSurface)
//
// Colours: use these, or Commons.Color.* yourself. They come from the Omarchy theme, so the shape changes colour with it.
// A fixed colour such as "#ff0000" would not. Wrap any duration in Style.duration(), so it stands still when animations are off.
// Optional: `property Component ambient: Item { ... }` is drawn around the panel over the whole screen, and stays put while
// the panel moves (Glow.qml draws its light along the screen's edges this way). A shape that would rather move itself sets
// `readonly property bool ownsMotion: true` and gives `progress` and `contentOpacity` (see Liquid.qml).
//
// A shape that fails to load falls back to Liquid; the reason is in `journalctl --user -u omarchy-shell` (search
// "assistant: shape"). A shape is code that runs in the shell: use only ones you wrote or read.
Item {
  id: shape

  property rect panel: Qt.rect(0, 0, 0, 0)
  property color fill: "black"
  property color stroke: "transparent"
  property real strokeWidth: 1
  property real radius: 18

  // ---- the drawing: here a plain card
  Rectangle {
    x: shape.panel.x; y: shape.panel.y; width: shape.panel.width; height: shape.panel.height
    radius: shape.radius
    color: shape.fill
    border.color: shape.stroke
    border.width: shape.strokeWidth
  }
}
