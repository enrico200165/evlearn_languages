"""Contenuti delle note giapponesi da sorgenti gratuite, senza modelli di linguaggio.

Sorgenti (preparate da build_core_5000_ja.py, extract_wiktionary_ja_it.py, prepare_tatoeba_ja.py):
  - data/core_5000_ja.csv, data/jmdict_core5000_ja.jsonl   lista BCCWJ e voci JMdict
  - data/wiktionary_ja_it.jsonl   coppie giapponese-italiano dalle tabelle di traduzione del
                                  Wiktionary inglese (collegate tramite l'inglese)
  - data/tatoeba_ja_it.tsv        frasi giapponesi con traduzione italiana (Tatoeba)

JapaneseGenerator ha la stessa interfaccia del generatore tedesco (run(rows)). Tag di avviso:
  tr_hand     spiegazione italiana scritta a mano (parole grammaticali, grammar_it_ja.py);
  tr_pivot    traduzione italiana dal Wiktionary inglese tramite pivot sull'inglese;
  tr_mt       traduzione automatica (modello locale) delle glosse inglesi di JMdict: da rivedere;
  tr_en       nessuna traduzione italiana disponibile: la traduzione è l'inglese di JMdict;
  ex_pivot    almeno un esempio ha la traduzione italiana ottenuta tramite l'inglese.
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from conjugation_ja import FORMS, conjugate, verb_class
from grammar_it_ja import GRAMMAR_IT

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
TOKEN = re.compile(r"^([^(]+)(?:\((.*)\))?$")
POS_IT = {"adv": "avverbio", "part": "particella", "aux": "verbo ausiliare", "conj": "congiunzione",
          "interj": "interiezione", "pron": "pronome", "adnom": "prenominale (modifica solo un nome)",
          "suff": "suffisso", "pref": "prefisso", "num": "numerale", "noun": "sostantivo",
          "adj": "aggettivo in -い", "adj_na": "aggettivo in -な", "verb": "verbo"}
GODAN_END = {"u": "う", "k": "く", "g": "ぐ", "s": "す", "t": "つ", "n": "ぬ", "b": "ぶ", "m": "む", "r": "る"}


def strip_gloss(g):
    g = g.lower().strip()
    for prefix in ("to ", "a ", "an ", "the "):
        if g.startswith(prefix):
            return g[len(prefix):]
    return g


def glosses_for(entry, limit=3):
    """Glosse inglesi da tradurre per una voce JMdict: le prime due del primo senso e la prima dei sensi seguenti."""
    out = []
    senses = entry["senses"]
    for k, g in [(0, 0), (0, 1), (1, 0), (2, 0), (3, 0)]:
        if k < len(senses) and g < len(senses[k]["gloss"]):
            gloss = senses[k]["gloss"][g]
            if gloss.lower() not in {o.lower() for o in out}:
                out.append(gloss)
        if len(out) == limit:
            break
    return out


class JapaneseGenerator:
    """Stessa interfaccia di Generator (run, tokens, model, client)."""

    model = "free"
    client = None
    anthropic = None

    def __init__(self, forms, all_rows):
        self.forms = forms
        self.tokens = [0, 0]
        self.jm = {}
        with (DATA / "jmdict_core5000_ja.jsonl").open(encoding="utf-8") as f:
            for line in f:
                e = json.loads(line)
                self.jm[e["id"]] = e
        self.pivot = defaultdict(list)
        with (DATA / "wiktionary_ja_it.jsonl").open(encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                self.pivot[d["ja"]].append(d)
        self.mt = {}  # glossa inglese -> italiano, da translate_glosses_ja.py (facoltativo)
        mt_path = DATA / "glosses_en_it.jsonl"
        if mt_path.exists():
            with mt_path.open(encoding="utf-8") as f:
                self.mt = {d["en"]: d["it"] for d in map(json.loads, f)}
        # lemma -> lettura più frequente (per distinguere le omografie nelle frasi)
        self.main_reading = {}
        for r in all_rows:
            self.main_reading.setdefault(r["lemma"], r["reading"])
        self.sent = []   # (jp, it, pivot, {token completi})
        self.idx = defaultdict(list)
        with (DATA / "tatoeba_ja_it.tsv").open(encoding="utf-8") as f:
            for line in f:
                kind, jp, it, words = line.rstrip("\n").split("\t")
                toks = set(words.split())
                i = len(self.sent)
                self.sent.append((jp, it, kind == "pivot", toks))
                for head in {TOKEN.match(t).group(1) for t in toks if TOKEN.match(t)}:
                    self.idx[head].append(i)

    # ----------------------------------------------------------- traduzione
    def italian(self, row, jm):
        cands = []
        # il pivot non vale per grammatica (particelle, ausiliari, suffissi, prefissi), dove darebbe
        # traduzioni fuorvianti, né per le letture secondarie di una parola con più letture
        if row["pos"] in ("part", "aux", "suff", "pref") or self.main_reading.get(row["lemma"]) != row["reading"]:
            return []
        for key in dict.fromkeys((row["lemma"], row["term"], row["reading"])):
            cands += self.pivot.get(key, [])
        if row["pos"] == "verb":
            cands = [c for c in cands if c["pos"] == "verb"]
        glosses = {strip_gloss(g) for s in (jm["senses"] if jm else []) for g in s["gloss"]}
        score, order = Counter(), {}
        for c in cands:
            weight = 3 if c["en"].lower() in glosses else 1
            for w in c["it"][:4]:
                if len(w.split()) <= 4:
                    score[w] += weight
                    order.setdefault(w, len(order))
        ranked = sorted(score, key=lambda w: (-score[w], order[w]))
        return ranked[:3]

    # ---------------------------------------------------------------- info
    def info(self, row, jm):
        first = jm["senses"][0] if jm else None
        tags = set(first["pos"]) if first else set()
        pos = row["pos"]
        text = POS_IT.get(pos, "")
        cls = verb_class(row["jm_pos"]) if pos == "verb" else None
        if pos == "verb":
            if cls in ("v1", "v1-s"):
                text = "verbo ichidan (る)"
            elif cls and cls.startswith("v5"):
                key = cls[2:3]
                text = f"verbo godan ({GODAN_END.get(key, '')})" + (" irregolare" if cls in ("v5k-s", "v5r-i", "v5u-s", "v5aru") else "")
            elif cls == "vk":
                text = "verbo irregolare (来る)"
            elif cls and cls.startswith("vs"):
                text = "verbo in する"
            if "vt" in tags and "vi" not in tags:
                text += ", transitivo"
            elif "vi" in tags and "vt" not in tags:
                text += ", intransitivo"
            elif "vi" in tags and "vt" in tags:
                text += ", transitivo e intransitivo"
        elif pos == "noun":
            if "ctr" in tags:
                text = "contatore"
            if "vs" in tags:
                text += "; con する diventa verbo"
            if "adj-no" in tags:
                text += "; con の fa da aggettivo"
        elif pos == "adj_na" and "adj-no" in tags:
            text += " (anche con の)"
        if first and "uk" in first["misc"]:
            text += "; di solito scritto in kana"
        return text

    # ------------------------------------------------------------- esempi
    def examples(self, row):
        lemma, reading = row["lemma"], row["reading"]
        cands = set(self.idx.get(lemma, []))
        top = self.main_reading.get(lemma) == reading
        keep = []
        for i in cands:
            toks = self.sent[i][3]
            if f"{lemma}({reading})" in toks or (top and lemma in toks):
                keep.append(i)
        ranked = sorted(keep, key=lambda i: (self.sent[i][2], abs(len(self.sent[i][0]) - 16), i))
        out, seen = [], set()
        for i in ranked:
            jp, it, pivot, _ = self.sent[i]
            if jp in seen or it in seen:
                continue
            seen.update((jp, it))
            out.append({"de": jp, "it": it, "pivot": pivot})  # "de" resta il nome del campo del formato comune
            if len(out) == 5:
                break
        return out

    # -------------------------------------------------------------- voce
    def entry(self, row):
        jm = self.jm.get(int(row["jmdict_id"])) if row["jmdict_id"] else None
        it = self.italian(row, jm)
        tr_source = ""
        if row["pos"] in ("part", "aux", "conj", "suff", "pref") and row["lemma"] in GRAMMAR_IT:
            translation, tr_source = GRAMMAR_IT[row["lemma"]], "hand"
        elif it:
            translation, tr_source = ", ".join(it), "pivot"
        else:
            mt = [self.mt[g] for g in glosses_for(jm) if g in self.mt] if jm else []
            if mt:
                translation, tr_source = ", ".join(dict.fromkeys(mt)), "mt"
            elif row["english"]:
                translation, tr_source = "(EN) " + row["english"], "en"
            else:
                translation = ""
        exs = self.examples(row)
        conj = []
        if row["pos"] == "verb":
            cls = verb_class(row["jm_pos"])
            for form in self.forms:
                res = conjugate(row["term"], row["reading"], cls, form) if cls else None
                if res:
                    conj.append({"form": form, "term": res[0], "kana": res[1]})
        return {"lemma": f"{row['lemma']}|{row['reading']}", "term": row["term"], "reading": row["reading"],
                "translation": translation, "info": self.info(row, jm),
                "examples": [{"de": e["de"], "it": e["it"]} for e in exs], "conjugations": conj,
                "_pivot": sum(e["pivot"] for e in exs), "_tr": tr_source,
                "_found": jm is not None}

    def run(self, rows):
        return {f"{r['lemma']}|{r['reading']}": self.entry(r) for r in rows}, []
