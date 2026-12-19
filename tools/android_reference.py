#!/usr/bin/env python3
"""Compare camchrome's Android persona with Chromium for Android running in an emulator.

The reference is Chromium 159 for Android (x86_64) on an Android 14 Pixel 7 emulator, reached
over DevTools forwarded by adb (docs/ANDROID-REFERENCE.md has the setup). Both browsers load the
same page and run the same probes:

  * identity: navigator.platform, client hints, connection (type, downlinkMax)
  * screen: size, availHeight (system bars), orientation, media queries
  * API surface: every own property of window and Navigator.prototype, in order
  * API answers on a normal page: contacts, Web NFC, Digital Goods, the NFC permission
  * voices: the list, and when voiceschanged fires with how many voices

Values that depend on the device rather than the browser (CPU count, memory, screen size, P3 and
HDR, the emulator's host mouse) and the desktop-only APIs of the x86_64 Android build (WebHID,
Document Picture-in-Picture, navigator.keyboard and the like, which phones do not ship) are
listed as known and left out of the verdict.

    adb forward tcp:9333 localabstract:chrome_devtools_remote
    tools/android_reference.py --emu-port 9333 --restart-reference --camchrome build/src/out/Default/chrome

Exit status 0 when nothing but known differences remain.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import CDP, Browser  # noqa: E402

PROBE = r"""(async () => {
  const mq = q => matchMedia(q).matches;
  const t0 = performance.now(); const voicesAtStart = speechSynthesis.getVoices().length;
  const voicesEvents = [];
  speechSynthesis.addEventListener('voiceschanged',
      () => voicesEvents.push([Math.round(performance.now() - t0), speechSynthesis.getVoices().length]));
  const settle = async (f, ms = 3000) => {
    try { await Promise.race([f(), new Promise((_, j) => setTimeout(() => j({name: 'PENDING'}), ms))]); return 'resolved'; }
    catch (e) { return (e && e.name) || String(e); }
  };
  let he = null;
  try { he = await navigator.userAgentData.getHighEntropyValues(['platformVersion', 'formFactors']); } catch (e) {}
  const o = {
    platform: navigator.platform,
    uaMobile: navigator.userAgentData && navigator.userAgentData.mobile,
    uaPlatform: navigator.userAgentData && navigator.userAgentData.platform,
    formFactors: he && he.formFactors,
    connection: navigator.connection && {type: navigator.connection.type,
                                         downlinkMax: String(navigator.connection.downlinkMax),
                                         ontypechange: 'ontypechange' in navigator.connection},
    systemBars: screen.height - screen.availHeight, availWidthFull: screen.availWidth === screen.width,
    orientation: window.orientation, orientationType: screen.orientation && screen.orientation.type,
    media: {coarse: mq('(pointer: coarse)'), fine: mq('(pointer: fine)'), hover: mq('(hover: hover)'),
            anyHover: mq('(any-hover: hover)')},
    plugins: navigator.plugins.length, pdfViewerEnabled: navigator.pdfViewerEnabled,
    contactsProperties: navigator.contacts ? await navigator.contacts.getProperties().catch(e => e.name) : 'absent',
    ndefScan: window.NDEFReader ? await settle(() => new NDEFReader().scan()) : 'absent',
    digitalGoods: window.getDigitalGoodsService ? await settle(() => getDigitalGoodsService('https://play.google.com/billing')) : 'absent',
    nfcPermission: await navigator.permissions.query({name: 'nfc'}).then(s => s.state, e => e.name),
    navProto: Object.getOwnPropertyNames(Navigator.prototype),
    windowKeys: Object.getOwnPropertyNames(window),
  };
  await new Promise(r => setTimeout(r, 4000));
  o.voicesAtStart = voicesAtStart;
  o.voicesEvents = voicesEvents;
  o.voices = speechSynthesis.getVoices().map(v => [v.name, v.lang, v.localService, v.default, v.voiceURI]);
  return o;
})()"""

# Not the browser's: the device or the emulator. Reported, not counted.
DEVICE_KEYS = {"media"}
# Desktop-only APIs the x86_64 Android build (desktop Android) has and phones do not.
DESKTOP_ANDROID_ONLY = {
    "hid", "keyboard", "managed", "windowControlsOverlay", "HID", "HIDConnectionEvent",
    "HIDDevice", "HIDInputReportEvent", "DocumentPictureInPicture",
    "DocumentPictureInPictureEvent", "documentPictureInPicture",
}
# Also desktop Android: the PDF viewer and its plugins; phones have none.
DESKTOP_ANDROID_VALUES = {"plugins", "pdfViewerEnabled"}


def run(cdp: CDP) -> dict:
    cdp.call("Page.enable")
    cdp.call("Page.navigate", {"url": "https://example.com/"})
    cdp.wait_for("document.readyState === 'complete'", timeout=60)
    return cdp.evaluate(PROBE)


def restart_reference(port: int, adb: str) -> None:
    """Start the emulator's Chromium fresh, so its TTS engine is cold like a just-launched persona's."""
    pkg = "org.chromium.chrome"
    subprocess.run([adb, "shell", "am", "force-stop", pkg], check=True)
    subprocess.run([adb, "shell", "am", "start", "-n", f"{pkg}/com.google.android.apps.chrome.Main",
                    "-d", "about:blank"], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([adb, "forward", f"tcp:{port}", "localabstract:chrome_devtools_remote"], check=True,
                   stdout=subprocess.DEVNULL)
    deadline = time.time() + 60
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as r:
                if any(t.get("type") == "page" for t in json.load(r)):
                    return
        except Exception:
            pass
        time.sleep(1)
    raise SystemExit("the emulator's Chromium did not come back")


def probe_emulator(port: int) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=10) as r:
        pages = [t for t in json.load(r) if t.get("type") == "page"]
    if not pages:
        raise SystemExit("no page in the emulator's Chromium; open a tab first")
    return run(CDP(pages[0]["webSocketDebuggerUrl"]))


def probe_camchrome(binary: str, seed: str, extra: list[str]) -> dict:
    b = Browser(binary, flags=[f"--fingerprint={seed}", "--fingerprint-platform=android", *extra])
    try:
        return run(b.open_page())
    finally:
        b.stop()


def compare(emu: dict, cam: dict) -> tuple[list[str], list[str]]:
    """Return (differences, known differences)."""
    diffs, known = [], []
    for key in emu:
        if key in ("navProto", "windowKeys", "voicesEvents"):
            continue
        if emu[key] != cam.get(key):
            line = f"{key}: reference {json.dumps(emu[key])[:160]} | camchrome {json.dumps(cam.get(key))[:160]}"
            (known if key in DEVICE_KEYS | DESKTOP_ANDROID_VALUES else diffs).append(line)
    # voiceschanged: an empty announcement first, then the full list, as the reference does.
    shape = lambda ev: [n == 0 for _, n in ev]  # noqa: E731
    if shape(emu["voicesEvents"]) != shape(cam.get("voicesEvents", [])):
        diffs.append(f"voicesEvents: reference {emu['voicesEvents']} | camchrome {cam.get('voicesEvents')}")
    for key in ("navProto", "windowKeys"):
        e, c = emu[key], cam.get(key, [])
        only_e = sorted(set(e) - set(c) - DESKTOP_ANDROID_ONLY)
        only_c = sorted(set(c) - set(e))
        known_e = sorted((set(e) - set(c)) & DESKTOP_ANDROID_ONLY)
        if only_e:
            diffs.append(f"{key} missing in camchrome: {only_e}")
        if only_c:
            diffs.append(f"{key} only in camchrome: {only_c}")
        if known_e:
            known.append(f"{key} desktop-Android only: {known_e}")
        common_e = [x for x in e if x in set(c)]
        common_c = [x for x in c if x in set(e)]
        ops = [o for o in difflib.SequenceMatcher(a=common_e, b=common_c, autojunk=False).get_opcodes()
               if o[0] != "equal"]
        if ops:
            tag, i1, i2, j1, j2 = ops[0]
            diffs.append(f"{key} order: {len(ops)} change(s), first: {common_e[i1:i1 + 4]} vs {common_c[j1:j1 + 4]}")
    return diffs, known


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--emu-port", type=int, default=9333, help="adb-forwarded DevTools port")
    ap.add_argument("--camchrome", required=True)
    ap.add_argument("--seed", default="android-reference")
    ap.add_argument("--extra-flag", action="append", default=[])
    ap.add_argument("--json", help="write both probes here")
    ap.add_argument("--restart-reference", action="store_true",
                    help="restart the emulator's Chromium first (cold TTS, like a fresh persona)")
    ap.add_argument("--adb", default=shutil.which("adb") or os.path.expanduser("~/Android/sdk/platform-tools/adb"))
    args = ap.parse_args()

    if args.restart_reference:
        restart_reference(args.emu_port, args.adb)
    emu = probe_emulator(args.emu_port)
    cam = probe_camchrome(args.camchrome, args.seed, args.extra_flag)
    if args.json:
        Path(args.json).write_text(json.dumps({"reference": emu, "camchrome": cam}, indent=1))
    diffs, known = compare(emu, cam)
    for line in known:
        print("KNOWN  " + line)
    for line in diffs:
        print("DIFF   " + line)
    print(f"\n{len(diffs)} difference(s), {len(known)} known (device or desktop-Android build)")
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(main())
