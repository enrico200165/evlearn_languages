"""Contenuti delle note da sorgenti gratuite, senza modelli a pagamento.

Sorgenti (preparate da extract_wiktionary.py e prepare_tatoeba.py):
  - data/wiktionary_core5000.jsonl  Wiktionary tedesco (CC BY-SA): traduzioni italiane,
                                    genere, plurale, forme dei verbi, casi richiesti.
  - data/tatoeba_de_it.tsv          Tatoeba (CC BY 2.0 FR): frasi tedesche con traduzione
                                    italiana, usate come esempi.

FreeGenerator ha la stessa interfaccia di Generator in make_anki_notes.py (run(rows)) e
restituisce voci con gli stessi campi. Le coniugazioni sono costruite con regole a partire
dalle forme principali del Wiktionary (1ª-3ª persona del presente, preterito, Partizip II,
ausiliare, imperativo), non scritte da un modello.

Limiti noti, segnalati nelle note con tag e in problems.tsv:
  - tag tr_en: il Wiktionary non ha una traduzione italiana, la traduzione è l'inglese;
  - tag ex_pivot: almeno un esempio ha la traduzione italiana ottenuta passando per
    l'inglese (Tatoeba collega tedesco e italiano tramite una frase inglese);
  - gli esempi sono solo frasi Tatoeba che contengono una forma della parola: per le
    parole rare possono essere meno di cinque;
  - "construction" è compilato solo per i casi (with-dative ecc.) che il Wiktionary marca.
"""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"

POS_MAP = {"noun": {"noun"}, "verb": {"verb"}, "adj": {"adj"}, "adv": {"adv"}, "prep": {"prep", "postp"},
           "pron": {"pron", "det"}, "conj": {"conj"}, "num": {"num"}, "part": {"particle"},
           "interj": {"intj"}, "art": {"det"}}
POS_IT = {"adv": "avverbio", "prep": "preposizione", "pron": "pronome", "conj": "congiunzione", "num": "numerale",
          "part": "particella", "interj": "interiezione", "art": "articolo", "adj": "aggettivo", "noun": "sostantivo",
          "verb": "verbo"}
GENDER = {"masculine": "m.", "feminine": "f.", "neuter": "n."}
ARTICLE_GENDER = {"der": "m.", "die": "f.", "das": "n."}
CASES = {"with-accusative": "Akkusativ", "with-dative": "Dativ", "with-genitive": "Genitiv"}
REFLEXIVE = ("mich", "dich", "sich", "uns", "euch", "sich")
PERSONS = ("ich", "du", "er/sie/es", "wir", "ihr", "sie/Sie")
WORD = re.compile(r"[^\W\d_]+")


def first(seq, default=""):
    return seq[0] if seq else default


class FreeGenerator:
    """Stessa interfaccia di Generator (run, tokens, model, client)."""

    model = "free"
    client = None
    anthropic = None

    def __init__(self, tenses):
        self.tenses = tenses
        self.tokens = [0, 0]
        self.wik = defaultdict(list)
        with (DATA / "wiktionary_core5000.jsonl").open(encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                self.wik[d["word"]].append(d)
        self.sent = []  # (de, it, pivot, tokens_lc)
        self.idx = defaultdict(list)     # token esatto -> frasi
        self.idx_lc = defaultdict(list)  # token minuscolo -> frasi
        with (DATA / "tatoeba_de_it.tsv").open(encoding="utf-8") as f:
            for line in f:
                kind, de, it = line.rstrip("\n").split("\t")
                toks = WORD.findall(de)
                if not 3 <= len(toks) <= 14:
                    continue
                i = len(self.sent)
                self.sent.append((de, it, kind == "pivot", {t.lower() for t in toks}))
                for t in set(toks):
                    self.idx[t].append(i)
                for t in {t.lower() for t in toks}:
                    self.idx_lc[t].append(i)

    # ---------------------------------------------------------------- selezione
    def records(self, row):
        recs = self.wik.get(row["lemma"], [])
        want = POS_MAP.get(row["pos"])
        if want:
            chosen = [r for r in recs if r["pos"] in want]
        else:
            chosen = [r for r in recs if r["pos"] not in ("name", "abbrev", "suffix", "unknown")]
        if row["pos"] == "noun" and len(chosen) > 1 and row["article"]:
            art = row["article"].split("/")[0].strip()
            same = [r for r in chosen if any(f["article"] == art and "nominative" in f["tags"]
                                             and "singular" in f["tags"] for f in r["forms"])]
            chosen = same or chosen
        return chosen

    @staticmethod
    def sense_tags(recs):
        out = []
        for r in recs:
            for s in r["senses"]:
                out += s["tags"]
        return out

    # ------------------------------------------------------------------- campi
    def noun_info(self, row, recs):
        rec = recs[0] if recs else None
        gender = ""
        if rec:
            gender = first([GENDER[t] for t in rec["tags"] if t in GENDER])
        gender = gender or ARTICLE_GENDER.get(row["article"].split("/")[0].strip(), "")
        plural = ""
        if rec:
            plural = first([(f["article"] + " " if f["article"] else "") + f["form"] for f in rec["forms"]
                            if "nominative" in f["tags"] and "plural" in f["tags"]])
        text = "sostantivo" + (f" {gender}" if gender else "")
        if plural:
            text += f"; pl. {plural}"
        elif rec:
            text += "; senza plurale"
        return text

    def adj_info(self, recs):
        comp = sup = ""
        if recs:
            comp = first([f["form"] for f in recs[0]["forms"] if f["tags"] == ["comparative"]])
            sup = first([f["form"] for f in recs[0]["forms"] if f["tags"] == ["superlative"]])
        text = "aggettivo"
        if comp and sup:
            text += f"; comp. {comp}, sup. {sup}"
        return text

    def construction(self, recs):
        lines = []
        tags = self.sense_tags(recs)
        cases = [CASES[t] for t in dict.fromkeys(tags) if t in CASES]
        if cases:
            lines.append(" / ".join(f"+ {c}" for c in cases))
        return "\n".join(dict.fromkeys(lines))

    # ------------------------------------------------------------------- verbi
    def verb_data(self, row, recs):
        """Forme principali dal Wiktionary, o None se non ci sono abbastanza dati."""
        if not recs:
            return None
        rec = recs[0]
        forms = rec["forms"]
        tag = lambda *t: [f["form"] for f in forms if f["tags"] == list(t)]
        present, past = tag("present"), tag("past")
        part2 = [f["form"] for f in forms if "participle-2" in f["tags"]]
        if part2 and part2[0] == row["lemma"]:  # modali: "können" -> "gekonnt" (da "gekonnt haben")
            alt = [f["form"].rsplit(" ", 1)[0] for f in forms if f["tags"] == ["active", "infinitive", "perfect"]]
            part2 = alt or part2
        aux = []
        for f in forms:
            if f["tags"] == ["auxiliary", "perfect"] and f["form"] in ("haben", "sein") and f["form"] not in aux:
                aux.append(f["form"])
        senses = [s for r in recs for s in r["senses"] if s["glosses"]]
        reflexive_only = bool(senses) and all("reflexive" in s["tags"] for s in senses)
        reflexive_any = any("reflexive" in s["tags"] for s in senses)
        inf = row["lemma"]
        prefix = ""
        if present:
            toks = present[0].split()
            if len(toks) > 1 and inf.startswith(toks[-1]):
                prefix = toks[-1]
        return {"inf": inf, "present": present[:3], "past": first(past), "participle": first(part2),
                "aux": aux, "subj": first(tag("subjunctive-ii")), "imp_sg": first([x.rstrip("!") for x in tag("imperative", "singular")]),
                "imp_pl": min([x.rstrip("!") for x in tag("imperative", "plural")], key=len, default=""), "prefix": prefix,
                "reflexive_only": reflexive_only, "reflexive_any": reflexive_any}

    @staticmethod
    def stem(inf):
        return inf[:-2] if inf.endswith("en") else inf[:-1]

    @staticmethod
    def with_pron(form, person, reflexive):
        """Inserisce il pronome riflessivo dopo il verbo coniugato ('fange an' -> 'fange mich an')."""
        if not reflexive:
            return form
        toks = form.split()
        return " ".join([toks[0], REFLEXIVE[person], *toks[1:]])

    def plural_inf(self, v):
        """Forma di wir/sie: infinito; con prefisso separabile 'fangen an'."""
        if v["prefix"]:
            return v["inf"][len(v["prefix"]):] + " " + v["prefix"]
        return v["inf"]

    @staticmethod
    def past_forms(past):
        """ich..sie del preterito dalla 1ª/3ª persona (prima parola; il resto è il prefisso separabile)."""
        toks = past.split()
        p, rest = toks[0], toks[1:]
        if p.endswith("e"):                      # debole/misto: spürte -> spürtest, spürten, spürtet
            du, wir, ihr = p + "st", p + "n", p + "t"
        elif re.search(r"(t|d)$", p):            # fand -> fandest, fanden, fandet
            du, wir, ihr = p + "est", p + "en", p + "et"
        elif re.search(r"(s|ß|x|z)$", p):        # las -> last, lasen, last
            du, wir, ihr = p + "t", p + "en", p + "t"
        else:                                    # fuhr -> fuhrst, fuhren, fuhrt
            du, wir, ihr = p + "st", p + "en", p + "t"
        return [" ".join([f, *rest]) for f in (p, du, p, wir, ihr, wir)]

    def conjugation(self, tense, v):
        """Righe di una coniugazione o [] se mancano le forme."""
        refl = v["reflexive_only"]
        inf = v["inf"]
        if tense == "presente":
            if len(v["present"]) < 3:
                return []
            if inf == "sein":
                forms = ["bin", "bist", "ist", "sind", "seid", "sind"]
            else:
                ihr = v["imp_pl"] or (self.stem(inf) + "t")
                if v["prefix"] and not ihr.endswith(v["prefix"]):
                    ihr = f"{ihr} {v['prefix']}"
                plural = self.plural_inf(v)
                forms = [v["present"][0], v["present"][1], v["present"][2], plural, ihr, plural]
            return [f"{PERSONS[i]} {self.with_pron(forms[i], i, refl)}" for i in range(6)]
        if tense == "preterito":
            if not v["past"]:
                return []
            forms = self.past_forms(v["past"])
            return [f"{PERSONS[i]} {self.with_pron(forms[i], i, refl)}" for i in range(6)]
        if tense == "perfetto":
            if not v["participle"] or not v["aux"]:
                return []
            haben = ["habe", "hast", "hat", "haben", "habt", "haben"]
            sein = ["bin", "bist", "ist", "sind", "seid", "sind"]
            a = haben if v["aux"][0] == "haben" else sein
            return [f"{PERSONS[i]} {a[i]} " + (REFLEXIVE[i] + " " if refl else "") + v["participle"] for i in range(6)]
        if tense == "futuro":
            werden = ["werde", "wirst", "wird", "werden", "werdet", "werden"]
            return [f"{PERSONS[i]} {werden[i]} " + (REFLEXIVE[i] + " " if refl else "") + inf for i in range(6)]
        if tense == "congiuntivo2":
            s = v["subj"]
            if not s:
                return []
            if inf == "sein":
                forms = ["wäre", "wärst", "wäre", "wären", "wäret", "wären"]
            else:
                toks = s.split()
                p, rest = toks[0], toks[1:]
                wir = p + ("n" if p.endswith("e") else "en")
                forms = [" ".join([f, *rest]) for f in (p, p + "st", p, wir, p + "t", wir)]
            return [f"{PERSONS[i]} {self.with_pron(forms[i], i, refl)}" for i in range(6)]
        if tense == "imperativo":
            if not v["imp_sg"] or not v["imp_pl"]:
                return []
            prefix = v["prefix"]
            sie = self.plural_inf(v).split()
            sie = " ".join([sie[0], "Sie", *sie[1:]])
            pl = v["imp_pl"] if not prefix or v["imp_pl"].endswith(prefix) else f"{v['imp_pl']} {prefix}"
            return [v["imp_sg"] + "!", pl + "!", sie + "!"]
        return []

    # ----------------------------------------------------------------- esempi
    def examples(self, row, recs, forms_v):
        pos = row["pos"]
        if not recs:
            return []
        prefix = forms_v["prefix"] if forms_v else ""
        skip_tags = {"abbreviation", "obsolete", "auxiliary", "variant"}
        single, pairs = set(), []  # forme in una parola; (radice, prefisso) dei verbi separabili
        for r in recs[:1]:
            for f in r["forms"]:
                if skip_tags & set(f["tags"]):
                    continue
                parts = f["form"].rstrip("!").split()
                if len(parts) == 1 and not (prefix and "finite" in f["tags"]):
                    single.add(parts[0])
                elif prefix and len(parts) == 2 and parts[1] == prefix:
                    pairs.append((parts[0].lower(), prefix))
        single.add(row["lemma"])
        if pos == "noun":
            cands = {i for t in single if t[:1].isupper() for i in self.idx.get(t, [])}
        else:
            cands = {i for t in single for i in self.idx_lc.get(t.lower(), [])}
        for stem, pre in set(pairs):
            for i in self.idx_lc.get(stem, []):
                if pre in self.sent[i][3]:
                    cands.add(i)
        ranked = sorted(cands, key=lambda i: (self.sent[i][2], abs(len(self.sent[i][0].split()) - 8), i))
        out, seen = [], set()
        for i in ranked:
            de, it, pivot, _ = self.sent[i]
            if it in seen or de in seen:
                continue
            seen.update((it, de))
            out.append({"de": de, "it": it, "pivot": pivot})
            if len(out) == 5:
                break
        return out

    # ------------------------------------------------------------------- voce
    def entry(self, row):
        lemma, pos = row["lemma"], row["pos"]
        recs = self.records(row)
        it = []
        for r in recs:
            for t in r["it"]:
                if t not in it:
                    it.append(t)
        translation = ", ".join(it[:3])
        english_only = False
        if not translation and row["english"]:
            translation, english_only = "(EN) " + row["english"], True
        v = self.verb_data(row, recs) if pos == "verb" else None

        term = lemma
        if pos == "noun":
            art = row["article"]
            if not art and recs:
                art = first([f["article"] for f in recs[0]["forms"]
                             if f["article"] and "nominative" in f["tags"] and "singular" in f["tags"]])
            term = f"{art} {lemma}".strip()
        elif v and v["reflexive_only"]:
            term = "sich " + lemma

        if pos == "noun":
            info = self.noun_info(row, recs)
        elif pos == "adj":
            info = self.adj_info(recs)
        elif pos == "verb":
            bits = ["verbo"]
            if v and v["past"]:
                base = v["inf"][len(v["prefix"]):] if v["prefix"] else v["inf"]
                weak = v["past"].split()[0].startswith(self.stem(base)) and v["past"].split()[0].endswith("te")
                bits.append("debole (regolare)" if weak else "irregolare (forte o misto)")
            if v and v["prefix"]:
                bits.append(f"separabile ({v['prefix']})")
            if v and v["reflexive_any"]:
                bits.append("riflessivo" if v["reflexive_only"] else "anche riflessivo")
            info = " ".join(bits[:1]) + (", " + ", ".join(bits[1:]) if bits[1:] else "")
        else:
            info = POS_IT.get(pos, "")

        exs = self.examples(row, recs, v)
        out = {"lemma": lemma, "term": term, "translation": translation, "hint": "", "info": info,
               "construction": self.construction(recs), "examples": [{"de": e["de"], "it": e["it"]} for e in exs],
               "present": "", "preterite": "", "participle": "", "aux": "", "conjugations": [],
               "_pivot": sum(e["pivot"] for e in exs), "_en": english_only, "_found": bool(recs)}
        if v:
            if v["present"][2:3]:
                out["present"] = "er " + v["present"][2]
            if v["past"]:
                out["preterite"] = "er " + v["past"]
            out["participle"] = v["participle"]
            out["aux"] = "/".join(v["aux"])
            for t in self.tenses:
                lines = self.conjugation(t, v)
                if lines:
                    out["conjugations"].append({"tense": t, "lines": lines})
        return out

    def run(self, rows):
        return {r["lemma"]: self.entry(r) for r in rows}, []
