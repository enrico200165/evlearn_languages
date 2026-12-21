#!/usr/bin/env python3
"""Traduce in italiano le glosse inglesi di JMdict con un modello locale gratuito.

JMdict non ha glosse italiane e il Wiktionary inglese ne copre solo una parte (vedi
extract_wiktionary_ja_it.py). Per le parole rimaste senza traduzione italiana si traducono
le glosse inglesi con Helsinki-NLP/opus-mt-tc-big-en-it (licenza CC BY 4.0), un modello di
traduzione automatica da circa 230 milioni di parametri, eseguito su CPU. I pesi sono in
formato safetensors (nessun codice eseguito al caricamento).

Dipendenze:  pip install torch transformers sentencepiece   (torch per sola CPU basta)
Uso:  python3 translate_glosses_ja.py [--limit N]

Legge data/core_5000_ja.csv e data/jmdict_core5000_ja.jsonl; scrive data/glosses_en_it.jsonl
({"en": glossa inglese, "it": traduzione}). Riprendibile: le glosse già tradotte non si rifanno.

La traduzione è automatica e fuori contesto: una glossa breve come "bank" può essere resa con
il senso sbagliato. Le note che la usano ricevono il tag tr_mt.
"""
import argparse
import csv
import json
import re
import time
from pathlib import Path

from free_content_ja import glosses_for

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
MODEL = "Helsinki-NLP/opus-mt-tc-big-en-it"
LEAD = re.compile(r"^(per|da|a|di) ", re.I)


def clean(source, target):
    """Il modello rende 'to eat' con 'per mangiare': si toglie la preposizione iniziale."""
    target = target.strip()
    if source.lower().startswith("to ") and LEAD.match(target):
        target = LEAD.sub("", target, count=1)
    return target


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--limit", type=int, help="traduce solo le glosse delle prime N parole")
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()

    entries = {}
    with (DATA / "jmdict_core5000_ja.jsonl").open(encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            entries[e["id"]] = e
    pivot = set()
    pivot_path = DATA / "wiktionary_ja_it.jsonl"
    if pivot_path.exists():
        with pivot_path.open(encoding="utf-8") as f:
            pivot = {json.loads(line)["ja"] for line in f}
    with (DATA / "core_5000_ja.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))[: args.limit]
    todo = []
    for r in rows:
        if not r["jmdict_id"] or {r["lemma"], r["term"], r["reading"]} & pivot:
            continue
        todo += glosses_for(entries[int(r["jmdict_id"])])
    out_path = DATA / "glosses_en_it.jsonl"
    done = {}
    if out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            done = {d["en"]: d["it"] for d in map(json.loads, f)}
    todo = [g for g in dict.fromkeys(todo) if g not in done]
    print(f"{len(todo)} glosse da tradurre ({len(done)} già fatte)", flush=True)
    if not todo:
        return

    import torch
    from transformers import MarianMTModel, MarianTokenizer
    tok = MarianTokenizer.from_pretrained(MODEL)
    model = MarianMTModel.from_pretrained(MODEL, use_safetensors=True).eval()
    torch.set_num_threads(10)
    todo.sort(key=len)  # frasi di lunghezza simile nello stesso gruppo: meno riempimento
    start = time.time()
    with out_path.open("a", encoding="utf-8") as out:
        for i in range(0, len(todo), args.batch):
            chunk = todo[i:i + args.batch]
            with torch.no_grad():
                batch = tok(chunk, return_tensors="pt", padding=True, truncation=True, max_length=96)
                ids = model.generate(**batch, num_beams=2, max_new_tokens=64)
            for src, tgt in zip(chunk, tok.batch_decode(ids, skip_special_tokens=True)):
                out.write(json.dumps({"en": src, "it": clean(src, tgt)}, ensure_ascii=False) + "\n")
            out.flush()
            if (i // args.batch) % 20 == 0:
                print(f"  {i + len(chunk)}/{len(todo)}  {time.time() - start:.0f}s", flush=True)
    print("fatto")


if __name__ == "__main__":
    main()
