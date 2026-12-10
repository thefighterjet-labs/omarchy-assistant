"""A media player with two songs and no sound, for controls_test.py."""
from gi.repository import Gio, GLib
XML = """<node><interface name="org.mpris.MediaPlayer2.Player"><method name="Play"/><method name="Pause"/><method name="Next"/><method name="Previous"/>
<property name="PlaybackStatus" type="s" access="read"/><property name="Metadata" type="a{sv}" access="read"/></interface></node>"""
now = {"status": "Paused", "n": 1}


def call(c, s, p, i, method, args, inv):
    now.update({"Play": {"status": "Playing"}, "Pause": {"status": "Paused"}, "Next": {"n": now["n"] + 1}, "Previous": {"n": now["n"] - 1}}[method]); inv.return_value(None)


def get(c, s, p, i, prop):
    return GLib.Variant("s", now["status"]) if prop == "PlaybackStatus" else GLib.Variant("a{sv}", {"xesam:title": GLib.Variant("s", f"Song {now['n']}"), "xesam:artist": GLib.Variant("as", ["Tester"])})


Gio.bus_own_name(Gio.BusType.SESSION, "org.mpris.MediaPlayer2.assttest", 0, lambda c, n: c.register_object("/org/mpris/MediaPlayer2", Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], call, get, None), None, None)
GLib.MainLoop().run()
