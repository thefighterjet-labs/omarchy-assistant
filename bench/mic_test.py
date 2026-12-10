"""Only a headphone microphone may be used.   python bench/mic_test.py [--live]   (--live records one second and lists what it was linked to)"""
import os, subprocess, sys, tempfile, time, wave
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from asst import mic  # noqa: E402
ok = n = 0


def check(name, got, want):
    global ok, n
    n += 1; ok += got == want; print("PASS" if got == want else "FAIL", name, "" if got == want else f"| got {got}, want {want}")


def node(name, desc, dev, bus="usb", port=None, avail="availability unknown", form=None, monitor=""):
    return {"name": name, "description": desc, "monitor_source": monitor, "active_port": "p" if port else None, "ports": [{"name": "p", "type": port, "availability": avail}] if port else [],
            "properties": {"device.id": dev, "device.bus": bus, "device.form_factor": form, "device.class": "monitor" if monitor else "sound"}}


jabra, jout = node("alsa_input.usb-GN_Jabra", "Jabra EVOLVE 20 MS Mono", "1", port="Headset"), node("alsa_output.usb-GN_Jabra", "Jabra", "1", port="Headphones")
cam = node("alsa_input.usb-046d_C270_HD_WEBCAM_F4BDC700-02.mono-fallback", "C270 HD WEBCAM Mono", "2", port="Mic")
cam2 = node("alsa_input.usb-Generic_USB_Video", "USB Video Device Mono", "3", port="Mic"); cam3 = node("alsa_input.usb-Logi_StreamCam", "Logitech StreamCam", "4", port="Headset")
sony, sout = node("bluez_input.58_18_62", "WH-1000XM5", "5", "bluetooth", "Headset"), node("bluez_output.58_18_62.1", "WH-1000XM5", "5", "bluetooth", "Headset")
desk = node("alsa_input.usb-Blue_Yeti", "Yeti Stereo Microphone", "6", port="Mic"); hdmi = node("alsa_output.hdmi", "HDMI", "7", "pci", "HDMI"); mon = node("alsa_output.usb-GN_Jabra.monitor", "Monitor of Jabra", "1", port="Headphones", monitor="alsa_output.usb-GN_Jabra")
jack = node("alsa_input.pci", "Built-in", "8", "pci", "Headset", "not available"); usb, uout = node("alsa_input.usb-X", "USB Audio", "9", port="Mic"), node("alsa_output.usb-X", "USB Audio", "9", port="Headphones")
for name, src, snk, want in [("the Jabra, with the webcam plugged in", [cam, jabra, mon], [jout, hdmi], jabra), ("only the webcam", [cam, mon], [hdmi], None), ("a webcam without 'cam' in its name", [cam2], [hdmi], None), ("a webcam that claims to be a headset", [cam3], [hdmi], None),
                             ("Bluetooth headphones", [cam, sony], [sout, hdmi], sony), ("a desk microphone", [desk], [hdmi], None), ("nothing plugged into the headset socket", [jack], [hdmi], None), ("USB headphones whose mic is just called Mic", [cam, usb], [uout], usb), ("nothing at all", [], [], None)]:
    check(name, mic.pick(src, snk, "x"), want and want["name"])
check("two headsets: the one that is playing", mic.pick([jabra, sony], [jout, sout], sout["name"]), sony["name"])
if "--live" in sys.argv:
    links = lambda: subprocess.run(["pw-link", "-l"], capture_output=True, text=True).stdout
    for real, want in ((None, True), ("not-there", False)):
        path = tempfile.mktemp(suffix=".wav"); old = mic.pick
        if real:
            mic.pick = lambda: real
        t = time.time(); p = mic.record(path); took = time.time() - t; time.sleep(1.2); l = links(); p.terminate(); p.wait(); mic.pick = old
        block = [x.strip() for i, x in enumerate(l.splitlines()) if "|<-" in x and "pw-record" in "".join(l.splitlines()[max(0, i - 2):i])]
        frames = wave.open(path).getnframes() if os.path.exists(path) and os.path.getsize(path) > 44 else 0
        print("   linked to", block, f"| {frames / 16000:.1f} s of sound | started in {took * 1000:.0f} ms"); check("live: " + ("records from the headset" if want else "a missing headset records nothing"), frames > 0, want)
print(f"{ok}/{n}"); sys.exit(ok != n)
