# Releasing camchrome

Every release follows these steps, in order. Nothing ships until the regression check in
step 4 is clean. Agents read this through CLAUDE.md.

## 1. Gather what goes in

- Run `tools/upstream_watch.py --no-reference` (docs/UPSTREAM-SOURCES.md section 0). Move
  the base when ungoogled-chromium tags a new version.
- New patches go into `patches/series` with the next number. Remember that the Docker
  volume's tree skips `01-apply-patches.sh` once `.camchrome-patched` exists (CLAUDE.md).

## 2. Write the changelog entry first

Add `## <chromium version>-camchrome.<n> (unreleased)` at the top of `CHANGELOG.md`:

- **Fixed:** one bullet per fix, led by its patch number. Say what a page could see
  before, what it sees now, and how that was verified: an audit check, a self-test id,
  or a comparison against Chrome for Testing. Also list what is still open.
- **Checked against <previous release>:** filled in at step 4.

## 3. Build: this machine's target first

Build `x64` first, with `ARGS_FILE=config/args.linux.gn scripts/docker-linux-build.sh x64`,
and run step 4 on it. Build `arm64` only after x64 passes and the maintainer confirms. Only
x64 is tested here, and the release notes say so.

## 4. Regression check against the previous release

Download the previous release's x64 tarball and extract it with `tar`, which keeps
modes. Run the same checks on it and on the candidate, on the same host, one after the
other, with no build loading the CPU:

```bash
python3 tools/release_check.py --binary <prev>/chrome --validator <prev validator> --out build/rc/prev
python3 tools/release_check.py --binary <new>/chrome  --validator <new validator>  --out build/rc/new
python3 tools/compare_releases.py build/rc/prev build/rc/new --markdown
```

`release_check.py` runs, per persona (Windows, Linux, Android, macOS):
- the Clearcote audit (`stealth_audit.py --interact` under `persona_display.py`)
- `fingerprint_selftest.py`
- the persona validator

It also runs `ua_selftest.py` and `network_selftest.py` once, and with `--validator` the
persona library's self-test (`fingerprint_library.py selftest`, which CI also runs). That one
has no baseline: any failure in `library-selftest.log` blocks the release.

- **Regressed** blocks the release: a check that passed (or an audit check that agreed)
  on the previous release and fails on the candidate, or a validator error count that
  went up. Rerun that check on both builds. If it still fails only on the candidate,
  fix it. Waive it only when it fails the same way on both builds, or when the cause is
  the host or the tool, and give the reason: `--waive "fp-linux.json:<check id>=<reason>"`.
- A **new check that fails** blocks the release too.
- **Fails on both** is a known gap. The changelog lists it; for example, Linux's empty
  `platformVersion` is stock Chrome's too.
- Compare against stock as well. The acceptance bar is still "indistinguishable from
  stock Chrome": `tools/render_compare.py` and `fingerprint_selftest.py --stock`
  against Chrome for Testing of the same version.

Paste the table and the result into the entry's "Checked against" section.

## 5. Merge and release

- Merge the PR. Tag `v<chromium version>-camchrome.<n>`.
- Upload the release from the local artifacts:
  - both tarballs
  - `persona_validator_cli-linux-{x64,arm64}`
  - `install-persona-fonts.sh`
  - `SHA256SUMS.txt`
- The release body is the changelog entry. Replace "(unreleased)" with the date.
- Verify the upload: download it, run `sha256sum -c`, and check that the tested binary
  is byte-identical to the tarball's.
