#!/usr/bin/env python3
"""Compare camchrome's TLS ClientHello and HTTP/2 opening with stock Chrome's, locally.

A local TLS server records every connection's ClientHello (cipher suites, extensions, groups,
key shares, signature algorithms, ALPN, ALPS, certificate compression, ECH GREASE) and the
HTTP/2 connection preface that follows (SETTINGS, WINDOW_UPDATE, the navigation's HEADERS
priority and header order: the Akamai h2 fingerprint). Each browser loads a page from it a few
times with a fresh profile; the host name is mapped to the server with --host-resolver-rules,
so the ClientHello carries a real SNI as it does on the internet.

What is compared is what does not change per connection in real Chrome: GREASE values and the
extension order (Chrome permutes it per connection) are normalized away, as are the
resumption-only extensions (pre_shared_key, early_data) and the ECH GREASE length.

    xvfb-run -a tools/tls_compare.py \\
        --stock build/ref/158.0.8127.107/chrome-linux64/chrome \\
        --camchrome build/src/out/Default/chrome \\
        [--extra label=/path/to/chrome[,--flag,...]] [--out build/tls-compare]

The reference is real Chrome stable. Chrome for Testing applies
testing/variations/fieldtrial_testing_config.json, which real Chrome does not (it gets the
server's variations seed instead), and that config turns on AddTLSServerHandshakePadding:
extension 4832 in every ClientHello. So the stock binary runs with --disable-field-trial-config.
A google-chrome-stable package unpacked with `dpkg -x` works as --stock too (no testing
config there; the flag is harmless). Before trusting a new major, check that no live variations
study changes the ClientHello: see docs/FINGERPRINT-TESTS.md "TLS and HTTP/2".

Header names need the `hpack` package (pip install hpack); without it the h2 header order is
skipped and everything else is still compared. Exits 1 when camchrome's fingerprint (with and
without a persona) differs from stock's.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

try:
    import hpack  # type: ignore
except ImportError:  # header order is skipped
    hpack = None

RESUMPTION_EXTS = {41, 42}  # pre_shared_key, early_data: only on a resumed session
EXT_NAMES = {
    0: "server_name", 5: "status_request", 10: "supported_groups", 11: "ec_point_formats",
    13: "signature_algorithms", 16: "alpn", 18: "signed_certificate_timestamp",
    23: "extended_master_secret", 27: "compress_certificate", 35: "session_ticket",
    41: "pre_shared_key", 43: "supported_versions", 45: "psk_key_exchange_modes",
    51: "key_share", 4832: "server_padding", 17513: "alps_old", 17613: "alps",
    51764: "trust_anchors", 65037: "encrypted_client_hello", 65281: "renegotiation_info",
}


def is_grease(v: int) -> bool:
    return (v & 0x0F0F) == 0x0A0A and (v >> 8) == (v & 0xFF)


def g(v: int):
    return "GREASE" if is_grease(v) else v


def u16s(b: bytes) -> list[int]:
    return [struct.unpack(">H", b[i:i + 2])[0] for i in range(0, len(b) - 1, 2)]


def parse_client_hello(rec: bytes) -> dict:
    p = rec[9:]  # record header (5) + handshake header (4)
    i = 2 + 32
    i += 1 + p[i]
    n = struct.unpack(">H", p[i:i + 2])[0]
    ciphers = u16s(p[i + 2:i + 2 + n])
    i += 2 + n
    i += 1 + p[i]
    end = i + 2 + struct.unpack(">H", p[i:i + 2])[0]
    i += 2
    exts, info = [], {}
    while i + 4 <= end:
        t, n = struct.unpack(">HH", p[i:i + 4])
        d = p[i + 4:i + 4 + n]
        i += 4 + n
        exts.append(t)
        if is_grease(t):
            continue
        if t == 0:
            info["sni"] = d[5:].decode(errors="replace")
        elif t == 10:
            info["groups"] = [g(x) for x in u16s(d[2:])]
        elif t == 11:
            info["ec_point_formats"] = list(d[1:])
        elif t == 13:
            info["sig_algs"] = [g(x) for x in u16s(d[2:])]
        elif t == 16:
            out, j = [], 2
            while j < len(d):
                out.append(d[j + 1:j + 1 + d[j]].decode())
                j += 1 + d[j]
            info["alpn"] = out
        elif t == 43:
            info["versions"] = [g(x) for x in u16s(d[1:])]
        elif t == 45:
            info["psk_modes"] = list(d[1:])
        elif t == 51:
            shares, j = [], 2
            while j + 4 <= len(d):
                grp, kl = struct.unpack(">HH", d[j:j + 4])
                shares.append([g(grp), kl])
                j += 4 + kl
            info["key_shares"] = shares
        elif t == 27:
            info["cert_compression"] = u16s(d[1:])
        elif t in (17513, 17613):
            info["alps"] = [t, d.hex()]
        elif t == 65037:
            info["ech_grease_len"] = n
    real_exts = [e for e in exts if not is_grease(e)]
    real_ciphers = [c for c in ciphers if not is_grease(c)]
    ver = max((v for v in info.get("versions", []) if v != "GREASE"), default=0x0303)
    alpn = (info.get("alpn") or [""])[0]
    sha12 = lambda s: hashlib.sha256(s.encode()).hexdigest()[:12]  # noqa: E731
    ja4 = "t{}{}{:02d}{:02d}{}_{}_{}".format(
        {0x0304: "13", 0x0303: "12"}.get(ver, "00"), "d" if "sni" in info else "i",
        len(real_ciphers), len(real_exts), (alpn[0] + alpn[-1]) if alpn else "00",
        sha12(",".join(f"{c:04x}" for c in sorted(real_ciphers))),
        sha12(",".join(f"{e:04x}" for e in sorted(e for e in real_exts if e not in (0, 16)))
              + "_" + ",".join(f"{s:04x}" for s in info.get("sig_algs", []) if s != "GREASE")))
    return {"ja4": ja4, "ciphers": [g(c) for c in ciphers], "extensions_wire": [g(e) for e in exts],
            **info}


def read_exact(s, n: int) -> bytes:
    b = b""
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c:
            raise EOFError
        b += c
    return b


def read_h2(t) -> dict:
    if read_exact(t, 24) != b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n":
        raise ValueError("no h2 preface")
    res: dict = {"settings": None, "window_update": None, "priority_frames": 0}
    dec = hpack.Decoder() if hpack else None
    for _ in range(16):
        hdr = read_exact(t, 9)
        n, typ, flags = int.from_bytes(hdr[:3], "big"), hdr[3], hdr[4]
        sid = int.from_bytes(hdr[5:9], "big") & 0x7FFFFFFF
        body = read_exact(t, n)
        if typ == 4 and not flags & 1:
            res["settings"] = [[int.from_bytes(body[i:i + 2], "big"), int.from_bytes(body[i + 2:i + 6], "big")]
                               for i in range(0, n, 6)]
            t.sendall(b"\x00\x00\x00\x04\x00\x00\x00\x00\x00\x00\x00\x00\x04\x01\x00\x00\x00\x00")
        elif typ == 8 and sid == 0:
            res["window_update"] = int.from_bytes(body, "big") & 0x7FFFFFFF
        elif typ == 2:
            res["priority_frames"] += 1
        elif typ == 1:
            j = 1 if flags & 8 else 0
            if flags & 0x20:
                dep = int.from_bytes(body[j:j + 4], "big")
                res["headers_priority"] = [dep >> 31, dep & 0x7FFFFFFF, body[j + 4] + 1]
                j += 5
            if dec:
                pad = body[0] if flags & 8 else 0
                names = [k.decode() if isinstance(k, bytes) else k for k, _ in dec.decode(body[j:n - pad])]
                res["headers"] = names
            res["navigation"] = True
            break
    return res


class Server:
    def __init__(self, workdir: Path):
        key, cert = workdir / "key.pem", workdir / "cert.pem"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key),
                        "-out", str(cert), "-days", "2", "-subj", "/CN=tls.test",
                        "-addext", "subjectAltName=DNS:*.tls.test"], check=True, capture_output=True)
        self.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.ctx.load_cert_chain(cert, key)
        self.ctx.set_alpn_protocols(["h2", "http/1.1"])
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(64)
        self.port = self.sock.getsockname()[1]
        self.records: list[dict] = []
        self.lock = threading.Lock()
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self):
        while True:
            c, _ = self.sock.accept()
            threading.Thread(target=self._handle, args=(c,), daemon=True).start()

    def _handle(self, c):
        try:
            c.settimeout(10)
            hdr = b""
            while len(hdr) < 5:
                hdr = c.recv(5, socket.MSG_PEEK)
            want = 5 + struct.unpack(">H", hdr[3:5])[0]
            rec = b""
            while len(rec) < want:
                rec = c.recv(want, socket.MSG_PEEK)
            r = parse_client_hello(rec)
            try:
                t = self.ctx.wrap_socket(c, server_side=True)
                if t.selected_alpn_protocol() == "h2":
                    r["h2"] = read_h2(t)
                t.close()
            except (OSError, ValueError, EOFError):
                pass
            with self.lock:
                self.records.append(r)
        except (OSError, ValueError, EOFError, IndexError, struct.error):
            pass
        finally:
            c.close()


def normalize(r: dict) -> dict:
    """What real Chrome keeps the same on every connection."""
    exts = sorted({e for e in r["extensions_wire"] if e != "GREASE"} - RESUMPTION_EXTS)
    h2 = r.get("h2") or {}
    return {
        "ciphers": r["ciphers"],
        "extensions": [f"{e} {EXT_NAMES.get(e, '?')}" for e in exts],
        "grease_first_extension": r["extensions_wire"][0] == "GREASE",
        "groups": r.get("groups"), "key_shares": r.get("key_shares"),
        "sig_algs": r.get("sig_algs"), "versions": r.get("versions"), "alpn": r.get("alpn"),
        "alps": r.get("alps"), "cert_compression": r.get("cert_compression"),
        "psk_modes": r.get("psk_modes"), "ec_point_formats": r.get("ec_point_formats"),
        "ech_grease": "ech_grease_len" in r,
        **({"h2_settings": h2.get("settings"), "h2_window_update": h2.get("window_update"),
            "h2_priority_frames": h2.get("priority_frames"), "h2_headers_priority": h2.get("headers_priority"),
            "h2_header_order": h2.get("headers")} if h2.get("navigation") else {}),
    }


def run_browser(server: Server, label: str, binary: str, flags: list[str], runs: int, wait: float) -> list[dict]:
    out = []
    for i in range(runs):
        host = f"{label}-{i}.tls.test"
        profile = tempfile.mkdtemp(prefix="tlscmp-")
        before = len(server.records)
        proc = subprocess.Popen(
            [binary, f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
             "--ignore-certificate-errors", f"--host-resolver-rules=MAP *.tls.test 127.0.0.1:{server.port}",
             *flags, f"https://{host}/"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(wait)
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
        shutil.rmtree(profile, ignore_errors=True)
        with server.lock:
            out += [r for r in server.records[before:] if r.get("sni") == host]
    return out


def merged(records: list[dict]) -> dict[str, list[str]]:
    """Field -> sorted distinct values. h2 fields from navigations only."""
    fields: dict[str, set[str]] = {}
    for r in records:
        for k, v in normalize(r).items():
            fields.setdefault(k, set()).add(json.dumps(v))
    return {k: sorted(v) for k, v in fields.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stock", required=True, help="stock Chrome (Chrome for Testing or google-chrome-stable)")
    ap.add_argument("--camchrome", required=True)
    ap.add_argument("--extra", action="append", default=[],
                    help="label=/path/to/chrome[,--flag,...]: another browser to show next to stock")
    ap.add_argument("--seed", default="4242")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--wait", type=float, default=8.0, help="seconds each launch stays open")
    ap.add_argument("--out", default="build/tls-compare")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    server = Server(out)
    common = ["--no-sandbox", "--window-size=1280,800"]
    configs = [
        ("stock", a.stock, [*common, "--disable-field-trial-config"], True),
        ("cam-noflag", a.camchrome, common, True),
        ("cam-windows", a.camchrome, [*common, f"--fingerprint={a.seed}", "--fingerprint-platform=windows"], True),
        ("cam-android", a.camchrome, [*common, f"--fingerprint={a.seed}", "--fingerprint-platform=android"], True),
    ]
    for spec in a.extra:
        label, _, rest = spec.partition("=")
        binary, *flags = rest.split(",")
        configs.append((label, binary, [*common, *flags], False))
    results, ok = {}, True
    for label, binary, flags, gating in configs:
        recs = run_browser(server, label, binary, flags, a.runs, a.wait)
        results[label] = recs
        print(f"{label}: {len(recs)} connections, JA4 {sorted({r['ja4'].split('_')[0] for r in recs})}", flush=True)
    (out / "connections.json").write_text(json.dumps(results, indent=1))
    ref = merged(results["stock"])
    if not results["stock"]:
        print("no connections from stock: is the binary runnable here (xvfb-run)?")
        return 2
    if hpack is None:
        print("note: hpack not installed, h2 header order not compared")
    for label, _, _, gating in configs[1:]:
        recs = results[label]
        if not recs:
            print(f"\n{label}: NO CONNECTIONS")
            ok = ok and not gating
            continue
        m = merged(recs)
        diffs = {k: (ref.get(k), m.get(k)) for k in sorted(set(ref) | set(m)) if ref.get(k) != m.get(k)}
        # Each distinct value set must be the same; a value seen on one side only is a difference.
        print(f"\n{label}: " + ("identical to stock" if not diffs else f"{len(diffs)} field(s) differ"))
        for k, (s, c) in diffs.items():
            print(f"  {k}\n    stock: {' | '.join(s or ['-'])[:300]}\n    {label}: {' | '.join(c or ['-'])[:300]}")
        if diffs and gating:
            ok = False
    print("\nPASS" if ok else "\nFAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
