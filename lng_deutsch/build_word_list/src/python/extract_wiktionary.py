#!/usr/bin/env python3
"""Estrae dal Wiktionary tedesco (kaikki.org) le voci delle parole di core_5000_de.csv.

Sorgente (gratuita, licenza CC BY-SA): https://kaikki.org/dewiktionary/Deutsch/kaikki.org-dictionary-Deutsch.jsonl
(circa 3,4 GB). Da scaricare una volta:  curl -O <url>

Uso:  python3 extract_wiktionary.py kaikki.org-dictionary-Deutsch.jsonl
Scrive data/wiktionary_core5000.jsonl con, per ogni voce trovata, solo i campi usati
da make_anki_notes_free.py. Una riga per voce: la stessa parola può averne più d'una
(parti del discorso diverse).
"""
import csv
import json
import re
import sys
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
HEAD = re.compile(r'^\{"word": "((?:[^"\\]|\\.)*)"')


def main(path):
    with (DATA / "core_5000_de.csv").open(encoding="utf-8", newline="") as f:
        lemmas = {r["lemma"] for r in csv.DictReader(f)}
    kept = 0
    with open(path, encoding="utf-8") as src, (DATA / "wiktionary_core5000.jsonl").open("w", encoding="utf-8") as out:
        for n, line in enumerate(src, 1):
            m = HEAD.match(line)
            if not m or json.loads('"' + m.group(1) + '"') not in lemmas:
                continue
            d = json.loads(line)
            if d.get("lang_code") != "de":
                continue
            rec = {
                "word": d["word"], "pos": d.get("pos"), "tags": d.get("tags", []),
                "forms": [{"form": x.get("form"), "tags": x.get("tags", []), "article": x.get("article")}
                          for x in d.get("forms", [])],
                "it": [t["word"] for t in d.get("translations", []) if t.get("lang_code") == "it"],
                "synonyms": [s["word"] for s in d.get("synonyms", [])][:5],
                "senses": [{"glosses": s.get("glosses", []), "tags": s.get("tags", []) + s.get("raw_tags", []),
                            "examples": [e.get("text") for e in s.get("examples", []) if e.get("text")]}
                           for s in d.get("senses", [])],
            }
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            kept += 1
            if kept % 1000 == 0:
                print(f"{kept} voci (riga {n})", flush=True)
    print("voci scritte:", kept)


if __name__ == "__main__":
    main(sys.argv[1])
