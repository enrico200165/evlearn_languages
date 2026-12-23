#!/usr/bin/env python3
"""Costruisce data/tatoeba_ru_it.tsv: frasi russe con traduzione italiana da Tatoeba.

Sorgente gratuita (CC BY 2.0 FR): https://tatoeba.org/it/downloads
File da scaricare in una cartella (passata come argomento):
  https://downloads.tatoeba.org/exports/per_language/rus/rus_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/ita/ita_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/links.tar.bz2

Coppie "direct" (russo collegato a italiano) e "pivot" (collegati alla stessa frase inglese).
Il russo è flessivo: ogni parola di ogni frase è ricondotta alla forma di dizionario con
pymorphy3 (pip install pymorphy3). Per contenere il file si tengono, per ogni parola della
lista, al massimo 12 frasi (prima le dirette, poi quelle di lunghezza vicina a 30 caratteri).

Colonne del TSV: chiave (lemma|pos della lista), tipo, russo, italiano.
"""
import bz2
import csv
import heapq
import re
import sys
import tarfile
from functools import lru_cache
from pathlib import Path

import pymorphy3

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
TOKEN = re.compile(r"[а-яё]+(?:-[а-яё]+)*", re.I)
KEEP = 12
# gruppo grammaticale di pymorphy -> gruppo confrontato con la parte del discorso della lista
GROUPS = {"NOUN": "noun", "VERB": "verb", "INFN": "verb", "PRTF": "verb", "PRTS": "verb", "GRND": "verb",
          "ADJF": "adj", "ADJS": "adj", "COMP": "adj"}


def yo(text):
    return text.replace("ё", "е")


def load(folder, lang):
    sentences = {}
    with bz2.open(folder / f"{lang}_sentences.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            i, _, text = line.rstrip("\n").split("\t")
            sentences[int(i)] = text
    return sentences


def main(folder):
    folder = Path(folder)
    with (DATA / "core_5000_ru.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    by_word = {}
    for r in rows:
        by_word.setdefault(yo(r["term"]), []).append(r)
    rus, ita, eng = (load(folder, x) for x in ("rus", "ita", "eng"))
    direct, r_en, en_it = {}, {}, {}
    with tarfile.open(folder / "links.tar.bz2", "r:bz2") as tf:
        for line in tf.extractfile(tf.getmembers()[0]):
            a, b = map(int, line.split())
            if a in rus:
                if b in ita:
                    direct.setdefault(a, b)
                elif b in eng:
                    r_en.setdefault(a, []).append(b)
            elif a in eng and b in ita:
                en_it.setdefault(a, b)
    pairs = [("direct", a, ita[b]) for a, b in direct.items()]
    for a, ens in r_en.items():
        if a not in direct:
            e = next((e for e in ens if e in en_it), None)
            if e is not None:
                pairs.append(("pivot", a, ita[en_it[e]]))
    print("coppie dirette:", len(direct), "tramite inglese:", len(pairs) - len(direct), flush=True)

    morph = pymorphy3.MorphAnalyzer()

    @lru_cache(maxsize=None)
    def analyse(token):
        p = morph.parse(token)[0]
        return yo(p.normal_form), GROUPS.get(p.tag.POS, "other")

    best = {}  # chiave -> heap dei migliori (il peggiore in cima)
    for i, (kind, a, it) in enumerate(pairs):
        text = rus[a]
        if not 8 <= len(text) <= 70:
            continue
        rank = (-(kind == "pivot"), -abs(len(text) - 30), -i)
        found = set()
        for token in TOKEN.findall(text.lower()):
            lemma, group = analyse(token)
            for word in {lemma, yo(token)}:
                for r in by_word.get(word, []):
                    pos = r["pos"]
                    if pos in ("noun", "verb", "adj"):
                        ok = word == lemma and group == pos
                    else:
                        ok = group == "other" or len(by_word[word]) == 1
                    if ok:
                        found.add(f"{r['term']}|{pos}")
        for key in found:
            heap = best.setdefault(key, [])
            item = (rank, kind, text, it)
            if len(heap) < KEEP:
                heapq.heappush(heap, item)
            elif item > heap[0]:
                heapq.heapreplace(heap, item)
    with (DATA / "tatoeba_ru_it.tsv").open("w", encoding="utf-8") as out:
        for r in rows:
            for _, kind, text, it in sorted(best.get(f"{r['term']}|{r['pos']}", []), reverse=True):
                out.write(f"{r['term']}|{r['pos']}\t{kind}\t{text}\t{it}\n")
    print("parole con almeno una frase:", len(best), "su", len(rows))


if __name__ == "__main__":
    main(sys.argv[1])
