#!/usr/bin/env python3
"""Search Google the way a person does and classify what comes back: real, degraded or blocked.

Opens google.com, accepts the consent page if one appears, clicks the search box, types the
query with trusted key events, presses Enter, then classifies the page:

  blocked   /sorry/ (the "unusual traffic" captcha) or a reCAPTCHA form
  degraded  the "enable JavaScript" retry page (httpservice/retry/enablejs, "having trouble
            accessing Google Search"), the basic HTML version (gbv=1), or a results page with
            fewer than 3 organic results
  real      a results page with organic results

It also records whether Google's BotGuard script (/js/bg/) loaded and whether an AI Overview
was shown. Run it on a launched camchrome (--binary + persona switches) or on a browser that
is already running (--attach PORT, e.g. the Android emulator's Chromium on 9333).

    tools/google_serp_check.py --binary build/src/out/Default/chrome --seed s1 --platform android \\
        --proxy http://host:port --proxy-auth user:pass --webrtc-ip <exit> --timezone <zone>
    tools/google_serp_check.py --attach 9333

Output: <out>/results.json and a screenshot per query.
"""

from __future__ import annotations

import argparse
import base64
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from cdp import AttachedBrowser, Browser  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
QUERIES = ["weather tomorrow", "how to tie a tie", "best pizza near me"]

CLASSIFY = r"""(() => {
  const t = document.body ? document.body.innerText : '';
  const res = performance.getEntriesByType('resource').map(e => e.name);
  // Desktop and mobile result pages differ in markup: count distinct outbound links (not to
  // Google's own hosts) whose anchor carries a visible title.
  const organic = new Set();
  // Mobile pages send result links through /goto?url= (desktop: direct or /url?q=).
  document.querySelectorAll('a[href]').forEach(a => {
    const raw = a.getAttribute('href');
    let h; try { h = new URL(a.href).hostname; } catch (e) { return; }
    const wrapped = /^\/(goto|url)\?/.test(raw);
    if (!wrapped && /(^|\.)(google\.[a-z.]+|gstatic\.com|googleusercontent\.com|blogger\.com)$/.test(h)) return;
    if ((a.innerText || '').trim().length >= 10 && a.getClientRects().length) organic.add(a.href);
  });
  return {
    url: location.href, title: document.title,
    sorry: location.pathname.startsWith('/sorry'),
    captcha: !!document.querySelector('#captcha-form, form[action*="sorry"], iframe[src*="recaptcha"]'),
    enablejs: /httpservice\/retry\/enablejs|\/enablejs/.test(location.href) ||
              /having trouble accessing Google Search|Turn on JavaScript to keep searching/i.test(t),
    basic: /[?&]gbv=1/.test(location.href) || !!document.querySelector('a[href*="gbv=2"]'),
    organic: organic.size,
    rso: !!document.querySelector('#rso'),
    botguard: res.some(n => /\/js\/bg\//.test(n)),
    ai_overview: /AI Overview/.test(t),
    head: t.slice(0, 200),
  };
})()"""


def verdict(c: dict) -> str:
    if not c:
        return "error"
    if c["sorry"] or c["captcha"]:
        return "blocked"
    if c["enablejs"] or c["basic"]:
        return "degraded"
    if c["organic"] >= 3:
        return "real"
    return "degraded"


def center_of(cdp, js_selector: str):
    return cdp.evaluate(
        "(() => { const e = %s; if (!e) return null; e.scrollIntoView({block: 'center'});"
        " const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"
        % js_selector)


def click(cdp, pos) -> None:
    x, y = pos
    cdp.call("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": x, "y": y})
    time.sleep(random.uniform(0.08, 0.2))
    for kind in ("mousePressed", "mouseReleased"):
        cdp.call("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": "left",
                                              "clickCount": 1})
        time.sleep(random.uniform(0.05, 0.12))


def type_text(cdp, text: str) -> None:
    for ch in text:
        cdp.call("Input.dispatchKeyEvent", {"type": "keyDown", "text": ch, "key": ch,
                                            "unmodifiedText": ch})
        cdp.call("Input.dispatchKeyEvent", {"type": "keyUp", "key": ch})
        time.sleep(random.uniform(0.06, 0.22))


def press_enter(cdp) -> None:
    for kind in ("rawKeyDown", "char", "keyUp"):
        p = {"type": kind, "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13,
             "nativeVirtualKeyCode": 13}
        if kind == "char":
            p["text"] = "\r"
        cdp.call("Input.dispatchKeyEvent", p)


def wait_loaded(cdp, timeout=30) -> None:
    cdp.wait_for("document.readyState === 'complete'", timeout=timeout)


def accept_consent(cdp) -> bool:
    pos = center_of(cdp, "[...document.querySelectorAll('button, [role=button], input[type=submit]')]"
                         ".find(b => /^(Accept all|I agree|Alle akzeptieren|Accepter tout|Aceptar todo)/i"
                         ".test((b.innerText || b.value || '').trim()))")
    if not pos:
        return False
    time.sleep(random.uniform(0.6, 1.2))
    click(cdp, pos)
    time.sleep(3)
    wait_loaded(cdp)
    return True


def search(cdp, query: str, out: Path, n: int) -> dict:
    r = {"query": query}
    try:
        cdp.call("Page.navigate", {"url": "https://www.google.com/"})
        time.sleep(2)
        wait_loaded(cdp)
        r["consent"] = accept_consent(cdp)
        box = None
        for _ in range(20):
            box = center_of(cdp, "document.querySelector('textarea[name=q], input[name=q]')")
            if box:
                break
            time.sleep(0.5)
        if not box:
            r["classify"] = cdp.evaluate(CLASSIFY)
            r["verdict"] = verdict(r["classify"]) if r["classify"]["sorry"] else "no-search-box"
            return r
        time.sleep(random.uniform(0.8, 1.6))
        click(cdp, box)
        time.sleep(random.uniform(0.4, 0.9))
        type_text(cdp, query)
        time.sleep(random.uniform(0.5, 1.2))
        press_enter(cdp)
        time.sleep(4)
        wait_loaded(cdp)
        time.sleep(3)
        r["classify"] = cdp.evaluate(CLASSIFY)
        r["verdict"] = verdict(r["classify"])
        try:
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            (out / f"q{n}.png").write_bytes(base64.b64decode(shot["data"]))
        except Exception:
            pass
    except Exception as e:
        r["error"] = str(e)[:300]
        r["verdict"] = "error"
    return r


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--binary")
    ap.add_argument("--attach", type=int, metavar="PORT")
    ap.add_argument("--seed", default="serp")
    ap.add_argument("--platform", choices=["windows", "macos", "linux", "android"])
    ap.add_argument("--proxy")
    ap.add_argument("--proxy-auth")
    ap.add_argument("--webrtc-ip")
    ap.add_argument("--timezone")
    ap.add_argument("--queries", default=",".join(QUERIES))
    ap.add_argument("--pause", type=float, default=20, help="seconds between searches")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.attach:
        browser = AttachedBrowser(args.attach)
    else:
        flags = [f"--fingerprint={args.seed}"]
        if args.platform:
            flags.append(f"--fingerprint-platform={args.platform}")
        if args.proxy:
            flags.append(f"--proxy-server={args.proxy}")
        if args.proxy_auth:
            flags.append(f"--proxy-auth={args.proxy_auth}")
        if args.webrtc_ip:
            flags.append(f"--webrtc-ip={args.webrtc_ip}")
        if args.timezone:
            flags.append(f"--timezone={args.timezone}")
        browser = Browser(args.binary, flags=flags, log_path=str(out / "browser.log"))
    results = []
    try:
        cdp = browser.open_page()
        cdp.call("Page.enable")
        for n, q in enumerate(args.queries.split(",")):
            if n:
                time.sleep(args.pause * random.uniform(0.8, 1.2))
            r = search(cdp, q, out, n)
            c = r.get("classify") or {}
            print(f"{r['verdict']:13} {q!r}: organic={c.get('organic')} botguard={c.get('botguard')} "
                  f"consent={r.get('consent')} url={(c.get('url') or '')[:90]}", flush=True)
            results.append(r)
        cdp.close()
    finally:
        browser.stop()
    (out / "results.json").write_text(json.dumps({"browser": browser.version, "results": results}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
