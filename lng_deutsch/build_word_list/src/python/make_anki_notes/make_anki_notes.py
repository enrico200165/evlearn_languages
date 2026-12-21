#!/usr/bin/env python3
"""Crea le note Anki dalla lista data/core_5000_de.csv, con tutti i campi compilati.

Per ogni parola:
  1. contenuti: da fonti gratuite (--source free, predefinito) oppure con l'API di Claude
     a pagamento (--source claude);
  2. audio con sintesi vocale gratuita (edge-tts, voce tedesca);
  3. un file .apkg per livello (Core-1000 ... Core-5000) con i tipi di nota di
     anki_models.py (campi e carte come in 00_concetti-e-info/formati_notes_anki.md).

Fonti gratuite (vedi free_content.py): Wiktionary tedesco per traduzioni, genere, plurale
e forme dei verbi; Tatoeba per gli esempi con traduzione italiana. Le coniugazioni sono
costruite con regole dalle forme principali del Wiktionary. Preparazione dei dati, una volta:
  curl -O https://kaikki.org/dewiktionary/Deutsch/kaikki.org-dictionary-Deutsch.jsonl   (3,4 GB)
  python3 ../extract_wiktionary.py kaikki.org-dictionary-Deutsch.jsonl
  python3 ../prepare_tatoeba.py <cartella con i file Tatoeba>      (elenco file in prepare_tatoeba.py)

I verbi (pos == "verb") diventano una nota EV_lng_verb_overview più una nota
EV_lng_verb_conjugation per ogni tempo richiesto (--tenses); tutte le altre parole
una nota EV_lng_word. Le frasi (EV_lng_sentence) non sono prodotte: la lista contiene
parole, non frasi. Tag utili per rivedere le note: tr_en (traduzione solo inglese),
ex_pivot (traduzione italiana di un esempio passata per l'inglese).

Dipendenze:  pip install genanki edge-tts   (anthropic solo con --source claude; ffmpeg solo con --mock)

Esempi:
  # prova senza rete (contenuti e audio finti, marcati [MOCK])
  python3 make_anki_notes.py --mock --limit 20 --out-dir /tmp/prova

  # prova reale su 20 parole, tutto gratuito
  python3 make_anki_notes.py --limit 20 --out-dir /tmp/prova

  # un livello alla volta
  python3 make_anki_notes.py --levels Core-1000

Il lavoro è riprendibile: i contenuti stanno in <out-dir>/cache e gli audio in
<out-dir>/media; rilanciando si rifà solo ciò che manca.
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
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import genanki

from anki_models import VERB_CONJUGATION, VERB_OVERVIEW, WORD

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
LANGUAGE = "tedesco"

# chiave -> (etichetta italiana, righe attese, indicazioni per il modello)
TENSES = {
    "presente": ("indicativo presente (Präsens)", 6, "ich gehe / du gehst / er/sie/es geht / wir gehen / ihr geht / sie/Sie gehen"),
    "preterito": ("indicativo preterito (Präteritum)", 6, "ich ging / du gingst / er/sie/es ging / wir gingen / ihr gingt / sie/Sie gingen"),
    "perfetto": ("indicativo perfetto (Perfekt)", 6, "ich bin gegangen / du bist gegangen / ... (ausiliare corretto)"),
    "futuro": ("indicativo futuro (Futur I)", 6, "ich werde gehen / du wirst gehen / ..."),
    "congiuntivo2": ("congiuntivo II (Konjunktiv II)", 6, "ich ginge / du gingest / ..."),
    "imperativo": ("imperativo (Imperativ)", 3, "geh(e)! / geht! / gehen Sie!  (du, ihr, Sie)"),
}
PRICES = {  # dollari per milione di token (input, output), da listino
    "claude-opus-5-5": (4.0, 20.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.1, 0.5),
}

SYSTEM = """You are a German lexicographer preparing Anki flashcards for an Italian-speaking learner (levels A2-B2).
You receive a JSON list of entries (lemma, article, pos, english gloss, functional category) and must return one output entry per input entry, in the same order, with "lemma" copied unchanged.

Fields:
- term: what the learner studies. Nouns with their article ("die See"; for several genders as given, e.g. "der/die Angestellte"); verbs in the infinitive, with "sich" if the verb is normally reflexive; every other word as is.
- translation: concise Italian, the 1-3 most useful meanings separated by commas. The English gloss is only a hint for choosing the sense; do not translate it.
- hint: only if the word has a close synonym that could be confused with it, a very short Italian hint to tell them apart; otherwise "".
- info: Italian, short. Nouns: "sostantivo m.; pl. die Bahnhöfe". Verbs: regular/irregular (forte/debole/misto), separable/inseparable, reflexive. Adjectives, adverbs and others: the part of speech and, if useful, comparative forms or register.
- construction: what the word requires: a preposition, a case, or both, e.g. "auf + Akkusativ"; one line per construction, with the meaning in Italian after a colon if the meaning changes; "" if there is nothing notable.
- examples: exactly five natural, everyday German sentences (6-14 words) that use the word in different typical ways, with an Italian translation each. Prefer a form of the lemma itself over derivatives; show the construction when there is one.
- present, preterite, participle, aux: verbs only, otherwise "". present and preterite are the 3rd person singular with any separable prefix ("er fängt an", "er fing an"); participle is the Partizip II ("angefangen"); aux is "haben", "sein" or "haben/sein".
- conjugations: verbs only, otherwise []. One item for each requested tense, in the requested order, with "tense" copied from the request and "lines" the full forms, one person per line, each with its pronoun. Separable verbs in main-clause order ("ich fange an"); reflexive verbs with the reflexive pronoun.

Accuracy matters more than completeness: if you are not sure of a form or a meaning, leave that field empty instead of guessing. Never add fields or comments."""

STR = {"type": "string"}
ENTRY = {
    "type": "object",
    "properties": {
        "lemma": STR, "term": STR, "translation": STR, "hint": STR, "info": STR, "construction": STR,
        "examples": {"type": "array", "items": {
            "type": "object", "properties": {"de": STR, "it": STR},
            "required": ["de", "it"], "additionalProperties": False}},
        "present": STR, "preterite": STR, "participle": STR, "aux": STR,
        "conjugations": {"type": "array", "items": {
            "type": "object",
            "properties": {"tense": STR, "lines": {"type": "array", "items": STR}},
            "required": ["tense", "lines"], "additionalProperties": False}},
    },
    "required": ["lemma", "term", "translation", "hint", "info", "construction", "examples",
                 "present", "preterite", "participle", "aux", "conjugations"],
    "additionalProperties": False,
}
SCHEMA = {"type": "object", "properties": {"entries": {"type": "array", "items": ENTRY}},
          "required": ["entries"], "additionalProperties": False}


class Refused(Exception):
    pass


# ------------------------------------------------------------------ contenuti
def is_verb(row):
    return row["pos"] == "verb"


def mock_entry(row, tenses):
    lemma = row["lemma"]
    entry = {
        "lemma": lemma, "term": f"{row['article']} {lemma}".strip(), "translation": f"[MOCK] {row['english'] or lemma}",
        "hint": "", "info": f"[MOCK] {row['pos'] or 'parola'}", "construction": "auf + Akkusativ" if len(lemma) % 3 == 0 else "",
        "examples": [{"de": f"[MOCK] Beispiel {i} mit {lemma}.", "it": f"[MOCK] Esempio {i}."} for i in range(1, 6)],
        "present": "", "preterite": "", "participle": "", "aux": "", "conjugations": [],
    }
    if is_verb(row):
        entry.update(present=f"er {lemma}t", preterite=f"er {lemma}te", participle=f"ge{lemma}t", aux="haben")
        for t in tenses:
            entry["conjugations"].append({"tense": t, "lines": [f"[MOCK] {p} {lemma}" for p in
                                                                 ("ich", "du", "er", "wir", "ihr", "sie")[:TENSES[t][1]]]})
    return entry


def build_request(rows, tenses):
    items = [{"lemma": r["lemma"], "article": r["article"], "pos": r["pos"] or "unknown",
              "english": r["english"], "category": r["category"]} for r in rows]
    tense_lines = [f'- "{t}" ({TENSES[t][0]}), {TENSES[t][1]} lines, e.g. {TENSES[t][2]}' for t in tenses]
    return ("Entries:\n" + json.dumps(items, ensure_ascii=False) +
            "\n\nTenses to produce for every verb entry (none for other words):\n" + "\n".join(tense_lines))


def validate(row, entry, tenses):
    """Restituisce (errori fatali, avvisi)."""
    fatal, warn = [], []
    if entry.get("lemma") != row["lemma"]:
        fatal.append("lemma diverso")
    if not entry.get("term", "").strip():
        fatal.append("term vuoto")
    if row["lemma"].lower().replace("sich ", "") not in entry.get("term", "").lower():
        warn.append("term non contiene il lemma")
    if not entry.get("translation", "").strip():
        fatal.append("traduzione vuota")
    good = [e for e in entry.get("examples", []) if e["de"].strip() and e["it"].strip()]
    if len(good) < 5:
        warn.append(f"{len(good)} esempi su 5")
    if is_verb(row):
        for f in ("present", "preterite", "participle", "aux"):
            if not entry.get(f, "").strip():
                warn.append(f"{f} vuoto")
        got = {c["tense"]: c["lines"] for c in entry.get("conjugations", [])}
        for t in tenses:
            if len(got.get(t, [])) != TENSES[t][1] or not all(l.strip() for l in got.get(t, [])):
                warn.append(f"coniugazione {t} incompleta")
    return fatal, warn


class Generator:
    def __init__(self, model, effort, tenses, batch_size, mock):
        self.model, self.effort, self.tenses, self.mock = model, effort, tenses, mock
        self.batch_size = batch_size
        self.tokens = [0, 0]
        self.lock = threading.Lock()
        self.client = None
        if not mock:
            import anthropic
            self.anthropic = anthropic
            self.client = anthropic.Anthropic()

    def call(self, rows):
        with self.client.messages.stream(
            model=self.model, max_tokens=32000, system=SYSTEM,
            messages=[{"role": "user", "content": build_request(rows, self.tenses)}],
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": SCHEMA}},
        ) as stream:
            msg = stream.get_final_message()
        with self.lock:
            self.tokens[0] += msg.usage.input_tokens
            self.tokens[1] += msg.usage.output_tokens
        if msg.stop_reason == "refusal":
            raise Refused(str(getattr(msg, "stop_details", "")))
        if msg.stop_reason == "max_tokens":
            raise ValueError("risposta troncata")
        text = next(b.text for b in msg.content if b.type == "text")
        entries = json.loads(text)["entries"]
        if [e.get("lemma") for e in entries] != [r["lemma"] for r in rows]:
            raise ValueError("voci restituite diverse da quelle richieste")
        return entries

    def run(self, rows):
        """Elabora un gruppo di righe; in caso di errore lo divide a metà."""
        if self.mock:
            return {r["lemma"]: mock_entry(r, self.tenses) for r in rows}, []
        try:
            entries = self.call(rows)
            return {r["lemma"]: e for r, e in zip(rows, entries)}, []
        except (ValueError, KeyError, StopIteration, json.JSONDecodeError, Refused) as exc:
            if len(rows) == 1:
                return {}, [(rows[0]["lemma"], f"errore: {exc}")]
            mid = len(rows) // 2
            a, pa = self.run(rows[:mid])
            b, pb = self.run(rows[mid:])
            return {**a, **b}, pa + pb


def load_cache(path, tenses):
    cache = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            if set(tenses) <= set(rec["tenses"]):
                cache[rec["lemma"]] = rec["entry"]
    return cache


# ----------------------------------------------------------------------- audio
class Audio:
    def __init__(self, engine, voice, media_dir, workers):
        self.engine, self.voice, self.dir, self.workers = engine, voice, media_dir, workers
        self.pending = {}
        media_dir.mkdir(parents=True, exist_ok=True)

    def name(self, text):
        return "de_" + hashlib.sha1(f"{self.voice}\0{text}".encode()).hexdigest()[:16] + ".mp3"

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


def forms_text(e):
    aux = {"haben": "hat", "sein": "ist"}.get(e["aux"], "hat oder ist")
    return ". ".join(x for x in (e["term"], e["present"], e["preterite"],
                                 f"{aux} {e['participle']}" if e["participle"] else "") if x)


def make_notes(row, entry, tenses, aref, listen):
    """Restituisce (word_or_overview_fields, modello, [(tense, fields)]) per una riga."""
    source = f"Core 5000 · {row['level']} · cat. {row['category']}"
    ex = [example_field(e, aref) for e in entry["examples"] if e["de"].strip() and e["it"].strip()][:5]
    ex += [""] * (5 - len(ex))
    term_audio = aref("term", entry["term"])
    sound = lambda n: f"[sound:{n}]" if n else ""
    listen_flag = "y" if listen and term_audio else ""
    construction = h(entry["construction"])
    if not is_verb(row):
        fields = [h(entry["term"]), h(entry["translation"]), LANGUAGE, "", h(entry["hint"]), construction,
                  h(entry["info"]), sound(term_audio), listen_flag, *ex, "", source, ""]
        return fields, WORD, []
    forms_audio = sound(aref("forms", forms_text(entry)))
    fields = [h(entry["term"]), h(entry["translation"]), h(entry["hint"]), h(entry["present"]), h(entry["preterite"]),
              h(entry["participle"]), h(entry["aux"]), construction, h(entry["info"]), sound(term_audio),
              forms_audio, listen_flag, *ex, source, ""]
    conj = []
    got = {c["tense"]: c["lines"] for c in entry["conjugations"]}
    for t in tenses:
        lines = got.get(t, [])
        if len(lines) != TENSES[t][1] or not all(l.strip() for l in lines):
            continue
        audio = sound(aref("conjugation", ". ".join(lines)))
        conj.append((t, [h(f"{entry['term']}, {TENSES[t][0]}"), "<br>".join(h(l) for l in lines),
                         LANGUAGE, audio, source, ""]))
    return fields, VERB_OVERVIEW, conj


def deck_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:8], 16)


# ------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--input", type=Path, default=DATA / "core_5000_de.csv")
    ap.add_argument("--out-dir", type=Path, default=DATA / "anki_out")
    ap.add_argument("--levels", help="es. Core-1000,Core-2000 (default: tutti)")
    ap.add_argument("--offset", type=int, default=0, help="salta le prime N parole (dopo il filtro per livello)")
    ap.add_argument("--limit", type=int, help="elabora solo N parole")
    ap.add_argument("--source", choices=["free", "claude"], default="free",
                    help="free: Wiktionary + Tatoeba, nessun costo (default); claude: API a pagamento")
    ap.add_argument("--model", default="claude-opus-5-5", help="solo con --source claude")
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--batch-size", type=int, default=6, help="parole per richiesta")
    ap.add_argument("--workers", type=int, default=4, help="richieste in parallelo")
    ap.add_argument("--tenses", default="presente,preterito,perfetto,futuro",
                    help="tempi delle note di coniugazione, tra: " + ",".join(TENSES) + "; 'none' per nessuna")
    ap.add_argument("--audio", choices=["edge", "mock", "none"], default="edge")
    ap.add_argument("--voice", default="de-DE-KatjaNeural")
    ap.add_argument("--audio-parts", default="term,examples,forms,conjugation",
                    help="quali audio produrre, tra: term,examples,forms,conjugation")
    ap.add_argument("--audio-workers", type=int, default=8)
    ap.add_argument("--no-listen", action="store_true", help="non attivare le carte di ascolto")
    ap.add_argument("--mock", action="store_true", help="contenuti e audio finti, senza rete né costi")
    args = ap.parse_args()

    tenses = [] if args.tenses == "none" else [t.strip() for t in args.tenses.split(",")]
    unknown = [t for t in tenses if t not in TENSES]
    if unknown:
        sys.exit(f"tempi sconosciuti: {unknown}")
    if args.mock:
        args.audio = "mock"

    with args.input.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if args.levels:
        wanted = {x.strip() for x in args.levels.split(",")}
        rows = [r for r in rows if r["level"] in wanted]
    rows = rows[args.offset:]
    if args.limit:
        rows = rows[: args.limit]
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)

    # 1. contenuti
    cache_path = out / "cache" / f"content_{args.source}.jsonl"
    cache_path.parent.mkdir(exist_ok=True)
    cache = {} if args.mock else load_cache(cache_path, tenses)
    todo = [r for r in rows if r["lemma"] not in cache]
    print(f"{len(rows)} parole, {len(cache.keys() & {r['lemma'] for r in rows})} già in cache, {len(todo)} da generare")
    if args.source == "free" and not args.mock:
        from free_content import FreeGenerator
        gen = FreeGenerator(tenses)
    else:
        gen = Generator(args.model, args.effort, tenses, args.batch_size, args.mock)
    problems = []
    batches = [todo[i:i + args.batch_size] for i in range(0, len(todo), args.batch_size)]
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(gen.run, b) for b in batches]
            for n, fut in enumerate(as_completed(futures), 1):
                got, bad = fut.result()
                problems += [(lemma, "generazione", msg) for lemma, msg in bad]
                with cache_path.open("a", encoding="utf-8") as f:
                    for lemma, entry in got.items():
                        if not args.mock:
                            f.write(json.dumps({"lemma": lemma, "tenses": tenses, "model": args.model,
                                                "entry": entry}, ensure_ascii=False) + "\n")
                        cache[lemma] = entry
                print(f"  contenuti: batch {n}/{len(batches)}", flush=True)
    except Exception as exc:
        name = type(exc).__name__
        if gen.client is not None and isinstance(exc, gen.anthropic.AuthenticationError):
            sys.exit("Credenziali mancanti o non valide: esegui `ant auth login` oppure imposta ANTHROPIC_API_KEY.")
        raise SystemExit(f"{name}: {exc}\n(i contenuti già generati sono in {cache_path}; rilancia per riprendere)")

    # 2. validazione
    ready = []
    for row in rows:
        entry = cache.get(row["lemma"])
        if entry is None:
            continue
        fatal, warn = validate(row, entry, tenses)
        for w in warn:
            problems.append((row["lemma"], "avviso", w))
        if entry.get("_en"):
            problems.append((row["lemma"], "avviso", "traduzione solo inglese"))
        if entry.get("_found") is False:
            problems.append((row["lemma"], "avviso", "assente nel Wiktionary"))
        if fatal:
            problems.append((row["lemma"], "scartata", "; ".join(fatal)))
        else:
            ready.append((row, entry))

    # 3. audio
    audio = Audio(args.audio, args.voice, out / "media", args.audio_workers)
    parts = {p.strip() for p in args.audio_parts.split(",")}
    rec = audio.recorder(parts)
    for row, entry in ready:
        make_notes(row, entry, tenses, rec, not args.no_listen)
    for line in audio.synthesize():
        problems.append(("", "audio", line))

    # 4. pacchetti .apkg, uno per livello
    def aref(part, text):  # come recorder, ma solo per file che esistono davvero
        name = audio.name(text) if (args.audio != "none" and part in parts and text.strip()) else ""
        return name if name and (audio.dir / name).exists() else ""

    decks, counts = {}, {"word": 0, "verb": 0, "conjugation": 0}
    media = {}
    for row, entry in ready:
        deck_name = f"Tedesco::Core 5000::{row['level']}"
        deck = decks.setdefault(row["level"], genanki.Deck(deck_id(deck_name), deck_name))
        fields, model, conj = make_notes(row, entry, tenses, aref, not args.no_listen)
        tags = [f"lvl_{row['level']}", f"cat_{row['category']}", f"pos_{row['pos'] or 'x'}",
                "src_" + row["source"].replace("+", "_")]
        if entry.get("_en"):
            tags.append("tr_en")
        if entry.get("_pivot"):
            tags.append("ex_pivot")
        deck.add_note(genanki.Note(model=model, fields=fields, tags=tags,
                                   guid=genanki.guid_for(model.name, row["lemma"])))
        counts["verb" if model is VERB_OVERVIEW else "word"] += 1
        for t, cfields in conj:
            deck.add_note(genanki.Note(model=VERB_CONJUGATION, fields=cfields, tags=tags + [f"tempo_{t}"],
                                       guid=genanki.guid_for(VERB_CONJUGATION.name, row["lemma"], t)))
            counts["conjugation"] += 1
        for value in [*fields, *(c for _, cf in conj for c in cf)]:
            for part in value.split("[sound:")[1:]:
                media[part.split("]")[0]] = audio.dir / part.split("]")[0]
    for level, deck in decks.items():
        pkg = genanki.Package(deck)
        names = {p.split("]")[0] for n in deck.notes for v in n.fields for p in v.split("[sound:")[1:]}
        pkg.media_files = [str(media[n]) for n in sorted(names) if n in media]
        path = out / f"core5000_{level}.apkg"
        pkg.write_to_file(str(path))
        print(f"scritto {path} ({len(deck.notes)} note, {len(pkg.media_files)} audio)")

    with (out / "problems.tsv").open("w", encoding="utf-8") as f:
        f.write("lemma\ttipo\tdettaglio\n")
        f.writelines(f"{a}\t{b}\t{c}\n" for a, b, c in problems)
    cost = ""
    if gen.model in PRICES and not args.mock:
        cost = f", costo stimato ${gen.tokens[0] / 1e6 * PRICES[gen.model][0] + gen.tokens[1] / 1e6 * PRICES[gen.model][1]:.2f}"
    print(f"note: {counts}; token in/out: {gen.tokens[0]}/{gen.tokens[1]}{cost}")
    kinds = {}
    for _, kind, _ in problems:
        kinds[kind] = kinds.get(kind, 0) + 1
    print(f"segnalazioni in {out / 'problems.tsv'}: {kinds or 'nessuna'}")


if __name__ == "__main__":
    main()
