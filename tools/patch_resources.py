#!/usr/bin/env python3
"""Patch the resource table of a decoded Gboard so the 12 AMOLED slots show up.

    python3 patch_resources.py work/stock                       # theme picker only
    python3 patch_resources.py work/stock --rename-package com.amitdev.amoledgboard
    python3 patch_resources.py work/stock --strip-splits        # required when merging splits
    python3 patch_resources.py work/stock --verify              # check current state

What it does
------------
1. ``--rename-package``  rewrites ``package="…"`` in AndroidManifest.xml so the
   mod installs *next to* real Gboard instead of replacing it.
2. ``--strip-splits``    removes ``android:requiredSplitTypes="base__density"``
   and ``android:splitTypes=""`` from AndroidManifest.xml. A merged, single-APK
   build fails with ``INSTALL_FAILED_MISSING_SPLIT`` if they stay.
3. ``--themes`` (default) rewrites two resources:

   * ``res/values/arrays.xml`` → string-array ``0x7f03004a`` ("Dark Themes").
     The picker renders one tile per entry, in array order.
   * ``res/values/strings.xml`` → one display name per slot. Gboard resolves a
     slot's label to the string resource whose id is exactly ``0x33B`` below the
     slot's asset-path string id, hence the ``- 0x33b`` in the table below.

apktool keeps unknown resource ids as ``APKTOOL_DUMMYVAL_0x…`` element names, so
everything here is addressed by id and survives re-decoding.
"""

import argparse
import os
import re
import sys

# slot -> (asset-path string id, name string id, display name)
# Order below is picker order.
SLOTS = [
    ("color_black",       0x7F1408C3, 0x7F140588, "Termux Neon Purple"),
    ("color_cyan",        0x7F1408C7, 0x7F14058C, "Termux Midnight"),
    ("color_red",         0x7F1408CC, 0x7F140591, "Termux Sunset"),
    ("color_green",       0x7F1408C9, 0x7F14058E, "Termux Emerald"),
    ("color_deep_purple", 0x7F1408C8, 0x7F14058D, "Termux Sapphire"),
    ("color_blue",        0x7F1408C4, 0x7F140589, "Termux Ember"),
    ("color_blue_grey",   0x7F1408C5, 0x7F14058A, "Termux Nebula"),
    ("color_brown",       0x7F1408C6, 0x7F14058B, "Termux Graphite"),
    ("color_light_pink",  0x7F1408CA, 0x7F14058F, "Termux Crimson"),
    ("color_pink",        0x7F1408CB, 0x7F140590, "Termux Neon"),
    ("color_sand",        0x7F1408CD, 0x7F140592, "AMOLED Blue"),
    ("color_teal",        0x7F1408CE, 0x7F140593, "AMOLED Pink"),
]

DARK_THEMES_ARRAY = 0x7F03004A
NAME_OFFSET = 0x33B


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def dummy(id_):
    return f"APKTOOL_DUMMYVAL_0x{id_:x}"


# --------------------------------------------------------------- themes -----
def patch_array(root):
    path = os.path.join(root, "res", "values", "arrays.xml")
    text = read(path)
    items = "".join(
        f'\n        <item>@string/{dummy(asset_id)}</item>' for _slot, asset_id, _n, _name in SLOTS
    )
    new = f'<string-array name="{dummy(DARK_THEMES_ARRAY)}">{items}\n    </string-array>'
    text, n = re.subn(
        rf'<string-array name="{re.escape(dummy(DARK_THEMES_ARRAY))}">.*?</string-array>',
        lambda _m: new,
        text,
        flags=re.S,
    )
    if n != 1:
        raise SystemExit(f"string-array 0x{DARK_THEMES_ARRAY:x} not found in {path}")
    write(path, text)
    print(f"  picker array: {len(SLOTS)} tiles -> {path}")


def patch_names(root):
    path = os.path.join(root, "res", "values", "strings.xml")
    text = read(path)
    for slot, asset_id, name_id, name in SLOTS:
        assert name_id == asset_id - NAME_OFFSET, slot
        pattern = re.compile(rf'(<string name="{re.escape(dummy(name_id))}">)([^<]*)(</string>)')
        text, n = pattern.subn(lambda m, name=name: m.group(1) + name + m.group(3), text)
        if n != 1:
            raise SystemExit(f"name string 0x{name_id:x} ({slot}) not found in {path}")
    write(path, text)
    print(f"  display names: {len(SLOTS)} -> {path}")


# -------------------------------------------------------------- manifest ----
def patch_package(root, package):
    path = os.path.join(root, "AndroidManifest.xml")
    text = read(path)
    if f'package="{package}"' in text:
        print(f"  package already {package}")
        return
    text, n = re.subn(r'package="[^"]+"', f'package="{package}"', text, count=1)
    if n != 1:
        raise SystemExit("package attribute not found in AndroidManifest.xml")
    write(path, text)
    print(f"  package -> {package}")


def strip_splits(root):
    path = os.path.join(root, "AndroidManifest.xml")
    text = read(path)
    before = text
    text = re.sub(r'\s+android:requiredSplitTypes="[^"]*"', "", text)
    text = re.sub(r'\s+android:splitTypes="[^"]*"', "", text)
    if text == before:
        print("  split attributes already absent")
    else:
        write(path, text)
        print("  split attributes removed")


# ---------------------------------------------------------------- verify ----
def verify(root):
    ok = True
    arrays = read(os.path.join(root, "res", "values", "arrays.xml"))
    for _slot, asset_id, name_id, name in SLOTS:
        if dummy(asset_id) not in arrays:
            print(f"  MISSING in picker array: {dummy(asset_id)}")
            ok = False
        if not os.path.exists(os.path.join(root, "assets", "theme",
                                           f"theme_package_metadata_{_slot}.binarypb")):
            print(f"  MISSING theme asset: {_slot}")
            ok = False
    names = read(os.path.join(root, "res", "values", "strings.xml"))
    for _slot, _a, name_id, name in SLOTS:
        m = re.search(rf'<string name="{re.escape(dummy(name_id))}">([^<]*)</string>', names)
        if not m or m.group(1) != name:
            print(f"  MISMATCH name 0x{name_id:x}: {m.group(1) if m else None!r} != {name!r}")
            ok = False
    print("verify:", "OK" if ok else "FAILED")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", help="apktool-decoded project directory")
    ap.add_argument("--rename-package", metavar="PKG")
    ap.add_argument("--strip-splits", action="store_true")
    ap.add_argument("--no-themes", action="store_true", help="skip array/name rewrite")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()

    if not os.path.isdir(args.tree):
        ap.error(f"{args.tree} is not a directory")

    if args.verify:
        sys.exit(verify(args.tree))

    if args.rename_package:
        patch_package(args.tree, args.rename_package)
    if args.strip_splits:
        strip_splits(args.tree)
    if not args.no_themes:
        patch_array(args.tree)
        patch_names(args.tree)

    verify(args.tree)


if __name__ == "__main__":
    main()
