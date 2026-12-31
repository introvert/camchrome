# camchrome

An open-source, anti-fingerprinting Chromium build: the latest
[ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium) plus an
engine-level fingerprint patch set, built from source you can read.

This repo holds patches, build configuration and scripts. The Chromium source itself
(~20 GB unpacked) is fetched into `build/`, which git ignores.

## Status

| Piece | Version | State |
|---|---|---|
| ungoogled-chromium base (Linux, Windows) | Chromium `159.0.8154.112` | pinned in `UPSTREAM` to the `159.0.8154.112-1` tag (Windows overlay `159.0.8154.112-1.1`); every patch in `patches/series` applies to it in order |
| ungoogled-chromium-macos overlay | `159.0.8154.112-1.1` | pinned; the series is not yet checked against the macOS tree, which needs a Mac. The last macOS build is 157 |
| Fingerprint patches (`patches/`) | 129 patches (965, 1027 and 1043 dropped on 159; 1029-1055 added; 1055 is not in a release yet) | Linux x64 and arm64 built on 159.0.8154.112 (official ThinLTO+PGO; arm64 cross-compiled); on Linux x64 every local self-test passes for Linux, Windows, macOS and Android personas (fingerprint 72/76/72/86 for Linux/Windows/macOS/Android, UA 15, network 21) and the Clearcote audit was run (see below). macOS arm64 was built and audited on 157 |
| Clearcote stealth audit | 381 checks | 159.0.8154.112 Linux x64, no GPU (`tools/persona_display.py`, persona fonts installed): **Windows 255/255, Android 212/212 and macOS 240/240 with no finding**; **Linux 234/235** with one finding (empty platformVersion), which Chromium leaves empty on Linux by design (`GetPlatformVersion()`), so every real Chrome on Linux shows it |

The current release is Chromium `159.0.8154.112` for Linux x64 and arm64, the version of Google Chrome
stable on Linux (160 is in early-stable rollout on Windows and macOS). The base is the ungoogled-chromium
`159.0.8154.112-1` tag. The
last macOS build is `v157.0.8103.78-camchrome.2`; the 156 macOS build is preserved at tag
`v156-audit100`. Windows is not ported.

The patches in `patches/` come from
[Clearcote](https://github.com/clearcotelabs/clearcote-browser) at commit
`ac40bdc` (BSD-3-Clause; see `LICENSE.clearcote` and `CREDITS.md`), rebased from 151 to
157 and extended with patches 986–994 (see below). They cover canvas, WebGL, WebGPU,
audio, fonts, GPU info, screen, timezone/locale, WebRTC, client hints, `navigator.webdriver`,
headless and CDP `Runtime.enable` signals, and more.

### What 986–989 add

| Patch | Fix |
|---|---|
| `986-canvas-alpha-and-grey-coherence` | alpha=0 pixels read black; grey stays grey |
| `987-engine-version-and-macos-persona` | every version surface derives from the engine; macOS personas get Apple Silicon GPU/screen/voices/devices |
| `988-webgl-readback-and-timing` | readPixels clips to the framebuffer, PBO and array exits agree, and spoofed `getParameter` values pay Chrome's GPU round-trip latency |
| `989-cpu-tier-and-netinfo-hints` | `navigator.cpuPerformance` follows the persona's cores; `RTT/Downlink/ECT` client hints match `navigator.connection` on navigations and subresources alike |

### What 990–991 add (network)

| Patch | Fix |
|---|---|
| `990-quic-over-socks5-udp` | HTTP/3 through a SOCKS5 proxy's UDP relay (`--socks5-udp`), with the origin resolved by the proxy, never locally; named relay proxies; no relaying to private addresses (also behind a proxy client on 127.0.0.1); a relay address the proxy reports from behind NAT is replaced by the proxy's own; a proxy that never answers UDP ASSOCIATE fails after 15 s |
| `991-webrtc-relay-exit-ip` | WebRTC's srflx candidate is the proxy's exit IP without `--webrtc-ip`: real STUN runs through the relay, host candidates stay hidden, and a STUN/TURN server **name** is resolved by the proxy, never by this machine's DNS |

Through a SOCKS5 proxy that supports UDP ASSOCIATE:

```bash
chrome --proxy-server=socks5://proxy.example:1080 --socks5-credentials=user:pass --socks5-udp
```

QUIC and WebRTC then leave through the proxy like TCP does. If the proxy refuses UDP, QUIC falls
back to HTTP/2 over the TCP tunnel and WebRTC has no UDP path (no direct fallback). Test the relay
locally with `tools/socks5_udp_proxy.py` (a SOCKS5 proxy with UDP ASSOCIATE).

### What 992 adds (Android personas)

| Patch | Fix |
|---|---|
| `992-android-persona-mobile-behaviour` | with `--fingerprint-platform=android` the mouse becomes touch on web pages (touchstart, `pointerType: "touch"`, taps), deviceorientation/devicemotion stream a phone held in a hand, fonts answer with the handset set from Android's `fonts.xml` (on Linux and macOS hosts), `getVoices()` lists the Google TTS voices, and `outerWidth` is the phone's screen width |

The window is sized to the persona's screen (975), and since 997 Chrome's 500 px desktop minimum
no longer widens it, so a `width=device-width` page lays out at exactly `screen.width` and a page
without a viewport tag at Android's 980 px. Drive it with mouse events, CDP `Input.dispatchMouseEvent` or `Browser.humanized*`
(all become touch; browser UI pages such as chrome:// and DevTools keep the mouse). A raw CDP
`Input.dispatchTouchEvent` switches that tab to injected touch, and mouse events stay mouse events
there afterwards.

### What 993 adds (human input)

| Patch | Fix |
|---|---|
| `993-humanized-typing-scroll-drag` | `Browser.humanizedType`, `Browser.humanizedScroll` and `Browser.humanizedDrag` next to 130's `humanizedClick`: human typing rhythm with Shift handling and corrected typos, per-OS wheel/trackpad/swipe scrolling, and drags, all as trusted input without attaching to the page |
| `994-persona-validator-cli` | The persona validator as a small standalone binary that CI builds on every push, plus the persona bugs it found: macOS personas validated against Windows rules, 10 touch points under a Mac UA, imported Android and macOS captures overwritten by the platform tables, and an unset platform validated as Windows |

```python
browser.call("Browser.humanizedClickSelector", {"targetId": tid, "selector": "#email"})
browser.call("Browser.humanizedType", {"targetId": tid, "text": "me@example.com", "typoRate": 0.03})
browser.call("Browser.humanizedScroll", {"targetId": tid, "deltaY": 900})
```

### What 995–996 add (identity and switches)

| Patch | Fix |
|---|---|
| `995-ua-client-hints-coherence` | the UA string, `Sec-CH-UA`, the full-version list and `navigator.userAgentData` (page and workers) always agree: with a persona, with `--fingerprint-brand`, with `--user-agent`, and with CDP `Emulation.setUserAgentOverride` with or without `userAgentMetadata` (explicit metadata is kept exactly as given). No Chrome version is hard-coded any more |
| `996-webgl-readback-no-farble` | `--cc-no-farble` also turns off the WebGL `readPixels` perturbation |
| `997-android-persona-viewport` | an Android persona's content area is the phone's width (no 500 px desktop minimum), and viewport meta tags stay off under a desktop-site override, as on Android |

### What 998–999 add (persona coherence)

| Patch | Fix |
|---|---|
| `998-persona-heap-and-webgpu-texture-coherence` | schema-1 personas below 8 GB report a JS heap V8 could give that RAM (the fixed 4.4 GB limit was impossible on 4 GB), and WebGPU's 1D/2D texture limits never exceed the persona's WebGL `MAX_TEXTURE_SIZE` (Android GPUs). The validator's 5,000-persona sweep now has 0 warnings |
| `999-android-persona-overlay-scrollbars` | the scrollbar style follows the persona OS, not the host theme: overlay (0 px) for Android, classic for Windows and Linux (also on a Mac host with overlay scrollbars). Set in the browser's renderer preferences, which is what Blink actually applies |

### What 1000–1002 add (no-GPU hosts, phone viewport)

| Patch | Fix |
|---|---|
| `1000-persona-webgl-without-gpu` | a persona always has WebGL. Since Chrome 137 a host without a usable GPU (server, VM, Xvfb) gets `getContext("webgl") === null`, which no real visitor shows; a persona now opts into SwiftShader, under the persona's GPU strings, limits and extensions. With a GPU nothing changes |
| `1001-android-persona-page-scale` | an Android persona takes Android's page-scale range (0.25 to 5), so a page without a viewport tag is zoomed out to fit (innerWidth 980, scale ~0.42) instead of scrolling sideways at scale 1; `-webkit-text-size-adjust` is honoured |
| `1002-android-persona-outer-height-unzoomed` | an Android persona's `outerHeight` is the window's height: the same in every frame, unchanged by page zoom, within the screen |

### What 1003–1028 add (found by the Clearcote audit on a Linux server)

| Patch | Fix |
|---|---|
| `1003-persona-cpu-affinity` | the persona's core count is true: on Linux the browser pins itself to as many CPUs as the persona claims before any thread pool or child process starts, so a 64-core server no longer runs 16 workers in parallel under a 6-core claim |
| `1004-persona-webgl-no-performance-caveat` | a persona GPU does not refuse `failIfMajorPerformanceCaveat` (over SwiftShader that refusal exposed software rendering) |
| `1005-persona-webcodecs-hardware-coherence` | WebCodecs `prefer-hardware` answers from the same persona codec table as MediaCapabilities `powerEfficient` |
| `1006-linux-persona-and-viewport-coherence` | a Linux persona sends the empty platformVersion Chromium on Linux sends, and Mesa's GL limits next to a Mesa renderer string; `MAX_VIEWPORT_DIMS` is the persona GPU's (D3D11: 32767) |
| `1007-windows-persona-coherence` | D3D11 renderer strings carry the 8-digit device id ANGLE prints; `ActiveText` is the Windows hotlight colour; the UA stylesheet follows the persona OS; shaders translate to HLSL under a D3D11 renderer string (966 on by default); Web Bluetooth for Windows, macOS and Android personas |
| `1008-android-persona-platform-surface` | an Android persona has Chrome for Android's API surface (no EyeDropper, `navigator.keyboard`, `windowControlsOverlay`, Document PiP, Local Font Access, WebHID; BarcodeDetector present), has a window the size of its screen (content exactly the phone's width on any X screen), and claims the Google Chrome brand by default |
| `1009-persona-orientation-and-mesa-limits` | a desktop persona's `screen.orientation` follows its own screen, not the X screen's shape; Mesa uniform components and varyings match a Mesa renderer |
| `1010-persona-fullscreen-outer-height` | a fullscreen window is as tall as the persona screen, not its work area |
| `1011-windows-persona-drive-letter-urls` | under a Windows persona every URL parse (`new URL()`, `<a>.href`, `Request`) reads `C:/x` as `file:///C:/x`, as a Windows build does |
| `1012-persona-color-depth` | `screen.colorDepth` is 24 or 30, never 32 (4% of personas drew 32, which the CSS `color` feature cannot decompose) |
| `1013-canvas-noise-idempotent-and-clipped` | canvas and WebGL noise is idempotent, so a `toDataURL` PNG drawn into another canvas reads back exactly what `getImageData`/`readPixels` returned; noise stays inside the `readPixels` clip; `toBlob` carries the same per-site noise as `toDataURL` |
| `1014-windows-persona-font-names-and-layout` | the localized CJK family names DirectWrite answers to; `local()` finds a persona font through its clone; unhinted linear advances under a Windows or macOS persona |
| `1015`, `1018`, `1019` | canvas text under a Windows persona carries DirectWrite's anti-aliasing ladder (16 levels) in every process, on both Skia font backends (FreeType and Fontations); `local()` by full name |
| `1016-windows-persona-no-flag-ligatures` | regional-indicator pairs render as two letters under a Windows persona (Segoe UI Emoji has no flags); ZWJ and skin-tone sequences still form |
| `1017-android-persona-raster-scale` | an Android persona rasterises at floor(width × dpr) / width: the viewport is exactly the phone's width and a 100 px box measures within one device pixel of 100 × dpr |
| `1020-persona-local-fallback-latin-only` | the `local()` fallback only accepts a clone that renders Latin, so a face never loads by name while being invisible to layout |
| `1021-windows-persona-fontations-float-advances` | a Windows persona's advances are read in design units and scaled in float, so stepping the font size by 0.01 px changes text width on nearly every step, as on Windows (Linux: ~64%, a 1/64 px size grid) |
| `1022-persona-cpu-blocks-per-instance` | each browser pins itself to its own block of CPUs, so several personas on one server do not slow each other's single-thread baseline (which read as more parallelism than claimed) |
| `1023-chrome-seed-feature-defaults` | the web surface Google's variations seed gives every Chrome: no Topics, Fenced Frames or Attribution Reporting names, and `navigator.globalPrivacyControl` and `<a hrefTranslate>` present; a Linux persona's 10588 global and prototype names equal Chrome for Testing 158's |
| `1024-blob-native-endings-follow-persona` | `new Blob(..., {endings: "native"})` writes CRLF for a Windows persona, LF otherwise |
| `1025-macos-persona-text-raster-webgpu` | a macOS persona steps text like CoreText, rasterises at its 2x ratio and prefers `bgra8unorm` in WebGPU. |
| `1026-gzip-os-byte-follows-persona` | `CompressionStream("gzip")` writes the claimed OS in the header's OS byte (10 Windows, 19 macOS, 3 Linux and Android), as Chrome's zlib on that OS does |
| `1028-arm-persona-nan-sign` | a macOS (Apple Silicon) or Android persona stores a NaN into a float typed array or a DataView with the sign bit clear, as an ARM CPU makes it (x86 sets it), in the runtime, the builtins and both JIT tiers; the Clearcote CPU-architecture check passes for a macOS persona on an x86-64 host. A NaN WebAssembly writes to its own memory keeps the host's sign |
| `1029-webgl-readback-noise-rendered-only` | WebGL readback noise applies only to rendered pixels (draws, clears, blits, copies of rendered pixels, uploads from a canvas, video or ImageBitmap). Bytes a page uploads from an array or ImageData and reads straight back come back unchanged, as on stock Chrome (Clearcote's texture read-back check) |
| `1030-webrtc-mdns-host-no-local-stun` | WebRTC offers an mDNS host candidate like stock Chrome (ungoogled's policy gave none behind a proxy without UDP); behind a proxy without `--webrtc-ip` or the SOCKS5 relay no STUN/TURN packet leaves this machine, so no candidate carries its IP (1034 moved that decision to the network service) |
| `1031-webgl-persona-size-limits` | on a host without a GPU, texture/renderbuffer/cube sizes report the persona GPU's (16384), not SwiftShader's 8192, and per-stage texture units the persona's (16/16/32 for D3D11, Metal, mobile; 32/32/64 Mesa) |
| `1032-navigator-property-order` | `Navigator.prototype` keeps stock Chrome's property order; an Android persona deletes the desktop-only attributes instead of gating them with a runtime flag |
| `1033-third-party-cookies-chrome-default` | third-party cookies follow Chrome's default (blocked in incognito only), so cross-site requests carry `Sec-Fetch-Storage-Access: active` as in stock Chrome |
| `1034-webrtc-udp-follows-context-proxy` | WebRTC's UDP follows the proxy of the browser context the page runs in (command line, PAC, system or a per-context CDP proxy): proxied without the SOCKS5 relay or `--webrtc-ip`, no P2P UDP leaves this machine; a direct connection gathers an srflx candidate like stock (was hidden under any persona, read as "WebRTC disabled") |
| `1035-android-persona-tts-warmup` | an Android persona's voice list arrives after a 1.5-3 s TTS warm-up on the first request in a session, as Android Chrome's lazy TTS binding does; later pages get it at once |
| `1036-speech-voiceschanged-once` | one `voiceschanged` per page under a persona, as stock (the renderer backfill fired a second one) |
| `1037-canvas-noise-busy-pixels-only` | canvas readback noise only on pixels whose 5x5 neighbourhood is busy (anti-aliased edges, thin lines, gradients), never on a flat fill or a solid stroke |
| `1038-noise-keeps-channel-relations` | readback noise leaves a colour channel that is 0 or equal to alpha, so a premultiplied edge keeps R == A and an undrawn channel stays 0 |
| `1039-android-persona-navigator-platform` | an Android persona's `navigator.platform` is Chrome for Android's hardcoded `Linux armv81` (was `Linux armv8l`) |
| `1040-android-persona-api-surface` | an Android persona has Chrome for Android's APIs (orientation, Contacts, Web NFC, ContentIndex, Digital Goods, `connection.type`) and not the desktop-only ones (`registerProtocolHandler`, CaptureController, Compute Pressure, built-in AI, Web Install, ...); their methods answer as on a phone instead of killing the tab |
| `1041-android-persona-window-global-order` | an Android persona's page context is built without the V8 context snapshot, as on every Android build, so `window` lists its globals in Android's order |
| `1042-android-persona-voices` | an Android persona's voices are an Android 14 phone's Google TTS list (64, default `bg_BG`), announced first empty, then full |
| `1044-android-persona-nfc-permission` | an Android persona's NFC permission reads `prompt`; a request with a gesture waits like an open prompt |
| `1045-lastmodified-persona-timezone` | `document.lastModified` is in the persona's timezone (ICU's), not the host's libc one |
| `1046-webrtc-ip-no-direct-udp-behind-proxy` | `--webrtc-ip` behind a proxy without the UDP relay keeps its fabricated srflx candidate and sends no UDP from this machine (ICE checks to a page's own peer showed the host IP) |
| `1047-android-persona-webrtc-lan-host` | an Android persona's WebRTC host candidate is a private LAN address of its own (no mDNS name), with the matching srflx `raddr`, as Chrome for Android, which has no mDNS responder, shows; this machine's addresses never appear |
| `1048-netinfo-per-persona-and-per-site` | `navigator.connection.rtt`/`downlink` and the `RTT`/`Downlink` hints are drawn per persona (measured tables) and carry Chrome's per-site noise, instead of 50 / 10 everywhere |
| `1049-cdp-platform-override-wins` | a CDP `Emulation.setNavigatorOverrides` platform wins over the persona, as it does in Chrome |
| `1050-brand-version-real-releases` | `--fingerprint-brand-version` for Chrome or Edge must be of the engine's major, and Edge with no known release for the engine claims plain Chromium instead of `<major>.0.0.0` |
| `1051-android-persona-exact-viewport` | an Android persona's layout viewport is the whole CSS pixels of the phone's panel: `innerWidth`/`clientWidth` 411 next to `screen.width` 412 on a 1080 px Pixel 7, as Chrome for Android (it rasterises at exactly its ratio; with `tools/persona_display.py`) |
| `1052-android-persona-android-fonts` | an Android persona answers to exactly Android 14's `fonts.xml` family names and aliases and draws them in Android's own fonts and weights (Roboto, Noto Serif, Droid Sans Mono, Cutive Mono, ...); generic families and `system-ui` as on the phone |
| `1053-persona-os-generic-fonts` | Windows and macOS personas use their own OS's generic font families (CSS `monospace` is Courier New / Menlo, not Linux's "Monospace"); Menlo renders through DejaVu Sans Mono; a macOS persona's `system-ui` resolves |
| `1054-android-persona-chrome-android-surface` | An Android persona's Web API surface, permissions and defaults are Google Chrome 159 for Android's: WebHID, `navigator.keyboard` (empty layout map), `navigator.managed`, `windowControlsOverlay` and Fenced Frames are back; `getDisplayMedia`, `setSinkId`, CropTarget/RestrictionTarget, `ariaActionsElements`, `new Notification()`, Global Privacy Control are gone; keyboard-lock/pointer-lock/captured-surface-control permission names throw and window-management is denied; Android tap-highlight colour; math in sans-serif and symbol fallback through the phone's subsetted Noto Sans Symbols; Bluetooth and a platform authenticator present; Google TTS's current 89 voices |
| `1055-persona-host-font-leaks` | Font names the host's fontconfig resolves (Helvetica Neue, Sans, BlinkMacSystemFont, Roboto) show only for the persona OS that has them; family names match in any case (`arial` was absent under a Linux persona); a Windows persona's regional-indicator letters all come from the emoji font; an Android persona's font names are present without AOSP's files installed |

## Running on a Linux server without a GPU

camchrome runs headful under Xvfb on a machine with no graphics card. What a site sees there,
compared with stock Chrome on the same machine (`tools/render_compare.py`, 2026-11-19, 64-core
Linux x64 server with only a BMC VGA adapter):

| | stock Chrome 157 / 158 | camchrome persona |
|---|---|---|
| WebGL | none (`getContext` returns null) | the persona GPU (e.g. Intel UHD 770 on D3D11 for Windows, Mali-G710 for Android) over SwiftShader (1000) |
| deviceandbrowserinfo.com bot test | "You are a bot" | "You are human" |
| CreepJS "like headless" | 50% | 31–38% |
| Mobile detection (whatismybrowser, browserleaks client hints, deviceandbrowserinfo) | — | Android persona: "Chrome on Android", `Sec-CH-UA-Mobile ?1`, phone model, `is mobile: true` |
| Real sites (Google, YouTube, Wikipedia, GitHub, BBC, Amazon, Reddit, DuckDuckGo) | desktop layout | desktop personas: the same layout as stock; Android persona: the same mobile pages as Chrome's own phone emulation (m.youtube.com, 412 px layouts, zoom-to-fit for pages without a viewport tag) |

How to look like a real browser on such a host:

1. **Run headful on a display shaped like the persona, with a window manager.**
   `tools/persona_display.py` asks the browser for the persona's screen and devicePixelRatio,
   starts Xvfb at exactly that size, starts a window manager (openbox, fluxbox, xfwm4, icewm…)
   and runs the browser (or a test harness) on it:
   ```bash
   sudo apt-get install xvfb openbox
   tools/persona_display.py --binary ./chrome --fingerprint=alice --fingerprint-platform=windows -- \
     ./chrome --fingerprint=alice --fingerprint-platform=windows
   ```
   Never `--headless`. Without a window manager X11 windows never change state, so a page's
   `requestFullscreen()` leaves the window at its size (stock Chrome too); with an X screen of
   another size than the persona's, a fullscreen window does not match the screen the page sees.
2. **Use a persona** (`--fingerprint=<seed>`). It brings WebGL (1000); without one the browser
   has no WebGL, like stock Chrome there.
3. **Pick the persona OS for the traffic you want to blend into.** Every persona answers font
   probes with its own OS's set, whatever the host has installed (040, 971, 992): a Windows
   persona shows Segoe UI, Calibri, Consolas and no DejaVu/Liberation; an Android persona shows
   Roboto and Android's `fonts.xml` aliases; a macOS persona Helvetica Neue, Menlo and Hiragino.
   A Windows persona joins the largest crowd; a Linux persona matches the host exactly.
4. **Match timezone, language and location to the proxy exit**: `--timezone`,
   `--accept-lang`, `--fingerprint-location`. On Linux `--lang` alone changes nothing a page
   sees (as in stock Chrome): `--accept-lang=de-DE,de` sets `navigator.languages`, `Intl` and the
   `Accept-Language` header, and the environment variable `LANGUAGE=de_DE` also puts the browser's
   own texts (form validation messages) in German. A server's own IP is a datacenter IP and its
   clock is usually UTC: pixelscan reports "Timezone spoofed, Proxy detected" for stock Chrome
   there too. Use a residential proxy (`--proxy-server=socks5://… --socks5-udp`).
5. **Install the persona fonts** for Windows, macOS and Android personas:
   `scripts/install-persona-fonts.sh --system` (or `--user` without root). A cross-OS persona
   renders each of its OS's fonts through an open metric-compatible clone (Arimo for Arial,
   Carlito for Calibri, Selawik for Segoe UI, WenQuanYi and IPA for the CJK faces, ...); without
   the clones those families fall back to a generic and pages can measure it. An Android persona
   renders through Android 14's own fonts (Roboto, Noto Serif, Droid Sans Mono, ...), which the
   script fetches from AOSP pinned by SHA-256 (1052). Use `--dir DIR` and run with
   `FONTCONFIG_FILE=DIR/fonts.conf` for exact Android serif text: that file also keeps the
   distribution's newer Noto Serif out, whose advances differ slightly from Android's.
6. **Run several personas side by side** freely: each browser takes its own block of CPUs (1022).
7. **Known limits on SwiftShader**: WebGL `MAX_TEXTURE_SIZE` stays at SwiftShader's 8192, so
   textures the page allocates really fit (a desktop D3D11 GPU would report 16384); there is
   no WebGPU adapter (as on a real GPU-less Windows VM); WebGL draws are CPU-speed. For
   pixel-exact GPU output use the canvas bridge (`--canvas-bridge-url`, 065) to a host with a GPU.

Every Chrome version claim comes from the engine (159.0.8154.112) or from
`--fingerprint-brand-version`. `--fingerprint-brand=edge` reports the Edge stable build for the
engine's Chromium major from 995's table: 158.0.4370.61 on 158, 159.0.4402.72 on 159. On a new
major with no row yet, Edge is not claimed (plain Chromium, with a warning; 1050) until the row
is added (`tools/upstream_watch.py` shows Edge stable) or a full Edge build of that major is passed
with `--fingerprint-brand-version`. A `--fingerprint-brand-version` of another major than the
engine's is ignored for Chrome and Edge, since the page reads the engine's JS features; without
the switch every claim is the engine's own version.
Opera and Vivaldi have no reliable default, so `--fingerprint-brand=opera|vivaldi` needs
`--fingerprint-brand-version=<their version>`; without it plain Chromium is claimed. An Android
persona claims Google Chrome by default (1008).

## Driving camchrome with Playwright or patchright

Measured on 159.0.8154.112-camchrome.3 with Playwright 1.66 and patchright 1.66 (Windows
persona, against camchrome launched without a driver). camchrome already hides the driver itself:
`navigator.webdriver` is false, the `Runtime.enable` console-stack check does not fire, no
globals are added to the page, request headers are identical and in the same order, and
pointer/hover media queries keep the persona's values. What gave the driver away were its
defaults:

| Default | What a page sees | Use instead |
|---|---|---|
| Viewport emulation (1280x720) | a 1280x720 content area in a 1296x768 window that is taller than the screen's available height, at x=35 | `viewport: null` (Python: `no_viewport=True`) on `new_page`/`new_context` |
| Headless | scrollbars 0 px wide (`--hide-scrollbars`) | `headless: false`, under Xvfb with `tools/persona_display.py` |
| `locale`, `timezone_id`, `user_agent`, `geolocation` options | values set over DevTools next to the persona's own | leave them unset; use the persona's switches (`--timezone`, `--fingerprint-location`, ...) |

With those settings both drivers matched the driver-less launch on every probed value. Prefer
patchright: it runs `page.evaluate` code in an isolated world, so the page's own stack traces
never show the driver's scripts.

```python
from patchright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="./chrome", headless=False,
                                args=["--fingerprint=alice", "--fingerprint-platform=windows"])
    page = browser.new_page(no_viewport=True)
    page.goto("https://example.com")
```

Not measured yet: the effect of the rest of Playwright's launch switches
(`--disable-features=ThirdPartyStoragePartitioning,HttpsUpgrades,...`,
`--disable-back-forward-cache`, `--disable-field-trial-config`, `--disable-extensions`,
`--disable-component-update`).

## Automation: local API, MCP, recorder, synchronised windows

`tools/camauto.py` drives camchrome with the engine's human input and never touches the page's
main world (reads run in an isolated world; `Runtime.enable` is never sent).

```bash
tools/camauto.py api --port 7878 -- --proxy-server=socks5://proxy:1080 --socks5-udp
#   POST /v1/browsers {"pick": {"os": "windows", "seed": "c42"}}  ->  {"id": "b1", ...}
#   POST /v1/browsers/b1/actions {"action": "click", "selector": "#login"}
tools/camauto.py mcp                       # MCP server on stdio (browser_launch, _click, _type, ...)
tools/camauto.py record --out flow.json --url https://example.com -- --fingerprint=alice
tools/camauto.py replay flow.json --secrets '{"#password": "..."}' -- --fingerprint=bob
tools/camauto.py sync --count 3 --flags-each "--fingerprint=s{n}" --url https://example.com
```

The API binds to loopback and wants the bearer token it prints. Add the MCP server to a client
as a stdio command: `python3 /path/to/camchrome/tools/camauto.py --binary /path/to/chrome mcp`.

## Customizing the persona

One seed drives every surface (UA, UA-CH, canvas, WebGL/WebGPU, audio, fonts, screen,
timezone, voices, devices). The same seed produces the same machine in every process and on
every origin; a different seed produces a different but internally coherent one.

```bash
build/src/out/Default/Chromium.app/Contents/MacOS/Chromium \
  --fingerprint=demo --fingerprint-platform=macos --window-size=1280,800
```

| Flag | Effect |
|---|---|
| `--fingerprint=<seed>` | Selects the persona. Non-numeric seeds are hashed deterministically. |
| `--fingerprint-platform=windows\|linux\|macos\|android` | OS the persona claims. Defaults to the host platform. |
| `--fingerprint-brand=chrome\|edge\|opera\|vivaldi`, `--fingerprint-brand-version=<v>` | UA brand and version. The default claims the engine's own Chromium version. |
| `--fingerprint-gpu-vendor=…`, `--fingerprint-gpu-renderer=…` | Override the derived GPU. The macOS persona defaults to ANGLE/Metal; Windows to ANGLE/D3D11. |
| `--fingerprint-hardware-concurrency=<n>`, `--fingerprint-device-memory=<gb>` | CPU/RAM. A claim below the host's real cores is refused by the coherence checks (the audit measures worker parallelism). |
| `--fingerprint-screen-width/-height/-avail-width/-avail-height/-color-depth/-device-pixel-ratio/-max-touch-points` | Explicit screen/touch values. |
| `--timezone=<IANA>`, `--fingerprint-location=<lat,lng>` | Timezone and geolocation. |
| `--fingerprint-schema=2` | Versioned derivation: couples screen class and GPU class to the hardware tier and sizes the JS heap from RAM. |
| `--fingerprint-profile=<base64>` | Import a captured profile. It is authoritative over the seed; fields it omits keep the seed's values. `tools/fingerprint_library.py` captures real devices into `profiles/library/` and prints these flags for one (see `profiles/README.md`). |
| `--fingerprint-tls-profile=chrome-156` | TLS ClientHello persona; absent/native leaves BoringSSL stock. |
| `--disable-gpu-fingerprint` | Present the real GPU (strings, limits, extensions, pixels) instead of the persona. |
| `--disable-gpu-string-spoof` | Only the UNMASKED vendor/renderer strings go real; limits, extensions and noise stay on the persona. |
| `--disable-canvas-noise`, `--disable-fingerprint-noise` | Turn canvas-only, or all, farbling off. |
| `--portable-profile`, `--profile-encryption-key=<secret>` | Store the profile's cookie key in the profile, or derive it from a caller secret. |
| `--canvas-bridge-url=ws://…` | Forward canvas/WebGL rendering to a real-GPU host (see 065). |
| `--socks5-udp` | With a SOCKS5 `--proxy-server`: relay QUIC (990) and WebRTC (973) UDP through the proxy's UDP ASSOCIATE. |
| `--socks5-credentials=user:pass` | RFC 1929 credentials for the SOCKS5 proxy (TCP and the UDP relay). |
| `--webrtc-ip=<ip>\|auto` | `<ip>`: fabricate the WebRTC srflx candidate at that IP, no STUN (100). `auto` or absent with `--socks5-udp`: real STUN through the relay finds the exit IP (991). |

## Requirements

- Linux x64 or macOS with Xcode + the Metal toolchain
  (`xcodebuild -downloadComponent MetalToolchain`)
- ~32 GB RAM for the official ThinLTO link; `config/args.mac.gn` builds without
  LTO/PGO/PCH so a 24 GB machine works. ~120 GB free disk, many CPU cores, several hours.
- `git`, `python3` (3.10+ for building), `ninja`, `xz`, `curl`; Linux also needs Chromium's
  [build deps](https://chromium.googlesource.com/chromium/src/+/main/docs/linux/build_instructions.md#install-additional-build-dependencies)
- macOS also needs `go`, `esbuild` and `typescript` (e.g. `brew install ninja esbuild typescript`)

## Build

```bash
scripts/00-fetch-source.sh            # ungoogled tooling + Chromium tarball -> build/src
scripts/01-apply-patches.sh --check   # ungoogled base + overlay, then list fingerprint patches that fail
scripts/01-apply-patches.sh           # apply everything
scripts/02-build.sh                   # gn gen + ninja -> build/src/out/Default/chrome
```

`TARGET` defaults to `linux` or `mac` from the host; `WORK` defaults to `./build`.
`TARGET_CPU=x64|arm64` cross-compiles (Linux arm64 from an x64 host, macOS x64 from Apple
Silicon). `GN_ONLY=1 scripts/02-build.sh` stops after `gn gen`, and
`NINJA_TARGETS="$(scripts/patched-sources.sh)" scripts/02-build.sh` compiles only the files the
series touches, a quick check that a rebase builds.

On Linux, `00-fetch-source.sh` also fetches what the lite tarball leaves out
(`scripts/linux-toolchain.sh`): Chromium's clang, Rust and Debian sysroot, the DEPS-pinned
libclang and node (`scripts/fetch-gcs-dep.py`, sha256-checked), tsgo and esbuild at the versions
DEPS names, and links the host `go`, `gperf` and `python3` where the build expects them. The host
needs `python3`, `npm`, `go`, `gperf`, `ninja` and `curl`.

### Linux on a Mac (Docker)

Chromium's Linux host toolchain is x86-64 only. On Apple Silicon, `scripts/docker-linux-build.sh`
builds inside an x86-64 Ubuntu 24.04 container (Docker Desktop runs it under Rosetta), with the
tree in a Docker volume:

```bash
scripts/docker-linux-build.sh arm64      # or x64; docker logs -f camchrome-linux-arm64
```

It uses `config/args.linux.lowmem.gn` (no ThinLTO/PGO, fits ~18 GB of container memory; pass
`ARGS_FILE=config/args.linux.gn` on a 64 GB machine for the official configuration), installs a
pinned Go 1.26 for Dawn, and resumes where it stopped. Any machine can pick another args file with
`ARGS_FILE=... scripts/02-build.sh`.

`config/args.win.gn` is Clearcote's Windows cross-compile config. It needs their xwin SDK setup,
which is not ported here.

## Stealth audit

`tools/stealth_audit.py` drives the built browser over raw CDP (no Playwright/Puppeteer,
so no driver flags or bindings pollute the result) and runs the public
[Clearcote audit](https://www.clearcotelabs.com/audit).

```bash
tools/stealth_audit.py --seed demo                      # 218/218 engine + fingerprint checks
tools/stealth_audit.py --seed demo --interact           # + the 18 input checks -> 236/236
tools/stealth_audit.py --seed demo --signals            # offline signal dump, no network
```

Without `--interact` the audit reports the 18 input checks as "not attempted" and scores
218/218. With `--interact` the harness completes its five optional input steps using
trusted CDP input (it aims inside each control, holds for a human interval, sends
`PointerEvent.pressure` 0.5 while a button is held and uses real key events), which lets
the audit score those checks too: 236/236 agree, 0 findings, score 100/100.

Chromium 157 builds Crubit's `cc_bindings_from_rs` against the rustc-dev toolchain;
`scripts/00-fetch-source.sh` sets that toolchain up and `scripts/02-build.sh` builds
Crubit before GN runs.

Results are written to `build/stealth-audit.txt` / `.json` (audit) and
`build/stealth-signals.json` (`--signals`).

## Tests

| Tool | What | Network |
|---|---|---|
| `scripts/check-repo.sh` | series integrity, patch syntax, dead doc links, shellcheck, Python | no |
| `tools/fingerprint_selftest.py` | one local check per patched surface, named after its patch | no |
| `tools/network_selftest.py` | proxies, QUIC and WebRTC over the SOCKS5 relay, humanized input, no-farble, portable profile | no (needs `aioquic`) |
| `tools/ua_selftest.py` | UA string, client hints and `userAgentData` agree in every identity mode (995) | no |
| `tools/render_compare.py` | detection sites and real sites in stock Chrome (desktop, and DevTools phone emulation) next to camchrome (desktop, Windows and Android personas): every probe where camchrome differs from stock, plus screenshots side by side | yes |
| `tools/stealth_audit.py` | the Clearcote audit (acceptance test) | yes |
| `tools/site_checks.py` | browserleaks QUIC, Twilio WebRTC, fingerprint.com, pixelscan, browserscan, reCAPTCHA… | yes, plus a SOCKS5 proxy with UDP |
| `tools/upstream_watch.py` | pinned upstreams vs their newest tags, Chrome stable, Clearcote patch changes, reference repos (`docs/UPSTREAM-SOURCES.md`); run weekly by `upstream-watch.yml` | yes |

```bash
tools/fingerprint_selftest.py --platform macos          # against the build
tools/fingerprint_selftest.py --stock --binary "$(command -v google-chrome)"   # harness only
```

`docs/FINGERPRINT-TESTS.md` maps every patch to its tests and lists the untested ones;
`docs/TEST-MATRIX.md` is the external-site matrix.

## CI

`.github/workflows/build.yml` runs the repository checks and the self-test harnesses on every
push, then fetches, patches, runs `gn gen` and compiles the patched files for linux-x64. The
other targets (linux-arm64, mac-arm64, mac-x64) are compile-checked when the workflow is
dispatched or a `v*` tag is pushed: hosted macOS minutes cost 10x, and two ~2 h macOS jobs on
every push are most of a month's free minutes. `upstream-watch.yml` checks the pins weekly.
Dispatch it with `mode=full` (or push a `v*` tag) to build
and upload the browser. A full build does not fit GitHub's standard runners (disk and the 6 h
limit): set `linux_runner` / `mac_runner`, or the repository variables
`CAMCHROME_LINUX_RUNNER` / `CAMCHROME_MAC_RUNNER`, to larger or self-hosted runners.

## Rebasing the patches to a new Chromium

1. Bump `UG_TAG` and `UGW_TAG` (and `UGM_TAG` when moving macOS) in `UPSTREAM`.
2. `scripts/00-fetch-source.sh && scripts/01-apply-patches.sh --check` lists the failing patches.
3. Fix each in order: run `patch -p1 -f < patches/<name>` in `build/src`, resolve the `.rej` hunks
   by hand, then regenerate that one patch from the commit that contains it. Keep one git commit
   per patch (`git init && git add -A && git commit` after the ungoogled base) so a patch that
   changed can be regenerated without dragging in later patches that touch the same file.
4. Update `PATCHES_BASE` in `UPSTREAM`.

## More

`NOTES.md` has the background, the patch repos compared, what has been verified, and what's next.

`docs/SHARDBROWSER-COMPARISON.md` compares the patch set with ShardBrowser's advertised
capabilities (QUIC/WebRTC over SOCKS5, mobile personas, input, automation) and lists the gaps.

`docs/UPSTREAM-SOURCES.md` lists the upstreams to watch for releases and security fixes, and the
repositories worth mining for more fingerprint work.

`COVERAGE.md` maps the 365 checks of the [Clearcote fingerprint audit](https://www.clearcotelabs.com/audit/checks)
to the patches that cover them, lists the gaps, and names other repos to take patches from.

## Credits

See `CREDITS.md`.
