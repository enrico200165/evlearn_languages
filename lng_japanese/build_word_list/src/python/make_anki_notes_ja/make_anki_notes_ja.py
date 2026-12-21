#!/usr/bin/env python3
"""Crea le note Anki giapponesi dalla lista data/core_5000_ja.csv, con tutti i campi compilati.

Stesso processo del tedesco (lng_deutsch/build_word_list), con fonti gratuite:
  1. contenuti: traduzione italiana (pivot dal Wiktionary inglese, poi traduzione automatica
     locale delle glosse JMdict, poi inglese), informazioni grammaticali da JMdict, esempi da
     Tatoeba, coniugazioni dei verbi costruite con regole (free_content_ja.py, conjugation_ja.py);
  2. audio con sintesi vocale gratuita (edge-tts, voce giapponese);
  3. un file .apkg per livello (Core-1000 ... Core-5000) con i tipi di nota di anki_models.py
     (gli stessi del tedesco: EV_lng_word e EV_lng_verb_conjugation).

I verbi diventano una nota EV_lng_word più una nota EV_lng_verb_conjugation per ogni forma
richiesta (--forms); tutte le altre parole una nota EV_lng_word. Il tipo EV_lng_verb_overview è
solo per i verbi tedeschi e non è usato.

Preparazione dei dati, una volta (vedi docs/lezev_produzione-cards-core5000-ja.md):
  python3 ../build_core_5000_ja/build_core_5000_ja.py <BCCWJ ...suw...tsv> <JMdict.gz>
  python3 ../extract_wiktionary_ja_it.py kaikki.org-dictionary-English.jsonl
  python3 ../prepare_tatoeba_ja.py <cartella con i file Tatoeba>
  python3 translate_glosses_ja.py             (facoltativo, richiede torch e transformers)

Dipendenze:  pip install genanki edge-tts

Esempi:
  python3 make_anki_notes_ja.py --audio mock --limit 20 --out-dir /tmp/prova_ja   # prova senza rete
  python3 make_anki_notes_ja.py --limit 20 --out-dir /tmp/prova_ja
  python3 make_anki_notes_ja.py --levels Core-1000

Il lavoro è riprendibile: i contenuti stanno in <out-dir>/cache e gli audio in <out-dir>/media.
"""
import argparse
import asyncio
import csv
import hashlib
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

import genanki

from anki_models import VERB_CONJUGATION, WORD
from conjugation_ja import FORMS, LABELS
from free_content_ja import JapaneseGenerator

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
LANGUAGE = "giapponese"
VOICE = "ja-JP-NanamiNeural"


def key_of(row):
    return f"{row['lemma']}|{row['reading']}"


def validate(row, entry, forms):
    """Restituisce (errori fatali, avvisi)."""
    fatal, warn = [], []
    if not entry.get("term", "").strip():
        fatal.append("termine vuoto")
    if not entry.get("translation", "").strip():
        fatal.append("traduzione vuota")
    if entry.get("_tr") == "en":
        warn.append("traduzione solo inglese")
    if entry.get("_tr") == "mt":
        warn.append("traduzione automatica")
    if entry.get("_found") is False:
        warn.append("assente in JMdict")
    n = len([e for e in entry.get("examples", []) if e["de"].strip() and e["it"].strip()])
    if n < 5:
        warn.append(f"{n} esempi su 5")
    if row["pos"] == "verb":
        got = {c["form"] for c in entry.get("conjugations", [])}
        for f in forms:
            if f not in got:
                warn.append(f"forma {f} non calcolabile")
    return fatal, warn


# ----------------------------------------------------------------------- audio
class Audio:
    def __init__(self, engine, voice, media_dir, workers):
        self.engine, self.voice, self.dir, self.workers = engine, voice, media_dir, workers
        self.pending = {}
        media_dir.mkdir(parents=True, exist_ok=True)

    def name(self, text):
        return "ja_" + hashlib.sha1(f"{self.voice}\0{text}".encode()).hexdigest()[:16] + ".mp3"

    def recorder(self, parts_enabled):
        def ref(part, text):
            if self.engine == "none" or part not in parts_enabled or not text.strip():
                return ""
            name = self.name(text)
            if not (self.dir / name).exists():
                self.pending[name] = text
            return name
        return ref

    def synthesize(self):
        todo = list(self.pending.items())
        if not todo or self.engine == "none":
            return []
        print(f"audio: {len(todo)} file da generare ({self.engine})", flush=True)
        if self.engine == "mock":
            silent = self.dir / "_silence.mp3"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono",
                            "-t", "0.3", "-q:a", "9", str(silent)], check=True)
            for name, _ in todo:
                shutil.copy(silent, self.dir / name)
            return []
        import edge_tts

        async def run_all():
            sem = asyncio.Semaphore(self.workers)
            done = 0

            async def one(name, text):
                nonlocal done
                async with sem:
                    err = None
                    for attempt in range(4):
                        part = self.dir / (name + ".part")
                        try:
                            await edge_tts.Communicate(text, self.voice).save(str(part))
                            part.rename(self.dir / name)
                            err = None
                            break
                        except Exception as exc:  # rete, servizio, voce
                            err = exc
                            part.unlink(missing_ok=True)
                            await asyncio.sleep(2 * (attempt + 1))
                    done += 1
                    if done % 200 == 0:
                        print(f"  audio {done}/{len(todo)}", flush=True)
                    return f"{text!r}: {err}" if err else None

            return [r for r in await asyncio.gather(*(one(n, t) for n, t in todo)) if r]

        return asyncio.run(run_all())


# ------------------------------------------------------------------------ note
def h(text):
    return html.escape(text.strip()).replace("\n", "<br>")


def example_field(ex, aref):
    audio = aref("examples", ex["de"])
    parts = [h(ex["de"]), h(ex["it"])] + ([f"[sound:{audio}]"] if audio else [])
    return "<br>".join(parts)


def make_notes(row, entry, aref, listen):
    """Restituisce (campi della nota parola, [(forma, campi nota di coniugazione)])."""
    source = f"Core 5000 ja · {row['level']} · cat. {row['category']}"
    ex = [example_field(e, aref) for e in entry["examples"] if e["de"].strip() and e["it"].strip()][:5]
    ex += [""] * (5 - len(ex))
    term, reading = entry["term"], entry["reading"]
    sound = lambda n: f"[sound:{n}]" if n else ""
    term_audio = aref("term", reading)  # la lettura in kana evita le letture sbagliate dei kanji isolati
    fields = [h(term), h(entry["translation"]), LANGUAGE, h(reading if reading != term else ""), "", "",
              h(entry["info"]), sound(term_audio), "y" if listen and term_audio else "", *ex, "", source, ""]
    conj = []
    for c in entry["conjugations"]:
        answer = c["term"] if c["term"] == c["kana"] else f"{c['term']}<br>{c['kana']}"
        audio = sound(aref("conjugation", c["kana"]))
        conj.append((c["form"], [h(f"{term}, {LABELS[c['form']]}"), answer, LANGUAGE, audio, source, ""]))
    return fields, conj


def deck_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", type=Path, default=DATA / "core_5000_ja.csv")
    ap.add_argument("--out-dir", type=Path, default=DATA / "anki_out_ja")
    ap.add_argument("--levels", help="es. Core-1000,Core-2000 (default: tutti)")
    ap.add_argument("--offset", type=int, default=0, help="salta le prime N parole (dopo il filtro per livello)")
    ap.add_argument("--limit", type=int, help="elabora solo N parole")
    ap.add_argument("--forms", default="masu,te,ta,nai",
                    help="forme delle note di coniugazione, tra: " + ",".join(FORMS) + "; 'none' per nessuna")
    ap.add_argument("--audio", choices=["edge", "mock", "none"], default="edge")
    ap.add_argument("--voice", default=VOICE)
    ap.add_argument("--audio-parts", default="term,examples,conjugation",
                    help="quali audio produrre, tra: term,examples,conjugation")
    ap.add_argument("--audio-workers", type=int, default=8)
    ap.add_argument("--no-listen", action="store_true", help="non attivare le carte di ascolto")
    args = ap.parse_args()

    forms = [] if args.forms == "none" else [t.strip() for t in args.forms.split(",")]
    unknown = [t for t in forms if t not in FORMS]
    if unknown:
        sys.exit(f"forme sconosciute: {unknown}")

    with args.input.open(encoding="utf-8", newline="") as f:
        all_rows = list(csv.DictReader(f))
    rows = all_rows
    if args.levels:
        wanted = {x.strip() for x in args.levels.split(",")}
        rows = [r for r in rows if r["level"] in wanted]
    rows = rows[args.offset:]
    if args.limit:
        rows = rows[: args.limit]
    out = args.out_dir
    (out / "cache").mkdir(parents=True, exist_ok=True)

    # 1. contenuti (con cache)
    cache_path = out / "cache" / "content_free.jsonl"
    cache = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if set(forms) <= set(rec["forms"]):
                cache[rec["key"]] = rec["entry"]
    todo = [r for r in rows if key_of(r) not in cache]
    print(f"{len(rows)} parole, {len(rows) - len(todo)} già in cache, {len(todo)} da generare")
    problems = []
    if todo:
        gen = JapaneseGenerator(forms, all_rows)
        got, _ = gen.run(todo)
        with cache_path.open("a", encoding="utf-8") as f:
            for key, entry in got.items():
                f.write(json.dumps({"key": key, "forms": forms, "entry": entry}, ensure_ascii=False) + "\n")
                cache[key] = entry

    # 2. validazione
    ready = []
    for row in rows:
        entry = cache.get(key_of(row))
        if entry is None:
            continue
        fatal, warn = validate(row, entry, forms)
        problems += [(key_of(row), "avviso", w) for w in warn]
        if fatal:
            problems.append((key_of(row), "scartata", "; ".join(fatal)))
        else:
            ready.append((row, entry))

    # 3. audio
    audio = Audio(args.audio, args.voice, out / "media", args.audio_workers)
    parts = {p.strip() for p in args.audio_parts.split(",")}
    rec = audio.recorder(parts)
    for row, entry in ready:
        make_notes(row, entry, rec, not args.no_listen)
    for line in audio.synthesize():
        problems.append(("", "audio", line))

    # 4. pacchetti .apkg, uno per livello
    def aref(part, text):  # come recorder, ma solo per file che esistono davvero
        name = audio.name(text) if (args.audio != "none" and part in parts and text.strip()) else ""
        return name if name and (audio.dir / name).exists() else ""

    decks, counts, media = {}, {"word": 0, "conjugation": 0}, {}
    for row, entry in ready:
        deck_name = f"Giapponese::Core 5000::{row['level']}"
        deck = decks.setdefault(row["level"], genanki.Deck(deck_id(deck_name), deck_name))
        fields, conj = make_notes(row, entry, aref, not args.no_listen)
        tags = [f"lvl_{row['level']}", f"cat_{row['category']}", f"pos_{row['pos']}", "src_" + row["source"].replace("+", "_")]
        if entry.get("_tr") in ("pivot", "mt", "en", "hand"):
            tags.append("tr_" + entry["_tr"])
        if entry.get("_pivot"):
            tags.append("ex_pivot")
        deck.add_note(genanki.Note(model=WORD, fields=fields, tags=tags, guid=genanki.guid_for(WORD.name, "ja", key_of(row))))
        counts["word"] += 1
        for form, cfields in conj:
            deck.add_note(genanki.Note(model=VERB_CONJUGATION, fields=cfields, tags=tags + [f"forma_{form}"],
                                       guid=genanki.guid_for(VERB_CONJUGATION.name, "ja", key_of(row), form)))
            counts["conjugation"] += 1
        for value in [*fields, *(c for _, cf in conj for c in cf)]:
            for part in value.split("[sound:")[1:]:
                media[part.split("]")[0]] = audio.dir / part.split("]")[0]
    for level, deck in decks.items():
        pkg = genanki.Package(deck)
        names = {p.split("]")[0] for n in deck.notes for v in n.fields for p in v.split("[sound:")[1:]}
        pkg.media_files = [str(media[n]) for n in sorted(names) if n in media]
        path = out / f"core5000_ja_{level}.apkg"
        pkg.write_to_file(str(path))
        print(f"scritto {path} ({len(deck.notes)} note, {len(pkg.media_files)} audio)")

    with (out / "problems.tsv").open("w", encoding="utf-8") as f:
        f.write("chiave\ttipo\tdettaglio\n")
        f.writelines(f"{a}\t{b}\t{c}\n" for a, b, c in problems)
    print(f"note: {counts}")
    kinds = {}
    for _, kind, _ in problems:
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f"segnalazioni in {out / 'problems.tsv'}: {kinds or 'nessuna'}")


if __name__ == "__main__":
    main()
