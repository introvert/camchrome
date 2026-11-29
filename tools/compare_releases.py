#!/usr/bin/env python3
"""Compare the release checks of the previous release and the candidate.

Takes two directories written by tools/release_check.py and reports, per check:

    regressed  passed (or agreed) on the previous release, fails on the candidate
    fixed      failed on the previous release, passes on the candidate
    added      only the candidate has it (a new check)

For the Clearcote audit, a finding is a check that disagrees: a finding that only the
candidate has is a regression, one that only the previous release had is fixed.

    python3 tools/compare_releases.py build/rc/prev build/rc/new [--markdown]
        [--waive "<file>:<check>=<reason>"]

Exits 1 while a regression is not waived. A waiver needs a reason, which goes into the
changelog: it says the failure is the host's or the tool's, not the browser's, after the
check was rerun on both builds.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PASSING = {"PASS", "XFAIL", "SKIP"}  # XFAIL/SKIP are not this build's failures


def load_checks(path: Path) -> dict[str, str]:
    """check id -> 'PASS' or 'FAIL' for any of the result formats."""
    data = json.loads(path.read_text())
    name = path.name
    if name.startswith("audit-"):
        # Every finding is a disagreeing check; the rest of the scored checks agree.
        return {f: "FAIL" for f in data.get("findings") or []}
    if name.startswith("fp-"):
        return {c["id"]: c["status"] for c in data["checks"]}
    if name == "net.json":
        return {c["id"]: c["status"] for c in data}
    if name == "ua.json":
        return {k: ("FAIL" if v.get("errors") else "PASS") for k, v in data.items()}
    raise SystemExit(f"unknown result file: {path}")


def validator_errors(path: Path) -> int | None:
    m = re.findall(r"(\d+) error", path.read_text(errors="replace"))
    return int(m[-1]) if m else None


def summary(path: Path) -> str:
    data = json.loads(path.read_text())
    if path.name.startswith("audit-"):
        return f"{data.get('agree')}/{data.get('scored')} agree"
    checks = load_checks(path)
    passed = sum(s == "PASS" for s in checks.values())
    failed = sum(s not in PASSING for s in checks.values())
    return f"{passed} pass, {failed} fail"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("previous", type=Path)
    ap.add_argument("candidate", type=Path)
    ap.add_argument("--waive", action="append", default=[], metavar="FILE:CHECK=REASON")
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()

    waivers: dict[str, str] = {}
    for w in args.waive:
        key, sep, reason = w.partition("=")
        if not sep or not reason.strip() or ":" not in key:
            raise SystemExit(f"--waive needs FILE:CHECK=REASON, got {w!r}")
        waivers[key.strip()] = reason.strip()

    b = "- " if args.markdown else "  "
    blocking: list[str] = []
    rows: list[str] = []
    lines: list[str] = []
    files = sorted({p.name for d in (args.previous, args.candidate) for p in d.glob("*.json")})
    if not files:
        raise SystemExit("no results in either directory")
    for name in files:
        prev_p, new_p = args.previous / name, args.candidate / name
        if not new_p.exists():
            blocking.append(f"{name}: missing on the candidate")
            continue
        new = load_checks(new_p)
        prev = load_checks(prev_p) if prev_p.exists() else {}
        audit = name.startswith("audit-")
        rows.append(f"| {name.removesuffix('.json')} | "
                    f"{summary(prev_p) if prev_p.exists() else 'n/a'} | {summary(new_p)} |")
        for check in sorted(set(prev) | set(new)):
            before, after = prev.get(check, "PASS" if audit else None), new.get(check, "PASS" if audit else None)
            key = f"{name}:{check}"
            if after is not None and after not in PASSING and (before is None or before in PASSING):
                kind = "new check fails" if before is None else "regressed"
                if key in waivers:
                    lines.append(f"{b}waived {kind}: `{key}`: {waivers[key]}")
                else:
                    blocking.append(f"{kind}: {key}")
            elif before is not None and before not in PASSING and after in PASSING:
                lines.append(f"{b}fixed: `{key}`")
            elif before is not None and before not in PASSING and after is not None and after not in PASSING:
                lines.append(f"{b}fails on both: `{key}`")

    for name in sorted({p.name for p in args.candidate.glob("validator-*.txt")}):
        before = validator_errors(args.previous / name) if (args.previous / name).exists() else None
        after = validator_errors(args.candidate / name)
        rows.append(f"| {name.removesuffix('.txt')} | {before} errors | {after} errors |")
        if after is None or (after > 0 and (before is None or after > before)):
            blocking.append(f"{name}: {after} errors (previous {before})")

    print("| Check | Previous | Candidate |\n|---|---|---|")
    print("\n".join(rows))
    print()
    print("\n".join(lines) if lines else "No check changed outcome apart from regressions below.")
    if blocking:
        print("\nNOT RELEASABLE:")
        for item in blocking:
            print(f"{b}{item}")
        return 1
    print("\nNo regressions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
