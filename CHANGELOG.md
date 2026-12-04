# Changelog

One entry per release, newest first. Each entry says what was fixed and how the release
was checked against the one before it (docs/RELEASING.md). The GitHub release notes are
made from the entry. Numbers in parentheses are patch numbers (`patches/series`).

## 158.0.8127.107-camchrome.2 (2026-12-04)

ungoogled-chromium 158.0.8127.107-1, Windows overlay 158.0.8127.107-1.1. Linux x64 and arm64.

### Fixed
- **995:** `--fingerprint-brand=edge` claims Edge 158.0.4370.61, the stable build Microsoft
  published on 2026-12-03, after .1 was built. Before, it claimed 158.0.4370.45, the previous
  week's build, in `fullVersionList` and `uaFullVersion`.
- The Windows overlay pin moves to its new `158.0.8127.107-1.1` tag. It changes only its
  domain-substitution list, which the Linux build does not use; its patches and downloads are
  identical to `158.0.8127.88-1.1`'s.

### Still open
- Chrome 159 is stable on Windows, macOS and Android; ungoogled-chromium has not started
  on 159. Personas claim the engine's 158 until then.

### Checked against .1
`tools/release_check.py` on the released .1 and on this build, one after the other on the
same host (2026-12-04), Linux x64. `tools/compare_releases.py`: **no regressions**.

| Check | .1 | .2 |
|---|---|---|
| Clearcote audit, Windows | 254/254 agree | 254/254 agree |
| Clearcote audit, Linux | 232/233 agree | 233/234 agree |
| Clearcote audit, Android | 211/211 agree | 211/211 agree |
| Clearcote audit, macOS | 239/239 agree | 239/239 agree |
| fingerprint_selftest, Windows / Linux / Android / macOS | 72 / 68 / 71 / 68 pass, 0 fail | 72 / 68 / 71 / 68 pass, 0 fail |
| ua_selftest | 12 pass | 12 pass |
| network_selftest | 15 pass | 15 pass |
| persona validator, 5,000 seeds per OS | 0 errors | 0 errors |

- ua_selftest's Edge persona: `Sec-CH-UA` full version list `Microsoft Edge;v=158.0.4370.45`
  on .1, `158.0.4370.61` on .2.
- Fails on both: the Linux audit's "desktop client hints are filled in" (stock Chrome's
  empty `platformVersion`).
- On .1, one Linux automation-surface check went unscored in this run (79/79 vs 80/80); .1
  scored it on 2026-12-03 (233/234). The host was shared with another user's load. Only x64
  is tested here.

## 158.0.8127.107-camchrome.1 (2026-12-03)

ungoogled-chromium 158.0.8127.107-1 (Windows overlay still 158.0.8127.88-1.1, its newest
tag). Linux x64 and arm64.

### Fixed
- **Base moved to 158.0.8127.107**, Google's Chrome 158 stable security update; see the
  Chrome Releases blog for its fixes. Upstream refreshed five of its own patches. All 105
  camchrome patches apply. In 991, one context line was refreshed, because Chromium made
  `P2PSocketUdp` `final`.
- **995:** `--fingerprint-brand=edge` on the 158 engine claims Edge 158.0.4370.45, Edge's
  stable build since 2026-11-25, in the UA token, Sec-CH-UA and every hint. Before, it
  had no 158 row and reported `158.0.0.0`.

### Still open
- Chrome 159 is stable on Windows, macOS and Android; ungoogled-chromium has not started
  on 159. Personas claim the engine's 158 until then.

### Checked against .3
`tools/release_check.py` on .3 and on this build, one after the other on the same host
(2026-12-03), Linux x64, and again on the final binary with 995's Edge row.
`tools/compare_releases.py`: **no regressions** both times.

| Check | .3 | .107 |
|---|---|---|
| Clearcote audit, Windows | 254/254 agree | 254/254 agree |
| Clearcote audit, Linux | 233/234 agree | 233/234 agree |
| Clearcote audit, Android | 211/211 agree | 211/211 agree |
| Clearcote audit, macOS | 239/239 agree | 239/239 agree |
| fingerprint_selftest, Windows / Linux / Android / macOS | 72 / 68 / 71 / 68 pass, 0 fail | 72 / 68 / 71 / 68 pass, 0 fail |
| ua_selftest | 12 pass | 12 pass |
| network_selftest | 15 pass, 2 skipped | 15 pass, 2 skipped |
| persona validator, 5,000 seeds per OS | 0 errors | 0 errors |

- Fails on both: the Linux audit's "desktop client hints are filled in". Linux's empty
  `platformVersion` is stock Chrome's too.
- Both runs shared the host with another user's load (load average about 130 on 64
  cores). Only x64 is tested here.

**Against stock Chrome for Testing 158.0.8127.107:** `fingerprint_selftest.py --stock`
48 pass, 0 fail. `tools/render_compare.py` (desktop, Windows persona and Android persona
against stock and stock phone emulation) shows only the persona's intended changes, plus
what .3 shows too:
- sannysoft's Android page reports one failed row on camchrome, as on 158.0.8127.36.
- pixelscan calls the fingerprint "inconsistent / masking detected" for camchrome .3,
  .107 and stock Chrome for Testing alike, on desktop and phone: this host trips it, not
  the build.
- dabi-bot says "bot" to stock Chrome for Testing and "human" to every persona.
- `--fingerprint-brand=edge` on a Windows persona: UA `Edg/158.0.0.0`; `fullVersionList`
  and `uaFullVersion` give Microsoft Edge 158.0.4370.45.

## 158.0.8127.88-camchrome.3 (2026-11-28)

ungoogled-chromium 158.0.8127.88-1. Linux x64 and arm64.

### Fixed
- **1028:** a macOS (Apple Silicon) or Android persona stores NaNs with ARM's sign bit
  clear, in the runtime, the builtins and both JIT tiers. The macOS persona passes the
  Clearcote CPU-architecture check on an x86-64 host. Still open: NaNs that WebAssembly
  writes into its own memory keep the host's sign.

### Checked against .2
- **Clearcote audit:** Windows 254/254, Linux 234/235, Android 211/211, macOS 239/239.
  macOS gained the CPU-architecture check.
- **Self-tests:** fingerprint_selftest 73/68/71/68 passed, 0 failed. ua_selftest 12/12.
  network_selftest 15 passed, 2 skipped.
- **Validator:** 0 errors on 5,000 personas.
- The Linux finding (empty `platformVersion`) is stock Chrome's too.

## 158.0.8127.88-camchrome.2 (2026-11-25)

### Fixed
- **1027:** a macOS persona's `Math.tanh` is correctly rounded, as Apple's libm is. Before,
  it gave glibc's value, which is 1 ULP off on about a quarter of inputs.

### Checked against .1
- **Clearcote audit:** Windows 251/251, Linux 230/231, Android 209/209, macOS 235/236.
- **Self-tests:** fingerprint_selftest 72/67/70/67 passed, 0 failed. ua_selftest 12/12.

## 158.0.8127.88-camchrome.1 (2026-11-25)

### Fixed
- Base moved to 158.0.8127.88. Upstream changed one patch; all 103 apply with no fuzz.
- **1026:** `CompressionStream("gzip")` writes the claimed OS in the gzip header's OS
  byte (10 Windows, 19 macOS, 3 Linux and Android).

### Checked against 158.0.8127.36 .5
- **Clearcote audit:** Windows 251/251, Linux 230/231, Android 208/208, macOS 234/236.
- **Self-tests:** fingerprint_selftest 71/66/70/66 passed, 0 failed. ua_selftest 12/12.
  network_selftest 15 passed, 2 skipped.

## 158.0.8127.36-camchrome.5 (2026-11-24)

### Fixed
- **1023:** the web surface Google's variations seed gives every Chrome.
  - No Topics, Fenced Frames or Attribution Reporting names (23 names).
  - `navigator.globalPrivacyControl` and `<a hrefTranslate>` are back.
- **1024:** `new Blob(..., {endings: "native"})` writes CRLF for a Windows persona.
- **1025:** a macOS persona's text steps like CoreText, rasterises at 2x, and prefers
  `bgra8unorm` in WebGPU.

### Checked against .4
- **Clearcote audit:** Windows 250/250, Linux 229/230, Android 208/208, macOS 233/235.
- **Self-tests:** fingerprint_selftest 70/65/69/65, 0 failed. ua_selftest 12/12.
  network_selftest 17/17.

## 158.0.8127.36-camchrome.4 (2026-11-19)

### Fixed
- **1021:** Windows persona text widths change on nearly every 0.01 px size step, as
  with DirectWrite.
- **1022:** each persona browser takes its own block of CPUs, so concurrent personas
  don't read as "impossible parallelism".

### Checked against .3
- **Clearcote audit, 10 seeds each:** Windows 249/249, Android 206/206, Linux 100/100
  (the `platformVersion` finding is stock's).
- **Self-tests:** 55/61/66/59/65, 0 failed (host/Linux/Windows/macOS/Android).
- **Validator:** 0 errors on 5,000 personas.

## 158.0.8127.36-camchrome.3 (2026-11-19)

### Fixed
- **1017:** an Android persona renders at its devicePixelRatio.
- **Windows persona on Linux:**
  - DirectWrite anti-aliasing in every process (1015, 1018, 1019)
  - flags as two letters (1016)
  - localized CJK font names (1014)
  - `local()` persona fonts (1014, 1018–1020)
- `install-persona-fonts.sh` is attached to the release.

## 158.0.8127.36-camchrome.2 (2026-11-19)

### Fixed
- **1013:** canvas and WebGL noise is idempotent across readback round trips.
- **1012:** `screen.colorDepth` is 24 or 30, never 32.

## 158.0.8127.36-camchrome.1 (2026-11-19)

Chromium 158 with all 88 fingerprint patches rebased.
- GPU-less Linux servers get WebGL that reports the persona's GPU (1000, 1004).
- Android personas behave like Chrome for Android (999, 1001, 1002, 1008).
- Clearcote coherence fixes (1003, 1005–1007, 1009–1011).
- Coherent persona heap and WebGPU limits (998).
