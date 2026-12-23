#!/usr/bin/env python3
"""Run a command on a virtual X display shaped like the persona's screen, with a window manager.

On a Linux server without a monitor, camchrome runs headful under Xvfb. Two things about that
display are visible to pages and differ from a desktop unless they are set up:

  * the screen size: a fullscreen or maximised window covers the *X* screen, so an X screen of
    another size than the persona's screen gives a window that does not fit the screen the page
    is told about;
  * the window manager: without one, X11 windows never change state, so requestFullscreen()
    switches display-mode but the window keeps its size (stock Chrome too).

This tool asks the browser for the persona's screen (`--clearcote-validate-persona=current`,
patch 974), starts Xvfb at exactly that size, starts a window manager, and runs the command with
DISPLAY pointing at it. A desktop persona renders at 1x, so the X screen is its screen in CSS
pixels; a phone persona renders at exactly its ratio (1051) on an X screen of the phone's panel,
made a whole number of CSS pixels wide (1078 px for a 1080 px panel at 2.625: innerWidth 411). Pass --scale only if you force another scale factor yourself.

    tools/persona_display.py --binary build/src/out/Default/chrome \\
        --fingerprint=alice --fingerprint-platform=windows -- \\
        build/src/out/Default/chrome --fingerprint=alice --fingerprint-platform=windows

    # or around a harness that launches the browser itself
    tools/persona_display.py --fingerprint=testseed --fingerprint-platform=linux -- \\
        tools/stealth_audit.py --seed testseed --platform linux --interact

Needs Xvfb (package xvfb) and a window manager on PATH (openbox, fluxbox, xfwm4, icewm,
matchbox-window-manager, metacity), or --wm "<command>". Persona switches go before `--`; they
only select the screen and are not added to the command.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WMS = ["openbox", "fluxbox", "xfwm4", "icewm", "matchbox-window-manager", "metacity"]

# Openbox without decorations: Chrome draws its own frame, and a border from the window manager
# would make the content area narrower than the persona's window (a phone has none at all).
# A phone persona's window is also maximized: a phone's browser fills the screen, and Chrome
# drops its own window border only for a maximized window.
OPENBOX_RC = """<?xml version="1.0" encoding="UTF-8"?>
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <applications><application class="*"><decor>no</decor>{maximized}</application></applications>
</openbox_config>
"""


def persona_screen(binary: str, persona_flags: list[str]) -> tuple[int, int, float, bool]:
    out = subprocess.run([binary, "--clearcote-validate-persona=current", *persona_flags],
                         capture_output=True, text=True, timeout=60).stdout
    m = re.search(r"screen=(\d+)x(\d+).*?dpr=([\d.]+)", out)
    if not m:
        raise SystemExit(f"could not read the persona screen from {binary}:\n{out[:400]}")
    mobile = re.search(r"\bmobile=1\b", out) is not None
    return int(m.group(1)), int(m.group(2)), float(m.group(3)), mobile


def free_display() -> int:
    for n in range(90, 200):
        if not Path(f"/tmp/.X11-unix/X{n}").exists() and not Path(f"/tmp/.X{n}-lock").exists():
            return n
    raise SystemExit("no free X display number")


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        print(__doc__)
        return 2
    cut = argv.index("--")
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--binary", default=str(REPO / "build/src/out/Default/chrome"))
    ap.add_argument("--wm", help="window manager command (default: the first of %s on PATH)"
                    % ", ".join(WMS))
    ap.add_argument("--depth", default="24")
    ap.add_argument("--scale", type=float, default=None,
                    help="X screen pixels per CSS pixel (default: 1 for a desktop persona; for a "
                         "phone, the scale the browser forces, floor(width x dpr) / width, 1017)")
    args, persona = ap.parse_known_args(argv[:cut])
    command = argv[cut + 1:]
    if not command:
        raise SystemExit("nothing to run after --")
    if not any(f.startswith("--fingerprint") for f in persona):
        raise SystemExit("pass the persona switches (--fingerprint=..., --fingerprint-platform=...)")

    w, h, dpr, mobile = persona_screen(args.binary, persona)
    import math
    scale = args.scale
    if scale is None:
        # A phone (1017) and a macOS persona (1025, Retina) rasterise at their ratio.
        mac = any(a == "--fingerprint-platform=macos" for a in persona)
        scale = (math.floor(w * dpr) / w) if (mac and dpr > 1) else 1.0
        if mobile and dpr > 1:
            scale = dpr  # 1051: a phone rasterises at exactly its ratio
    pw, ph = math.ceil(w * scale), math.ceil(h * scale)
    if mobile and dpr > 1 and args.scale is None:
        # 1051: the phone's real panel is CSS size x dpr down to a multiple of 4 (412 x 915 at
        # 2.625 -> 1080 x 2400; 360 x 780 at 3 -> 1080 x 2340), and a phone's layout viewport is
        # the whole CSS pixels that fit it (1080 / 2.625 = 411.43 -> innerWidth 411). A desktop
        # window's size is whole DIPs, rounded up from pixels, so the X screen is made exactly
        # floor(panel / dpr) DIPs wide (1078 px -> 411), which gives innerWidth 411 next to
        # screen.width 412 as on the phone (visualViewport.width 411.05, the phone 411.43).
        panel_w = int(w * dpr) // 4 * 4
        pw, ph = math.floor(math.floor(panel_w / dpr) * dpr), int(h * dpr) // 4 * 4
    wm = args.wm or next((x for x in WMS if shutil.which(x)), None)
    if not wm:
        raise SystemExit("no window manager found; install openbox or pass --wm")
    if not shutil.which("Xvfb"):
        raise SystemExit("Xvfb not found; install the xvfb package")

    # Several instances may start at once and pick the same free number: Xvfb then exits at
    # once (display in use), and the next number is tried.
    xvfb, n = None, None
    for _ in range(20):
        n = free_display()
        cand = subprocess.Popen(["Xvfb", f":{n}", "-screen", "0", f"{pw}x{ph}x{args.depth}",
                                 "-nolisten", "tcp"], stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        for _ in range(100):
            if cand.poll() is not None or Path(f"/tmp/.X11-unix/X{n}").exists():
                break
            time.sleep(0.05)
        time.sleep(0.2)
        if cand.poll() is None:
            xvfb = cand
            break
    if xvfb is None:
        raise SystemExit("could not start Xvfb")
    display = f":{n}"
    procs = [xvfb]
    try:
        env = dict(os.environ, DISPLAY=display)
        if "openbox" in wm:
            rc = tempfile.NamedTemporaryFile("w", suffix=".xml", delete=False)
            rc.write(OPENBOX_RC.format(
                maximized="<maximized>yes</maximized>" if mobile else ""))
            rc.close()
            wm = f"{wm} --config-file {rc.name}"
        procs.append(subprocess.Popen(wm, shell=True, env=env, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, start_new_session=True))
        time.sleep(1.0)
        print(f"persona_display: {display} {pw}x{ph} (persona {w}x{h}, reported dpr {dpr}), "
              f"wm: {wm}",
              file=sys.stderr, flush=True)
        return subprocess.call(command, env=env)
    finally:
        for p in reversed(procs):
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGTERM) if p is not xvfb else p.terminate()
                p.wait(timeout=5)
            except Exception:
                p.kill()


if __name__ == "__main__":
    sys.exit(main())
