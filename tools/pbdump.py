#!/usr/bin/env python3
"""Dump Gboard `.binarypb` theme style sheets as human-readable colour tables.

Works on both file types in `assets/theme/`:

  * style_sheet_*.binarypb        StyleSheet{ repeated Entry entries = 2 }
                                  Entry{ string key = 1; Value value = 2 }
                                  Value{ uint32 argb = 1 | double d = 10 }
  * theme_package_metadata_*.pb   ThemePackageMetadata{ repeated string layers = 2;
                                  Bordered{...} bordered = 3; string name = 4 }

Usage:
    python3 pbdump.py assets/theme/style_sheet_color_black.binarypb
    python3 pbdump.py assets/theme/theme_package_metadata_color_black.binarypb --meta
"""

import argparse
import struct


def read_varint(buf, i):
    shift = 0
    val = 0
    while True:
        b = buf[i]
        i += 1
        val |= (b & 0x7F) << shift
        if not b & 0x80:
            return val, i
        shift += 7


def fields(buf):
    """Yield (field_number, wire_type, payload) for one protobuf message."""
    i = 0
    n = len(buf)
    while i < n:
        key, i = read_varint(buf, i)
        field, wire = key >> 3, key & 7
        if wire == 0:
            val, i = read_varint(buf, i)
            yield field, wire, val
        elif wire == 1:
            yield field, wire, buf[i:i + 8]
            i += 8
        elif wire == 2:
            ln, i = read_varint(buf, i)
            yield field, wire, buf[i:i + ln]
            i += ln
        elif wire == 5:
            yield field, wire, buf[i:i + 4]
            i += 4
        else:
            raise ValueError(f"unsupported wire type {wire} at byte {i}")


def parse_value(blob):
    for field, wire, payload in fields(blob):
        if field == 1 and wire == 0:
            return "color", payload & 0xFFFFFFFF
        if field == 10 and wire == 1:
            return "float", struct.unpack("<d", payload)[0]
    return "?", None


def dump_sheet(buf):
    rows = []
    for field, wire, payload in fields(buf):
        if field != 2 or wire != 2:
            continue
        key, kind, val = "", "?", None
        for f2, w2, p2 in fields(payload):
            if f2 == 1 and w2 == 2:
                key = p2.decode("utf-8", "replace")
            elif f2 == 2 and w2 == 2:
                kind, val = parse_value(p2)
        rows.append((key, kind, val))
    return rows


def dump_metadata(buf):
    layers, name, border = [], "", []
    for field, wire, payload in fields(buf):
        if field == 2 and wire == 2:
            layers.append(payload.decode("utf-8", "replace"))
        elif field == 4 and wire == 2:
            name = payload.decode("utf-8", "replace")
        elif field == 3 and wire == 2:
            for f2, w2, p2 in fields(payload):
                if f2 == 2 and w2 == 2:
                    border.append(p2.decode("utf-8", "replace"))
    return name, layers, border


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--meta", action="store_true", help="file is a theme package metadata")
    ap.add_argument("--hex", action="store_true", help="print ARGB as 0xAARRGGBB literals")
    args = ap.parse_args()

    with open(args.path, "rb") as f:
        buf = f.read()

    if args.meta:
        name, layers, border = dump_metadata(buf)
        print(f"name: {name}")
        print("layers:")
        for layer in layers:
            print(f"  {layer}")
        print("border layers:")
        for layer in border:
            print(f"  {layer}")
        return

    rows = dump_sheet(buf)
    print(f"{len(rows)} entries\n")
    for key, kind, val in rows:
        if kind == "color":
            print(f"0x{val:08X}  {key}" if args.hex else f"#{val:08X}  {key}")
        else:
            print(f"{val!s:>11}  {key}")


if __name__ == "__main__":
    main()
