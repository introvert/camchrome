# Changelog

One entry per release, newest first. Each entry says what was fixed and how the release
was checked against the one before it (docs/RELEASING.md). The GitHub release notes are
made from the entry. Numbers in parentheses are patch numbers (`patches/series`).

## 159.0.8154.112-camchrome.6 (unreleased)

ungoogled-chromium 159.0.8154.112-1 (unchanged base). **Not built or run yet:** the patched files
compile; the full build and the checks below are still to do.

### Fixed
Persona fonts on a host with its own fontconfig rules or without the persona fonts, found by
running .5 on a second Ubuntu 24.04 host.

- **1055 (new):**
  - **Host font names showing through:** Windows and Linux personas answered to Helvetica Neue and
    BlinkMacSystemFont, and Windows and macOS personas to Sans, whenever the host's fontconfig
    resolves them; Roboto would show the same way once the Android persona fonts are installed.
    Each is now absent unless the persona's OS has it.
  - **Lowercase names:** a Linux persona had no `arial`, `helvetica` or `times new roman`, only the
    capitalised spellings; a Windows persona had no `helvetica`. Stock Chrome answers to any case.
  - **Flag letters on Windows:** a regional-indicator pair was 1.41 times as wide as its two
    letters, because a single letter came from a host text font and the pair from the emoji font.
    No flag was drawn. Both now come from the emoji font, as on Windows.
  - **Android names without Android's fonts:** all 34 of a phone's font names, Arial and
    sans-serif-condensed included, were absent until `install-persona-fonts.sh` had run. They now
    render through the host's fonts. The widths match a phone's only with the script's fonts.
  - **To verify on the build:** `fingerprint_selftest` `fonts-basic-any-case` (new; fails on .5 for
    Windows and Linux, passes on stock), `fonts-no-foreign-os-families` (three more names; fails on
    .5 for all three desktop personas), `windows-no-flag-ligature` and `android-handset-fonts`
    (both fail on .5 on that host). Run them on a host with the persona fonts and on one without.

### Checked against 159.0.8154.112-camchrome.5
To do (docs/RELEASING.md step 4).

## 159.0.8154.112-camchrome.5 (2026-12-24)

ungoogled-chromium 159.0.8154.112-1 (unchanged base). Android persona only; desktop personas
are unchanged.

### Fixed
Users still saw alternative Google results on the Android persona. The persona was diffed against
**Google Chrome 159.0.8154.109 for Android** (Play Store, Android 14 emulator) on every global, the
Navigator / Element / MediaDevices / MediaStreamTrack / HTMLMediaElement / HTMLInputElement
prototypes, 33 permission names, media queries, default styles, fonts and voices
(docs/ANDROID-REFERENCE.md, "API surface and Google requests"). Earlier patches had taken
Chromium's desktop-Android build, the Clearcote audit and the desktop variations seed as the
reference for what a phone has; Google Chrome for Android differs from all three.

- **1054 (new):**
  - **APIs the phone has but the persona lacked:**
    - `navigator.hid`, `navigator.keyboard`, `navigator.managed`, `navigator.windowControlsOverlay` (removed by 1008 and 1032), and `Fence`, `FencedFrameConfig`, `HTMLFencedFrameElement`, `window.fence` (switched off by 1023, following the desktop seed). All are back.
    - They now answer as on the phone: `getLayoutMap()` gives an empty map, `getManagedConfiguration()` rejects with NotSupportedError, and `hid.requestDevice()` resolves `[]`.
    - `<input capture>` and the WebAuthn `payment` extension were missing; both are added.
  - **APIs the persona had but the phone lacks:** `navigator.globalPrivacyControl`, `getDisplayMedia`, `setCaptureHandleConfig`/`getCaptureHandle`, `setSinkId`/`sinkId` on media elements, `CropTarget`, `RestrictionTarget`, `ariaActionsElements`, `unspokenPunctuation` and CSS `AccentColor`. All are removed. `new Notification()` now throws "Illegal constructor", as on the phone.
  - **Permissions:** querying `keyboard-lock`, `pointer-lock` or `captured-surface-control` threw on the phone, while the persona answered granted, granted and prompt. They now throw. `window-management` is denied, as on the phone.
  - **Defaults:**
    - `-webkit-tap-highlight-color` is Android's `rgba(51, 181, 229, 0.4)`, not Linux's 18 % black.
    - CSS `math` draws in sans-serif.
    - Characters Roboto lacks fall back to the phone's own subsetted Noto Sans Symbols. MathML `<mi>x</mi>` measured 11.30 px with the host's DejaVu Math; it is now 6.64 px, as on the phone. `install-persona-fonts.sh` installs both AOSP files (byte-identical to the phone's) under their own family names.
  - **Devices:** `bluetooth.getAvailability()`, `isUserVerifyingPlatformAuthenticatorAvailable()` and `getClientCapabilities()` now report Bluetooth, a platform authenticator, passkeys and hybrid transport, as a phone with a screen lock does.
  - **Voices:** the 89 voices of the current Google TTS, in the phone's order with its first voice as the default. 1042 had an older Google TTS's 64.
  - **Verified:** the probe diff against Google Chrome is empty for everything Chrome itself decides. What remains differs because of the device or emulator: model, screen, GPU, battery and timezone.
  - **Self-test:** `fingerprint_selftest` gains `android-chrome-api-surface`, `android-permission-names`, `android-bluetooth-and-platform-authenticator` and `android-keyboard-empty-layout`. It now expects fenced frames and no Global Privacy Control on Android.

### Checked against 159.0.8154.112-camchrome.4
`tools/release_check.py` ran on .4 and on the candidate on the same idle host, with the same
`fonts.conf`, then `tools/compare_releases.py` (build/rc/prev5, build/rc/new5).

| Check | .4 | Candidate |
|---|---|---|
| audit-android | 213/214 | 213/215 |
| audit-linux | 236/237 | 236/237 |
| audit-macos | 242/242 | 242/242 |
| audit-windows | 257/257 | 257/257 |
| fp-android | 83 pass, 6 fail | 89 pass, 0 fail |
| fp-linux / macos / windows | 72 / 72 / 75 pass, 0 / 0 / 1 fail | 72 / 72 / 76 pass, 0 fail |
| net / ua | 21 / 15 pass | 21 / 15 pass |
| validators (5,000 personas each) | 0 errors | 0 errors |

- The six fp-android failures on .4 are the new 1054 checks, so they fail on .4 by design.
- `windows-no-flag-ligature` failed on .4 only because the new `fonts.conf` installs Android's symbol fonts. On the candidate those fonts are kept out of automatic fallback (1054), and the check passes.
- Failing on both, unchanged from .4: the mDNS row, waived since .4 because Google Chrome for Android shows a literal LAN address; and Linux's blank desktop client hints.

**Waived:** audit-android's new row, "form-factor-gated APIs match the form factor the client hints claim". It scores `navigator.keyboard` and `windowControlsOverlay` as desktop-only ("Chrome for Android does not ship them"). Google Chrome 159.0.8154.109 for Android exposes both, along with `navigator.managed` and `navigator.hid`. In Chromium 159 both attributes are unconditional in the IDL, and their modules build on every platform. The audit's table is wrong for 159; the row's own text warns that availability tables go stale between milestones.

### Still open
- **`x-browser-*` headers:** Google Chrome sends `x-browser-channel`, `x-browser-copyright`, `x-browser-year` and `x-browser-validation` on every request to Google. The code is not in Chromium, so no camchrome persona sends them, while each claims "Google Chrome". Not addressed.
- **HEVC** (`canPlayType` is "probably" on the phone; the Linux build has no decoder).
- **Widevine** (every phone has it; the persona has none).

## 159.0.8154.112-camchrome.4 (2026-12-23)

ungoogled-chromium 159.0.8154.112-1 (unchanged base). Linux x64 and arm64; only x64 is tested
here (arm64 is cross-compiled from the same patched tree).

### Fixed
- **1046 (new):** with `--webrtc-ip` behind a proxy that has no UDP relay (any TCP-only proxy),
  .3 still sent WebRTC UDP from this machine: 1034 made an exception for `--webrtc-ip`, and
  while the srflx candidate was fabricated (100), the ICE connectivity checks to a page's own
  peer left from the host interface. Through a TCP-only residential proxy browserscan showed
  "WebRTC <host IP> (USA)" next to "WebRTC STUN <exit IP>" in 10 of 10 sessions and deducted
  "IP addresses are different". Now no UDP leaves; the fabricated candidate stays. Verified:
  `network_selftest` `webrtc-peer-checks-blocked-behind-proxy` (new: fails on .3 with 64
  checks reaching the peer, passes with 0) and `webrtc-peer-checks-direct` (positive control),
  all 21 network checks pass; through the same proxy browserscan now scores 100 % with WebRTC
  "disabled" and STUN at the exit IP.

Issue #28 (an alternate Google results page for camchrome clients) listed six surfaces where
camchrome differs from Chrome. Three were already fixed in .3 for the builds the issue used
(platform `Linux armv81` 1039, `connection.type` 1040, WebRTC candidates behind a proxy 1030 and
1034). The rest, and what a new reference turned up, are below. The reference is now **Google
Chrome 159.0.8154.109 for Android** (Play Store, on the Android 14 emulator), not only Chromium's
desktop-Android build, which differs from it in WebRTC, screen and fonts
(docs/ANDROID-REFERENCE.md, "Google Chrome 159 for Android").

- **1047 (new):** an Android persona offered an mDNS `<uuid>.local` host candidate. Chrome for
  Android has no mDNS responder and shows its LAN address: Google Chrome gives
  `10.0.2.16 typ host`, and `typ srflx raddr 10.0.2.16`. The persona now shows a private LAN
  address of its own (a home-router subnet drawn from the seed, e.g. `192.168.1.197`) with the
  real port, the same address as the srflx `raddr`, and `network-cost 10` (Wi-Fi; was 999). The
  socket is unchanged and this machine's addresses never appear; desktop personas keep mDNS, as
  desktop Chrome does. A page's own two peer connections still reach each other (a phone's LAN
  address reaches the phone): the renderer's UDP sockets deliver packets for the LAN address to
  this machine's real one and show their source as the LAN address, so the page only ever sees
  the LAN address (the Clearcote audit's self-connection check agrees again). Verified: `coherence_probe.py` on six Android seeds and two desktop
  seeds; `fingerprint_selftest` `android-webrtc-lan-host` (new) and `webrtc-no-private-ip` (now:
  none of this machine's addresses, and no private address on desktop).
- **1048 (new):** `navigator.connection` was rtt 50 / downlink 10 for every persona of the default
  schema on every site (the measured draw ran for `--fingerprint-schema=2` only). Schema-1
  personas now draw both from the same 180-capture tables, from a separate stream of the seed so
  no other field changes, and the page's and the `RTT`/`Downlink` hints' values pass through
  Chrome's own per-site noise (x0.90-1.10, then 50 ms / 50 kbps rounding), as Google Chrome's do
  (downlink 1.5 on example.com, 1.65 on iana.org). Verified: six Android seeds read (100, 9 /
  10), (50, 10 / 9.8), (0, 10), (350, 8.6 / 8.2), (300, 10), (50, 10) on two sites; validator 0
  errors on 5,000 personas per platform.
- **1049 (new):** a CDP `Emulation.setNavigatorOverrides` platform was ignored under a persona.
  It now wins, as in Chrome and as 995 makes a UA override win. Verified: `MacIntel` under an
  Android persona (was `Linux armv81`).
- **1050 (new):** `--fingerprint-brand-version` could claim a major the engine is not (Chrome 999
  on a 159 engine; Edge `999.0.0.0`), and Edge with no row for the engine claimed
  `<major>.0.0.0` (the issue's `158.0.0.0` on 158.0.8127.36). A Chrome or Edge version of
  another major is now ignored with a warning, a bare major claims the engine's full build, and
  Edge with no known release claims plain Chromium. Verified: `ua_selftest` 15/15 (3 new cases;
  2 of them fail on .3).
- **1043 dropped:** Google Chrome for Android draws edge to edge (it targets SDK 37), so
  `screen.availHeight == height` and `availTop == 0`. 1043 had copied the 75 px system bars of
  Chromium's non-edge-to-edge build; .3 reported 840 with availTop 0, which neither shows.
- **1051 (new):** an Android persona's `innerWidth`/`clientWidth` were 412 on the 412 px devices; a
  Pixel 7 (1080 px at 2.625) reports 411 next to `screen.width` 412. The toolbar's and tab
  strip's minimum widths held a phone window at 1082 px; a phone persona's window now has no
  minimum, it rasterises at exactly its ratio, asks for the window width that reads back as
  411, and `tools/persona_display.py` sizes the X screen so the maximised window lays out at 411
  CSS px. Without a window manager it stays at .3's 412 (`render_compare.py` against stock phone
  emulation: same widths on every page). Verified: `innerWidth` 411, `clientWidth` 411,
  `outerWidth` 412, `screen.width` 412, `devicePixelRatio` 2.625 (the phone's
  `visualViewport.width` is 411.43, the persona's 411.05: a desktop window is whole DIPs).
- **1052 (new):** an Android persona's fonts were desktop clones under 992's guessed name list: 22
  of 52 family names answered a detection script differently from Google Chrome for Android,
  and the generic widths differed (serif 806.31 vs 941.63 px, sans-serif 844.80 vs 862.00 for
  the 72 px probe text; `system-ui` drew serif). It now answers to exactly Android 14's
  `fonts.xml` names and draws them in Android's own files and weights, which
  `scripts/install-persona-fonts.sh` fetches from AOSP's android14-release branch
  (byte-identical to the emulator's `/system/fonts`, pinned by SHA-256); generic families and
  `system-ui` are the phone's. Verified: all 52 names and all seven generic widths identical to
  Google Chrome's (`coherence_probe.py`, fonts section).
- **1053 (new):** Windows and macOS personas used Chrome's Linux generic families: CSS
  `monospace` drew the host's monospace (693.56 px) instead of Courier New (Windows) or Menlo
  (macOS), and a macOS persona's cursive and fantasy were Comic Sans MS and Impact. Each now uses
  its own OS's Chrome defaults; Menlo renders through DejaVu Sans Mono (Menlo's own Vera
  lineage; it was falling back to proportional Arimo) and a macOS persona's `system-ui`
  resolves (it fell back to serif). Verified: Windows `monospace` 691.31 (Cousine), macOS
  693.56 (DejaVu Sans Mono), macOS `system-ui` 844.80; the Linux persona is unchanged and
  identical to stock Chrome for Testing.

### Checked against 159.0.8154.112-camchrome.3
`tools/release_check.py` on .3 and on this build, same host, one after the other, then
`tools/compare_releases.py` (the Android audit, the Android self-test and the network self-test
were re-run on the final build after the 1047 self-connection fix; the final binary's Android
audit again reads 213/214 and its Android self-test 86 pass, 0 fail):

| Check | Previous | Candidate |
|---|---|---|
| audit-android | 214/214 agree | 213/214 agree |
| audit-linux | 236/237 agree | 236/237 agree |
| audit-macos | 242/242 agree | 242/242 agree |
| audit-windows | 257/257 agree | 257/257 agree |
| fp-android | 84 pass, 2 fail | 86 pass, 0 fail |
| fp-linux | 72 pass, 0 fail | 72 pass, 0 fail |
| fp-macos | 72 pass, 0 fail | 72 pass, 0 fail |
| fp-windows | 76 pass, 0 fail | 76 pass, 0 fail |
| net | 20 pass, 1 fail | 21 pass, 0 fail |
| ua | 13 pass, 2 fail | 15 pass, 0 fail |
| validator-android | None errors | 0 errors |
| validator-linux | None errors | 0 errors |
| validator-macos | None errors | 0 errors |
| validator-windows | None errors | 0 errors |

- waived regressed: `audit-android.json:host candidates use an mDNS hostname rather than a literal LAN address`: Google Chrome 159.0.8154.109 for Android (Play Store, Android 14 emulator) offers a literal LAN host candidate (10.0.2.16 typ host), also with WebRtcHideLocalIpsWithMdns forced on: Chrome for Android is built without the mDNS responder. 1047 matches it; the audit's expectation is desktop Chrome's.
- fails on both: `audit-linux.json:desktop client hints are filled in, not left blank`
- fixed: `fp-android.json:android-avail-is-screen`
- fixed: `fp-android.json:android-webrtc-lan-host`
- fixed: `net.json:webrtc-peer-checks-blocked-behind-proxy`
- fixed: `ua.json:brand chrome, version of another major`
- fixed: `ua.json:brand edge, version of another major`

No regressions.

The waived check is the audit expecting desktop Chrome's mDNS host candidate from an Android
persona; Google Chrome for Android does not offer one. Persona library self-test: 40 passed,
0 failed.

### Tools
- `site_checks.py --attach PORT` drives an already running browser (the Android emulator's
  Chromium); `--wait-scale` stretches the waits for slow hosts.
- `coherence_probe.py` reads issue #28's surfaces plus font names and generic font widths from
  one page, on camchrome or an attached browser (`--attach 9334` for Google Chrome on the
  emulator), and `--diff` compares two readings.
- `google_serp_check.py` classifies real Google searches (real, degraded, blocked).
- openfingerprint's `capture`/`compare` (github.com/introvert/openfingerprint, CDP `connect`)
  was used as an independent cross-check; it is what found the Android font difference.

### Still open
- Android `innerHeight` is 772 where a Pixel 7 in Chrome reads 782 (the desktop toolbar is taller
  than the phone's URL bar) and `visualViewport.width` 411.05 where it reads 411.43.
- Request-desktop-site mode (issue #28 item 4) is not emulated.
- A macOS persona's cursive (Apple Chancery) and system font have no measured clone.
- fingerprint.com reports `tampering: true` for the Android persona (anomaly score 0.8077 on
  every seed and device) and for the Windows persona (`anti_detect_browser: true`), not for the
  Linux persona (docs/ANDROID-REFERENCE.md, "Check sites through a proxy").

## 159.0.8154.112-camchrome.3 (2026-12-19)

ungoogled-chromium 159.0.8154.112-1, as .2. Found by reading what browserscan.net, creepjs and
deviceandbrowserinfo report for .2 next to Chrome for Testing 159 (render_compare), and by
capturing the requests browserscan's page sends to its own verdict API: its server returns,
per visit, whether the OS is consistent and which "competitor" class (anti-detect family) the
canvas and WebGL pixels belong to. Stock gets class 0; .2 got 12 (Windows, Linux) or 14
(Android) for canvas and 1 for WebGL.

### Fixed
- **1034 (new):** WebRTC under a persona on a direct connection offered no srflx candidate:
  1030 turned STUN off whenever `--fingerprint` was set, so browserscan showed WebRTC
  "disabled" and creepjs "blocked", where stock shows the IP the page already sees. The same
  rule missed every proxy not on the command line: with a proxy set per browser context over
  CDP (as Playwright's per-context proxy does) and no persona, .2 sent STUN from this machine
  and the page got this machine's address as srflx. Now the network service decides from the
  proxy configuration of the page's own network context: proxied without the SOCKS5 relay or
  `--webrtc-ip`, no P2P UDP datagram leaves this machine (as on a network that blocks UDP; the
  mDNS host candidate is still offered); direct, STUN works as in stock. Verified:
  `network_selftest` `webrtc-persona-direct-srflx` and `webrtc-context-proxy-no-udp` (new;
  both fail on .2), `webrtc-ip-mock-behind-proxy` (new; passes on both), and the existing
  relay and `webrtc-no-relay-mdns-only` checks.
- **1035 (new):** browserscan marked an Android persona's OS as wrong in 4 of 5 fresh
  sessions. Its page sends the voice count it reads within 1 s of the first `getVoices()`;
  .2 delivered all 51 voices within milliseconds, while Android Chrome binds the TTS engine
  lazily and lists the engine's locales before `voiceschanged` fires, so a fresh session reads
  0. With no voices in that second the check passed 4 of 4. The Android persona now delivers
  its list 1.5-3 s after the first request of the session (one `voiceschanged`), and at once
  on later pages. Verified: browserscan's OS check passed 4 of 4 fresh sessions (other seeds);
  page 1 `voiceschanged` at 1919-2013 ms, page 2 at 1 ms.
- **1036 (new):** every persona fired `voiceschanged` twice per page (170's renderer backfill
  ran before the browser's reply, and the reply fired again); stock fires it once. The
  backfill now waits 1 s and does nothing once the browser has answered. Verified:
  `fingerprint_selftest` `voiceschanged-at-most-once` (new; fails on .2 for Windows, macOS and
  Android).
- **1037 (new):** canvas readback noise changed pixels in flat fills. browserscan draws an "H"
  on a 21x120 `rgba(102,102,102,0.4)` fill and lists every pixel whose red is not 102: stock
  returns glyph pixels only, .2 also returned background pixels (indices 67, 240, 367, 1002,
  1414, 1450, the same under every persona), and its server classified the canvas as
  competitor 12/14. A pixel is now changed only when fewer than a quarter of its 5x5
  neighbours share its colour (anti-aliased edges, thin lines, gradients); a sub-rectangle
  `getImageData` reads a 2-pixel margin so it decides as a full read does. Simulated on stock
  159's pixels: 0 eligible background pixels outside browserscan's expected set (was 2463),
  while the FingerprintJS text, geometry and gradient canvases keep 2790, 1250 and 4094
  eligible pixels. Verified: browserscan canvas class 0 for Windows, Linux and Android
  personas (was 12/14), pixel list equal to stock's (Linux, Android) or inside the expected set
  (Windows); `fingerprint_selftest` `canvas-two-flat-fills-two-colours` (new; 23 stray pixels
  on .2), and `canvas-differs-per-seed` / `-per-site` still pass; the toDataURL → image →
  getImageData round trip still returns identical bytes.
- **1038 (new):** WebGL readback noise broke R == A on a premultiplied edge: browserscan draws
  a red triangle into a 41x41 WebGL canvas and lists pixels whose red differs from alpha;
  every GPU returns none, .2 returned 3 (an edge pixel (64,0,0,64) read as (65,1,1,64)), and
  the server classified WebGL as competitor 1. The noise now leaves a colour channel that is 0
  or equal to alpha (compared without the low bit, so it stays idempotent; grey stays grey).
  Verified: `fingerprint_selftest` `webgl-red-edges-keep-r-equals-a` (new; 3 bad pixels on
  .2, 0 now).

- **Android persona against Chromium for Android (new reference).** DevTools phone emulation
  is desktop Chrome, so it could not show what the Android persona gets wrong. Chromium
  159.0.8154.0 for Android now runs on an Android 14 Pixel 7 emulator on the build server
  (setup and findings in `docs/ANDROID-REFERENCE.md`), and `tools/android_reference.py`
  (new) compares every window and Navigator property in order, the Android-only APIs and
  their answers, screen, connection and voices. On .2 it found 15 differences; on this build
  none remain beyond the known device and desktop-Android-build ones.
- **1039 (new):** `navigator.platform` under an Android persona was `Linux armv8l`; Chrome for
  Android hardcodes `Linux armv81` (digit one) on every device. Window and workers.
- **1040 (new):** the Android persona lacked `window.orientation`/`onorientationchange`,
  Contacts (`navigator.contacts`), Web NFC (`NDEFReader`), ContentIndex,
  `getDigitalGoodsService` and `navigator.connection.type`/`downlinkMax`, and had
  desktop-only `registerProtocolHandler`, CaptureController, Compute Pressure, built-in AI
  (`LanguageModel`, `Summarizer`, `Translator`), `FileSystemObserver`, Web Install and
  `SpeechRecognitionPhrase`. Now the reverse. The methods answer as on the phone: on Linux
  the NFC and Digital Goods interfaces had no browser binder (calling them would kill the
  tab); NFC now closes the pipe, Digital Goods answers `OperationError` "unsupported context",
  and a contacts picker opened with a gesture stays pending, as an untouched one does.
- **1041 (new):** `Object.getOwnPropertyNames(window)` came in the desktop build's order.
  Android builds have no V8 context snapshot (`use_v8_context_snapshot` excludes Android), so
  their globals come in template order; an Android persona now builds its page context the
  same way. The common-property order now matches the reference exactly.
- **1042 (new):** Android voices: the emulator's Google TTS list (64 voices, default
  `Bulgarian Bulgaria`/`bg_BG`, script variants such as `zh_HK_#Hant`) replaces the
  hand-written 51, and `voiceschanged` fires first with an empty list, then with the full one,
  as on the phone (1035's warm-up kept).
- **1043 (new):** an Android persona's `screen.availHeight` equalled the height (DevTools
  emulation does that); Chrome for Android leaves out the system bars, 75 CSS px with button
  and with gesture navigation. The persona validator checks the new rule.
- **1044 (new):** `navigator.permissions.query({name: "nfc"})` read `denied` under an Android
  persona (desktop blocks NFC); the phone reads `prompt`. A request with a gesture now waits
  like an open prompt (handing it to the desktop prompt killed the page's renderer in testing;
  caught before release by the reference tool).
- **1045 (new):** `document.lastModified` was formatted in the host's libc timezone (UTC on a
  server) while `Date` used the persona's: "13:00:49" next to "08:00:49 GMT-0500". It now uses
  ICU's timezone, as `Date` does; without a persona the value is unchanged. (Found by a survey of
  other anti-detect Chromium builds; written here.)
- Verified for 1039-1045: `fingerprint_selftest --platform android` checks
  `android-platform-armv81`, `android-apis-present`, `android-desktop-apis-absent`,
  `android-connection-wifi`, `android-api-answers`, `android-window-global-order`,
  `android-voices-google-tts`, `android-avail-minus-system-bars`, `android-nfc-permission-prompt`
  (all new, all fail on .2), and `lastmodified-in-date-timezone` for every persona.

### Still open
- browserscan's OS check under an Android persona passes when browserscan is the first page
  of a session (3 of 3) and fails on a later page, when the voice list is already loaded
  (7 of 8 seeds, Pixel and Samsung alike; .2 failed it too). Its engine probe now reads the
  window and JS features as Chrome 157 with `liedJS`/`liedWindow`, because the desktop-only APIs
  1040 removed are in its version tables; the persona's globals match Chromium for Android's.
  Whether a real Android 159 phone gets the same verdict is not verified: the emulator's
  Chromium never reached browserscan's analysis calls.
- From the survey of other builds (not changed here): Google's `X-Browser-*` validation
  headers on Google domains (needs a policy decision; ungoogled removes them); WebGL
  `getInternalformatParameter(SAMPLES)` over SwiftShader; popups opened with `window.open`
  sizes clamped to the real screen; `RTCRtpSender.getCapabilities()` codecs follow the host.
  Each needs a probe before a patch.
- macOS overlay: `upstream_watch` reports ungoogled-chromium-macos 159.0.8154.112-1.1 (pinned
  .107-1.1); macOS is not built here.
- browserscan's WebGL class stays 1 on this host: Chrome for Testing has no WebGL here at all
  (no GPU, SwiftShader fallback off), so there is no stock reference for its other WebGL
  checks on this machine. To be compared on a host with a GPU.
- Real Chrome stable's `ListAccounts` and network-time calls, and BotGuard loading on about
  half of Google searches (from .2).
- `--webrtc-ip` without the SOCKS5 relay still sends STUN from this machine (by design, the
  srflx is rewritten), so a STUN server the page names sees this machine's IP. Use the relay
  (`--socks5-udp`) behind a proxy.
- macOS: needs a Mac.

### Checked against .2
`tools/release_check.py` on the released .2 and on this build's x64 tarball, on the same host
(2026-12-19). `tools/compare_releases.py`: **no regressions**.

| Check | .2 | .3 |
|---|---|---|
| Clearcote audit, Windows | 257/257 agree | 257/257 agree |
| Clearcote audit, Linux | 236/237 agree | 236/237 agree |
| Clearcote audit, Android | 214/214 agree | 214/214 agree |
| Clearcote audit, macOS | 242/242 agree | 242/242 agree |
| fingerprint_selftest, Windows / Linux / Android / macOS | 72/69/72/68 pass, 4/3/13/4 fail | 76/72/85/72 pass, 0 fail |
| ua_selftest | 12 pass | 12 pass |
| network_selftest | 17 pass, 2 fail | 19 pass |
| persona validator | 0 errors | 0 errors |

- Every check that fails on .2 and passes on .3 is one of the new checks above.
- Fails on both: the Linux audit's "desktop client hints are filled in" (stock's empty
  `platformVersion`).
- `fingerprint_selftest` now grants geolocation with `Browser.setPermission`: its
  `Browser.grantPermissions` also denied every other permission for the test origin, which hid
  the browser's own defaults (it made NFC read `denied` on the candidate). Both builds were
  re-run with the corrected harness.
- Against stock: `tls_compare.py` identical (no persona, Windows, Android);
  `fingerprint_selftest --stock` on Chrome for Testing 159.0.8154.112: 51 pass, 0 fail;
  `android_reference.py --restart-reference`: 0 differences besides the 4 known ones;
  `render_compare.py`: only the persona's intended differences, and under the Android
  persona creepjs reads 31% "like headless" (stock phone emulation 50%, .2 56%) and pixelscan
  "No masking detected".
- Only Linux x64 was tested here; arm64 is cross-compiled from the same tree.
- After release, CI's persona library self-test (`fingerprint_library.py selftest`) failed one
  check: its synthetic Android capture fixture still had `availHeight == height`, which 1043's
  validator rule correctly refuses. Only the test fixture changed (no binary change);
  `release_check.py` now runs that self-test too, so the release gate covers it.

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
