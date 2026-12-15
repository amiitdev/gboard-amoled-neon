#!/usr/bin/env python3
"""Apply the three smali patches that turn a stock Gboard into this AMOLED build.

Run it on an apktool-decoded tree (``apktool d -f base.apk -o work/stock``):

    python3 patch_smali.py work/stock
    python3 patch_smali.py work/stock --mic-fix      # optional Termux voice-typing fix
    python3 patch_smali.py --selftest                # verify the matchers

Every patch is idempotent: running it twice is a no-op, and a patch that cannot
find its anchor aborts with a non-zero exit code instead of silently doing
nothing.

Patch 1 — theme default
    ``rrp.a(Context,Z)`` (smali/) and ``kih.e(Context,Lrrp;)`` (smali_classes2/)
    read the selected theme with an empty-string default, which makes Gboard fall
    back to "dynamic / system" colours. Point the default at the AMOLED slot.

Patch 2 — remove the forced-theme whitelist
    A five-entry whitelist left over from debugging forced any other slot back to
    ``color_black``, so every theme except the original five "reverted" as soon as
    the keyboard reloaded. Delete it.

Patch 3 (--mic-fix) — Termux voice typing
    Termux reports ``EditorInfo.inputType == TYPE_NULL (0)``, which makes Gboard
    disable voice typing entirely. Rewrite it to
    ``TYPE_CLASS_TEXT | TYPE_TEXT_FLAG_NO_SUGGESTIONS`` (0x00080001).
"""

import argparse
import os
import re
import sys

AMOLED_DEFAULT = "assets:theme_package_metadata_color_black.binarypb"
THEME_PREF_ID = "0x7f1409ff"
TERMUX_INPUT_TYPE = "0x00080001"


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def find_file(root, name):
    """Locate ``name`` anywhere in an apktool smali tree."""
    for base, _dirs, files in os.walk(root):
        if name in files:
            return os.path.join(base, name)
    return None


# --------------------------------------------------------------- patch 1 ----
_PREF_CALL = re.compile(
    r"const v(?P<id>\d+), " + re.escape(THEME_PREF_ID) + r"\s*"
    r"(?P<between>(?:\.line \d+\s*)*)"
    r"const-string v(?P<reg>\d+), \"(?P<value>[^\"]*)\""
)


def patch_theme_default(text):
    matches = list(_PREF_CALL.finditer(text))
    if not matches:
        raise SystemExit("patch 1: theme preference read not found "
                         f"(looked for const {THEME_PREF_ID})")
    if all(m.group("value") == AMOLED_DEFAULT for m in matches):
        return text, 0
    changed = 0
    for m in reversed(matches):
        if m.group("value") == AMOLED_DEFAULT:
            continue
        start, end = m.span("value")
        text = text[:start] + AMOLED_DEFAULT + text[end:]
        changed += 1
    return text, changed


# --------------------------------------------------------------- patch 2 ----
_WHITELIST = re.compile(
    r"\n(?P<indent> *)invoke-virtual \{v\d+, v0\}, Ljava/lang/String;->equals"
    r"\(Ljava/lang/Object;\)Z.*?\n *:cond_custom_ok\n",
    re.S,
)


def patch_whitelist(text):
    if ":cond_custom_ok" not in text:
        return text, 0
    new, n = _WHITELIST.subn("\n", text)
    if n == 0:
        raise SystemExit("patch 2: whitelist block found but body did not match")
    return new, n


# --------------------------------------------------------------- patch 3 ----
_ON_START_INPUT = re.compile(
    r"(?P<sig>\.method public onStartInput\(Landroid/view/inputmethod/EditorInfo;Z\)V\s*\n"
    r"(?:[^\n]*\n)*?\s*\.locals (?P<locals>\d+)[^\n]*\n)"
)


def patch_mic_fix(text):
    if TERMUX_INPUT_TYPE in text:
        return text, 0
    m = _ON_START_INPUT.search(text)
    if not m:
        raise SystemExit("patch 3: onStartInput(EditorInfo,Z) not found")
    if int(m.group("locals")) < 1:
        raise SystemExit("patch 3: onStartInput has no spare register")
    insert = (
        "\n"
        "    # --- AMOLED mod: Termux sends TYPE_NULL, which disables voice typing.\n"
        f"    iget v0, p1, Landroid/view/inputmethod/EditorInfo;->inputType:I\n"
        "    if-nez v0, :amoled_mic_ok\n"
        f"    const v0, {TERMUX_INPUT_TYPE}\n"
        "    iput v0, p1, Landroid/view/inputmethod/EditorInfo;->inputType:I\n"
        "    :amoled_mic_ok\n"
    )
    end = m.end("locals")
    return text[:end] + insert + text[end:], 1


# ------------------------------------------------------------------ main ----
def apply_file(path, patcher, label):
    text = read(path)
    new, changed = patcher(text)
    if changed:
        write(path, new)
        print(f"  {label}: {changed} change(s) -> {path}")
    else:
        print(f"  {label}: already patched -> {path}")
    return changed


def selftest():
    fixture = (
        ".method public static a(Landroid/content/Context;Z)Lrrp;\n"
        "    .locals 4\n\n"
        "    .line 47\n"
        "    const v1, 0x7f1409ff\n\n"
        "    .line 51\n"
        '    const-string v3, ""\n\n'
        "    invoke-virtual {v0, v1, v3}, Lcgm;->o(ILjava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        '    invoke-virtual {v3, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z\n\n'
        "    move-result v1\n\n"
        "    if-nez v1, :cond_custom_ok\n\n"
        '    const-string v1, "assets:theme_package_metadata_color_cyan.binarypb"\n\n'
        "    :cond_custom_ok\n"
        "    new-instance v2, Lrrp;\n"
        ".end method\n"
    )
    out, n1 = patch_theme_default(fixture)
    assert n1 == 1 and AMOLED_DEFAULT in out, n1
    out, n2 = patch_whitelist(out)
    assert n2 == 1 and "cond_custom_ok" not in out and "color_cyan" not in out, n2
    out2, n3 = patch_theme_default(out)
    assert n3 == 0 and out2 == out, "patch 1 is not idempotent"

    mic = (
        ".method public onStartInput(Landroid/view/inputmethod/EditorInfo;Z)V\n"
        "    .locals 3\n"
        "    return-void\n"
        ".end method\n"
    )
    out3, n4 = patch_mic_fix(mic)
    assert n4 == 1 and TERMUX_INPUT_TYPE in out3, n4
    assert patch_mic_fix(out3)[1] == 0, "patch 3 is not idempotent"

    print("selftest OK: patches 1-3 match, apply and are idempotent")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tree", nargs="?", help="apktool-decoded project directory")
    ap.add_argument("--mic-fix", action="store_true", help="also patch the Termux mic bug")
    ap.add_argument("--selftest", action="store_true", help="run the matcher self-test")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return
    if not args.tree or not os.path.isdir(args.tree):
        ap.error("tree must be an apktool-decoded directory")

    total = 0
    for smali_file, flags in (("rrp.smali", False), ("kih.smali", False)):
        path = find_file(args.tree, smali_file)
        if not path:
            raise SystemExit(f"{smali_file} not found under {args.tree}")
        total += apply_file(path, patch_theme_default, "patch 1 theme default")
        total += apply_file(path, patch_whitelist, "patch 2 whitelist")

    if args.mic_fix:
        path = find_file(args.tree, "pki.smali")
        if not path:
            raise SystemExit(f"pki.smali not found under {args.tree}")
        total += apply_file(path, patch_mic_fix, "patch 3 termux mic")

    print(f"\n{total} change(s) applied. Reassemble with apktool b <tree>.")
    if total == 0:
        sys.exit(0)


if __name__ == "__main__":
    main()
