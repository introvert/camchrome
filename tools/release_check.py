#!/usr/bin/env python3
"""Run every release check on one browser and keep the results in one directory.

Run it on the previous release and on the candidate, on the same host, then compare
the two directories with tools/compare_releases.py (docs/RELEASING.md):

    python3 tools/release_check.py --binary <unpacked release>/chrome --out build/rc/prev
    python3 tools/release_check.py --binary <candidate>/chrome        --out build/rc/new
    python3 tools/compare_releases.py build/rc/prev build/rc/new

Writes, per persona (windows linux android macos):
    audit-<persona>.txt/.json   Clearcote audit (tools/stealth_audit.py --interact)
    fp-<persona>.json           tools/fingerprint_selftest.py --platform <persona>
and once:
    ua.json, net.json           tools/ua_selftest.py, tools/network_selftest.py
    validator-<persona>.txt     persona_validator_cli, when --validator is given
    library-selftest.log        tools/fingerprint_library.py selftest, when --validator is given
Each tool's console output is kept beside its result as <name>.log.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PERSONAS = ("windows", "linux", "android", "macos")


def run(cmd: list[str], log: Path, env: dict, timeout: float) -> int:
    print("$ " + " ".join(cmd), flush=True)
    with log.open("w") as f:
        try:
            code = subprocess.run(cmd, cwd=REPO, env=env, stdout=f, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            f.write(f"\nTIMEOUT after {timeout}s\n")
            code = 124
    tail = log.read_text(errors="replace").strip().splitlines()[-1:] or [""]
    print(f"  exit {code}: {tail[0][:160]}", flush=True)
    return code


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--binary", required=True, help="the chrome binary of an unpacked build")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--personas", default=",".join(PERSONAS))
    ap.add_argument("--seed-prefix", default="rc", help="the same prefix on both runs keeps personas equal")
    ap.add_argument("--validator", help="persona_validator_cli of the same build")
    ap.add_argument("--wm", default=str(REPO / "build/wm/openbox.sh"),
                    help="window manager script for tools/persona_display.py")
    ap.add_argument("--fonts-conf", default=str(REPO / "build/fonts-persona/fonts.conf"),
                    help="FONTCONFIG_FILE with the persona fonts (scripts install-persona-fonts.sh)")
    ap.add_argument("--skip", default="", help="comma-separated: audit,fp,ua,net,validator")
    args = ap.parse_args()

    binary = str(Path(args.binary).resolve())
    if not os.access(binary, os.X_OK):
        print(f"not an executable: {binary} (extract releases with tar, which keeps modes)", file=sys.stderr)
        return 2
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    skip = set(filter(None, args.skip.split(",")))
    env = dict(os.environ)
    if Path(args.fonts_conf).exists():
        env["FONTCONFIG_FILE"] = args.fonts_conf
    else:
        print(f"warning: {args.fonts_conf} missing; persona text checks will differ from a release run")
    py = sys.executable
    failures = 0

    for p in args.personas.split(","):
        seed = f"{args.seed_prefix}{p}"
        if "audit" not in skip:
            cmd = [py, "tools/persona_display.py", "--wm", args.wm, "--binary", binary,
                   f"--fingerprint={seed}", f"--fingerprint-platform={p}", "--",
                   py, "tools/stealth_audit.py", "--binary", binary, "--seed", seed,
                   "--platform", p, "--interact", "--out", str(out / f"audit-{p}.txt")]
            failures += run(cmd, out / f"audit-{p}.log", env, 900) != 0
        if "fp" not in skip:
            cmd = ["xvfb-run", "-a", py, "tools/fingerprint_selftest.py", "--binary", binary,
                   "--platform", p, "--json", str(out / f"fp-{p}.json")]
            failures += run(cmd, out / f"fp-{p}.log", env, 900) != 0
        if args.validator and "validator" not in skip:
            cmd = [args.validator, "--clearcote-validate-persona=5000", f"--fingerprint-platform={p}"]
            failures += run(cmd, out / f"validator-{p}.txt", env, 900) != 0

    if "ua" not in skip:
        failures += run(["xvfb-run", "-a", py, "tools/ua_selftest.py", "--binary", binary,
                         "--json", str(out / "ua.json")], out / "ua.log", env, 900) != 0
    if "net" not in skip:
        failures += run(["xvfb-run", "-a", py, "tools/network_selftest.py", "--binary", binary,
                         "--json", str(out / "net.json")], out / "net.log", env, 900) != 0

    # The persona library's own self-test (CI runs it too): its fixtures must still import
    # through this build's validator. It has no previous-release baseline; any failure blocks.
    if args.validator and "validator" not in skip:
        failures += run([py, "tools/fingerprint_library.py", "selftest", "--validator",
                         args.validator], out / "library-selftest.log", env, 900) != 0

    (out / "binary.txt").write_text(binary + "\n")
    print(f"\n{failures} check run(s) reported failures; compare with tools/compare_releases.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
