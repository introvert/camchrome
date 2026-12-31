# Handoff notes

Background and open work for whoever picks this up. "What's next" and "Upstream versions" are as of
2026-12-31; the build and rebase notes below them describe the 157 work of 2026-11-17.

## Why this repo exists

The starting point was [CloakBrowser](https://github.com/CloakHQ/CloakBrowser). Its public repo
holds only the Python/JS/.NET wrappers. The browser is a closed binary, and its
`BINARY-LICENSE.md` claims the build config and C++ patches as CloakHQ property. Its latest
build, `156.0.8078.47.1`, is only downloadable with a license key. CloakBrowser can't be rebuilt
or upgraded from source, and its patches can't be reused, so this repo starts from open-source
parts instead.

## Patch sources considered

| Repo | Patches | Chromium | License | Notes |
|---|---|---|---|---|
| [clearcotelabs/clearcote-browser](https://github.com/clearcotelabs/clearcote-browser) | 62 in `patches/series` (68 files incl. 3 macOS-only) | 151.0.7922.108 | BSD-3 | **Vendored and rebased here.** Most complete public set; active. The paid tier has extra private patches that are not in the public repo. |
| [adryfish/fingerprint-chromium](https://github.com/adryfish/fingerprint-chromium) | 18 (`patches/extra/fingerprint/`) | 148.0.7778.215 | BSD-3 | The project Clearcote builds on. Useful as a second reference. |
| [pocchian/fingerprint-chromium-arm-mac](https://github.com/pocchian/fingerprint-chromium-arm-mac) | — | — | — | macOS arm64 fork; not inspected. |

Vendored from Clearcote commit `ac40bdcaeba73d71984c83656a899246a25cb5ba`. `patches/` started as
a byte-for-byte copy of its `patches/` directory; every patch has since been rebased (now on
159) and patches were added (987–1054), so 128 patches are in `patches/series` now.

## Upstream versions (checked 2026-12-31)

- Google Chrome stable: 159.0.8154.112 on Linux. The version API also lists 160.0.8195.45 (Windows,
  macOS) and 160.0.8195.60 (Android), which is the early-stable rollout; the broad 160 release is
  reported for 2027-01-05.
- ungoogled-chromium: `159.0.8154.112-1`, which `UPSTREAM` pins. The series was rebased onto it
  (see CHANGELOG "159.0.8154.112-camchrome.1"); 965 and 1027 are dropped because V8 159 computes
  `Math.tanh` with the bundled llvm-libc on every OS.
- ungoogled-chromium-windows `159.0.8154.112-1.1` and -macos
  `159.0.8154.112-1.1`, both pinned.
- Edge stable: 159.0.4402.72 (edgeupdates.microsoft.com, 2026-12-18; not re-checked), in 995's table.
- `tools/upstream_watch.py --no-reference` prints all of this (docs/UPSTREAM-SOURCES.md
  section 0).

## How the pieces fit

1. ungoogled-chromium base patches (de-Google).
2. ungoogled-chromium-windows overlay. It is applied for **Linux too**: Clearcote's series was
   written against that tree, and `905-rc-invoked-guard` needs the overlay's
   `chrome_command_ids.h`. Its Windows-only files don't affect a Linux build.
3. `patches/series`, applied in order with `patch -p1`.

Chromium 157's macOS overlay adds two build prerequisites:
`third_party/rust-toolchain/rustc-dev` (its crates move into the host sysroot) and Crubit's
`cc_bindings_from_rs`, built from `third_party/rust-toolchain/crubit` and installed at
`crubit/bin/`. `00-fetch-source.sh` and `02-build.sh` handle both. Dawn's `generate-sources`
runs `go build`, so `02-build.sh` also points `GOCACHE`/`GOPATH` inside `build/` (the default
`~/Library/Caches/go-build` is not writable for a sandboxed builder).

## Build machine

macOS 26.1 arm64, 10 cores, 24 GB RAM, Xcode 17. Built without LTO/PGO/PCH
(`config/args.mac.gn`), which is why it links on 24 GB. The 157 build took ~3 h 55 min of
ninja wall time (with three restarts for the rebase fixes below); the linked app is
`build/src/out/Default/Chromium.app`.

Chromium 157's build scripts need Python >= 3.10. macOS's `/usr/bin/python3` shim fails inside
a non-interactive build (it asks Xcode to install command line tools), so
`scripts/02-build.sh` prepends a Homebrew Python as `python3`. The same PATH is required when
re-running ninja by hand.

## What has been verified (157)

For 158 and 159 see `CHANGELOG.md` and `docs/BUILD-STATUS.md`.

- `00-fetch-source.sh` fetches and unpacks the Chromium 157 lite tarball plus the overlay's
  LLVM/node/Rust/rustc-dev/Crubit resources and sets up the rust/llvm/go symlink layout.
- `01-apply-patches.sh --check`: **all 64 series patches that apply to macOS (900/905 are
  Windows cross-build mechanics) apply cleanly**, in order.
- A fresh apply of the full series onto the ungoogled 157 base was compared file-by-file with
  the built tree: it reproduces it exactly.
- `gn gen out/Default --fail-on-unused-args` succeeds (36,260 targets) and the full `chrome`
  target compiles and links to `Chromium.app`.
- **Stealth audit: 100/100, 236/236 scored checks agree, 0 findings**, on macOS arm64 for
  seeds `testseed` and `alpha`, using
  `tools/stealth_audit.py --seed testseed --interact`. Without `--interact`:
  218/218 and the 18 input checks are reported as not attempted.
- The 156 build reached the same 100/100 (237/237) and is tagged `v156-audit100`.
- **Linux x64 (2026-11-17, Ubuntu 24.04 container):** the full series applies in order to the
  ungoogled 157 base; `gn gen --fail-on-unused-args` succeeds (36,541 targets) and every
  patched source file compiles. Getting there needed four fixes, now in the scripts: the
  Windows overlay's host-tooling patches broke gn's bootstrap and the hermetic Python on
  Linux and are skipped; `900`'s `tool_wrapper.py` hunk was re-indented for 157;
  `enable_nacl` (removed in 157) was dropped from `config/args.linux.gn`; and the prebuilts
  the lite tarball leaves out are fetched by `scripts/linux-toolchain.sh`. No Linux browser
  has been linked or audited yet. Details in `docs/BUILD-STATUS.md`.

## 156 → 157 rebase notes

The series applied almost entirely. The changes needed:

- `010`: 157's `GetUserAgentPlatform`/`GetUnifiedPlatform` and `Navigator::platform` gained
  extra context; the switch-driven platform code was re-inserted at the top of each.
- `020`: the old audio "noise" helpers were already dead code (later patches disable the
  farble); they were not added on 157.
- `060`: canvas include block changed; the `RecordBridgeOp` calls moved to the current
  `fillRect`/`strokeRect`/`clearRect` bodies.
- `092`: 157 replaced `base::i18n::SetICUDefaultLocale` with a pass-key-only
  `SetDefaultIcuLocale`. Blink's `LocaleController::instance().SetLocaleOverride()` is the
  sanctioned owner and also flushes every isolate's cached Intl locale.
- `220`: two includes moved; the offline-audio helper gates were dropped with the helpers.
- `966`: the 156 patch file had lost its `Shader.h` hunks (the declarations were only in the
  built tree). They are restored here, so the series is reproducible from scratch.
- `974`: 157 moved `version_info::GetVersionNumber` behind
  `base/version_info/version_info.h`; the include is added.
- `987–989` applied unchanged.

## What's next, in order

Reviewed 2026-12-31 at `159.0.8154.112-camchrome.5` (main `201180c`). Update this list with
every release; the changelog's "Still open" sections are the detail behind it.

**Waiting on upstream**

1. **Chromium 160.** Windows and macOS have been getting 160 as an early-stable rollout since
   2026-12-09; the broad release is reported for 2027-01-05, and Linux stable is still
   159.0.8154.112. ungoogled-chromium has no 160 tag yet (checked 2026-12-31). When it tags:
   rebase (README "Rebasing the patches"), add the Edge 160 row to 995, then build and run
   `docs/RELEASING.md`. 159.0.8154.112 already has the critical fix of 2026-12-17
   (CVE-2026-155242), so there is no security reason to move sooner.

**Can be fixed in this repo**

2. **Fonts on hosts that alias or lack the persona fonts.** Reproduced with the .5 x64 build on a
   second Ubuntu 24.04 host without the persona fonts; `fingerprint_selftest.py` fails there on:
   - `fonts-no-foreign-os-families`: Windows and Linux personas show Helvetica Neue. The cause is
     a host fontconfig rule that aliases the name to an installed font
     (`/etc/fonts/conf.d/56-prefer-inter.conf` there). With a `FONTCONFIG_FILE` that leaves the
     host's rules out, the check passes for both. `install-persona-fonts.sh --dir` does not
     help as written: its `fonts.conf` includes `/etc/fonts/fonts.conf`, aliases and all. The
     engine should refuse a family the persona does not have before fontconfig resolves it.
   - `windows-no-flag-ligature`: depends on which font the fallback picks. It failed with the
     host's fonts (1.41) and with the desktop clones added (1.63), and passed with the host's
     fonts under the alias-free config.
   - `android-handset-fonts`: `sans-serif-condensed` and Droid Sans Mono are missing until
     `install-persona-fonts.sh` has fetched Android's fonts. Not re-tested with them there (the
     host could not reach android.googlesource.com).
3. **CDP locale override is refused.** `Emulation.setLocaleOverride` answers "Another locale
   override is already in effect" in every camchrome, with or without a persona; stock 159
   accepts it. 092 claims the override for itself. Playwright's `locale` option still works
   (page and worker checked), so this only affects raw CDP clients. Clearcote's current 092 sets
   the locale through a new `LocaleController::SetEmbedderLanguage` instead, which leaves the
   override free; port it and add a self-test.
4. **`upstream-watch` fails every Monday** and will keep doing so: it compares with
   `CLEARCOTE_COMMIT`, which records what was vendored, not what was last reviewed. Give it a
   separate "reviewed up to" key, so that red means something new (section 1 of
   `docs/UPSTREAM-SOURCES.md` has the 2026-12-31 review).
5. **Open differences from Google Chrome** (CHANGELOG .4 and .5): `x-browser-*` headers to Google,
   HEVC and Widevine on the Android persona, Android `innerHeight` (772 vs 782), desktop-site
   mode, macOS cursive and system fonts; fingerprint.com `tampering` for the Android and
   Windows personas; browserscan's OS check on a later page of an Android session.

**Needs a machine, a device or an answer from outside**

6. **Issue #28:** waiting for the reporter to re-run their check on .4 or later. Ask for .5, which
   has the Android API changes (1054).
7. **macOS:** the last build is 157. The overlay now has a tag for the 159 base (pinned
   2026-12-31), but the series has never been applied to that tree. Needs a Mac with Xcode 26;
   the scrollbar style of a desktop persona on a Mac host (999) has to be checked there too.
8. **Linux arm64** is released but has never been run on arm64 hardware. Run
   `tools/release_check.py` on one before relying on it.
9. **Profile library** (`profiles/library/`) is empty: it needs captures from real devices
   (`profiles/README.md`).
10. **Windows build:** not started; `config/args.win.gn` needs Clearcote's xwin setup.

**Limits that are not planned work**

- Stock Playwright/Puppeteer leave driver-side traces the engine cannot fix; see README "Driving
  camchrome with Playwright or patchright".
- An ungoogled build has no Google services (built-in AI, Google network voices).
- A NaN that WebAssembly writes to its own memory keeps the host CPU's sign (1028).
- A visual flow editor, a fleet runner and a GUI launcher: `docs/SHARDBROWSER-COMPARISON.md`.

## Committing the Chromium source

The plan is to put the source in this repo. Before doing that, note:

- The unpacked tree is ~23 GB and tens of thousands of files. GitHub blocks files over 100 MB
  and gets slow or refuses pushes for repos that size.
- Chromium itself is BSD-3, so redistributing it is allowed. Some `third_party/` code is under
  other licenses, which ship with it.
- Alternatives: keep fetching the pinned tarball (what the scripts do now; reproducible from
  the ungoogled hashes), or keep the patched tree in a separate repo/branch, or store the
  tarball as a release asset.
