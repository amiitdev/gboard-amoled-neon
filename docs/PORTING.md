# Keeping up with Gboard updates

**Short answer: this build never updates itself, and that's by design.** Play
Store pushes go to Google's `com.google.android.inputmethod.latin`; this is
`com.amitdev.amoledgboard`, signed with a key Google doesn't have. Nothing on
your phone will ever move it to a newer Gboard.

That's fine most of the time — both keyboards coexist, so a Gboard update
doesn't break or replace this one. The only reason to port is wanting a
**newer Gboard feature** or an Android compatibility fix.

This document is the porting runbook for when you do.

---

## What survives a version bump, and what doesn't

| Piece | Stability | What happens on a new version |
|---|---|---|
| Theme protobuf format (`StyleSheet`/`Entry`/`Value`) | 🟢 stable for years | Our sheets keep loading |
| Colour *key names* (`default_bordered_key_color`, …) | 🟢 mostly stable | New keys appear, ours still win for the ones we set |
| Layer list in `theme_package_metadata_*` | 🟡 occasional | Google adds/renames a layer → copy the new stock metadata's field 2 list |
| Picker array id (`0x7f03004a`) | 🔴 reassigned every build | Must be rediscovered, never hardcoded |
| Name-string mapping (asset id − `0x33B`) | 🔴 reassigned every build | Recompute per slot; the offset itself can change |
| Slot asset names (`color_black`, `color_teal`, …) | 🟡 occasionally reordered | A slot may disappear or be renamed |
| Obfuscated class names (`rrp`, `kih`, `pki`) | 🔴 renamed every build | The three smali patches need new anchors |
| Theme pref resource id (`0x7f1409ff`) | 🔴 reassigned every build | Re-find it before patching |
| Manifest split attributes | 🟡 depends on the bundle | Usually still present, still must be stripped |

Rule of thumb: **assets are stable, ids are not.** Anything expressed as a
resource id in `tools/` is a snapshot of 18.8.3 and must be re-measured.

---

## Runbook: porting to Gboard `X.Y.Z`

Time: 20–40 minutes, most of it apktool.

### 1. Check whether it's worth it

```bash
adb shell dumpsys package com.google.android.inputmethod.latin | grep versionName
# compare with the newest build on APKMirror's Gboard page
```

If the only changes are emoji or dictionary updates, skip it — you lose nothing.

### 2. Unpack the new bundle

```bash
unzip -o com_google_android_inputmethod_latin_<ver>_release_arm64.apkm -d apkm-new
apktool d -f -o work/stock-new apkm-new/base.apk
# merge the density + dictation splits (see README step 2)
```

Keep the old tree until the new build is verified:

```bash
mv work/stock work/stock-18.8.3     # known good, rollback target
```

### 3. See what moved

```bash
python3 tools/port_check.py work/stock-new
```

Output is a per-area verdict against the 18.8.3 baseline:

```
✅ picker array           APKTOOL_DUMMYVAL_0x7f03004a = 12 tiles
⚠️  name mapping          color_black.binarypb: no string at 0x7f140588 — offset may no longer be 0x33b
⚠️  patch 1 default       pref key 0x7f1409ff not present — the theme pref resource id changed
❌ smali anchors          rrp.smali / kih.smali not found
```

That single command tells you exactly which of the next four steps you actually
need to think about.

### 4. Re-discover the picker array

The array is whatever `string-array` resolves to `assets:theme_package_metadata_*`
values. `port_check.py` prints its id; to eyeball it:

```bash
grep -n "assets:theme_package_metadata" work/stock-new/res/values/strings.xml | head -3
# then find which string-array references those @string ids:
grep -B2 -A2 "APKTOOL_DUMMYVAL_0x7f1408c3" work/stock-new/res/values/arrays.xml
```

Update the constant, then re-run the checker until step 1 is ✅:

```python
# tools/patch_resources.py
DARK_THEMES_ARRAY = 0x7F03004A   # <- new id
```

### 5. Re-measure the name offset

For each slot, `port_check.py` verifies `name_id == asset_id - 0x33B`. If it
warns, print the candidate labels and read them yourself:

```bash
python3 - <<'EOF'
import re
s = open('work/stock-new/res/values/strings.xml', encoding='utf-8').read()
for m in re.finditer(r'<string name="APKTOOL_DUMMYVAL_0x([0-9a-f]{8})">([^<]*)</string>', s):
    if 0x7f140580 <= int(m.group(1), 16) <= 0x7f1405c0:
        print(f'0x{m.group(1)}  {m.group(2)}')
EOF
```

Theme labels sit in a contiguous block — usually just above/below where they
were. Update `NAME_OFFSET` in `patch_resources.py` and `BASELINE` in
`port_check.py`.

> If the offset is no longer constant, the picker is indexing a *name array*
> instead of using the id arithmetic. In that case set
> `NAME_OFFSET = None` and write the labels straight into the array positions.

### 6. Re-locate the three smali anchors

When obfuscation reshuffles, find each target by *behaviour*, not by name:

```bash
# the theme preference reader — search for the asset path, not the class
grep -rl "theme_package_metadata" work/stock-new/smali*/ | head

# the pref key resource id (find its string value first)
grep -o 'APKTOOL_DUMMYVAL_0x7f[0-9a-f]*">[^<]*theme[^<]*' work/stock-new/res/values/strings.xml

# the IME input-type entry point
grep -rl "onStartInput(Landroid/view/inputmethod/EditorInfo;Z)V" work/stock-new/smali*/ | head
```

Patch, then confirm with:

```bash
python3 tools/port_check.py work/stock-new     # all three patches green
```

`patch_smali.py` anchors on method names and the pref id, so it fails loudly
rather than silently skipping — a failed run means the anchor moved.

### 7. Regenerate and build

```bash
python3 tools/gen_themes.py --out work/stock-new/assets/theme
python3 tools/patch_resources.py work/stock-new \
  --rename-package com.amitdev.amoledgboard --strip-splits
python3 tools/patch_smali.py work/stock-new --mic-fix
./tools/build.sh
```

Bump `android:versionCode` past `176125047` so `adb install -r` accepts the
upgrade.

### 8. Verify on the device, then keep both

```bash
adb install -r dist/Gboard-AMOLED.apk
adb shell pm clear com.amitdev.amoledgboard
# pick a theme, then sample real pixels (README step 8)
```

If it's good:

```bash
mv work/stock-18.8.3 work/stock-old        # or delete
git tag v2.0.0-gboard-<newver> && git push --tags
```

If it's bad, `adb install -r` the previous release APK — same signing key, so
downgrade-in-place works as long as the versionCode is the old one. Keep the
last two release APKs locally.

---

## What would actually break this for good

| Risk | Impact | Mitigation |
|---|---|---|
| Google changes the style-sheet protobuf schema | sheets won't load, stock colours fall back | rewrite `sheet()`/`metadata()` from a new stock asset with `tools/pbdump.py` |
| Themes move out of `assets/theme/` into code or a server | port becomes a much bigger job | pin the last version that works |
| Play Integrity / attestation gatekeeps IMEs | modded keyboard may refuse to run | pin; nothing else to do |
| Android drops `assets:` theme loading for third-party IMEs | same | pin |
| You lose `keys/amoled.keystore` | can't update in place, must uninstall + lose settings | it's committed in this repo — keep it backed up |

None of these are likely soon; the theme asset format has been essentially
unchanged for years.

---

## Do you even need to chase updates?

Most people don't. Consider pinning:

- **Every 6–12 months**, or when a feature you care about ships.
- **Never**, if the keyboard already works — you're on Gboard 18.8.3 with all
  12 themes and voice typing in Termux, and no Play Store update can touch it.

The one thing that *does* move forward on its own is the **Google app** (speech
service). Keep that updated — voice typing in Termux depends on it, and it
updates independently of this APK.
