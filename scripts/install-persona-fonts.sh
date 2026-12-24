#!/usr/bin/env bash
# Install the open fonts a cross-OS persona renders through on a Linux host.
#
# A Windows, macOS or Android persona on Linux answers font probes with its own OS's families
# (040, 971, 992) and renders each through a metric-compatible clone (font_cache.cc
# MetricCompatibleSubstitute): Arimo/Tinos/Cousine for Arial/Times New Roman/Courier New,
# Carlito/Caladea for Calibri/Cambria, Selawik for Segoe UI, WenQuanYi and IPA for the CJK
# faces, Noto for the complex-script UI fonts, and so on. Without the clones a family the persona
# lists falls back to a generic, which pages can measure.
#
#   scripts/install-persona-fonts.sh --system      # apt packages + extras (needs root)
#   scripts/install-persona-fonts.sh --user        # no root: ~/.local/share/fonts/camchrome
#   scripts/install-persona-fonts.sh --dir DIR     # scoped: DIR + DIR/fonts.conf, then run the
#                                                  # browser with FONTCONFIG_FILE=DIR/fonts.conf
#
# Ubuntu/Debian packages, plus four OFL families Ubuntu does not package (Selawik from
# microsoft/Selawik 1.01; Anton, Oswald, Gelasio from google/fonts) and Android 14's own fonts
# (AOSP), pinned by SHA-256.
set -euo pipefail

PACKAGES=(fonts-croscore fonts-crosextra-carlito fonts-crosextra-caladea fonts-wqy-zenhei
          fonts-ipafont-gothic fonts-noto-core fonts-noto-extra fonts-noto-color-emoji
          fonts-comic-neue fonts-lato fonts-inconsolata fonts-liberation fonts-dejavu-core)
GOOGLE_FONTS=cc5661d43cd4f9aad5567033a8e15ca28dc35c86
EXTRAS=(
  "https://raw.githubusercontent.com/google/fonts/$GOOGLE_FONTS/ofl/anton/Anton-Regular.ttf Anton-Regular.ttf a4ba3a92350ebb031da0cb47630ac49eb265082ca1bc0450442f4a83ab947cab"
  "https://raw.githubusercontent.com/google/fonts/$GOOGLE_FONTS/ofl/oswald/Oswald%5Bwght%5D.ttf Oswald-wght.ttf 5b38c246e255a12f5712d640d56bcced0472466fc68983d2d0410ec0457c2817"
  "https://raw.githubusercontent.com/google/fonts/$GOOGLE_FONTS/ofl/gelasio/Gelasio%5Bwght%5D.ttf Gelasio-wght.ttf 4daecea457258c9ebeb8bc99ed3fd24353618bfad3ea4b93fa0b5d0468fc04e4"
  "https://raw.githubusercontent.com/google/fonts/$GOOGLE_FONTS/ofl/gelasio/Gelasio-Italic%5Bwght%5D.ttf Gelasio-Italic-wght.ttf 52559e845a4d33514e5f93bb9ae7dbeae1894a53f2c565a15f18af40cd337c09"
)
# Android persona (1052): the files Android 14's fonts.xml names, from AOSP's android14-release
# branch (byte-identical to /system/fonts on Android 14 UE1A.230829.036). Apache 2.0 (Roboto, Droid
# Sans Mono, Coming Soon) and OFL (the rest). Gitiles serves them base64-encoded (?format=TEXT).
AOSP_GIT=https://android.googlesource.com/platform
AOSP=refs/heads/android14-release
ANDROID_FONTS=(
  "$AOSP_GIT/external/roboto-fonts/+/$AOSP/Roboto-Regular.ttf Roboto-Regular.ttf 9ca9debb09459bf4e3e7f826f5cd0f35f253902b85684921fce2ba3f28dd0f50"
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notoserif/NotoSerif-Regular.ttf NotoSerif-Regular.ttf 1e65d9bbb6864fd4a32b96a8f0de3739b667c9eac793ec2d6d00bab7adb5a965"
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notoserif/NotoSerif-Bold.ttf NotoSerif-Bold.ttf d245c6187216b7e2f943431525beb29a22c2141dd1c9e4a9de14f3899e6ab699"
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notoserif/NotoSerif-Italic.ttf NotoSerif-Italic.ttf bb2ad30a8b95b367ed9576cea42bc085b7e69a6f81e6fe53ac3db6f10c7ff5f3"
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notoserif/NotoSerif-BoldItalic.ttf NotoSerif-BoldItalic.ttf e9421c1ca461ff0e5c9c3149e05a9880f92378def342dd09a567ee104330eef5"
  "$AOSP_GIT/frameworks/base/+/$AOSP/data/fonts/DroidSansMono.ttf DroidSansMono.ttf db19a1fdaba41cc4a2fec0330e5c15e71c6dd68a3ef074f4f28268828b45c862"
  "$AOSP_GIT/external/google-fonts/cutive-mono/+/$AOSP/CutiveMono.ttf CutiveMono.ttf 543c74f6185531aebf6151fba7c618f5aeb43af8cb6b09d70e97e3611b351e6e"
  "$AOSP_GIT/external/google-fonts/coming-soon/+/$AOSP/ComingSoon.ttf ComingSoon.ttf cf81388f587ff6122de1a705d1070b8f00abccdba66108509908b5d10715068c"
  "$AOSP_GIT/external/google-fonts/dancing-script/+/$AOSP/DancingScript-Regular.ttf DancingScript-Regular.ttf 21808625578fe8d8cd10cb684be546dca077b27cd03a53a2f1ec11dc743c924c"
  "$AOSP_GIT/external/google-fonts/carrois-gothic-sc/+/$AOSP/CarroisGothicSC-Regular.ttf CarroisGothicSC-Regular.ttf 3dfc5fe797ab3e04327287d9dbae313847623670417e850d39e24662071f1c98"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-Regular.ttf SourceSansPro-Regular.ttf 71d10a86b4c54a5a9c0c8b467e53ac67d79edb96c956e4e9f65a7074dfb9992a"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-Italic.ttf SourceSansPro-Italic.ttf dac7846e443ec58c0802cd6fa55836060a62d8a7448c0bccff5242bac9e71d0e"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-SemiBold.ttf SourceSansPro-SemiBold.ttf 1abd7bd14daea0c793865e0df0e17b3f07ec1cbf22855676c4716726b930f17e"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-SemiBoldItalic.ttf SourceSansPro-SemiBoldItalic.ttf f819a0030a22a416cf14cda512e731643faf8d5615e833b57c6f2ac2e316643e"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-Bold.ttf SourceSansPro-Bold.ttf da4f442e66843990825ed4757e27ad3442cad83f9844cc503e8ece85e00f77f2"
  "$AOSP_GIT/external/google-fonts/source-sans-pro/+/$AOSP/SourceSansPro-BoldItalic.ttf SourceSansPro-BoldItalic.ttf 4413cbf92a508e6a6eb0a089ee9bcf1b94f0b366ea755c5c64b6d4755f160c40"
  # 1054: the phone's symbol fallback (math alphanumerics, arrows, dingbats); byte-identical to
  # /system/fonts on the Android 14 emulator.
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notosanssymbols/NotoSansSymbols-Regular-Subsetted.ttf NotoSansSymbols-Regular-Subsetted.ttf e47300d639a32c08610384baf325f021859da84a7ca129599af5130212dfea43"
  "$AOSP_GIT/external/noto-fonts/+/$AOSP/notosanssymbols/NotoSansSymbols-Regular-Subsetted2.ttf NotoSansSymbols-Regular-Subsetted2.ttf e178faa39809e969f59ab1eab9680fa8e03f07d728b5ed692f98809fcbed17a0"
)
SELAWIK="https://github.com/microsoft/Selawik/releases/download/1.01/Selawik_Release.zip"
SELAWIK_SHA=3f62c51e05e3b5a1e6241cf92a371f0be2ea1183aa87b30718bbd40832a8d423

mode="${1:-}"
case "$mode" in
  --system) dest=/usr/local/share/fonts/camchrome ;;
  --user)   dest="${XDG_DATA_HOME:-$HOME/.local/share}/fonts/camchrome" ;;
  --dir)    dest="${2:?--dir needs a directory}" ;;
  *) sed -n '2,20p' "$0"; exit 2 ;;
esac

fetch_extras() { # dir
  local dir="$1" tmp
  mkdir -p "$dir"
  for e in "${EXTRAS[@]}"; do
    read -r url name sha <<< "$e"
    curl -fsSL -o "$dir/$name" "$url"
    echo "$sha  $dir/$name" | sha256sum -c --quiet -
  done
  mkdir -p "$dir/android"
  for e in "${ANDROID_FONTS[@]}"; do
    read -r url name sha <<< "$e"
    curl -fsSL "$url?format=TEXT" | base64 -d > "$dir/android/$name"
    echo "$sha  $dir/android/$name" | sha256sum -c --quiet -
  done
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/selawik.zip" "$SELAWIK"
  echo "$SELAWIK_SHA  $tmp/selawik.zip" | sha256sum -c --quiet -
  python3 -c 'import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); [z.extract(n, sys.argv[2]) for n in z.namelist() if n.lower().endswith(".ttf")]' \
    "$tmp/selawik.zip" "$dir"
}

if [ "$mode" = --system ]; then
  apt-get install -y "${PACKAGES[@]}"
  fetch_extras "$dest"
  fc-cache -f >/dev/null
else
  # No root: unpack the packages' files instead of installing them.
  tmp="$(mktemp -d)"
  (cd "$tmp" && apt-get download "${PACKAGES[@]}" >/dev/null)
  mkdir -p "$dest/pkg"
  for deb in "$tmp"/*.deb; do dpkg-deb -x "$deb" "$dest/pkg"; done
  fetch_extras "$dest/extra"
  if [ "$mode" = --dir ]; then
    cat > "$dest/fonts.conf" <<EOF
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <include ignore_missing="yes">/etc/fonts/fonts.conf</include>
  <dir>$(cd "$dest" && pwd)/pkg/usr/share/fonts</dir>
  <dir>$(cd "$dest" && pwd)/extra</dir>
  <cachedir>$(cd "$dest" && pwd)/cache</cachedir>
  <!-- 1052: "Noto Serif" is Android's own (extra/android, v1.07, as on Android 14), not the
       distribution's v2 static files, whose advances differ (943.20 vs 943.07 px for the same
       72 px text). -->
  <selectfont><rejectfont>
    <glob>*/noto/NotoSerif-Regular.ttf</glob><glob>*/noto/NotoSerif-Bold.ttf</glob>
    <glob>*/noto/NotoSerif-Italic.ttf</glob><glob>*/noto/NotoSerif-BoldItalic.ttf</glob>
  </rejectfont></selectfont>
  <!-- 1054: Android's subsetted Noto Sans Symbols under their own family names, so an Android
       persona's fallback (font_cache_linux.cc) reaches them and not the distribution's full
       Noto Sans Symbols, which shares the name but not the coverage or the metrics. -->
  <match target="scan">
    <test name="file" compare="contains"><string>/android/NotoSansSymbols-Regular-Subsetted.ttf</string></test>
    <edit name="family" mode="assign" binding="same"><string>Android Noto Sans Symbols</string></edit>
  </match>
  <match target="scan">
    <test name="file" compare="contains"><string>/android/NotoSansSymbols-Regular-Subsetted2.ttf</string></test>
    <edit name="family" mode="assign" binding="same"><string>Android Noto Sans Symbols2</string></edit>
  </match>
</fontconfig>
EOF
    FONTCONFIG_FILE="$dest/fonts.conf" fc-cache >/dev/null 2>&1 || true
    echo "run the browser with FONTCONFIG_FILE=$dest/fonts.conf"
  else
    fc-cache >/dev/null 2>&1 || true
  fi
fi
echo "persona fonts installed in $dest"
