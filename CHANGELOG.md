# Changelog

One entry per release, newest first. Each entry says what was fixed and how the release
was checked against the one before it (docs/RELEASING.md). The GitHub release notes are
made from the entry. Numbers in parentheses are patch numbers (`patches/series`).

## 159.0.8154.112-camchrome.2 (2026-12-19)

ungoogled-chromium 159.0.8154.112-1, Windows overlay 159.0.8154.112-1.1. Linux x64 and arm64 (arm64 is
cross-compiled and not run here). Found by comparing camchrome with stock Chrome 159 on the same
host: every JS surface and prototype, and every request a Google search sends, against Chrome for
Testing with its field-trial test config off (live stable variations seed checked for each
difference).

### Fixed
- **1030 (new):** WebRTC offered no ICE candidate at all behind a proxy without UDP (an HTTP proxy,
  or SOCKS5 without `--socks5-udp`), with or without a persona. ungoogled-chromium defaults the IP
  handling policy to `disable_non_proxied_udp`; stock Chrome 159 offers an mDNS host candidate
  (`<uuid>.local`) and, with a STUN server, a server-reflexive one. The default is Chrome's again,
  and the host stays private: the host candidate is the mDNS name only, and with a persona or
  `--proxy-server` but neither `--webrtc-ip` nor the SOCKS5 relay, no STUN or TURN packet is sent
  (it would carry this machine's IP), as on a network where STUN is unreachable. With
  `--webrtc-ip=<exit>` the page sees the mDNS host plus a srflx at the exit IP, like stock behind
  that IP. Verified: `network_selftest` `webrtc-no-relay-mdns-only` (new; fails on .1), and the
  relay tests (`webrtc-relay-exit-ip`, `-stun-name-via-proxy`, `-private-destination-dropped`) now
  allow the mDNS host candidate and still forbid a host address.
- **1031 (new):** on a host with no GPU (SwiftShader), a Windows persona claiming
  `Intel(R) UHD Graphics 770 ... Direct3D11` reported MAX_TEXTURE_SIZE and MAX_RENDERBUFFER_SIZE 8192
  next to MAX_CUBE_MAP_TEXTURE_SIZE 16384, and texture units 32/32 (combined 64), SwiftShader's.
  ANGLE/D3D11 reports 16384 and 16/16/32. The size limits now report the persona's value, the
  per-stage units min(persona, driver): 16384 and 16/16/32 for Windows, macOS and Android personas,
  32/32/64 for Linux (Mesa).
- **1032 (new):** `for (k in navigator)` listed `windowControlsOverlay`, `keyboard` and `managed`
  out of stock order (10 -> 34, 39 -> 51, 40 -> 52) in every mode, because 1008 gated them with a
  runtime flag. They are unconditional again; an Android persona deletes them from
  `Navigator.prototype`. Verified: Navigator.prototype's own-property order matches stock 159 for a
  Windows persona (plus the APIs Windows Chrome has) and an Android persona (minus the ones Android
  Chrome lacks).
- **1033 (new):** third-party cookies follow Chrome's default (blocked in incognito only).
  ungoogled-chromium blocks them everywhere, which Google saw on every cross-site request as
  `Sec-Fetch-Storage-Access: none` (stock: `active`) and as no cookie on gstatic requests. Verified
  in the net log of a Google search: `active` on every request, as stock.

### Checked, not changed
- `Chrome-Search-Capabilities-Version`, Fenced Frames (`window.fence`, `HTMLFencedFrameElement`) and
  `navigator.globalPrivacyControl` differ between camchrome and Chrome for Testing only because of
  CfT's field-trial test config. In the live stable seed (Windows and Linux, 159) `ContextualTasks`
  is not enabled, `FencedFramesDeprecation` disables Fenced Frames for 100% and
  `UniversalOptOutSettings` enables Global Privacy Control for 100%: camchrome matches stable.
- No other 100% stable launch in the seed changes a web-visible feature.
- `navigator.connection` rtt 50 / downlink 10 / 4g is Chrome's bucketed value for a fast link, the
  most common desktop reading.

### Still open
- Real Chrome stable calls `accounts.google.com/ListAccounts` and Chrome's network-time service
  while on Google; ungoogled-chromium removed both. In lab runs from this host, stock Chrome loaded
  Google's BotGuard script (`/js/bg`) on every search, camchrome on about half. The cause is not
  known yet.
- macOS: needs a Mac (see .1).

### Checked against .1
`tools/release_check.py` on the released .1 and on this build on the same host (2026-12-19), Linux
x64. `tools/compare_releases.py`: **no regressions**.

| Check | .1 | .2 |
|---|---|---|
| Clearcote audit, Windows | 255/255 agree | 257/257 agree |
| Clearcote audit, Linux | 234/235 agree | 236/237 agree |
| Clearcote audit, Android | 212/212 agree | 214/214 agree |
| Clearcote audit, macOS | 240/240 agree | 242/242 agree |
| fingerprint_selftest, Windows / Linux / Android / macOS | 72 / 68 / 72 / 68 pass, 0 fail | 72 / 68 / 72 / 68 pass, 0 fail |
| ua_selftest | 12 pass | 12 pass |
| network_selftest | 15 pass | 16 pass (2 QUIC checks skipped: no `aioquic`) |
| persona validator, 5,000 seeds per OS | 0 errors | 0 errors |

- The audit scores two more checks per persona on .2 (WebRTC now gathers); all agree.
- network_selftest: the three relay tests first failed on .2 because they forbade any host
  candidate; 1030 adds the mDNS one by design. They now forbid a host *address*, and pass on both
  builds; the new `webrtc-no-relay-mdns-only` passes on .2 and fails on .1 (no candidate).
- Fails on both: the Linux audit's "desktop client hints are filled in" (stock's empty
  `platformVersion`).
- Against stock Chrome for Testing 159.0.8154.112: `tls_compare.py` identical (no persona,
  Windows, Android); `render_compare.py` the same persona-only differences as .1.

## 159.0.8154.112-camchrome.1 (2026-12-19)

ungoogled-chromium 159.0.8154.112-1, Windows overlay 159.0.8154.112-1.1. Linux x64 and arm64 (arm64 is cross-compiled and not run here).

### Fixed
- **Base moved to Chromium 159** (from 158.0.8127.107). Personas now claim 159, one major behind
  Chrome stable on Windows and macOS (160) and the same version as Linux stable (159.0.8154.112).
  The base is 159.0.8154.112 (2026-12-17), Chrome 159's second stable security update: .107 has
  236 security fixes over 158 and .112 16 more, none listed as exploited in the wild (Chrome
  Releases blog). Of 105 patches, 103 carry over: 21 were refreshed for 159 and 2 were dropped
  (below); 1029 is new, so the series has 104.
  On .112, `scripts/rebase-series.sh` applied all 103 in order with no rejected hunk; the 62 that
  applied with an offset or fuzz were regenerated against the .112 tree, and their added and
  removed lines are unchanged (only context moved).
- **Refreshed for upstream changes** (same behaviour intended, new code shape):
  - 060: `measureText()` now builds its metrics from `shapeText()`; the canvas-bridge override and
    the persona noise gate were moved into the new body. `ImageDataBuffer::EncodeImage()` passes
    HDR metadata; the per-site seed is passed after it.
  - 070: the bridge and persona-limit helpers sit after the new `LINT.IfChange` marker.
  - 148: the persona device roster is substituted in the reworked enumeration callback (video
    enumeration mode bookkeeping kept).
  - 990: DNS aliases are `base::flat_set` now; the relay job follows. The new proactive-pooling
    path reads aliases through the relay-aware accessor.
  - 991: the relay-placeholder answer runs before the new concurrent-DNS-request cap.
  - 1013, 1021, 092, 200, 1007: context-only refreshes (new includes, fontations bridge refs now
    dereferenced).
  - 040, 977: `FontFaceCreationType` is a scoped enum now (`FontFaceCreationType::kFamily`).
  - 050, 130, 140, 960, 988, 995, 1005: regenerated so they apply without fuzz.
- **965 and 1027 dropped.** V8 159 computes `Math.tanh` with the bundled llvm-libc on every OS
  instead of the host libm (`v8/src/base/ieee754.cc`), so stock Chrome 159 returns the same bits
  on Windows, macOS and Linux and there is nothing per-OS to reproduce. llvm-libc's tanh, built
  from the 159 tree, gives `tanh(0.7, 0.8, 0.9) = 0.6043677771171635, 0.664036770267849,
  0.7162978701990245` (the correctly rounded values, same with and without FMA).
  Stock Chrome for Testing 159.0.8154.112 on Linux returns exactly these; stock 158.0.8127.107
  returned glibc's `0.6043677771171636, 0.6640367702678491` for the first two.
  `fingerprint_selftest`'s `tanh-last-bit-follows-os` now expects those for every persona and
  for stock on a 159 engine, and the per-OS libm bits on 158 and older (picked by the engine's
  major), so it also holds on the 158 release and on the CI's stock Chrome.
- **1028** keeps working without 965: it now carries the `/proc/self/cmdline` persona read
  (re-read after the zygote fork) that it used to share with 965.
- **1023:** Chromium 159 turned Topics and Attribution Reporting off by default itself, so those
  hunks are gone; Fenced Frames and `navigator.globalPrivacyControl` are still set here. While
  rebasing, one of the old hunks matched (with fuzz) inside the `SharedWorker` entry and would
  have removed `SharedWorker`; the regenerated patch does not touch it.
- **1029 (new):** WebGL readback noise only on rendered pixels. The Clearcote audit's new
  "pixels the page uploads to a WebGL texture read back unchanged" fills a texture from its own
  bytes and reads it straight back. Stock Chrome 158 and 159 return all 884 bytes; .2 and the
  159 build without 1029 changed 2 of them in WebGL 1 and 2, window and worker, under every
  persona. Each texture and renderbuffer now records whether rendered pixels reached it (a
  draw, clear, blit, a copy from rendered pixels, or an upload from a canvas, video or
  ImageBitmap); readPixels perturbs only those. Uploads from a canvas keep the noise, so WebGL
  cannot hand back the 2D canvas's un-noised pixels. Verified: the audit reads the check as
  coherent ("884 bytes ... read back identical in webgl, webgl2, worker webgl, worker webgl2"),
  render coherence 69/69 (was 68/69).
- **995:** `--fingerprint-brand=edge` on the 159 engine claims Edge 159.0.4402.72, Edge's
  Windows stable build on 2026-12-18 (edgeupdates.microsoft.com). Without the row it would have
  reported `159.0.0.0`.

### Still open
- macOS: ungoogled-chromium-macos has tagged 159.0.8154.107-1.1, not .112. The macOS arm64 build
  needs a Mac; the last macOS build is 157.
- Chrome stable on Windows and macOS is 160 (160.0.8195.45); personas claim 159 until
  ungoogled-chromium tags 160.
- Linux arm64 is built (cross-compiled) but not run here; only x64 is tested.

### Checked against 158.0.8127.107-camchrome.2
`tools/release_check.py` on the released .2 and on this build, one after the other on the same
host (2026-12-19), Linux x64. `tools/compare_releases.py`: **no regressions**.

| Check | .2 | 159.0.8154.112 |
|---|---|---|
| Clearcote audit, Windows | 254/255 agree | 255/255 agree |
| Clearcote audit, Linux | 233/235 agree | 234/235 agree |
| Clearcote audit, Android | 211/212 agree | 212/212 agree |
| Clearcote audit, macOS | 239/240 agree | 240/240 agree |
| fingerprint_selftest, Windows / Linux / Android / macOS | 72 / 68 / 71 / 68 pass, 0 fail | 72 / 68 / 72 / 68 pass, 0 fail |
| ua_selftest | 12 pass | 12 pass |
| network_selftest | 15 pass | 15 pass |
| persona validator, 5,000 seeds per OS | 0 errors | 0 errors |

- Fixed on every persona: the audit's new "pixels the page uploads to a WebGL texture read back
  unchanged" (1029). On .2 it fails for every persona; the 159 build without 1029 failed it too.
- Fails on both: the Linux audit's "desktop client hints are filled in" (stock Chrome's empty
  `platformVersion` on Linux).
- Against stock Chrome for Testing 159.0.8154.112 on the same host:
  - `fingerprint_selftest.py --stock`: 48 pass, 0 fail (5 persona-only checks XFAIL by design).
  - `tls_compare.py`: the ClientHello (JA4 `t13d1517h2`/`t13d1518h2`), HTTP/2 SETTINGS, window
    update and header order are identical to stock with no persona, a Windows persona and an
    Android persona.
  - `render_compare.py` over 19 pages: the differences are the persona's own (platform, phone
    model, viewport), plus "human" where stock Chrome under automation on this host is called a
    bot (deviceandbrowserinfo). sannysoft's "Plugins length 0" under the Android persona is what
    Android Chrome reports (stock with phone emulation keeps the desktop plugins); .2 shows the same.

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
