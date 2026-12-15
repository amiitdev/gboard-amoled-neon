#!/usr/bin/env python3
"""Report whether this AMOLED port still fits a newly decoded Gboard tree.

Gboard re-assigns resource ids, renames obfuscated classes and moves assets
between versions, so nothing here is stable across releases. This script does
*not* assume the 18.8.3 layout — it discovers the current one and tells you what
moved:

    python3 tools/port_check.py work/stock-new
    python3 tools/port_check.py work/stock-new --json
    python3 tools/port_check.py --selftest

Exit code 0 = the tree still matches the port (safe to regenerate + build),
1 = something moved and needs a look, 2 = hard failure (missing file/array).

Checks
  1. picker array   — finds the string-array that lists `assets:theme_package_metadata_*`
  2. name mapping   — verifies each slot's label string (asset id − 0x33B)
  3. theme assets   — every slot has metadata + sheet + border sheet
  4. smali anchors  — the three patches still have somewhere to land
  5. manifest       — package name and the split attributes that break installs
  6. dex layout     — raw classes*.dex present (apktool needs them to build)
"""

import argparse
import json
import os
import re
import sys
import tempfile

# Layout as measured on Gboard 18.8.3.1022711984 (arm64-v8a).
BASELINE = {
    "version": "18.8.3.1022711984",
    "dark_themes_array": 0x7F03004A,
    "theme_pref_key_id": 0x7F1409FF,
    "theme_pref_value": "pref_keyboard_theme",   # resolved + reported, not assumed
    "name_offset": 0x33B,
    "package": "com.amitdev.amoledgboard",
    "stock_package": "com.google.android.inputmethod.latin",
}

SLOTS = [
    ("color_black",        0x7F1408C3, "Termux Neon Purple"),
    ("color_cyan",         0x7F1408C7, "Termux Midnight"),
    ("color_red",          0x7F1408CC, "Termux Sunset"),
    ("color_green",        0x7F1408C9, "Termux Emerald"),
    ("color_deep_purple",  0x7F1408C8, "Termux Sapphire"),
    ("color_blue",         0x7F1408C4, "Termux Ember"),
    ("color_blue_grey",    0x7F1408C5, "Termux Nebula"),
    ("color_brown",        0x7F1408C6, "Termux Graphite"),
    ("color_light_pink",   0x7F1408CA, "Termux Crimson"),
    ("color_pink",         0x7F1408CB, "Termux Neon"),
    ("color_sand",         0x7F1408CD, "AMOLED Blue"),
    ("color_teal",         0x7F1408CE, "AMOLED Pink"),
]

OK, WARN, FAIL = "ok", "warn", "fail"
ICON = {OK: "✅", WARN: "⚠️ ", FAIL: "❌"}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, status, area, detail):
        self.rows.append({"status": status, "area": area, "detail": detail})
        print(f"{ICON[status]} {area:22s} {detail}")

    def worst(self):
        if any(r["status"] == FAIL for r in self.rows):
            return FAIL
        if any(r["status"] == WARN for r in self.rows):
            return WARN
        return OK

    def exit_code(self):
        worst = self.worst()
        if worst == FAIL:
            # missing artefacts are fatal, a moved id only needs attention
            hard = any(r["status"] == FAIL and r["area"].startswith(("tree", "assets"))
                       for r in self.rows)
            return 2 if hard else 1
        return 1 if worst == WARN else 0


# ------------------------------------------------------------------ parsing --
def xml_strings(path):
    """name -> value for <string> and <item type="string"> entries."""
    if not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'<string name="([^"]+)"[^>]*>(.*?)</string>', text, re.S):
        out[m.group(1)] = re.sub(r"<[^>]+>", "", m.group(2)).strip()
    return out


def xml_arrays(path):
    """array name -> [item text] preserving order."""
    if not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8").read()
    out = {}
    for m in re.finditer(r'<string-array name="([^"]+)"[^>]*>(.*?)</string-array>', text, re.S):
        out[m.group(1)] = re.findall(r"<item>(.*?)</item>", m.group(2), re.S)
    return out


def id_of(name):
    m = re.search(r"0x([0-9a-fA-F]{8})", name or "")
    return int(m.group(1), 16) if m else None


def find_file(root, name):
    for base, _dirs, files in os.walk(root):
        if name in files:
            return os.path.join(base, name)
    return None


# ------------------------------------------------------------------- checks --
def check_tree(report, root):
    if not os.path.isdir(root):
        report.add(FAIL, "tree", f"{root} is not a directory")
        return False
    for required in ("AndroidManifest.xml", "res/values/strings.xml", "assets/theme"):
        if not os.path.exists(os.path.join(root, required)):
            report.add(FAIL, "tree", f"missing {required} — is this an apktool tree?")
            return False
    report.add(OK, "tree", f"decoded project at {root}")
    return True


def check_array(report, root, strings):
    arrays = xml_arrays(os.path.join(root, "res", "values", "arrays.xml"))
    best = None
    for name, items in arrays.items():
        resolved = []
        for item in items:
            ref = re.sub(r"^@string/", "", item.strip())
            value = strings.get(ref, "")
            if value.startswith("assets:theme_package_metadata_"):
                resolved.append((ref, value))
        if len(resolved) >= 2 and (best is None or len(resolved) > len(best[2])):
            best = (name, items, resolved)

    if not best:
        report.add(FAIL, "picker array", "no string-array of theme package assets found "
                                        "— Gboard changed how the picker is built")
        return None

    name, items, resolved = best
    array_id = id_of(name)
    status = OK if array_id == BASELINE["dark_themes_array"] else WARN
    report.add(status, "picker array",
               f"{name} = {len(items)} tiles"
               + ("" if status == OK else f" (was 0x{BASELINE['dark_themes_array']:08x} in "
                                          f"{BASELINE['version']} — id moved, patcher "
                                          f"needs the new one)"))
    return {"name": name, "id": array_id, "items": items, "slots": resolved}


def check_names(report, slots, strings):
    """Gboard labels a slot with the string id 0x33B below its asset string id."""
    offset = BASELINE["name_offset"]
    good = 0
    for ref, value in slots:
        asset_id = id_of(ref)
        if asset_id is None:
            continue
        label_ref = f"APKTOOL_DUMMYVAL_0x{asset_id - offset:08x}"
        label = strings.get(label_ref)
        if label:
            good += 1
        else:
            report.add(WARN, "name mapping",
                       f"{value.split('metadata_')[-1][:24]}: no string at "
                       f"0x{asset_id - offset:08x} — offset may no longer be 0x{offset:x}")
            break
    if good == len(slots):
        report.add(OK, "name mapping",
                   f"all {good} slots resolve via asset_id - 0x{offset:x}")
    return good


def check_assets(report, root, slots):
    theme_dir = os.path.join(root, "assets", "theme")
    missing = []
    for ref, value in slots:
        stem = value.split("metadata_")[-1].removesuffix(".binarypb")
        for suffix in ("", "_border"):
            path = os.path.join(theme_dir, f"style_sheet_{stem}{suffix}.binarypb")
            if not os.path.exists(path):
                missing.append(os.path.basename(path))
        if not os.path.exists(os.path.join(theme_dir, f"theme_package_metadata_{stem}.binarypb")):
            missing.append(f"theme_package_metadata_{stem}.binarypb")
    if missing:
        report.add(FAIL, "assets", f"{len(missing)} missing, first: {missing[0]}")
    else:
        report.add(OK, "assets", f"{len(slots)} slots complete (metadata + sheet + border)")


def check_smali(report, root):
    found = {}
    for name in ("rrp.smali", "kih.smali", "pki.smali"):
        found[name] = find_file(root, name)
    if not found["rrp.smali"] or not found["kih.smali"]:
        report.add(FAIL, "smali anchors",
                   "rrp.smali / kih.smali not found — class names were re-obfuscated, "
                   "re-locate the theme preference reader")
        return

    # patch 1: the theme preference read
    pref_id = BASELINE["theme_pref_key_id"]
    patched = unpatched = 0
    for name in ("rrp.smali", "kih.smali"):
        text = open(found[name], encoding="utf-8").read()
        patched += text.count("assets:theme_package_metadata_color_black.binarypb")
        unpatched += text.count(f"const v1, 0x{pref_id:08x}")
    if patched:
        report.add(OK, "patch 1 default", f"{patched} patched theme-pref read(s)")
    elif unpatched:
        report.add(WARN, "patch 1 default",
                   f"pref key 0x{pref_id:08x} still unpatched (expected on a fresh decode)")
    else:
        report.add(WARN, "patch 1 default",
                   f"pref key 0x{pref_id:08x} not present — the theme pref resource id "
                   f"changed; find it again before patching")

    # patch 2: whitelist leftover
    leftovers = 0
    for name in ("rrp.smali", "kih.smali"):
        leftovers += open(found[name], encoding="utf-8").read().count(":cond_custom_ok")
    report.add(WARN if leftovers else OK, "patch 2 whitelist",
               f"{leftovers} whitelist block(s) present" if leftovers else "no forced-theme whitelist")

    # patch 3: termux mic
    if not found["pki.smali"]:
        report.add(WARN, "patch 3 termux mic", "pki.smali not found — mic fix needs a new home")
        return
    text = open(found["pki.smali"], encoding="utf-8").read()
    if "0x00080001" in text:
        report.add(OK, "patch 3 termux mic", "TYPE_NULL rewrite present")
    elif "onStartInput(Landroid/view/inputmethod/EditorInfo;Z)V" in text:
        report.add(WARN, "patch 3 termux mic", "onStartInput found but unpatched")
    else:
        report.add(WARN, "patch 3 termux mic", "onStartInput(EditorInfo,Z) not found")


def check_manifest(report, root):
    path = os.path.join(root, "AndroidManifest.xml")
    text = open(path, encoding="utf-8").read()
    m = re.search(r'package="([^"]+)"', text)
    pkg = m.group(1) if m else "?"
    if pkg == BASELINE["stock_package"]:
        report.add(WARN, "manifest", f"package is still {pkg} (stock) — will replace real Gboard")
    elif pkg == BASELINE["package"]:
        report.add(OK, "manifest", f"package {pkg} (coexists with stock Gboard)")
    else:
        report.add(WARN, "manifest", f"unexpected package {pkg}")

    splits = [a for a in ("requiredSplitTypes", "splitTypes") if f"android:{a}=" in text]
    report.add(FAIL if splits else OK, "manifest splits",
               f"still declares {', '.join(splits)} — install will fail with "
               f"INSTALL_FAILED_MISSING_SPLIT" if splits else "no split attributes")


def check_dex(report, root):
    dexes = sorted(f for f in os.listdir(root)
                   if re.fullmatch(r"classes\d*\.dex", f)) if os.path.isdir(root) else []
    smali_dirs = sorted(d for d in os.listdir(root) if d.startswith("smali")) if os.path.isdir(root) else []
    if not dexes:
        report.add(WARN, "dex layout", "no raw classes*.dex in the tree root — apktool "
                                       "will rebuild from smali (slower, but fine)")
        return
    orphan = [d for d in smali_dirs if d not in ("smali", "smali_classes2", "smali_classes3",
                                                 "smali_classes4")]
    report.add(OK if not orphan else WARN, "dex layout",
               f"{len(dexes)} raw dex, {len(smali_dirs)} smali dir(s)"
               + (f"; unmapped: {', '.join(orphan)}" if orphan else ""))


# ------------------------------------------------------------------ selftest --
def build_fixture(root):
    os.makedirs(os.path.join(root, "res", "values"), exist_ok=True)
    os.makedirs(os.path.join(root, "assets", "theme"), exist_ok=True)
    os.makedirs(os.path.join(root, "smali"), exist_ok=True)
    os.makedirs(os.path.join(root, "smali_classes2"), exist_ok=True)

    items = "".join(f"\n        <item>@string/APKTOOL_DUMMYVAL_0x{i:08x}</item>"
                    for _s, i, _n in SLOTS)
    open(os.path.join(root, "res", "values", "arrays.xml"), "w").write(
        f'<resources><string-array name="APKTOOL_DUMMYVAL_0x{BASELINE["dark_themes_array"]:08x}">'
        f"{items}\n    </string-array></resources>")

    strings = ['<resources>',
               f'<string name="APKTOOL_DUMMYVAL_0x{BASELINE["theme_pref_key_id"]:08x}">pref_keyboard_theme</string>']
    for slot, asset_id, name in SLOTS:
        strings.append(f'<string name="APKTOOL_DUMMYVAL_0x{asset_id:08x}">'
                       f'assets:theme_package_metadata_{slot}.binarypb</string>')
        strings.append(f'<string name="APKTOOL_DUMMYVAL_0x{asset_id - BASELINE["name_offset"]:08x}">'
                       f'{name}</string>')
    strings.append("</resources>")
    open(os.path.join(root, "res", "values", "strings.xml"), "w").write("\n".join(strings))

    for slot, _a, _n in SLOTS:
        for f in (f"theme_package_metadata_{slot}.binarypb",
                  f"style_sheet_{slot}.binarypb",
                  f"style_sheet_{slot}_border.binarypb"):
            open(os.path.join(root, "assets", "theme", f), "wb").write(b"\x00")

    pref = f"const v1, 0x{BASELINE['theme_pref_key_id']:08x}"
    whitelist = ("    move-result-object v0\n\n"
                 "    invoke-virtual {v3, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n"
                 "    move-result v1\n\n"
                 "    if-nez v1, :cond_custom_ok\n\n"
                 "    :cond_custom_ok\n")
    body = f"{pref}\n\n    const-string v3, \"\"\n\n{whitelist}"
    open(os.path.join(root, "smali", "rrp.smali"), "w").write(body)
    open(os.path.join(root, "smali_classes2", "kih.smali"), "w").write(body)
    open(os.path.join(root, "smali_classes2", "pki.smali"), "w").write(
        ".method public onStartInput(Landroid/view/inputmethod/EditorInfo;Z)V\n"
        "    .locals 4\n    return-void\n.end method\n")

    open(os.path.join(root, "AndroidManifest.xml"), "w").write(
        f'<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
        f'package="{BASELINE["package"]}"></manifest>')
    open(os.path.join(root, "classes.dex"), "wb").write(b"dex\n")


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        root = os.path.join(tmp, "tree")
        build_fixture(root)
        print("--- clean fixture (expect exit 0 after patching) ---")
        for name in ("smali", "smali_classes2"):
            pass
        # patch the fixture the way the real pipeline does
        for name in ("smali/rrp.smali", "smali_classes2/kih.smali"):
            p = os.path.join(root, name)
            text = open(p).read().replace('const-string v3, ""',
                                          'const-string v3, "assets:theme_package_metadata_color_black.binarypb"')
            text = re.sub(r"\n    invoke-virtual \{v3, v0\}.*?\n    :cond_custom_ok\n", "\n", text, flags=re.S)
            open(p, "w").write(text)
        p = os.path.join(root, "smali_classes2/pki.smali")
        text = open(p).read()
        open(p, "w").write(text.replace("return-void", "const v0, 0x00080001\n    return-void"))

        report = Report()
        run(report, root, quiet=False)
        assert report.exit_code() == 0, f"patched fixture should pass, got {report.exit_code()}"

        print("\n--- name offset broken (expect warn) ---")
        broken = os.path.join(tmp, "broken")
        build_fixture(broken)
        p = os.path.join(broken, "res", "values", "strings.xml")
        text = open(p).read().replace(f"0x{SLOTS[0][1] - BASELINE['name_offset']:08x}", "0x7f1405ff")
        open(p, "w").write(text)
        report = Report()
        run(report, broken, quiet=False)
        assert report.exit_code() == 1, f"broken offset should warn, got {report.exit_code()}"

        print("\nselftest OK")


def run(report, root, quiet=False):
    if not check_tree(report, root):
        return report
    strings = xml_strings(os.path.join(root, "res", "values", "strings.xml"))
    array = check_array(report, root, strings)
    if array:
        check_names(report, array["slots"], strings)
        check_assets(report, root, array["slots"])
    check_smali(report, root)
    check_manifest(report, root)
    check_dex(report, root)
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", nargs="?", help="apktool-decoded project directory")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return
    if not args.tree:
        ap.error("tree is required (or pass --selftest)")

    print(f"Gboard AMOLED port check — baseline {BASELINE['version']}\n")
    report = run(Report(), args.tree)
    print()
    if args.json:
        print(json.dumps(report.rows, indent=2))
    worst = report.worst()
    verdict = {OK: "READY — regenerate themes and build",
               WARN: "CHANGED — review the ⚠️  rows before building",
               FAIL: "BLOCKED — fix the ❌ rows first"}[worst]
    print(f"{ICON[worst]} {verdict}")
    sys.exit(report.exit_code())


if __name__ == "__main__":
    main()
