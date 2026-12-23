#!/usr/bin/env python3
"""Lista Core 5000 russa: le parole più frequenti del Corpus Nazionale Russo, unite al Wiktionary.

Fonti (gratuite):
  - O. N. Ljaševskaja, S. A. Šarov, dizionario di frequenza del russo contemporaneo (2009),
    file freqrnc2011.csv dentro http://dict.ruslang.ru/Freq2011.zip
  - Wiktionary inglese, parole russe, estratto di wiktextract (CC BY-SA):
    https://kaikki.org/dictionary/Russian/kaikki.org-dictionary-Russian.jsonl   (circa 950 MB)

Uso:  python3 build_core_5000_ru.py freqrnc2011.csv kaikki.org-dictionary-Russian.jsonl

Scrive in lng_russian/data/:
  core_5000_ru.csv          n, lemma, term, stressed, pos, english, ipm, level, source, category
  wiktionary_core5000_ru.jsonl   per ogni parola: sensi e forme (accento, declinazione, coniugazione)

Regole di selezione:
  - una voce per coppia (lemma, parte del discorso);
  - esclusi nomi propri, sigle e parole senza una voce del Wiktionary con un significato proprio;
  - particelle, interiezioni e simili: escluse se molto più rare dell'uso principale dello stesso lemma;
  - il livello è la posizione: Core-1000 per le prime 1000, e così via.
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from categories_ru import category_for  # noqa: E402

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
TOTAL = 5000
# parte del discorso del dizionario di frequenza -> parti del discorso del Wiktionary, in ordine
POS_MAP = {"s": ("noun",), "a": ("adj",), "v": ("verb",), "adv": ("adv",), "advpro": ("adv", "pron"),
           "anum": ("adj", "num"), "apro": ("det", "pron", "adj"), "num": ("num", "noun"), "pr": ("prep",),
           "conj": ("conj",), "part": ("particle", "adv"), "intj": ("intj",), "spro": ("pron", "det")}
WORD = re.compile(r"^[а-яё][а-яё\- ]*$")
SKIP_TAGS = {"form-of", "alt-of", "obsolete", "archaic", "dated", "dialectal", "historical", "misspelling"}


def yo(text):
    return text.replace("ё", "е")


def read_freq(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["PoS"] in POS_MAP and WORD.match(r["Lemma"]):
                rows.append((r["Lemma"], r["PoS"], float(r["Freq(ipm)"])))
    top = {}
    for lemma, _, ipm in rows:
        top[lemma] = max(top.get(lemma, 0), ipm)
    rows = [r for r in rows if not (r[1] in ("part", "intj", "advpro") and r[2] < 0.1 * top[r[0]])]
    return sorted(rows, key=lambda r: (-r[2], r[0], r[1]))


def compact(entry):
    """Riduce la voce ai campi usati dagli script successivi."""
    senses = []
    for s in entry.get("senses", []):
        tags = set(s.get("tags", []))
        gloss = (s.get("raw_glosses") or s.get("glosses") or [None])[-1]
        if not gloss or tags & SKIP_TAGS or s.get("form_of") or s.get("alt_of"):
            continue
        senses.append({"gloss": gloss, "tags": sorted(tags), "topics": s.get("topics", [])})
    forms, tables = [], 0
    for f in entry.get("forms", []):
        tags = f.get("tags", [])
        if "inflection-template" in tags:
            tables += 1
        if tables > 1 and "dated" in tags:  # tabella nella grafia anteriore al 1918
            continue
        if "romanization" not in tags and "dated" not in tags and f.get("form"):
            forms.append([f["form"], tags])
    head = (entry.get("head_templates") or [{}])[0]
    return {"word": entry["word"], "pos": entry["pos"], "senses": senses, "forms": forms,
            "head": head.get("expansion", "")}


def read_wiktionary(path, wanted):
    """(parola con е al posto di ё, pos) -> voci."""
    index = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            d = json.loads(line)
            key = (yo(d.get("word", "")), d.get("pos"))
            if key[0] in wanted:
                entry = compact(d)
                if entry["senses"]:
                    index.setdefault(key, []).append(entry)
    return index


def pick(lemma, pos, index):
    for kpos in POS_MAP[pos]:
        cands = index.get((yo(lemma), kpos), [])
        if not cands:
            continue
        exact = [e for e in cands if e["word"] == lemma] or cands
        first = exact[0]
        richest = max(exact, key=lambda e: len(e["senses"]))
        return richest if len(richest["senses"]) > 2 * len(first["senses"]) else first
    return None


def stressed_of(entry):
    for form, tags in entry["forms"]:
        if "canonical" in tags:
            return form
    head = entry["head"].split(" • ")[0]
    return head if yo(head.replace("\u0301", "")) == yo(entry["word"]) else entry["word"]


def english_of(entry):
    return "; ".join(s["gloss"] for s in entry["senses"][:3])


def main(freq_path, wiki_path):
    freq = read_freq(freq_path)
    index = read_wiktionary(wiki_path, {yo(r[0]) for r in freq[: TOTAL * 3]})
    out, seen, used = [], set(), []
    for lemma, pos, ipm in freq:
        entry = pick(lemma, pos, index)
        if entry is None:
            continue
        key = (entry["word"], entry["pos"])
        if key in seen:
            continue
        seen.add(key)
        n = len(out) + 1
        kpos = "part" if entry["pos"] == "particle" else entry["pos"]
        topics = entry["senses"][0]["topics"]
        out.append([n, lemma, entry["word"], stressed_of(entry), kpos, english_of(entry), ipm,
                    f"Core-{(n - 1) // 1000 + 1}000", "rnc+wiktionary", category_for(entry["word"], kpos, topics, n)])
        used.append(entry)
        if n == TOTAL:
            break
    with (DATA / "core_5000_ru.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "lemma", "term", "stressed", "pos", "english", "ipm", "level", "source", "category"])
        w.writerows(out)
    with (DATA / "wiktionary_core5000_ru.jsonl").open("w", encoding="utf-8") as f:
        for e in used:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    print(f"{len(out)} parole")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
