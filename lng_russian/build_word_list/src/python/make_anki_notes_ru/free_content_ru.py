"""Contenuti delle note russe da sorgenti gratuite, senza modelli di linguaggio.

Sorgenti (preparate da build_core_5000_ru.py, extract_wiktionary_ru_it.py, prepare_tatoeba_ru.py):
  - data/core_5000_ru.csv, data/wiktionary_core5000_ru.jsonl   parole, sensi, accento, flessione
  - data/wiktionary_ru_it.jsonl   coppie russo-italiano collegate tramite l'inglese
  - data/tatoeba_ru_it.tsv        frasi russe con traduzione italiana
  - data/glosses_en_it.jsonl      traduzione automatica delle glosse (translate_glosses_ru.py)

Tag di avviso: tr_hand (scritta a mano), tr_pivot, tr_mt (automatica, da rivedere),
tr_en (solo inglese), ex_pivot (esempio con traduzione ottenuta tramite l'inglese).
"""
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from grammar_it_ru import CONSTRUCTIONS, GRAMMAR_IT

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
ACCENT = "\u0301"
POS_IT = {"noun": "sostantivo", "adj": "aggettivo", "verb": "verbo", "adv": "avverbio", "pron": "pronome",
          "det": "determinante", "prep": "preposizione", "conj": "congiunzione", "part": "particella",
          "intj": "interiezione", "num": "numerale"}
CASES = {"nominative": "nominativo", "genitive": "genitivo", "dative": "dativo", "accusative": "accusativo",
         "instrumental": "strumentale", "prepositional": "prepositivo"}
FORMS = ("presente", "passato", "imperativo")


def plain(text):
    return text.replace(ACCENT, "")


def yo(text):
    return plain(text).replace("ё", "е")


def clean_gloss(gloss):
    """Toglie note tra parentesi e reggenze, per tradurre solo il significato."""
    for _ in range(3):
        gloss = re.sub(r"\([^()]*\)|\[[^\[\]]*\]", "", gloss)
    return re.sub(r"\s+", " ", gloss).strip(" ;,:.")


def glosses_for(entry, limit=3):
    """Le glosse inglesi da tradurre: la prima accezione dei primi sensi."""
    out = []
    for sense in entry["senses"]:
        gloss = clean_gloss(sense["gloss"]).split(";")[0].strip()
        if gloss and len(gloss) <= 80 and gloss.lower() not in {o.lower() for o in out}:
            out.append(gloss)
        if len(out) == limit:
            break
    return out


def gloss_words(entry):
    """Espressioni inglesi dei primi sensi, per confrontarle con la voce inglese del pivot."""
    out = set()
    for sense in entry["senses"][:4]:
        for part in re.split(r"[;,]", clean_gloss(sense["gloss"]).lower()):
            out.add(re.sub(r"^(to|a|an|the) ", "", part.strip()))
    return out


def find_form(entry, wanted, excluded=()):
    """Prima forma che ha tutti i tag richiesti e nessuno degli esclusi."""
    for form, tags in entry["forms"]:
        if set(wanted) <= set(tags) and not set(excluded) & set(tags) and form != "-":
            return form
    return ""


def aspect_of(entry):
    for _, tags in entry["forms"]:
        if "canonical" in tags:
            got = [a for a in ("imperfective", "perfective") if a in tags]
            if got:
                return got
    m = re.search(r"\)\s*(impf|pf)(\s+or\s+(impf|pf))?", entry["head"])
    if not m:
        return []
    return sorted({"imperfective" if x == "impf" else "perfective" for x in (m.group(1), m.group(3)) if x})


def conjugate(entry, aspects):
    """{forma: [righe]} dalla tabella di coniugazione del Wiktionary."""
    out = {}
    tense = "present" if "imperfective" in aspects else "future"
    persons = [("я", "first-person", "singular"), ("ты", "second-person", "singular"),
               ("он/она", "third-person", "singular"), ("мы", "first-person", "plural"),
               ("вы", "second-person", "plural"), ("они", "third-person", "plural")]
    lines = [(who, find_form(entry, (tense, person, number), ("participle",))) for who, person, number in persons]
    lines = [f"{who} {form}" for who, form in lines if form and " " not in form]
    if lines:
        out["presente"] = lines
    past = [("он", ("masculine", "past", "singular")), ("она", ("feminine", "past", "singular")),
            ("оно", ("neuter", "past", "singular")), ("они", ("past", "plural"))]
    lines = [(who, find_form(entry, tags, ("participle", "adverbial"))) for who, tags in past]
    lines = [f"{who} {form}" for who, form in lines if form]
    if lines:
        out["passato"] = lines
    imp = [(who, find_form(entry, ("imperative", number, "second-person"))) for who, number in
           (("ты", "singular"), ("вы", "plural"))]
    lines = [f"({who}) {form}" for who, form in imp if form]
    if lines:
        out["imperativo"] = lines
    return out


class RussianGenerator:
    def __init__(self, forms):
        self.forms = forms
        self.wk = {}
        with (DATA / "wiktionary_core5000_ru.jsonl").open(encoding="utf-8") as f:
            for line in f:
                e = json.loads(line)
                pos = "part" if e["pos"] == "particle" else e["pos"]
                self.wk[(e["word"], pos)] = e
        self.pivot = defaultdict(list)
        with (DATA / "wiktionary_ru_it.jsonl").open(encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                self.pivot[d["ru"]].append(d)
        self.mt = {}
        mt_path = DATA / "glosses_en_it.jsonl"
        if mt_path.exists():
            with mt_path.open(encoding="utf-8") as f:
                self.mt = {d["en"]: d["it"] for d in map(json.loads, f)}
        self.sent = defaultdict(list)
        with (DATA / "tatoeba_ru_it.tsv").open(encoding="utf-8") as f:
            for line in f:
                key, kind, ru, it = line.rstrip("\n").split("\t")
                self.sent[key].append((ru, it, kind == "pivot"))

    def italian(self, row, entry):
        """Traduzioni pivot, solo dove la voce inglese è una delle glosse della parola russa."""
        kpos = {"prep": "prep", "intj": "intj", "det": "det"}.get(row["pos"], row["pos"])
        glosses = gloss_words(entry)
        score, order = Counter(), {}
        for c in self.pivot.get(yo(row["term"]), []):
            if c["pos"] != kpos or c["en"].lower() not in glosses:
                continue
            for rank, w in enumerate(c["it"][:4]):
                if len(w.split()) <= 4:
                    score[w] += 4 - rank
                    order.setdefault(w, len(order))
        return sorted(score, key=lambda w: (-score[w], order[w]))[:3]

    def info(self, row, entry):
        pos = row["pos"]
        parts = [POS_IT.get(pos, "")]
        if pos == "noun":
            # la riga di intestazione ha la forma "кни́га • (kníga) f inan (genitive ...)"
            m = re.search(r"\)\s+((?:[mfn]\s+(?:or\s+)?)*[mfn])\b((?:\s+(?:anim|inan|pl|or))*)", entry["head"])
            genders, flags = (re.findall(r"\b[mfn]\b", m.group(1)), m.group(2).split()) if m else ([], [])
            if genders and "pl" not in flags:  # i pluralia tantum non hanno genere
                parts[0] += " " + "/".join(g + "." for g in genders)
            if "anim" in flags:
                parts[0] += ", animato"
            elif "inan" in flags:
                parts[0] += ", inanimato"
            if "indeclinable" in entry["head"]:
                parts.append("indeclinabile")
            elif "pl" in flags or "plural only" in entry["head"]:
                parts.append("solo plurale")
                form = find_form(entry, ("genitive", "plural"))
                if form:
                    parts.append(f"gen. {form}")
            else:
                for label, wanted, excluded in (("gen. sing.", ("genitive",), ("plural",)),
                                                ("nom. pl.", ("nominative", "plural"), ()),
                                                ("gen. pl.", ("genitive", "plural"), ())):
                    form = find_form(entry, wanted, excluded)
                    if form:
                        parts.append(f"{label} {form}")
        elif pos == "verb":
            aspects = aspect_of(entry)
            names = {"imperfective": "imperfettivo", "perfective": "perfettivo"}
            if aspects:
                parts[0] += " " + " e ".join(names[a] for a in aspects)
            table = next((f for f, t in entry["forms"] if "table-tags" in t), "")
            if "intransitive" in table:
                parts[0] += ", intransitivo"
            elif "transitive" in table:
                parts[0] += ", transitivo"
            if row["term"].endswith(("ся", "сь")):
                parts[0] += ", riflessivo"
            if len(aspects) == 1:
                other = "perfective" if aspects == ["imperfective"] else "imperfective"
                partner = []
                for form, tags in entry["forms"]:
                    if tags == [other]:
                        partner.append(form)
                if partner:
                    parts.append(f"{names[other]}: {', '.join(dict.fromkeys(partner))}")
        elif pos == "adj":
            for label, tag in (("comparativo", "comparative"), ("avverbio", "adverb")):
                form = find_form(entry, (tag,))
                if form:
                    parts.append(f"{label} {form}")
        return "; ".join(p for p in parts if p)

    def construction(self, row, entry):
        key = (row["pos"], row["term"])
        if key in CONSTRUCTIONS:
            return CONSTRUCTIONS[key]
        if row["pos"] not in ("verb", "adj", "noun"):
            return ""
        out = []
        for sense in entry["senses"][:3]:
            for note in re.findall(r"\[([^\[\]]*with[^\[\]]*)\]", sense["gloss"]):
                cases = [CASES[w] for w in re.findall(r"[a-z]+", note) if w in CASES]
                preps = re.findall(r"[а-яё]+", note)
                if cases:
                    line = " ".join(preps[:1] + ["+ " + " o ".join(dict.fromkeys(cases))])
                    meaning = clean_gloss(sense["gloss"]).split(";")[0]
                    if line not in {o.split(" (")[0] for o in out}:
                        out.append(f"{line} ({meaning})" if len(meaning) <= 40 else line)
        return "\n".join(out[:3])

    def entry(self, row):
        wk = self.wk[(row["term"], row["pos"])]
        key = (row["pos"], row["term"])
        if key in GRAMMAR_IT:
            translation, source = GRAMMAR_IT[key], "hand"
        elif it := self.italian(row, wk):
            translation, source = ", ".join(it), "pivot"
        elif mt := [self.mt[g] for g in glosses_for(wk) if g in self.mt]:
            translation, source = ", ".join({m.lower(): m for m in mt}.values()), "mt"
        else:
            translation, source = "(EN) " + row["english"], "en"
        examples = self.sent.get(f"{row['term']}|{row['pos']}", [])[:5]
        conj = []
        if row["pos"] == "verb":
            table = conjugate(wk, aspect_of(wk))
            for form in self.forms:
                if form in table:
                    label = "futuro" if form == "presente" and "imperfective" not in aspect_of(wk) else form
                    conj.append({"form": form, "label": label, "lines": table[form]})
        stressed = row["stressed"]
        return {"term": row["term"], "reading": stressed if stressed != row["term"] else "",
                "translation": translation, "construction": self.construction(row, wk), "info": self.info(row, wk),
                "examples": [{"de": ru, "it": it} for ru, it, _ in examples],  # "de": nome del formato comune
                "conjugations": conj, "_pivot": sum(p for _, _, p in examples), "_tr": source}

    def run(self, rows):
        return {f"{r['term']}|{r['pos']}": self.entry(r) for r in rows}
