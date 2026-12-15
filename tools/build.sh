#!/usr/bin/env bash
# Build, sign and (optionally) install the AMOLED Gboard from a decoded tree.
#
#   ./tools/build.sh                    # build + sign -> dist/Gboard-AMOLED.apk
#   ./tools/build.sh --install          # ... then adb install -r + clear cache
#   APKTOOL=/path/to/apktool.jar ./tools/build.sh
#
# Environment:
#   TREE      apktool project dir      (default: work/base-neon)
#   OUT       output apk               (default: dist/Gboard-AMOLED.apk)
#   KEYSTORE  signing keystore         (default: amoled.keystore)
#   KS_PASS   store/key password       (default: amoled1911)
#   KS_ALIAS  key alias                (default: amoled)
#   PKG       application id           (default: com.amitdev.amoledgboard)

set -euo pipefail

cd "$(dirname "$0")/.."

TREE="${TREE:-work/base-neon}"
OUT="${OUT:-dist/Gboard-AMOLED.apk}"
KEYSTORE="${KEYSTORE:-amoled.keystore}"
KS_PASS="${KS_PASS:-amoled1911}"
KS_ALIAS="${KS_ALIAS:-amoled}"
PKG="${PKG:-com.amitdev.amoledgboard}"
APKTOOL="${APKTOOL:-tools/apktool.jar}"

INSTALL=0
[[ "${1:-}" == "--install" ]] && INSTALL=1

step() { printf '\n\033[1;35m==> %s\033[0m\n' "$*"; }

step "1/5  checking inputs"
[[ -d "$TREE" ]]        || { echo "missing tree: $TREE"; exit 1; }
[[ -f "$KEYSTORE" ]]    || { echo "missing keystore: $KEYSTORE"; exit 1; }
[[ -f "$APKTOOL" ]]     || { echo "missing apktool jar: $APKTOOL (set APKTOOL=...)"; exit 1; }
mkdir -p "$(dirname "$OUT")"

step "2/5  apktool build"
java -jar "$APKTOOL" b -f "$TREE" -o "$(dirname "$OUT")/raw.apk"

step "3/5  zipalign (4-byte, page-aligned)"
zipalign -f -p 4 "$(dirname "$OUT")/raw.apk" "$(dirname "$OUT")/aligned.apk"

step "4/5  apksigner (v3 scheme)"
apksigner sign \
  --ks "$KEYSTORE" --ks-pass "pass:$KS_PASS" \
  --ks-key-alias "$KS_ALIAS" --key-pass "pass:$KS_PASS" \
  --v3-signing-enabled true \
  --out "$OUT" "$(dirname "$OUT")/aligned.apk"

apksigner verify --print-certs "$OUT" | head -3
ls -lh "$OUT"

if [[ $INSTALL -eq 1 ]]; then
  step "5/5  install"
  adb install -r "$OUT"
  # Gboard caches compiled style sheets: without this the new colours do not
  # show up until the app's data is cleared (the picker thumbnails update, the
  # live keyboard does not - that asymmetry is the tell).
  adb shell "pm clear $PKG"
  echo "done - re-open the theme picker and pick a theme"
else
  step "5/5  skipped install (pass --install)"
fi
