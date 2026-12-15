#!/usr/bin/env python3
"""Generate Gboard theme style sheets for every TermuxKeyboard theme.

Source of truth: https://github.com/amiitdev/TermuxKeyboard
  app/src/main/res/values/styles.xml  (KeyboardTheme.* -> kbd* attributes)

Twelve slots are available in Gboard's theme picker. The "Dark Themes" grid is
driven by string-array 0x7f03004a; each slot's *display name* is the string whose
resource id is exactly 0x33B below its asset-path string id.

Slot -> theme
  color_black        Termux Neon Purple   (KeyboardTheme.Amoled / app default)
  color_cyan         Termux Midnight
  color_red          Termux Sunset
  color_green        Termux Emerald
  color_deep_purple  Termux Sapphire
  color_blue         Termux Ember
  color_blue_grey    Termux Nebula
  color_brown        Termux Graphite
  color_light_pink   Termux Crimson
  color_pink         Termux Neon
  color_sand         AMOLED Blue          (classic neon extra)
  color_teal         AMOLED Pink          (classic neon extra)

Usage:
    python3 gen_themes.py [--out DIR]

The output directory must be the apktool tree's assets/theme/ folder.
"""

import argparse
import os
import struct

DEFAULT_OUT = "work/base-neon/assets/theme"


# ----------------------------------------------------------------- protobuf --
def varint(n):
    n &= 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def tag(field, wire):
    return varint((field << 3) | wire)


def ld(field, payload):
    return tag(field, 2) + varint(len(payload)) + payload


def s(field, text):
    return ld(field, text.encode())


def color_value(argb):
    """Value { uint32 argb = 1 } wrapped in Entry.value (field 2)."""
    inner = tag(1, 0) + varint(argb & 0xFFFFFFFF)
    return tag(2, 2) + varint(len(inner)) + inner


def float_value(val):
    """Value { double d = 10 } for the handful of elevation keys."""
    inner = tag(10, 1) + struct.pack("<d", val)
    return tag(2, 2) + varint(len(inner)) + inner


def sheet(entries):
    """StyleSheet { repeated Entry entries = 2 } / Entry { key = 1; value = 2 }."""
    out = bytearray()
    for key, val in entries:
        v = float_value(val) if isinstance(val, float) else color_value(val)
        out += ld(2, s(1, key) + v)
    return bytes(out)


def metadata(layers, name, border_layers):
    """ThemePackageMetadata { layers = 2; bordered = 3; name = 4 }."""
    out = bytearray()
    for layer in layers:
        out += s(2, layer)
    grp = tag(1, 0) + varint(1)
    for layer in border_layers:
        grp += s(2, layer)
    out += ld(3, grp) + s(4, name)
    return bytes(out)


# ------------------------------------------------------------------ helpers --
def blend(accent, pct):
    r = round(((accent >> 16) & 0xFF) * pct)
    g = round(((accent >> 8) & 0xFF) * pct)
    b = round((accent & 0xFF) * pct)
    return 0xFF000000 | (r << 16) | (g << 8) | b


def light(accent, pct):
    def ch(c):
        return round(c * pct + 255 * (1 - pct))

    return (
        0xFF000000
        | (ch((accent >> 16) & 0xFF) << 16)
        | (ch((accent >> 8) & 0xFF) << 8)
        | ch(accent & 0xFF)
    )


def luma(argb):
    r, g, b = (argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


# TermuxKeyboard styles.xml -> (slot, display name, panel, surface, key_start,
#   key_end, key_pressed, key_selected, border, accent, accent2, text,
#   text_secondary, glow)
TERMUX = [
    ("color_black", "Termux Neon Purple", 0xFF000000, 0xFF0B0B12, 0xFF22222E, 0xFF191923,
     0xFF2A1740, 0xFF3B2258, 0xFF303040, 0xFFA855F7, 0xFF8B5CF6, 0xFFFFFFFF, 0xFFA1A1AA, 0xFF7C3AED),
    ("color_cyan", "Termux Midnight", 0xFF050B14, 0xFF0A1622, 0xFF12283B, 0xFF0E1E2E,
     0xFF123C57, 0xFF155E75, 0xFF1E3A52, 0xFF22D3EE, 0xFF3B82F6, 0xFFF0F9FF, 0xFF93C5FD, 0xFF0EA5E9),
    ("color_red", "Termux Sunset", 0xFF12060B, 0xFF1B0A12, 0xFF331426, 0xFF26101D,
     0xFF5B1F3A, 0xFF7A2A4D, 0xFF4A2038, 0xFFFB7185, 0xFFF59E0B, 0xFFFFF1F2, 0xFFFDA4AF, 0xFFF43F5E),
    ("color_green", "Termux Emerald", 0xFF03120C, 0xFF071C14, 0xFF0E2A20, 0xFF0A2018,
     0xFF0F3D2E, 0xFF0F5138, 0xFF1B4333, 0xFF34D399, 0xFF10B981, 0xFFECFDF5, 0xFFA7F3D0, 0xFF059669),
    ("color_deep_purple", "Termux Sapphire", 0xFF060914, 0xFF0B1226, 0xFF16203A, 0xFF10182C,
     0xFF1E2A52, 0xFF26377A, 0xFF253459, 0xFF60A5FA, 0xFF3B82F6, 0xFFEFF6FF, 0xFFBFDBFE, 0xFF2563EB),
    ("color_blue", "Termux Ember", 0xFF120C06, 0xFF1C130B, 0xFF332213, 0xFF271A0E,
     0xFF4A2F14, 0xFF6B3F14, 0xFF4A3320, 0xFFFBBF24, 0xFFF59E0B, 0xFFFFFBEB, 0xFFFDE68A, 0xFFF59E0B),
    ("color_blue_grey", "Termux Nebula", 0xFF07030D, 0xFF0F0819, 0xFF231132, 0xFF180B24,
     0xFF371950, 0xFF4D2269, 0xFF3B1D4F, 0xFFE879F9, 0xFFA855F7, 0xFFFDF4FF, 0xFFE9B8F7, 0xFFC026D3),
    ("color_brown", "Termux Graphite", 0xFF07080A, 0xFF0E1013, 0xFF1E2126, 0xFF15171B,
     0xFF2A2E35, 0xFF383D46, 0xFF2C3037, 0xFF93A6BF, 0xFF64748B, 0xFFF8FAFC, 0xFF9AA6B5, 0xFF64748B),
    ("color_light_pink", "Termux Crimson", 0xFF0B0304, 0xFF150709, 0xFF291014, 0xFF1C0A0D,
     0xFF44161C, 0xFF5C1D25, 0xFF451A20, 0xFFF87171, 0xFFDC2626, 0xFFFEF2F2, 0xFFFCA5A5, 0xFFB91C1C),
    ("color_pink", "Termux Neon", 0xFF070902, 0xFF0D1105, 0xFF1B2410, 0xFF131A0B,
     0xFF2A3A12, 0xFF3A5016, 0xFF2C3A1A, 0xFFA3E635, 0xFF65A30D, 0xFFF7FEE7, 0xFFD9F99D, 0xFF65A30D),
]

# Extra neon themes kept from the first pass (flat AMOLED + one accent).
NEON = [
    ("color_sand", "AMOLED Blue", 0xFF00A8FF),
    ("color_teal", "AMOLED Pink", 0xFFFF2D9C),
]


def palette(panel, surface, key_start, key_end, key_pressed, key_selected, border,
            accent, accent2, text, text_secondary, glow):
    """Map one TermuxKeyboard style onto Gboard's style-sheet colour keys."""
    space_label = 0xFF000000 if luma(accent) > 0.6 else 0xFFFFFFFF
    return [
        ("default_keyboard_background_primary_color", panel),
        ("default_keyboard_background_secondary_color", surface),
        ("default_keyboard_background_header_color", panel),
        ("navbar_background", panel),
        ("default_generic_accent_color", accent),
        ("default_generic_accent_color_pressed", accent2),
        ("default_generic_accent_color_strong", light(accent, 0.6)),
        ("default_generic_accent_color_contrast", 0xFF000000),
        ("default_generic_accent_color_pressed_contrast", 0xFF000000),
        ("default_bordered_key_color", key_end),
        ("default_bordered_key_color_pressed", key_pressed),
        ("default_bordered_key_color_hovered", key_pressed),
        ("default_bordered_key_dark_color", accent2),
        ("default_bordered_key_dark_color_pressed", accent),
        ("default_bordered_key_dark_color_hovered", accent),
        ("default_bordered_key_dark_color_contrast", text),
        ("default_borderless_key_dark_color_contrast", text),
        ("gb_letter_key_color", key_end),
        ("default_pill_shaped_key_color", key_end),
        ("default_pill_shaped_key_color_pressed", key_pressed),
        ("default_pill_shaped_key_label_color", text),
        ("default_pill_shaped_key_label_color_pressed", text),
        ("default_action_key_background_color", accent2),
        ("default_action_key_background_color_hovered", accent),
        ("default_action_key_background_color_pressed", accent),
        ("default_action_key_background_color_contrast", text),
        ("default_function_key_color_active", accent),
        ("default_function_key_color_active_pressed", accent2),
        ("default_function_key_color_active_contrast", 0xFF000000),
        ("default_bordered_function_key_color_active", accent),
        ("default_transparent_key_color", 0x00000000),
        ("default_transparent_key_color_pressed", 0x26FFFFFF),
        ("default_borderless_space_bar_color", accent),
        ("default_borderless_space_bar_color_pressed", accent2),
        ("default_label_color", text),
        ("default_label_color_variant", text),
        ("color_label_secondary", text_secondary),
        ("color_label_dynamic", text_secondary),
        ("color_label_space_key", space_label),
        ("color_state_label_candidate", text),
        ("color_state_label_candidate_selected", accent),
        ("color_icon", text),
        ("color_icon_more_candidates_background", surface),
        ("color_keyboard_separator", border),
        ("color_candidate_separator", border),
        ("color_candidate_panel_separator", border),
        ("color_keyboard_top_separator", 0x00000000),
        ("color_composing_text_background", key_selected),
        ("color_generic_extension_background_activated", surface),
        ("color_bottom_indicator_active", accent),
        ("color_keyboard_editing_overlay", panel),
        ("default_popup_background_color", surface),
        ("default_popup_label_color", text),
        ("default_popup_label_color_pressed", 0xFF000000),
        ("default_popup_item_color_pressed", accent),
        ("color_state_popup_item_pressed", accent),
        ("default_chip_background_color", key_start),
        ("widget_chip_background_color", key_start),
        ("color_clipboard_item_background", key_start),
        ("featured_sticker_pack_background", key_start),
        ("color_expression_footer_background", panel),
        ("color_expression_content_accented", accent),
        ("default_color_expression_content_accented", accent),
        ("color_expression_corpus_selector_background_active", key_selected),
        ("color_expression_category_selector_background_cn", key_selected),
        ("color_expression_search_entry_background_cn", key_selected),
        ("color_jarvis_background_active", key_selected),
        ("access_point_item_background", surface),
        ("access_point_item_activated_background", key_selected),
        ("access_point_entry_menu_background", surface),
        ("access_point_entry_menu_activated_background", key_selected),
        ("access_point_confirm_customize_entry_background", surface),
        ("drag_handler_access_point_item_background", key_selected),
        ("access_point_customized_state_indicator_fill", accent),
        ("access_point_customized_state_indicator_stroke", accent),
        ("color_set_access_point_icon", text),
        ("color_set_access_point_icon_activated", 0xFF000000),
        ("bg_color_widget_popup_menu_wrapper", surface),
        ("color_widget_popup_menu_entry_selected", key_selected),
        ("bg_color_widget_popup_menu_entry_header_label", text_secondary),
        ("widget_item_background_selected", key_selected),
        ("widget_item_background_activate", key_start),
        ("access_points_panel_page_indicator_color", border),
        ("access_points_panel_page_indicator_enabled_color", accent),
        ("elevation_keyboard_clipboard_item", surface),
        ("inline_space_animation_color", accent),
        ("voice_text_color_generic_accent", accent),
        ("default_keytop_elevation", 0.0),
    ]


def write_theme(out_dir, stem, name, entries):
    sheet_name = f"style_sheet_{stem}.binarypb"
    border_name = f"style_sheet_{stem}_border.binarypb"
    with open(os.path.join(out_dir, sheet_name), "wb") as f:
        f.write(sheet(entries))
    # Empty border sheet = "no border layer", which is what flat AMOLED wants.
    with open(os.path.join(out_dir, border_name), "wb") as f:
        f.write(b"")
    with open(os.path.join(out_dir, f"theme_package_metadata_{stem}.binarypb"), "wb") as f:
        f.write(metadata(
            ["style_sheet_color_common.binarypb",
             "style_sheet_color_label_white.binarypb",
             "style_sheet_color_expression_dark.binarypb",
             "style_sheet_color_rules.binarypb",
             sheet_name],
            name,
            ["style_sheet_color_rules_border.binarypb", border_name],
        ))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=DEFAULT_OUT, help="apktool assets/theme directory")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    for row in TERMUX:
        slot, name = row[0], row[1]
        write_theme(args.out, slot, name, palette(*row[2:]))
        print(f"{slot:20s} {name:20s} accent #{row[9] & 0xFFFFFF:06X}")

    for slot, name, accent in NEON:
        args_ = (0xFF000000, 0xFF000000, blend(accent, 0.30), blend(accent, 0.22),
                 blend(accent, 0.36), blend(accent, 0.36), blend(accent, 0.20),
                 accent, blend(accent, 0.80), 0xFFFFFFFF, 0xA1A1AA, accent)
        write_theme(args.out, slot, name, palette(*args_))
        print(f"{slot:20s} {name:20s} accent #{accent & 0xFFFFFF:06X}")


if __name__ == "__main__":
    main()
