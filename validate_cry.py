#!/usr/bin/env python3
"""Validate cry_entries.json against cry_map.json and report field changes.

Run on every CRY refresh, before the build uses the book.

    python3 validate_cry.py cry_entries.json cry_map.json [previous_entries.json]

Exit code 1 if any mapped code fails to resolve.
"""
import json
import sys

WATCH = ["rpm", "eff", "sale", "disc", "width", "widths", "reed", "reedcm", "hrs"]


def load(p):
    with open(p) as f:
        return json.load(f)


def index(book):
    return {s["qual"]: s for s in book["specs"]}


def resolve(entries, cmap):
    idx = index(entries)
    missing = []
    for row in cmap["unit2"]:
        if row["cry"] not in idx:
            missing.append((row["code"], row["cry"]))
    return missing


def construction_sig(spec):
    """Everything that feeds kg/day and realisation."""
    sig = {k: spec.get(k) for k in WATCH}
    sig["warp"] = [(w.get("ql"), w.get("den"), w.get("en"), w.get("wa"), w.get("pr"))
                   for w in spec.get("warp", [])]
    sig["weft"] = [(w.get("ql"), w.get("den"), w.get("pk"), w.get("wa"), w.get("pr"))
                   for w in spec.get("weft", [])]
    return sig


def diff(old, new, cmap):
    """Report changes on entries we actually map to."""
    used = {r["cry"] for r in cmap["unit2"]}
    o, n = index(old), index(new)
    out = []
    for name in sorted(used):
        if name not in o and name in n:
            out.append((name, "ENTRY", "-", "added"))
            continue
        if name in o and name not in n:
            out.append((name, "ENTRY", "present", "REMOVED"))
            continue
        if name not in o:
            continue
        so, sn = construction_sig(o[name]), construction_sig(n[name])
        for k in so:
            if so[k] != sn[k]:
                out.append((name, k, so[k], sn[k]))
    return out


def main():
    entries = load(sys.argv[1])
    cmap = load(sys.argv[2])

    missing = resolve(entries, cmap)
    print(f"entries: {len(entries['specs'])}  yarns: {len(entries['yarns'])}  "
          f"mapped codes: {len(cmap['unit2'])}")

    if missing:
        print("\nUNRESOLVED - build should stop:")
        for code, cry in missing:
            print(f"  {code}  ->  {cry!r} not found in book")
    else:
        print("all mapped codes resolve")

    for row in cmap["unit2"]:
        if row.get("flag"):
            print(f"\nFLAGGED: {row['code']} [{row['flag']}] {row['note']}")

    if len(sys.argv) > 3:
        changes = diff(load(sys.argv[3]), entries, cmap)
        print(f"\nCRY CHANGES since previous issue: {len(changes)}")
        for name, field, old, new in changes:
            print(f"  {name} | {field}: {old} -> {new}")

    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
