#!/usr/bin/env python3
"""Crea le note Anki russe dalla lista data/core_5000_ru.csv, con tutti i campi compilati.

Stesso processo del tedesco e del giapponese, con fonti gratuite: contenuti
(free_content_ru.py), audio edge-tts con voce russa, un file .apkg per livello.
I verbi diventano una nota EV_lng_word più una nota EV_lng_verb_conjugation per ogni forma
(--forms: presente, che per i perfettivi è il futuro, passato, imperativo).

Preparazione dei dati: vedi docs/lezev_produzione-cards-core5000-ru.md
Dipendenze:  pip install genanki edge-tts

Esempi:
  python3 make_anki_notes_ru.py --audio mock --limit 20 --out-dir /tmp/prova_ru   # prova senza rete
  python3 make_anki_notes_ru.py --levels Core-1000

Il lavoro è riprendibile: gli audio già prodotti in <out-dir>/media non si rifanno.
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
from free_content_ru import FORMS, RussianGenerator, plain

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
LANGUAGE = "russo"
VOICE = "ru-RU-SvetlanaNeural"


def key_of(row):
    return f"{row['term']}|{row['pos']}"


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
        return "ru_" + hashlib.sha1(f"{self.voice}\0{text}".encode()).hexdigest()[:16] + ".mp3"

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
    source = f"Core 5000 ru · {row['level']} · cat. {row['category']}"
    ex = [example_field(e, aref) for e in entry["examples"] if e["de"].strip() and e["it"].strip()][:5]
    ex += [""] * (5 - len(ex))
    term = entry["term"]
    sound = lambda n: f"[sound:{n}]" if n else ""
    term_audio = aref("term", term)
    fields = [h(term), h(entry["translation"]), LANGUAGE, h(entry["reading"]), "", h(entry["construction"]),
              h(entry["info"]), sound(term_audio), "y" if listen and term_audio else "", *ex, "", source, ""]
    conj = []
    for c in entry["conjugations"]:
        spoken = ", ".join(plain(line).replace("он/она", "он").strip() for line in c["lines"])
        spoken = spoken.replace("(ты) ", "").replace("(вы) ", "")
        audio = sound(aref("conjugation", spoken))
        conj.append((c["form"], [h(f"{term}, {c['label']}"), h("\n".join(c["lines"])), LANGUAGE, audio, source, ""]))
    return fields, conj


def deck_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", type=Path, default=DATA / "core_5000_ru.csv")
    ap.add_argument("--out-dir", type=Path, default=DATA / "anki_out_ru")
    ap.add_argument("--levels", help="es. Core-1000,Core-2000 (default: tutti)")
    ap.add_argument("--offset", type=int, default=0, help="salta le prime N parole (dopo il filtro per livello)")
    ap.add_argument("--limit", type=int, help="elabora solo N parole")
    ap.add_argument("--forms", default="presente,passato,imperativo",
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

    # 1. contenuti (pochi secondi: nessuna cache, così le correzioni si vedono subito)
    cache = RussianGenerator(forms).run(rows)
    print(f"{len(rows)} parole")
    problems = []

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
        deck_name = f"Russo::Core 5000::{row['level']}"
        deck = decks.setdefault(row["level"], genanki.Deck(deck_id(deck_name), deck_name))
        fields, conj = make_notes(row, entry, aref, not args.no_listen)
        tags = [f"lvl_{row['level']}", f"cat_{row['category']}", f"pos_{row['pos']}", "src_" + row["source"].replace("+", "_")]
        if entry.get("_tr") in ("pivot", "mt", "en", "hand"):
            tags.append("tr_" + entry["_tr"])
        if entry.get("_pivot"):
            tags.append("ex_pivot")
        deck.add_note(genanki.Note(model=WORD, fields=fields, tags=tags, guid=genanki.guid_for(WORD.name, "ru", key_of(row))))
        counts["word"] += 1
        for form, cfields in conj:
            deck.add_note(genanki.Note(model=VERB_CONJUGATION, fields=cfields, tags=tags + [f"forma_{form}"],
                                       guid=genanki.guid_for(VERB_CONJUGATION.name, "ru", key_of(row), form)))
            counts["conjugation"] += 1
        for value in [*fields, *(c for _, cf in conj for c in cf)]:
            for part in value.split("[sound:")[1:]:
                media[part.split("]")[0]] = audio.dir / part.split("]")[0]
    for level, deck in decks.items():
        pkg = genanki.Package(deck)
        names = {p.split("]")[0] for n in deck.notes for v in n.fields for p in v.split("[sound:")[1:]}
        pkg.media_files = [str(media[n]) for n in sorted(names) if n in media]
        path = out / f"core5000_ru_{level}.apkg"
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
