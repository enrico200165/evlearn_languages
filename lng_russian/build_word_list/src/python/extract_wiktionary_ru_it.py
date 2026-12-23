#!/usr/bin/env python3
"""Traduzioni russo -> italiano dalle tabelle di traduzione del Wiktionary inglese.

Sotto uno stesso significato di una parola inglese compaiono sia la traduzione russa sia
quella italiana: le due si collegano tramite l'inglese ("pivot").

Sorgente (CC BY-SA): https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl

Uso:  python3 extract_wiktionary_ru_it.py kaikki.org-dictionary-English.jsonl

Scrive lng_russian/data/wiktionary_ru_it.jsonl, solo per le parole di core_5000_ru.csv.
"""
import csv
import json
import sys
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"


def plain(word):
    return word.replace("\u0301", "").replace("ё", "е")


def main(path):
    with (DATA / "core_5000_ru.csv").open(encoding="utf-8", newline="") as f:
        wanted = {plain(r["term"]) for r in csv.DictReader(f)}
    kept = lines = 0
    with open(path, "rb") as src, (DATA / "wiktionary_ru_it.jsonl").open("w", encoding="utf-8") as out:
        for line in src:
            lines += 1
            if b'"lang_code": "ru"' not in line or b'"lang_code": "it"' not in line:
                continue
            d = json.loads(line)
            by_sense = {}
            tables = list(d.get("translations", []))
            for s in d.get("senses", []):
                tables += s.get("translations", [])
            for t in tables:
                code = t.get("lang_code")
                if code in ("ru", "it") and t.get("word"):
                    slot = by_sense.setdefault(t.get("sense", ""), {"ru": [], "it": []})
                    slot[code].append(t["word"])
            for sense, slot in by_sense.items():
                if not slot["it"]:
                    continue
                for ru in dict.fromkeys(plain(w) for w in slot["ru"]):
                    if ru in wanted:
                        out.write(json.dumps({"ru": ru, "en": d["word"], "pos": d.get("pos"), "sense": sense,
                                              "it": list(dict.fromkeys(slot["it"]))}, ensure_ascii=False) + "\n")
                        kept += 1
    print(f"{lines} voci lette, {kept} coppie russo-italiano scritte")


if __name__ == "__main__":
    main(sys.argv[1])
