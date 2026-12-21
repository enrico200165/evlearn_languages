#!/usr/bin/env python3
"""Aggiunge la colonna `category` (A-F, X) a data/core_5000_de.csv.

Ordine di precedenza: liste esplicite di categories_de.py, poi regole di default.
Uso: python3 build_core_5000_categories.py
"""
import csv
from collections import Counter
from pathlib import Path

from categories_de import LISTS

CSV = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data" / "core_5000_de.csv"
FUNCTION_POS = {"art", "conj", "prep", "pron", "part", "num", "aux", "interj", "adv"}
ORDER = "XABCDEF"  # in caso di più liste vince la prima: X poi A ... F


def assign(row):
    word = row["lemma"]
    for cat in ORDER:
        if word in LISTS.get(cat, ()):
            return cat
    if row["pos"] in FUNCTION_POS:
        return "A"
    rank = int(row["n"])
    if rank <= 1000:
        return "A" if row["pos"] in {"verb", "adj"} else "E"
    if "B1" in row["source"]:
        return "D"
    return "A" if row["pos"] == "verb" else "E"


def main():
    with CSV.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    fields = [c for c in rows[0] if c != "category"] + ["category"]
    for r in rows:
        r["category"] = assign(r)
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for label, part in (("1-3000", rows[:3000]), ("1-5000", rows)):
        c = Counter(r["category"] for r in part)
        print(label, {k: c[k] for k in "ABCDEFX"})


if __name__ == "__main__":
    main()
