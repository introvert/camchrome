#!/usr/bin/env python3
"""Read the surfaces GitHub issue #28 lists, on camchrome or on a browser that is already running.

Issue #28 compares what Google sees from camchrome with real Chrome on six surfaces:
navigator.platform, navigator.connection, window geometry, the desktop-site viewport, WebRTC ICE
candidates and version claims (UA, UA-CH, userAgentData). This reads all of them from one page so
two browsers can be diffed field by field (and, since 1052, font names and generic font widths):

    tools/coherence_probe.py --attach 9333 --out build/coherence/emu.json   # emulator Chromium
    tools/coherence_probe.py --binary build/src/out/Default/chrome --seed s1 --platform android \\
        --out build/coherence/cam-android-s1.json

    tools/coherence_probe.py --diff build/coherence/emu.json build/coherence/cam-android-s1.json fonts,window

The page is https://example.com/ (and https://www.iana.org/ for the per-host connection noise
real Chrome adds). WebRTC gathers for 4 s with a data channel only, the way a page without camera
permission does, and lists every candidate's type, protocol and address.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cdp import AttachedBrowser, Browser  # noqa: E402

PROBE = r"""(async () => {
  const o = {};
  o.userAgent = navigator.userAgent;
  o.platform = navigator.platform;
  o.appVersion = navigator.appVersion;
  try {
    const d = navigator.userAgentData;
    o.uaData = d && Object.assign({brands: d.brands, mobile: d.mobile, platform: d.platform},
      await d.getHighEntropyValues(['architecture', 'bitness', 'model', 'platformVersion',
        'uaFullVersion', 'fullVersionList', 'wow64', 'formFactors']));
  } catch (e) { o.uaData = 'err ' + e.name; }
  const c = navigator.connection;
  o.connection = c && {type: c.type, effectiveType: c.effectiveType, rtt: c.rtt,
                       downlink: c.downlink, downlinkMax: c.downlinkMax, saveData: c.saveData};
  o.window = {innerWidth, innerHeight, outerWidth, outerHeight, screenX, screenY,
              devicePixelRatio,
              screen: {width: screen.width, height: screen.height, availWidth: screen.availWidth,
                       availHeight: screen.availHeight, availTop: screen.availTop,
                       orientation: screen.orientation && screen.orientation.type},
              visualViewport: visualViewport && {width: visualViewport.width,
                height: visualViewport.height, scale: visualViewport.scale},
              clientWidth: document.documentElement.clientWidth,
              meta_viewport: !!document.querySelector('meta[name=viewport]')};
  o.webrtc = await new Promise(resolve => {
    const out = [];
    let pc;
    try { pc = new RTCPeerConnection({iceServers: [{urls: 'stun:stun.l.google.com:19302'}]}); }
    catch (e) { return resolve({error: String(e)}); }
    pc.createDataChannel('x');
    pc.onicecandidate = e => {
      if (!e.candidate || !e.candidate.candidate) return;
      const f = e.candidate.candidate.split(' ');
      out.push({type: f[7], protocol: f[2], address: f[4], port: +f[5],
                ipv6: (f[4] || '').includes(':'), mdns: /\.local$/.test(f[4] || ''),
                raw: e.candidate.candidate});
    };
    pc.createOffer().then(d => pc.setLocalDescription(d)).catch(e => out.push({error: String(e)}));
    setTimeout(() => { try { pc.close(); } catch (e) {} resolve(out); }, 4000);
  });
  // Font detection the way fingerprinting scripts do it: a family against each generic
  // (monospace, serif, sans-serif) at 72 px; '1' where the width differs from the generic's.
  // And the generic families' own widths, in canvas and in page text.
  o.fonts = (() => {
    const x = document.createElement('canvas').getContext('2d'), t = 'mmmmmmmmmmlliWQ@';
    const bases = ['monospace', 'serif', 'sans-serif'];
    const w = f => { x.font = '72px ' + f; return x.measureText(t).width; };
    const base = bases.map(w), names = {};
    for (const f of FONT_NAMES) names[f] = bases.map((b, i) => w('"' + f + '",' + b) !== base[i] ? 1 : 0).join('');
    const dom = f => { const e = document.createElement('span');
      e.style.cssText = 'font-size:72px;position:absolute;white-space:nowrap;font-family:' + (f || 'initial');
      e.textContent = t; document.body.appendChild(e); const r = +e.getBoundingClientRect().width.toFixed(2); e.remove(); return r; };
    const generic = {};
    for (const g of ['', 'serif', 'sans-serif', 'monospace', 'system-ui', 'cursive', 'fantasy']) generic[g || 'unstyled'] = dom(g);
    return {canvas_base: base.map(v => +v.toFixed(2)), names, generic};
  })();
  o.features = {
    // JS features that arrived in recent majors; a claimed version must not run ahead of them.
    'Iterator.concat': typeof Iterator !== 'undefined' && typeof Iterator.concat === 'function',
    'Math.sumPrecise': typeof Math.sumPrecise === 'function',
    'Error.isError': typeof Error.isError === 'function',
    'Uint8Array.fromBase64': typeof Uint8Array.fromBase64 === 'function',
    'RegExp.escape': typeof RegExp.escape === 'function',
    'Promise.try': typeof Promise.try === 'function',
  };
  return o;
})()"""

PROBE = PROBE.replace("FONT_NAMES", '["sans-serif-condensed", "sans-serif-medium", "sans-serif-light", "sans-serif-thin", "sans-serif-black", "sans-serif-condensed-medium", "sans-serif-condensed-light", "serif-monospace", "casual", "cursive", "sans-serif-smallcaps", "source-sans-pro", "source-sans-pro-semi-bold", "Roboto", "Roboto Flex", "Noto Serif", "Noto Sans", "Droid Sans Mono", "Droid Sans", "Cutive Mono", "Coming Soon", "Dancing Script", "Carrois Gothic SC", "Arial", "Helvetica", "Tahoma", "Verdana", "Times", "Times New Roman", "Palatino", "Georgia", "Baskerville", "Goudy", "fantasy", "ITC Stone Serif", "sans-serif-monospace", "Monaco", "Courier", "Courier New", "Google Sans", "Google Sans Text", "Product Sans", "Noto Color Emoji", "Calibri", "Segoe UI", "Liberation Sans", "DejaVu Sans", "Arimo", "Tinos", "Cousine", "Comic Neue", "Ubuntu", "Cambria", "Consolas", "Menlo", "Helvetica Neue", "SF Pro Text", "Apple Chancery", "Papyrus"]')

CONN = r"""(() => { const c = navigator.connection;
  return c && {host: location.host, rtt: c.rtt, downlink: c.downlink, effectiveType: c.effectiveType}; })()"""


def run(cdp) -> dict:
    cdp.call("Page.enable")
    res = {}
    cdp.call("Page.navigate", {"url": "https://example.com/"})
    cdp.wait_for("document.readyState === 'complete'", timeout=60)
    res["probe"] = cdp.evaluate(PROBE)
    res["connection_by_host"] = [cdp.evaluate(CONN)]
    cdp.call("Page.navigate", {"url": "https://www.iana.org/help/example-domains"})
    cdp.wait_for("document.readyState === 'complete' && location.host === 'www.iana.org'", timeout=60)
    res["connection_by_host"].append(cdp.evaluate(CONN))
    return res


def flatten(v, prefix=""):
    if isinstance(v, dict):
        for k, x in v.items():
            yield from flatten(x, f"{prefix}.{k}" if prefix else str(k))
    else:
        yield prefix, v


def diff(ref: str, other: str, keys: str) -> int:
    """Print the fields that differ between two probe files (only under `keys`, comma-separated)."""
    a = dict(flatten(json.loads(Path(ref).read_text())["probe"]))
    b = dict(flatten(json.loads(Path(other).read_text())["probe"]))
    wanted = [k for k in keys.split(",") if k]
    shown = same = 0
    for k in sorted(set(a) | set(b)):
        if wanted and not any(k == w or k.startswith(w + ".") for w in wanted):
            continue
        if a.get(k) == b.get(k):
            same += 1
        else:
            shown += 1
            print(f"{k:45} {json.dumps(a.get(k))[:70]:72} {json.dumps(b.get(k))[:70]}")
    print(f"{same} same, {shown} different")
    return 1 if shown else 0


def main() -> int:
    if len(sys.argv) >= 4 and sys.argv[1] == "--diff":
        return diff(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else "")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--binary")
    ap.add_argument("--attach", type=int, metavar="PORT")
    ap.add_argument("--seed", default="probe")
    ap.add_argument("--platform", choices=["windows", "macos", "linux", "android"])
    ap.add_argument("--flag", action="append", default=[], help="extra browser switch (repeatable)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.attach:
        browser = AttachedBrowser(args.attach)
    else:
        flags = [f"--fingerprint={args.seed}"] + args.flag
        if args.platform:
            flags.append(f"--fingerprint-platform={args.platform}")
        browser = Browser(args.binary, flags=flags)
    try:
        cdp = browser.open_page()
        res = run(cdp)
        cdp.close()
    finally:
        browser.stop()
    res["browser"] = browser.version
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
