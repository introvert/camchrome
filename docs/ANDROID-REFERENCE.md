# Android reference: Chromium for Android in an emulator

DevTools phone emulation is desktop Chrome with a phone-sized viewport. It keeps every desktop
API, desktop window globals order, `availHeight == height` and desktop speech voices, so it
cannot tell which of these an Android persona gets wrong. This setup runs Chromium for Android
itself, on an Android 14 emulator on the build server, and compares the persona with it.

## Setup (headless server, KVM, no GPU)

Done once on 2026-12-19:

```bash
sudo apt-get install openjdk-17-jre-headless unzip scrcpy x11vnc
sudo usermod -aG kvm $USER                     # /dev/kvm is root:kvm
mkdir -p ~/Android/sdk/cmdline-tools && cd ~/Android/sdk/cmdline-tools
curl -LO https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
unzip commandlinetools-linux-11076708_latest.zip && mv cmdline-tools latest
export ANDROID_SDK_ROOT=~/Android/sdk; S=$ANDROID_SDK_ROOT/cmdline-tools/latest/bin
yes | $S/sdkmanager --licenses
$S/sdkmanager "platform-tools" "emulator" "build-tools;35.0.0" \
  "system-images;android-34;google_apis_playstore;x86_64"
echo no | $S/avdmanager create avd -n cam-pixel7 \
  -k "system-images;android-34;google_apis_playstore;x86_64" -d pixel_7
```

Run it (start `adb` once before the first boot, so the image accepts its key):

```bash
adb start-server
sg kvm -c "$ANDROID_SDK_ROOT/emulator/emulator -avd cam-pixel7 -no-window -no-audio \
  -no-boot-anim -gpu swiftshader_indirect -memory 4096 -cores 4 -no-snapshot-save" &
adb wait-for-device; until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 5; done
```

To watch it: `Xvfb :98 -screen 0 540x1200x24`, `DISPLAY=:98 scrcpy --max-size 1200 --max-fps 20`,
`x11vnc -display :98 -localhost -rfbport 5998 -rfbauth <file> -threads -noxdamage`, and an SSH
tunnel to port 5998.

## The browser

The image ships Google Chrome 113, and updating it needs a Google account. Google's own Chromium
builds work without one:

| Build | Use |
|---|---|
| `chromium-browser-snapshots/AndroidDesktop_x64/1739839` (159.0.8154.0, x86_64) | **The reference.** Runs natively. |
| `chromium-browser-snapshots/Android_Arm64/1739815` (159.0.8154.0, arm64) | The phone build, but it crashes at start under the emulator's ARM translation (SIGSEGV loading `libchrome` from the APK). |
| `chromium-browser-snapshots/Android/1739858` | 32-bit ARM only; the image has no 32-bit ABI. |

```bash
curl -LO https://storage.googleapis.com/chromium-browser-snapshots/AndroidDesktop_x64/1739839/chrome-android-desktop.zip
unzip chrome-android-desktop.zip
adb install -r chrome-android-desktop/apks/ChromePublic.apk
adb shell am set-debug-app --persistent org.chromium.chrome
adb shell am start -n org.chromium.chrome/com.google.android.apps.chrome.Main -d about:blank
adb forward tcp:9333 localabstract:chrome_devtools_remote
tools/android_reference.py --emu-port 9333 --restart-reference --camchrome build/src/out/Default/chrome
```

What the reference cannot show: it is unbranded Chromium, not Google Chrome (brands, Widevine),
and it is the *desktop Android* build, which has desktop APIs phones lack (WebHID, Document
Picture-in-Picture, `navigator.keyboard`, `windowControlsOverlay`, `navigator.managed`, the PDF
plugins). `android_reference.py` lists those as known. The emulator's GPU (SwiftShader), CPU
count, memory, screen and its host mouse (`any-pointer: fine`) are the emulator's, not a phone's.

## Google Chrome 159 for Android (2026-12-23, issue #28)

Since 2026-12-21 the image also has **Google Chrome 159.0.8154.109** (x86_64, installed by the
Play Store, `com.android.chrome`). It is the better reference wherever Chrome and Chromium differ:
it is the phone build, branded, and it targets SDK 37. It reads the command-line file too:

```bash
adb shell am set-debug-app --persistent com.android.chrome
adb shell "echo 'chrome --no-first-run --disable-fre' > /data/local/tmp/chrome-command-line"
adb shell am start -n com.android.chrome/com.google.android.apps.chrome.Main -d about:blank
# dismiss the notifications prompt once, then:
adb forward tcp:9334 localabstract:chrome_devtools_remote
tools/coherence_probe.py --attach 9334 --out build/coherence/gchrome.json
```

`tools/coherence_probe.py` reads the surfaces issue #28 lists (platform, connection, window and
screen, viewport, WebRTC candidates, UA / UA-CH / `userAgentData`) on example.com and
iana.org. Direct connection, fresh profile, same emulator:

| Surface | Google Chrome 159.0.8154.109 | Chromium 159.0.8154.0 (AndroidDesktop) | Android persona, .3 + 1046 |
|---|---|---|---|
| `navigator.platform` | `Linux armv81` | `Linux armv81` | `Linux armv81` |
| Brands (full) | Google Chrome, Not/A)Brand, Chromium 159.0.8154.109 | Chromium, Not/A)Brand | Google Chrome, Not/A)Brand, Chromium 159.0.8154.112 |
| `connection` | wifi, 4g, rtt 100, downlink 1.5 / 1.65 (example.com / iana.org) | wifi, 4g, rtt 100, downlink 2.45 / 2.7 | wifi, 4g, rtt 50, downlink 10 on every seed and site |
| `screen` / avail | 412x915 / 412x915, availTop 0 | 412x915 / 412x840, availTop 51 | 412x915 / 412x840, availTop 0 |
| inner / outer | 411x782 / 412x915 | 411x726 / 412x915 | 412x773 / 412x915 |
| `visualViewport.width` | 411.43 | 411.43 | 412 |
| WebRTC, data channel only, no camera permission | `10.0.2.16 typ host`, an IPv6 host, `typ srflx raddr 10.0.2.16` | two mDNS `.local` hosts, srflx | one mDNS `.local` host, srflx |

What this changed:

- **WebRTC (1047).** Chrome for Android is built without the mDNS responder, so it shows its
  LAN address; Chromium's desktop-Android build has one. Forcing `WebRtcHideLocalIpsWithMdns`
  on in Google Chrome still gives the raw address. The persona now shows a LAN address of its
  own (never this machine's) and the matching srflx `raddr`.
- **Screen (1043 dropped).** Google Chrome draws edge to edge (it targets SDK 35+), so
  `availHeight == height` and `availTop == 0`; 1043 had copied Chromium's 75 px system bars,
  and .3's persona was a mix of both (840 with availTop 0).
- **Connection (1048).** Chrome's values carry per-site noise; the persona's were one fixed pair.
- `outerWidth/outerHeight == screen` on both browsers, so issue #28's "outer == inner" (seen on
  Chrome 124 on Android 15) does not hold for 159 here; the persona keeps outer == screen.

- **Viewport (1051).** `innerWidth`/`clientWidth` were 412; the phone's are 411 (1080 px / 2.625
  = 411.43, whole pixels down) next to `screen.width` 412. Now 411. A desktop window's size is
  whole DIPs, so `visualViewport.width` is 411.05 where the phone's is 411.43.
- **Fonts (1052).** Measured with the width test detection scripts use (a family against each
  generic, 72 px canvas text) on 52 names: 22 answered differently. Chrome for Android matches
  only fonts.xml's family names and aliases, so "Roboto", "Noto Serif", "Droid Sans Mono",
  "Cutive Mono", "Coming Soon", "Dancing Script" and "Carrois Gothic SC" do not match by name;
  the weight aliases (`sans-serif-medium`, ...) draw their weight; "courier" is Cutive Mono.
  Every face was a desktop clone (serif 806.31 px, Noto Serif 941.63; sans-serif 844.80,
  Roboto 862.00). Now all 52 names and the seven generic widths (unstyled, serif, sans-serif,
  monospace, system-ui, cursive, fantasy) are identical to Google Chrome's, drawing Android
  14's own font files (AOSP android14-release, byte-identical to the emulator's).

Still different: `innerHeight` 772 instead of 782 (the desktop window's toolbar is taller than
the phone's URL bar; the phone's own value moves with the URL bar and the navigation mode).

## Google Chrome 159 for Android: API surface and Google requests (2026-12-24, 1054)

Google Chrome 159.0.8154.109 (Play Store) on the emulator against the .4 Android persona, same
host and IP. Probes: every global; the prototypes of Navigator, Element, MediaDevices,
MediaStreamTrack, HTMLMediaElement and HTMLInputElement; 33 permission names; media queries;
default styles; voices; and the request headers of one Google search (CDP
`Network.requestWillBeSentExtraInfo`).

| Surface | Chrome for Android | Persona (.4) | Since 1054 |
|---|---|---|---|
| `navigator.hid`, `keyboard`, `managed`, `windowControlsOverlay` | present | absent (1008, 1032) | present; `getLayoutMap()` empty, `getManagedConfiguration()` NotSupportedError, `hid.requestDevice()` `[]` |
| `Fence`, `FencedFrameConfig`, `HTMLFencedFrameElement`, `window.fence` | present | absent (1023, desktop seed) | present |
| `navigator.globalPrivacyControl` | absent | `false` (1023) | absent |
| `getDisplayMedia`, `setCaptureHandleConfig`, `getCaptureHandle`, `setSinkId`/`sinkId`, `CropTarget`, `RestrictionTarget`, `ariaActionsElements`, `unspokenPunctuation`, CSS `AccentColor` | absent | present | absent |
| `new Notification('')` | TypeError (Illegal constructor) | works | TypeError |
| `HTMLInputElement.capture`, WebAuthn `extension:payment` | present | absent | present |
| permissions: keyboard-lock, pointer-lock, captured-surface-control | TypeError | granted, granted, prompt | TypeError |
| permissions: window-management | denied | prompt | denied |
| `-webkit-tap-highlight-color` | `rgba(51, 181, 229, 0.4)` | `rgba(0, 0, 0, 0.18)` | Android's |
| CSS `math` / MathML `<mi>x</mi>` | sans-serif / Noto Sans Symbols (subsetted), 6.64 px | serif / DejaVu Math TeX Gyre, 11.30 px | sans-serif / the phone's Noto Sans Symbols |
| `bluetooth.getAvailability()`, `isUserVerifyingPlatformAuthenticatorAvailable()`, hybrid transport | true | false | true |
| voices | 89 (Assamese India first, default) | 64 (an older Google TTS, 1042) | the 89 |

Left as they are: HEVC (`canPlayType` "probably" on the phone; the Linux build has no HEVC
decoder), Widevine (every phone has it, the persona none; claiming it without a CDM would fail
on use), and what came from the emulator rather than Chrome (GPU, battery, timezone, CPU and
memory, storage quota, audio latency, colour gamut).

**Google requests.** Google Chrome adds `x-browser-channel: stable`, `x-browser-copyright`,
`x-browser-year` and `x-browser-validation` (a hash) to every request to Google hosts
(document, script, XHR, image, ping). The code is not in Chromium, so camchrome sends none of
them while its client hints claim "Google Chrome"; this applies to every persona. The published
derivation (SHA-1 of a per-platform API key and the user agent) does not reproduce the Android
value with the desktop keys. Not addressed. On this IP both browsers got the same results page
for the same search (the same `xjs.qs` bundle, organic results, AI Overview), so the difference
does not show without the proxy.

CloakBrowser (github.com/CloakHQ/CloakBrowser) was checked for ideas: its browser is closed
source, it has no Android persona yet (only Windows and macOS) and sends none of the
`x-browser-*` headers.

## Findings (2026-12-19, camchrome 159.0.8154.112-camchrome.2 vs the reference)

| Surface | Chromium 159 for Android | Android persona in .2 | Fixed by |
|---|---|---|---|
| `navigator.platform` | `Linux armv81` (hardcoded, digit one) | `Linux armv8l` | 1039 |
| `window.orientation`, `onorientationchange` | present (0) | missing | 1040 |
| `navigator.connection` | `type` `wifi`, `downlinkMax` `Infinity`, `ontypechange` | no `type` | 1040 |
| Contacts, Web NFC, ContentIndex, Digital Goods | present | missing | 1040 |
| `registerProtocolHandler`, `CaptureController`, Compute Pressure, built-in AI (`LanguageModel`, `Summarizer`, `Translator`), `FileSystemObserver`, `navigator.install`, `HTMLInstallElement`, `SpeechRecognitionPhrase` | absent | present | 1040 |
| `contacts.getProperties()` / `select()` with a gesture | `[email,name,tel,address,icon]` / pending (picker open) | absent | 1040 |
| `NDEFReader.scan()` with a gesture / without | pending (prompt open) / `NotAllowedError` | absent | 1040, 1044 |
| `getDigitalGoodsService()` | `OperationError` "unsupported context" | absent | 1040 |
| `permissions.query({name: "nfc"})` | `prompt` | `TypeError` (absent), then `denied` | 1040, 1044 |
| Order of `Object.getOwnPropertyNames(window)` | no V8 context snapshot: runtime-enabled interfaces right after the ES globals | desktop snapshot order (`Option`, `Image`, ... first) | 1041 |
| Voices | 64 (Google TTS of the image), default `bg_BG`; `voiceschanged` first with 0 voices, then with all | 51 hand-written, default `bn_BD`, one event | 1035, 1042 |
| `screen.availHeight` | `height - 75` (button and gesture navigation alike) | `height` | 1043, dropped: Google Chrome reports `height` (see above) |

Not changed:

- `innerHeight`: the phone's is the screen minus the status bar and URL bar (77 CSS px with
  gesture navigation, 189 with buttons) and grows when the URL bar scrolls away; the persona's
  is its desktop window's content area (142 px under `tools/persona_display.py`) and stays put.
  `outerHeight == screen.height` holds under `persona_display.py`. On an X screen smaller than
  the phone's (e.g. a 1080 px Xvfb) the window is cut down to it; always run Android personas
  under `persona_display.py`.
- Voice names follow the phone's UI language; the persona always uses the English list.
- `devicePixelRatio`, screen size, P3/HDR, CPU and memory are per device in the persona.

After the fixes, `tools/android_reference.py` reports no difference other than the known ones.

## Check sites through a proxy (2026-12-20, 159.0.8154.112-camchrome.3)

`tools/site_checks.py --attach 9333` drives the emulator's Chromium over DevTools; the camchrome
Android persona ran under `persona_display.py` at the same time, both through the same sticky
session of a TCP-only residential proxy (no SOCKS5 UDP ASSOCIATE), 10 sessions. The emulator
reaches the proxy through a local forwarder that adds the credentials (stock Chromium for
Android cannot log in to a proxy without a dialog); camchrome used `--proxy-server=http://…
--proxy-auth` with `--webrtc-ip=<exit IP>` and `--timezone=<exit zone>`, and the emulator was set
to the same zone (`cmd alarm set-timezone`). Raw texts: `build/site-checks/proxy/s*/`.

The provider's sessions did not hold their IP: 9 of 10 changed exit (and country) within the
~5 minutes a session took, so "time zone does not match the IP" appears for both browsers alike.

| Site | Emulator Chromium (stock) | camchrome Android persona |
|---|---|---|
| deviceandbrowserinfo | human 10/10 | human 10/10 |
| pixelscan masking | **Masking detected 9/10** (its WebRTC shows the host IP) | No masking 10/10 |
| pixelscan proxy | No proxy 10/10 | No proxy 10/10 |
| browserscan score | 80 % ×9, 90 % ×1 | 80 % ×7, 75 % ×2, 85 % ×1 |
| browserscan "Different operating systems" | 0/10 | **3/10** (open since .3: the kernel probe) |
| browserscan "WebRTC" field | host IP 10/10 | **host IP 10/10** in .3; with 1046 "disabled" (STUN: exit IP), score 100 % |
| fingerprint.com tampering | false (3 runs that completed; 7 never loaded in the emulator) | **true 9/9**, anomaly score 0.8077 every time |
| ProxyShard WebRTC | "Your real IP leaks through WebRTC" 8/10 | "No UDP candidates received" 10/10 |
| ProxyShard browser check | never finished in the emulator | regular browser, risk 1/100 |

Without a proxy (same host IP for both) the emulator's Chromium was flagged as a bot by
deviceandbrowserinfo (`hasSuspiciousWeakSignals`: an x86 emulator with SwiftShader), the persona
was not. The QUIC JA4 differed only because the emulator's profile was warm (resumption token).

Open from this run:

- fingerprint.com's `tampering` is true for the Android persona (anomaly 0.8077, constant over
  seeds and device models) and for the Windows persona (`anti_detect_browser: true`), false for
  the Linux persona. Its WebGL parameter and extension hashes are the same for a Mali-G710 and an
  Adreno 740 persona, which no pair of real phones shares; that is the first suspect.

## Google Search through the same proxy (2026-12-20, 1046 build)

`tools/google_serp_check.py` opens google.com, clicks the search box, types the query with
trusted key events, presses Enter and classifies the page: *blocked* (`/sorry/`, "unusual
traffic"), *degraded* (the enable-JavaScript retry page, the basic HTML version, or fewer than 3
result links) or *real*. Mobile result links go through `/goto?url=`, which it counts. 10 fresh
sessions of the TCP-only residential proxy, emulator Chromium and the camchrome Android persona
at the same time on the same session (fresh profiles, zone of the exit), 3 queries each, ~20 s
apart. Raw results: `build/serp/proxy/s*/{emu,cam}/results.json`.

| | Real | Degraded | Blocked (`/sorry/`) |
|---|---|---|---|
| Emulator Chromium (stock) | 26/30 | 1/30 (the page was still empty when read: the emulator's slowness, not Google) | 3/30 |
| camchrome Android persona | 26/30 | 0/30 | 4/30 |

Three of each browser's blocks are one session (a Brazilian exit) where Google blocked both
browsers on every query: the IP, not the browser. camchrome's fourth was the last query of a
session whose exit rotated from Brazil to Colombia during the run, so which IP it hit is not
known. BotGuard (`/js/bg/`) loaded on 7 of the emulator's 30 searches and 7 of camchrome's. On
this sample Google treats the persona as it treats Chromium for Android.
