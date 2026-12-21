#!/usr/bin/env python3
"""Costruisce data/tatoeba_ja_it.tsv: frasi giapponesi con traduzione italiana da Tatoeba.

Sorgente gratuita (CC BY 2.0 FR): https://tatoeba.org/it/downloads
File da scaricare in una cartella (passata come argomento):
  https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/ita/ita_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2
  https://downloads.tatoeba.org/exports/links.tar.bz2
  https://downloads.tatoeba.org/exports/jpn_indices.tar.bz2

Le coppie sono di due tipi, come per il tedesco: "direct" (giapponese collegato direttamente a
italiano) e "pivot" (giapponese e italiano collegati alla stessa frase inglese).

jpn_indices.csv di Tatoeba segmenta ogni frase giapponese in parole di dizionario, nel formato
  forma_di_dizionario(lettura)[senso]{forma_nella_frase}
per esempio "直ぐに{すぐに} 戻る{戻ります}" o "為る(する){する}". Se ne ricavano le parole di ogni
frase, che servono a trovare gli esempi di una parola senza un analizzatore morfologico.

Colonne del TSV: tipo, giapponese, italiano, parole (forma_di_dizionario o forma(lettura),
separate da spazio). Richiede circa un minuto.
"""
import bz2
import re
import sys
import tarfile
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
TOKEN = re.compile(r"^([^(\[{]+)(?:\(([^)]*)\))?(?:\[\d+\])?(?:\{[^}]*\})?$")


def load(folder, lang):
    sentences = {}
    with bz2.open(folder / f"{lang}_sentences.tsv.bz2", "rt", encoding="utf-8") as f:
        for line in f:
            i, _, text = line.rstrip("\n").split("\t")
            sentences[int(i)] = text
    return sentences


def words_of(tokens):
    out = []
    for tok in tokens.split():
        m = TOKEN.match(tok)
        if m:
            out.append(m.group(1) + (f"({m.group(2)})" if m.group(2) else ""))
    return out


def main(folder):
    folder = Path(folder)
    jpn, ita, eng = (load(folder, x) for x in ("jpn", "ita", "eng"))
    indices = {}
    with tarfile.open(folder / "jpn_indices.tar.bz2", "r:bz2") as tf:
        for line in tf.extractfile(tf.getmembers()[0]):
            sid, _, tokens = line.decode("utf-8").rstrip("\n").split("\t", 2)
            indices[int(sid)] = words_of(tokens)
    direct, j_en, en_it = {}, {}, {}
    with tarfile.open(folder / "links.tar.bz2", "r:bz2") as tf:
        for line in tf.extractfile(tf.getmembers()[0]):
            a, b = map(int, line.split())
            if a in jpn:
                if b in ita:
                    direct.setdefault(a, b)
                elif b in eng:
                    j_en.setdefault(a, []).append(b)
            elif a in eng and b in ita:
                en_it.setdefault(a, b)
    rows = [("direct", a, ita[b]) for a, b in direct.items()]
    for a, ens in j_en.items():
        if a in direct:
            continue
        for e in ens:
            if e in en_it:
                rows.append(("pivot", a, ita[en_it[e]]))
                break
    kept = 0
    with (DATA / "tatoeba_ja_it.tsv").open("w", encoding="utf-8") as out:
        for kind, a, it in rows:
            if a in indices and 4 <= len(jpn[a]) <= 45:
                out.write(f"{kind}\t{jpn[a]}\t{it}\t{' '.join(indices[a])}\n")
                kept += 1
    print("coppie dirette:", len(direct), "tramite inglese:", len(rows) - len(direct), "scritte:", kept)


if __name__ == "__main__":
    main(sys.argv[1])
