<div align="center">

# ⌨️ Gboard AMOLED Neon

**Twelve neon-on-black Gboard themes — ten of them ported 1:1 from [TermuxKeyboard](https://github.com/amiitdev/TermuxKeyboard) — plus the fix that makes voice typing work inside Termux.**

[![Android](https://img.shields.io/badge/Android-9%2B-3DDC84?logo=android&logoColor=white&style=flat-square)](#-requirements)
[![Gboard](https://img.shields.io/badge/Gboard-18.8.3.1022711984-4285F4?logo=google&logoColor=white&style=flat-square)](#-requirements)
[![Themes](https://img.shields.io/badge/themes-12-8B5CF6?style=flat-square)](#-the-themes)
[![ABI](https://img.shields.io/badge/arch-arm64--v8a-555555?style=flat-square)](#-requirements)
[![License](https://img.shields.io/badge/license-MIT-22C55E?style=flat-square)](LICENSE)
[![Release](https://img.shields.io/github/v/release/amiitdev/gboard-amoled-neon?style=flat-square&color=8B5CF6)](../../releases/latest)

<img src="docs/screenshots/02-theme-preview.png" width="30%" alt="Termux Sunset theme preview" />&nbsp;
<img src="docs/screenshots/03-keyboard-live.png" width="30%" alt="Live keyboard in Termux" />&nbsp;
<img src="docs/screenshots/01-theme-picker.png" width="30%" alt="Theme picker grid" />

<sub>Left: the picker preview for <b>Termux Sunset</b> · Middle: the same theme live in Termux, mic key intact · Right: the 12-tile grid</sub>

</div>

---

## 📖 Table of contents

- [Why this exists](#-why-this-exists)
- [The themes](#-the-themes)
- [Requirements](#-requirements)
- [Install](#-install)
- [Build it yourself](#-build-it-yourself)
  - [Step 1 — Get the Gboard bundle](#step-1--get-the-gboard-bundle)
  - [Step 2 — Merge the splits and decode](#step-2--merge-the-splits-and-decode)
  - [Step 3 — Rename the package](#step-3--rename-the-package)
  - [Step 4 — Patch the smali](#step-4--patch-the-smali)
  - [Step 5 — Generate the theme sheets](#step-5--generate-the-theme-sheets)
  - [Step 6 — Register the themes in the picker](#step-6--register-the-themes-in-the-picker)
  - [Step 7 — Build, align, sign](#step-7--build-align-sign)
  - [Step 8 — Install and verify](#step-8--install-and-verify)
- [How it works](#-how-it-works)
- [Keeping up with Gboard updates](#-keeping-up-with-gboard-updates)
- [The bug that made themes "revert"](#-the-bug-that-made-themes-revert)
- [Troubleshooting](#-troubleshooting)
- [Known limits](#-known-limits)
- [Repo layout](#-repo-layout)
- [Credits & legal](#-credits--legal)

---

## 💡 Why this exists

[TermuxKeyboard](https://github.com/amiitdev/TermuxKeyboard) has ten hand-tuned terminal themes — Neon Purple, Midnight, Sunset, Emerald, Sapphire, Ember, Nebula, Graphite, Crimson, Neon. They look great, but the app is a small standalone IME: no glide typing, no emoji search, no clipboard history, no voice typing.

Gboard has all of that. So the goal was simple: **make Gboard look exactly like TermuxKeyboard, without losing a single Gboard feature.**

What came out of it:

| | |
|---|---|
| 🎨 **12 themes** | All 10 TermuxKeyboard palettes, mapped key-for-key, plus 2 classic neon extras |
| 🖤 **True AMOLED** | Boards are `#000000` or the palette's own near-black — pixels genuinely off |
| 🎤 **Voice typing in Termux** | Termux sends `TYPE_NULL`, which silently disables Gboard's mic. Patched |
| 📦 **Installs next to Gboard** | Package renamed to `com.amitdev.amoledgboard` — keep stock Gboard and switch at will |
| 🔁 **Fully reproducible** | `tools/gen_themes.py` regenerates the shipped assets **byte-for-byte** (verified: 36/36 files identical) |

---

## 🎨 The themes

Ten palettes copied straight out of `TermuxKeyboard/app/src/main/res/values/styles.xml` (`KeyboardTheme.*` → `kbd*` attributes), plus two flat neon extras.

| # | Theme | Board | Accent | Key | Space bar | Source |
|:-:|-------|:-----:|:------:|:---:|:---------:|--------|
| 1 | **Termux Neon Purple** | ![](https://placehold.co/34x14/000000/000000.png) `#000000` | ![](https://placehold.co/34x14/A855F7/A855F7.png) `#A855F7` | `#191923` | `#A855F7` | `KeyboardTheme.Amoled` |
| 2 | **Termux Midnight** | ![](https://placehold.co/34x14/050B14/050B14.png) `#050B14` | ![](https://placehold.co/34x14/22D3EE/22D3EE.png) `#22D3EE` | `#0E1E2E` | `#22D3EE` | `KeyboardTheme.Midnight` |
| 3 | **Termux Sunset** | ![](https://placehold.co/34x14/12060B/12060B.png) `#12060B` | ![](https://placehold.co/34x14/FB7185/FB7185.png) `#FB7185` | `#26101D` | `#FB7185` | `KeyboardTheme.Sunset` |
| 4 | **Termux Emerald** | ![](https://placehold.co/34x14/03120C/03120C.png) `#03120C` | ![](https://placehold.co/34x14/34D399/34D399.png) `#34D399` | `#0A2018` | `#34D399` | `KeyboardTheme.Emerald` |
| 5 | **Termux Sapphire** | ![](https://placehold.co/34x14/060914/060914.png) `#060914` | ![](https://placehold.co/34x14/60A5FA/60A5FA.png) `#60A5FA` | `#10182C` | `#60A5FA` | `KeyboardTheme.Sapphire` |
| 6 | **Termux Ember** | ![](https://placehold.co/34x14/120C06/120C06.png) `#120C06` | ![](https://placehold.co/34x14/FBBF24/FBBF24.png) `#FBBF24` | `#271A0E` | `#FBBF24` | `KeyboardTheme.Ember` |
| 7 | **Termux Nebula** | ![](https://placehold.co/34x14/07030D/07030D.png) `#07030D` | ![](https://placehold.co/34x14/E879F9/E879F9.png) `#E879F9` | `#180B24` | `#E879F9` | `KeyboardTheme.Nebula` |
| 8 | **Termux Graphite** | ![](https://placehold.co/34x14/07080A/07080A.png) `#07080A` | ![](https://placehold.co/34x14/93A6BF/93A6BF.png) `#93A6BF` | `#15171B` | `#93A6BF` | `KeyboardTheme.Graphite` |
| 9 | **Termux Crimson** | ![](https://placehold.co/34x14/0B0304/0B0304.png) `#0B0304` | ![](https://placehold.co/34x14/F87171/F87171.png) `#F87171` | `#1C0A0D` | `#F87171` | `KeyboardTheme.Crimson` |
| 10 | **Termux Neon** | ![](https://placehold.co/34x14/070902/070902.png) `#070902` | ![](https://placehold.co/34x14/A3E635/A3E635.png) `#A3E635` | `#131A0B` | `#A3E635` | `KeyboardTheme.Neon` |
| 11 | **AMOLED Blue** | ![](https://placehold.co/34x14/000000/000000.png) `#000000` | ![](https://placehold.co/34x14/00A8FF/00A8FF.png) `#00A8FF` | `#002538` | `#00A8FF` | neon extra |
| 12 | **AMOLED Pink** | ![](https://placehold.co/34x14/000000/000000.png) `#000000` | ![](https://placehold.co/34x14/FF2D9C/FF2D9C.png) `#FF2D9C` | `#380A22` | `#FF2D9C` | neon extra |

> The keyboard follows your **Key borders** setting. With borders **off** (what the Termux themes are tuned for) letter keys sit directly on the board colour and the space bar becomes the accent pill. With borders **on**, letter keys use the palette's `kbdKeyEnd` and the space bar shares the letter-key colour — Gboard has no separate bounded-space-bar colour.

---

## 📱 Requirements

| | |
|---|---|
| **Device** | arm64-v8a, Android 9 (API 28) or newer — built against `minSdk 29`, `targetSdk 37` |
| **Base** | Gboard **18.8.3.1022711984** (`arm64-v8a` bundle) |
| **Signing** | self-signed RSA-4096, v3 scheme — *not* Google's key, so this cannot update real Gboard |
| **Disk** | ~100 MB for the APK, ~1.5 GB free while building |

The package is **`com.amitdev.amoledgboard`**, deliberately different from `com.google.android.inputmethod.latin`, so both keyboards coexist. Some ROMs cap you at a handful of IMEs — if Android refuses to register a third one, disable one you don't use.

---

## 📥 Install

### Option A — adb (2 commands)

```bash
adb install -r Gboard-AMOLED-18.8.3-arm64.apk
adb shell am start -a android.settings.INPUT_METHOD_SETTINGS   # then enable "Gboard AMOLED"
```

### Option B — on the phone

1. Copy the APK to the device and tap it.
2. Allow "install unknown apps" for your file manager when prompted.
3. **Settings → System → Languages & input → On-screen keyboard → Manage keyboards →** enable **Gboard AMOLED**.
4. Switch to it with the keyboard switcher (🌐 button in the nav bar).

### First run

1. Open the **Gboard AMOLED** app icon → **Theme**.
2. Tap a tile → preview appears → tick **Key borders** the way you like → **Apply**.
3. If the colours don't change, see [`pm clear`](#-troubleshooting).

### Updating later

Every build is signed with the same key, so `adb install -r` works without uninstalling:

```bash
adb install -r Gboard-AMOLED-<new>.apk && adb shell pm clear com.amitdev.amoledgboard
```

### Uninstall

```bash
adb uninstall com.amitdev.amoledgboard
```

---

## 🛠 Build it yourself

Everything below was the actual pipeline for the shipped APK. On Debian/Mint the whole toolchain is one `apt` line.

```bash
sudo apt install -y openjdk-17-jdk apktool smali zipalign apksigner \
                    android-sdk-platform-tools python3 unzip
```

<details>
<summary>No apt package for apktool / smali? Grab the jars instead.</summary>

```bash
mkdir -p tools
# apktool — latest release jar
curl -sL https://api.github.com/repos/iBotPeaches/Apktool/releases/latest \
  | grep -o 'https://[^"]*\.jar' | head -1 \
  | xargs -I{} curl -Lo tools/apktool.jar {}
# smali/baksmali — fat jar
curl -Lo tools/smali-cli.jar \
  https://github.com/baksmali/smali/releases/download/v3.0.9/smali-3.0.9-fat.jar
```

Then swap `apktool` for `java -jar tools/apktool.jar` and `smali` for
`java -jar tools/smali-cli.jar` in the commands below.
</details>

### Step 1 — Get the Gboard bundle

APKMirror is the only source that publishes the split bundle in one file. Download
**Gboard 18.8.3.1022711984 · arm64-v8a · Android 9+**, then:

```bash
unzip -o com_google_android_inputmethod_latin_18_8_3_1022711984_release_arm64.apkm -d apkm
ls apkm
# base.apk
# split_config.xxhdpi.apk
# split_config.xxxhdpi.apk
# split_dictation_feature_split.apk
```

`base.apk` alone is missing the high-density drawables and the dictation native
library — keep the splits, they get merged in the next step.

### Step 2 — Merge the splits and decode

```bash
# 1. decode the base
apktool d -f -o work/stock apkm/base.apk

# 2. decode each split and overlay its res/ + lib/ onto the base tree
for s in apkm/split_*.apk; do
  name=$(basename "$s" .apk)
  apktool d -f -o "work/$name" "$s"
  # density splits only add drawable-<density>/ folders
  cp -rn "work/$name"/res/drawable-*  work/stock/res/ 2>/dev/null || true
  cp -rn "work/$name"/assets/*        work/stock/assets/ 2>/dev/null || true
  cp -rn "work/$name"/lib/*           work/stock/lib/   2>/dev/null || true
done
```

> Density-split resources live in their own `drawable-xxhdpi` / `drawable-xxxhdpi`
> folders, which the base tree doesn't have — a plain copy is enough. If `apktool`
> complains about a duplicate `resources.arsc` when decoding a split, decode it
> with `--no-res` and copy only `lib/` and `assets/`.

Sanity check:

```bash
ls work/stock/lib/arm64-v8a | grep -i dictation     # libdictation_jni.so
ls work/stock/assets/theme | wc -l                  # ~120 binarypb files
```

### Step 3 — Rename the package

```bash
python3 tools/patch_resources.py work/stock \
  --rename-package com.amitdev.amoledgboard \
  --strip-splits \
  --no-themes
```

`--strip-splits` removes `android:requiredSplitTypes="base__density"` and
`android:splitTypes=""` from `AndroidManifest.xml`. **Leave them in and the
install dies with `INSTALL_FAILED_MISSING_SPLIT`**, because the merged APK
declares a split type it no longer carries.

### Step 4 — Patch the smali

Three patches, all idempotent, all anchored — the script aborts rather than
silently skipping if it can't find its target:

```bash
python3 tools/patch_smali.py work/stock --mic-fix
#   patch 1 theme default: 2 change(s)
#   patch 2 whitelist:     2 change(s)
#   patch 3 termux mic:    1 change(s)
```

<details>
<summary><b>What each patch actually changes</b></summary>

**Patch 1 — theme default.** `rrp.a(Context, Z)` (`smali/`) and
`kih.e(Context, Lrrp;)` (`smali_classes2/`) read the selected theme with an empty
default, so a fresh install falls back to dynamic colours. The default string
becomes `assets:theme_package_metadata_color_black.binarypb`:

```diff
     const v1, 0x7f1409ff
-    const-string v3, ""
+    const-string v3, "assets:theme_package_metadata_color_black.binarypb"
     invoke-virtual {v0, v1, v3}, Lcgm;->o(ILjava/lang/String;)Ljava/lang/String;
```

**Patch 2 — the whitelist.** See
[the bug that made themes revert](#-the-bug-that-made-themes-revert).

**Patch 3 — Termux voice typing.** Termux reports
`EditorInfo.inputType == TYPE_NULL (0)`; Gboard reads that as "this field cannot
take text" and vanishes the mic key. Rewrite it to
`TYPE_CLASS_TEXT | TYPE_TEXT_FLAG_NO_SUGGESTIONS` (`0x00080001`) on the way in:

```diff
 .method public onStartInput(Landroid/view/inputmethod/EditorInfo;Z)V
     .locals 8
+    # --- AMOLED mod: Termux sends TYPE_NULL, which disables voice typing.
+    iget v0, p1, Landroid/view/inputmethod/EditorInfo;->inputType:I
+    if-nez v0, :amoled_mic_ok
+    const v0, 0x00080001
+    iput v0, p1, Landroid/view/inputmethod/EditorInfo;->inputType:I
+    :amoled_mic_ok
```

`NO_SUGGESTIONS` is kept so Termux still gets no autocorrect spam — you only gain
the suggestion strip and the mic.
</details>

### Step 5 — Generate the theme sheets

```bash
python3 tools/gen_themes.py --out work/stock/assets/theme
```

Thirty-six files, 88 colour keys each:

```
color_black        Termux Neon Purple   accent #A855F7
color_cyan         Termux Midnight      accent #22D3EE
...
color_teal         AMOLED Pink         accent #FF2D9C
```

Verify what landed:

```bash
python3 tools/pbdump.py work/stock/assets/theme/style_sheet_color_red.binarypb | head
python3 tools/pbdump.py --meta work/stock/assets/theme/theme_package_metadata_color_red.binarypb
```

### Step 6 — Register the themes in the picker

```bash
python3 tools/patch_resources.py work/stock          # array + display names
```

This rewrites exactly two resources:

| Resource | What it does |
|---|---|
| `res/values/arrays.xml` → `string-array` **`0x7f03004a`** | The "Dark Themes" grid. One tile per `<item>`, in array order. |
| `res/values/strings.xml` → 12 strings | The label under each tile. |

**The naming rule** — Gboard resolves a slot's label to the string resource whose
id is exactly **`0x33B` below** the slot's asset-path string id:

```
@string/0x7f1408c3  "assets:theme_package_metadata_color_black.binarypb"   ← slot path
@string/0x7f140588  "Termux Neon Purple"                                  ← 0x8c3 - 0x33b
```

That offset is why there are **twelve** usable slots: after `color_teal`
(`0x7f1408ce`) the parallel name block ends, and `0x7f140598` is already
`"Material Dark Theme"` rather than a theme label. Twelve is the ceiling for this
build, not an arbitrary choice.

<details>
<summary>Adding a 13th slot (what breaks)</summary>

```bash
grep -o 'APKTOOL_DUMMYVAL_0x7f1405[0-9a-f]*">[^<]*' work/stock/res/values/strings.xml
# 0x7f140597: AMOLED Pearl      ← 0x8d2 - 0x33b  ✅ last usable
# 0x7f140598: Material Dark Theme  ← not a label  ❌
```

You cannot invent the missing name resource id — aapt2 assigns ids, so a new
`<string>` gets a fresh id in a different range and the picker ignores it.
Twelve it is.
</details>

### Step 7 — Build, align, sign

```bash
java -jar tools/apktool.jar b -f work/stock -o dist/raw.apk
zipalign -f -p 4 dist/raw.apk dist/aligned.apk
apksigner sign \
  --ks keys/amoled.keystore --ks-pass pass:amoled1911 \
  --ks-key-alias amoled --key-pass pass:amoled1911 \
  --v3-signing-enabled true \
  --out dist/Gboard-AMOLED.apk dist/aligned.apk
```

Or just:

```bash
./tools/build.sh --install
```

> `apktool b` needs the raw `classes*.dex` files sitting in the project root —
> they're copied as-is, not rebuilt from smali. If you edited smali, reassemble it
> first or the old dex ships again:
>
> ```bash
> # after editing smali/ and smali_classes2/
> java -jar tools/smali-cli.jar assemble -a 29 -j 8 work/stock/smali          -o work/stock/classes.dex
> java -jar tools/smali-cli.jar assemble -a 29 -j 8 work/stock/smali_classes2 -o work/stock/classes2.dex
> ```

### Step 8 — Install and verify

```bash
adb install -r dist/Gboard-AMOLED.apk
adb shell pm clear com.amitdev.amoledgboard     # mandatory after theme asset changes
```

Don't trust the picker thumbnails — they update from the asset, the **live
keyboard** comes from a compiled cache. Sample real pixels:

```bash
adb shell am start -n com.termux/.app.TermuxActivity
adb shell input tap 540 800                      # show keyboard
adb exec-out screencap -p > shot.png

python3 - <<'EOF'
from PIL import Image
im = Image.open('shot.png').convert('RGB')
for label, (x, y) in {'space': (540, 2180), 'enter': (1000, 2180)}.items():
    print(label, im.getpixel((x, y)))            # e.g. (251,113,133) = #FB7185 Sunset
EOF
```

Confirm which theme the IME actually loaded:

```bash
adb shell "dumpsys activity service com.amitdev.amoledgboard/com.android.inputmethod.latin.LatinIME" \
  | grep -o 'builtin_color_[a-z_]*' | sort -u
```

---

## 🔬 How it works

Gboard themes aren't XML — they're **protobuf style sheets** in `assets/theme/`:

```
style_sheet_color_<slot>.binarypb          StyleSheet {
                                             repeated Entry entries = 2;   // 88 of them
                                           }
                                           Entry {
                                             string key   = 1;             // "default_bordered_key_color"
                                             Value  value = 2;
                                           }
                                           Value {
                                             uint32 argb = 1;              // 0xAARRGGBB
                                             double d    = 10;             // only for elevations
                                           }

style_sheet_color_<slot>_border.binarypb   0 bytes = "no extra border layer"

theme_package_metadata_<slot>.binarypb     ThemePackageMetadata {
                                             repeated string layers = 2;   // compositing order
                                             Bordered        group  = 3;   // border overlay layers
                                             string          name   = 4;   // ignored by the UI
                                           }
```

The layer order matters — every theme is composited as:

```
color_common → label_white → expression_dark → color_rules → style_sheet_color_<slot>
```

so `gen_themes.py` only writes the last layer and reuses Google's own common
sheets for everything else. `default_keyboard_background_primary_color` in our
sheet wins because it's applied last.

### Palette mapping

`KeyboardTheme.*` → Gboard keys, one-way:

| TermuxKeyboard attribute | Gboard style-sheet key(s) |
|---|---|
| `kbdPanel` | `default_keyboard_background_primary_color`, `…_header_color`, `navbar_background` |
| `kbdSurface` | `default_keyboard_background_secondary_color`, popups, chips, clipboard |
| `kbdKeyEnd` | `default_bordered_key_color`, `gb_letter_key_color`, `default_pill_shaped_key_color` |
| `kbdKeyPressed` | `…_color_pressed`, `…_color_hovered` |
| `kbdKeySelected` | `color_composing_text_background`, all `*_activated*` surfaces |
| `kbdAccent` | `default_generic_accent_color`, `default_borderless_space_bar_color`, indicator |
| `kbdAccent2` | `default_action_key_background_color` (enter/shift), `…_pressed` |
| `kbdText` / `kbdTextSecondary` | `default_label_color`, `color_label_secondary`, `color_icon` |
| `kbdBorder` | `color_keyboard_separator`, `color_candidate_separator` |

<details>
<summary><b>Why the space bar is the accent colour</b></summary>

`default_borderless_space_bar_color` only applies when **Key borders** is OFF.
With borders ON the space bar uses `default_bordered_key_color` and cannot be
coloured separately — Gboard has no bounded-space-bar key. So the space bar is
either the palette's key colour (borders on) or the accent pill (borders off).
The picker thumbnails read the same key, which is why every tile gets its own
coloured pill.
</details>

---

## 🐛 The bug that made themes "revert"

Worth documenting, because it looked exactly like a rendering problem.

**Symptom:** tap any theme except the first five → preview renders perfectly →
**Apply** → keyboard goes back to the default theme. Every time.

**Cause:** a debugging leftover in the *already-patched* smali. `rrp.a(Context,Z)`
and `kih.e(Context,Lrrp;)` had grown a five-entry whitelist that rewrote any
unrecognised theme back to the default:

```smali
invoke-virtual {v3, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z   # color_black?
move-result v1
if-nez v1, :cond_custom_ok
const-string v1, "assets:theme_package_metadata_color_cyan.binarypb"
invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z
...
move-object v0, v3        # ← not on the list? force the default
:cond_custom_ok
```

It was probably added to force a theme while chasing a colour bug, then never
removed. The picker's *preview* bypasses this path, which is why the preview was
always correct and only the commit failed.

**Fix:** delete the block, keep `move-result-object v0` → `new-instance … Lrrp;`.
That's patch 2 in `tools/patch_smali.py`.

### The other trap: cached style sheets

Gboard compiles theme assets into an internal cache. Replace a sheet **in place**
and:

- the picker thumbnails update immediately ✅
- the live keyboard keeps the old colours ❌

That asymmetry is the tell. Always:

```bash
adb shell pm clear com.amitdev.amoledgboard
```

`pm clear` resets the theme preference to the default (`color_black`) but leaves
your IME enabled — just re-pick a theme.

---

## 🔄 Keeping up with Gboard updates

**This build never updates itself.** Play Store pushes go to Google's
`com.google.android.inputmethod.latin`; this is `com.amitdev.amoledgboard`,
signed with a key Google doesn't have. Nothing on your phone will ever move it
to a newer Gboard — including a Gboard update, because the two packages coexist.

The only reason to port is wanting a **newer Gboard feature**. When you do:

```bash
apktool d -f -o work/stock-new apkm-new/base.apk
python3 tools/port_check.py work/stock-new      # ← tells you exactly what moved
```

`port_check.py` re-discovers the current layout instead of assuming 18.8.3 —
picker array id, name-string mapping, all three smali anchors, manifest splits,
dex layout — and prints a per-area verdict:

```
✅ picker array        APKTOOL_DUMMYVAL_0x7f03004a = 12 tiles
⚠️  name mapping       no string at 0x7f140588 — offset may no longer be 0x33b
⚠️  patch 1 default    pref key 0x7f1409ff not present — resource id changed
✅ patch 2 whitelist   no forced-theme whitelist
```

Assets and the protobuf schema are stable across versions; **resource ids and
obfuscated class names are not**. Every id baked into `tools/` is a snapshot of
18.8.3 and gets re-measured on each port.

Full runbook, what breaks per release, and what would end this project for good:
**[docs/PORTING.md](docs/PORTING.md)**.

---

## 🔧 Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `INSTALL_FAILED_MISSING_SPLIT` | merged APK still declares split types | `python3 tools/patch_resources.py <tree> --strip-splits` |
| `INSTALL_FAILED_UPDATE_INCOMPATIBLE` | different signing key | `adb uninstall com.amitdev.amoledgboard` first, or sign with `keys/amoled.keystore` |
| `INSTALL_FAILED_INVALID_APK` | signed before zipalign | zipalign **then** sign, never the reverse |
| Keyboard doesn't appear | IME not enabled | `adb shell ime enable com.amitdev.amoledgboard/com.android.inputmethod.latin.LatinIME`<br>`adb shell ime set com.amitdev.amoledgboard/com.android.inputmethod.latin.LatinIME` |
| Theme applies, colours unchanged | compiled-theme cache | `adb shell pm clear com.amitdev.amoledgboard` |
| Theme reverts to default on its own | smali whitelist | run patch 2 (`tools/patch_smali.py`) |
| 6th+ tile missing from the grid | `arrays.xml` not rebuilt | `python3 tools/patch_resources.py <tree>` then rebuild |
| Tile shows the wrong name | name id ≠ asset id − 0x33B | see [step 6](#step-6--register-the-themes-in-the-picker) |
| No mic in Termux | `TYPE_NULL` | patch 3 (`--mic-fix`) |
| "Voice typing not available" | Google app missing/outdated | install/update the Google app — Gboard's speech service lives there |
| Fonts render as boxes | density split not merged | merge `split_config.*hdpi.apk` (step 2) |
| `adb` loses the device mid-build | USB flake | `adb reconnect` |

---

## 🚧 Known limits

- **Not Google-signed.** No Play Store updates, ever; self-signed with
  `keys/amoled.keystore` (password `amoled1911`) so *this* repo's builds upgrade
  each other in place.
- **Voice typing still needs the Google app.** The mic key now appears and opens
  voice typing in Termux, but the recognition itself is Google's speech service.
  No Google app → "voice typing not available".
- **Twelve themes max** (see [step 6](#step-6--register-the-themes-in-the-picker)).
- **English strings only.** The mod renames existing resources; it doesn't add
  translations.
- **Borders on ≠ TermuxKeyboard exactly.** With borders on the space bar must
  share the letter-key colour (Gboard limitation).
- **Rebuild, don't re-sign.** `apktool b` copies the original `classes*.dex`
  unless you reassemble the smali you edited — easy way to ship old code.

---

## 📂 Repo layout

```
.
├── tools/
│   ├── gen_themes.py        # 12 palettes → *.binarypb style sheets
│   ├── pbdump.py            # human-readable dump of any theme binarypb
│   ├── patch_smali.py       # 3 anchored, idempotent smali patches (+ --selftest)
│   ├── port_check.py        # re-discover a new Gboard version's layout (+ --selftest)
│   ├── patch_resources.py   # picker array, display names, package, split attrs
│   └── build.sh             # apktool b → zipalign → apksigner → adb install
├── keys/
│   └── amoled.keystore      # RSA-4096, pass amoled1911, alias amoled
├── docs/
│   ├── PORTING.md           # runbook for porting to a new Gboard version
│   └── screenshots/         # picker, preview, live keyboard
├── dist/                    # build output (git-ignored; releases carry the APK)
└── README.md
```

Self-test without a Gboard tree:

```bash
python3 tools/patch_smali.py --selftest
python3 tools/port_check.py --selftest
python3 tools/gen_themes.py --out /tmp/themes && python3 tools/pbdump.py /tmp/themes/style_sheet_color_red.binarypb
```

---

## 🙏 Credits & legal

- **[TermuxKeyboard](https://github.com/amiitdev/TermuxKeyboard)** — every one of
  the ten palettes is lifted verbatim from its `styles.xml`. The Gboard port keeps
  the exact accents, key colours and near-black boards.
- **Gboard 18.8.3** — Google's keyboard, its resources and dex code remain
  Google's property. This repo ships **no** Google source, only locally generated
  style sheets and patch scripts.
- Built with [apktool](https://github.com/iBotPeaches/Apktool),
  [smali/baksmali](https://github.com/baksmali/smali),
  [zipalign/apksigner](https://developer.android.com/tools).

> **Personal use only.** The release APK is a re-signed rebuild of a Gboard
> version you're expected to obtain yourself. Don't redistribute it, don't put it
> on a store, and don't present it as Google's. Modifying an app you've purchased
> or licensed for personal use is generally fine in your own home; publishing a
> patched proprietary binary is a different question — that call is yours.

**Tooling & docs:** [MIT](LICENSE) © 2026 [Amit Kumar](https://github.com/amiitdev)

<div align="center">
<sub>If a theme looks off, the palette is one line in <code>tools/gen_themes.py</code> — PRs welcome.</sub>
</div>
