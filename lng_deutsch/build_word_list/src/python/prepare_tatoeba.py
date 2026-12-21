#!/usr/bin/env python3
"""Costruisce data/tatoeba_de_it.tsv: frasi tedesche con traduzione italiana da Tatoeba.

Sorgente gratuita (CC BY 2.0 FR): https://tatoeba.org/it/downloads
File da scaricare in una cartella (passata come argomento):
  https://downloads.tatoeba.org/exports/per_language/deu/deu_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/ita/ita_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/links.tar.bz2

Le coppie sono di due tipi: "direct" (tedesco collegato direttamente a italiano) e
"pivot" (tedesco e italiano collegati alla stessa frase inglese). Le dirette hanno la
precedenza. Colonne del TSV: tipo, tedesco, italiano.
Richiede circa un minuto.
"""
import bz2
import sys
import tarfile
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"


def load(folder, lang):
    sentences = {}
    with bz2.open(folder / f"{lang}_sentences.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            i, _, text = line.rstrip("\n").split("\t")
            sentences[int(i)] = text
    return sentences


def main(folder):
    folder = Path(folder)
    deu, ita, eng = (load(folder, x) for x in ("deu", "ita", "eng"))
    direct, de_en, en_it = {}, {}, {}
    with tarfile.open(folder / "links.tar.bz2", "r:bz2") as tf:
        for line in tf.extractfile(tf.getmembers()[0]):
            a, b = map(int, line.split())
            if a in deu:
                if b in ita:
                    direct.setdefault(a, b)
                elif b in eng:
                    de_en.setdefault(a, []).append(b)
            elif a in eng and b in ita:
                en_it.setdefault(a, b)
    rows = [("direct", deu[a], ita[b]) for a, b in direct.items()]
    for a, ens in de_en.items():
        if a in direct:
            continue
        for e in ens:
            if e in en_it:
                rows.append(("pivot", deu[a], ita[en_it[e]]))
                break
    with (DATA / "tatoeba_de_it.tsv").open("w", encoding="utf-8") as out:
        out.writelines(f"{k}\t{d}\t{i}\n" for k, d, i in rows)
    print("coppie dirette:", len(direct), "tramite inglese:", len(rows) - len(direct))


if __name__ == "__main__":
    main(sys.argv[1])
