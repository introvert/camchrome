# camchrome: notes for agents

- Updating Chromium or checking upstreams: start with `docs/UPSTREAM-SOURCES.md` section 0 and
  `tools/upstream_watch.py --no-reference`. A new major shows up first as an open
  "Update to Chromium N" PR in ungoogled-software/ungoogled-chromium, before any tag.
- The acceptance bar is "indistinguishable from stock Chrome": compare against Chrome for Testing
  of the same version with `tools/render_compare.py` (desktop and Android persona vs stock and
  stock phone emulation), plus `tools/fingerprint_selftest.py` and `tools/ua_selftest.py`,
  and `tools/tls_compare.py` for the ClientHello and HTTP/2. For the network layer the reference
  is real Chrome stable, not Chrome for Testing's field-trial config (docs/FINGERPRINT-TESTS.md).
- It must also work on Linux servers with no GPU (headful under Xvfb). See README "No-GPU Linux".
- Build on Linux: `ARGS_FILE=config/args.linux.gn scripts/docker-linux-build.sh x64`. The Docker
  volume keeps the patched tree; `01-apply-patches.sh` is skipped when `.camchrome-patched`
  exists, so patches added later must be applied to the tree by hand before rebuilding.
- Patch numbering and persona design: `patches/README.md`, `COVERAGE.md`. The prioritized list of
  open work is `NOTES.md` "What's next"; update it with every release.
- Never call `ungoogled::PersonaActive()`, `CurrentPersona()` or `GetPersonaPlatform()` from code
  that runs in every process at startup (e.g. `ChromeMainDelegate::BasicStartupComplete`) without
  first checking for the browser process (`!HasSwitch(switches::kProcessType)`). They cache in a
  function-local static; the zygote has no `--fingerprint` switch, caches "no persona", and every
  renderer forked from it inherits that, silently disabling renderer-side persona code.
- Releases follow `docs/RELEASING.md`. Two rules agents must not skip:
  - **Document what was fixed.** Every release gets a `CHANGELOG.md` entry, written before
    the build. Each fix gets one bullet with its patch number: what a page saw before, what
    it sees now, and how that was verified. What is still open is listed too. The GitHub
    release body is that entry.
  - **Prove nothing broke since the previous release.** Run `tools/release_check.py` on
    the previous release and on the candidate, on the same idle host, then
    `tools/compare_releases.py`. A check that passed before and fails now blocks the
    release until it is fixed, or waived with the reason it is the host's or the tool's.
    The comparison goes in the changelog entry.
- Verify fixes with the Clearcote audit (`tools/stealth_audit.py --interact --platform <os>
  --out build/reports/<name>.txt`), not only the self-tests: it found regressions they missed.
