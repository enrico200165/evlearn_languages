#!/usr/bin/env python3
"""Traduzioni giapponese -> italiano dalle tabelle di traduzione del Wiktionary inglese.

JMdict non ha glosse italiane. Il Wiktionary inglese però elenca, per ogni significato di
una parola inglese, le traduzioni in molte lingue: sotto lo stesso significato compaiono
sia giapponese sia italiano (per esempio "dictionary": 辞書 / dizionario). Le due traduzioni
sono quindi collegate tramite l'inglese ("pivot"), significato per significato.

Sorgente (CC BY-SA, estratto da wiktextract):
  https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl   (circa 3,4 GB)

Uso:  python3 extract_wiktionary_ja_it.py kaikki.org-dictionary-English.jsonl

Scrive lng_japanese/data/wiktionary_ja_it.jsonl: una riga per (parola giapponese, voce inglese,
significato) con le traduzioni italiane nell'ordine del Wiktionary. Sono tenute solo le parole
giapponesi che compaiono in core_5000_ja.csv (lemma, termine o lettura).
"""
import csv
import json
import sys
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"


def main(path):
    with (DATA / "core_5000_ja.csv").open(encoding="utf-8", newline="") as f:
        wanted = set()
        for r in csv.DictReader(f):
            wanted.update((r["lemma"], r["term"], r["reading"]))
    kept = lines = 0
    with open(path, "rb") as src, (DATA / "wiktionary_ja_it.jsonl").open("w", encoding="utf-8") as out:
        for line in src:
            lines += 1
            if b'"lang_code": "ja"' not in line or b'"lang_code": "it"' not in line:
                continue
            d = json.loads(line)
            by_sense = {}
            for t in d.get("translations", []):
                code = t.get("lang_code")
                if code in ("ja", "it") and t.get("word"):
                    slot = by_sense.setdefault(t.get("sense", ""), {"ja": [], "it": []})
                    slot[code].append(t["word"])
            for sense, slot in by_sense.items():
                if not slot["it"]:
                    continue
                for ja in dict.fromkeys(slot["ja"]):
                    if ja in wanted:
                        out.write(json.dumps({"ja": ja, "en": d["word"], "pos": d.get("pos"), "sense": sense,
                                              "it": list(dict.fromkeys(slot["it"]))}, ensure_ascii=False) + "\n")
                        kept += 1
    print(f"{lines} voci lette, {kept} coppie giapponese-italiano scritte")


if __name__ == "__main__":
    main(sys.argv[1])
