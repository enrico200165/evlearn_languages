#!/usr/bin/env python3
"""Traduce in italiano le glosse inglesi del Wiktionary con un modello locale gratuito.

Modello: Helsinki-NLP/opus-mt-tc-big-en-it (CC BY 4.0), su CPU, pesi safetensors. Si
traducono solo le parole senza traduzione scritta a mano o dal pivot.

Dipendenze:  pip install torch transformers sentencepiece
Uso:  python3 translate_glosses_ru.py

Scrive data/glosses_en_it.jsonl ({"en", "it"}). Riprendibile: le glosse già tradotte non si
rifanno. La traduzione è fuori contesto: le note che la usano ricevono il tag tr_mt.
"""
import csv
import json
import re
import time
from pathlib import Path

from free_content_ru import RussianGenerator, glosses_for
from grammar_it_ru import GRAMMAR_IT

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
MODEL = "Helsinki-NLP/opus-mt-tc-big-en-it"
LEAD = re.compile(r"^(per|da|a|di) ", re.I)


def clean(source, target):
    """Il modello rende 'to eat' con 'per mangiare': si toglie la preposizione iniziale."""
    target = target.strip().rstrip(".")
    if source.lower().startswith("to ") and LEAD.match(target):
        target = LEAD.sub("", target, count=1)
    return target


def main():
    gen = RussianGenerator([])
    with (DATA / "core_5000_ru.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    todo = []
    for r in rows:
        entry = gen.wk[(r["term"], r["pos"])]
        if (r["pos"], r["term"]) not in GRAMMAR_IT and not gen.italian(r, entry):
            todo += glosses_for(entry)
    out_path = DATA / "glosses_en_it.jsonl"
    done = set()
    if out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            done = {json.loads(line)["en"] for line in f}
    todo = [g for g in dict.fromkeys(todo) if g not in done]
    print(f"{len(todo)} glosse da tradurre ({len(done)} già fatte)", flush=True)
    if not todo:
        return

    import torch
    from transformers import MarianMTModel, MarianTokenizer
    tok = MarianTokenizer.from_pretrained(MODEL)
    model = MarianMTModel.from_pretrained(MODEL, use_safetensors=True).eval()
    torch.set_num_threads(10)
    todo.sort(key=len)
    start = time.time()
    with out_path.open("a", encoding="utf-8") as out:
        for i in range(0, len(todo), 32):
            chunk = todo[i:i + 32]
            with torch.no_grad():
                batch = tok(chunk, return_tensors="pt", padding=True, truncation=True, max_length=96)
                ids = model.generate(**batch, num_beams=2, max_new_tokens=64)
            for src, tgt in zip(chunk, tok.batch_decode(ids, skip_special_tokens=True)):
                out.write(json.dumps({"en": src, "it": clean(src, tgt)}, ensure_ascii=False) + "\n")
            out.flush()
            if (i // 32) % 20 == 0:
                print(f"  {i + len(chunk)}/{len(todo)}  {time.time() - start:.0f}s", flush=True)
    print("fatto")


if __name__ == "__main__":
    main()
