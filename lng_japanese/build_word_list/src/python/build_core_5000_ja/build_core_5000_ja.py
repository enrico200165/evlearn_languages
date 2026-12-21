#!/usr/bin/env python3
"""Lista Core 5000 giapponese: le 5000 parole più frequenti del BCCWJ, unite a JMdict.

Fonti (gratuite):
  - BCCWJ, lista di frequenza delle "short unit words" (NINJAL), libera per ricerca e
    didattica: https://clrd.ninjal.ac.jp/bccwj/en/freq-list.html  (dati: DOI 10.15084/00003218)
    file: BCCWJ_frequencylist_suw_ver1_0.tsv
  - JMdict (EDRDG, licenza CC BY-SA): http://ftp.edrdg.org/pub/Nihongo/JMdict.gz

Uso:  python3 build_core_5000_ja.py <BCCWJ_frequencylist_suw_ver1_0.tsv> <JMdict.gz>

Scrive in lng_japanese/data/:
  core_5000_ja.csv           n, lemma, reading, term, pos, jm_pos, jmdict_id, uk, english,
                             freq_rank, level, source, category
  jmdict_core5000_ja.jsonl   voci JMdict collegate alle parole (sensi, glosse inglesi, tag)

Regole di selezione:
  - una voce per coppia (lemma, lettura); si tiene la riga più frequente;
  - esclusi simboli, nomi propri (tranne i nomi di paesi) e righe senza lettura;
  - restano particelle, ausiliari, suffissi e prefissi: sono parole da studiare;
  - il livello è la posizione: Core-1000 per le prime 1000, e così via.
"""
import csv
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from categories_ja import category_for  # noqa: E402

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
TOTAL = 5000

POS_MAP = [  # (prefisso del tag BCCWJ, codice)
    ("名詞-数詞", "num"), ("名詞-固有名詞-地名-国", "noun"), ("名詞", "noun"), ("代名詞", "pron"),
    ("動詞", "verb"), ("形容詞", "adj"), ("形状詞", "adj_na"), ("副詞", "adv"), ("連体詞", "adnom"),
    ("接続詞", "conj"), ("感動詞", "interj"), ("助詞", "part"), ("助動詞", "aux"),
    ("接尾辞", "suff"), ("接頭辞", "pref"),
]
# famiglie di tag JMdict compatibili con ciascun codice (per scegliere la voce giusta)
JM_FAMILY = {
    "noun": ("n", "n-adv", "n-t", "n-suf", "n-pref", "ctr", "vs", "adj-no"), "num": ("num", "n", "ctr"),
    "pron": ("pn", "n"), "verb": ("v",), "adj": ("adj-i",), "adj_na": ("adj-na", "adj-no", "adj-t", "n"),
    "adv": ("adv", "adv-to", "n-adv"), "adnom": ("adj-pn",), "conj": ("conj",), "interj": ("int",),
    "part": ("prt", "conj", "suf"), "aux": ("aux", "aux-v", "aux-adj", "prt"), "suff": ("suf", "n-suf", "ctr"),
    "pref": ("pref", "n-pref"),
}


LETTERS = re.compile(r"^[぀-ヿ一-鿿々〆ー]+$")  # solo kana e kanji
KATAKANA = re.compile(r"^[゠-ヿー]+$")


def to_hira(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def pos_code(bccwj_pos):
    for prefix, code in POS_MAP:
        if bccwj_pos.startswith(prefix):
            return code
    return None


# ------------------------------------------------------------------- BCCWJ
def read_bccwj(path):
    csv.field_size_limit(10 ** 9)
    seen, out = set(), []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f, delimiter="\t")
        next(reader)
        for row in reader:
            rank, lform, lemma, pos, sub, wtype = int(row[0]), row[1], row[2], row[3], row[4], row[5]
            code = pos_code(pos)
            if code is None or wtype == "記号" or not lform or not lemma or not LETTERS.match(lemma):
                continue
            if pos.startswith("名詞-固有名詞") and not pos.startswith("名詞-固有名詞-地名-国"):
                continue
            key = (lemma, lform)
            if key in seen:
                continue
            seen.add(key)
            # le parole scritte in katakana (prestiti) mantengono la lettura in katakana
            reading = lform if KATAKANA.match(lemma) else to_hira(lform)
            out.append({"lemma": lemma, "reading": reading, "pos": code, "pos_bccwj": pos, "rank": rank})
            if len(out) >= TOTAL + 400:  # margine per le voci scartate dopo
                break
    return out


# ------------------------------------------------------------------- JMdict
def parse_entry(block):
    entry = {"id": int(re.search(r"<ent_seq>(\d+)", block).group(1)), "keb": [], "reb": [], "pri": False, "senses": []}
    for k in re.findall(r"<k_ele>(.*?)</k_ele>", block, re.S):
        entry["keb"].append(re.search(r"<keb>(.*?)</keb>", k).group(1))
        entry["pri"] = entry["pri"] or bool(re.search(r"<ke_pri>(ichi1|news1|spec1|gai1)", k))
    for r in re.findall(r"<r_ele>(.*?)</r_ele>", block, re.S):
        entry["reb"].append(re.search(r"<reb>(.*?)</reb>", r).group(1))
        entry["pri"] = entry["pri"] or bool(re.search(r"<re_pri>(ichi1|news1|spec1|gai1)", r))
    pos = []
    for s in re.findall(r"<sense>(.*?)</sense>", block, re.S):
        new_pos = re.findall(r"<pos>&(.*?);</pos>", s)
        if new_pos:
            pos = new_pos  # i tag di parte del discorso valgono anche per i sensi seguenti
        glosses = [g for g in re.findall(r'<gloss(?: xml:lang="(\w+)")?[^>]*>(.*?)</gloss>', s)
                   if g[0] in ("", "eng")]
        if not glosses:
            continue  # sensi con glosse solo in altre lingue
        entry["senses"].append({
            "pos": pos, "gloss": [g[1] for g in glosses],
            "misc": re.findall(r"<misc>&(.*?);</misc>", s), "field": re.findall(r"<field>&(.*?);</field>", s)})
    return entry


def read_jmdict(path, wanted):
    """Voci JMdict che hanno una scrittura o una lettura tra quelle cercate."""
    index = {}  # chiave (scrittura o lettura) -> [voci]
    with gzip.open(path, "rt", encoding="utf-8") as f:
        buf, inside = [], False
        for line in f:
            if "<entry>" in line:
                inside, buf = True, []
            if inside:
                buf.append(line)
            if "</entry>" in line:
                inside = False
                block = "".join(buf)
                keys = set(re.findall(r"<(?:keb|reb)>(.*?)</(?:keb|reb)>", block))
                if keys & wanted:
                    entry = parse_entry(block)
                    if entry["senses"]:
                        for k in keys & wanted:
                            index.setdefault(k, []).append(entry)
    return index


def pick_entry(row, index):
    """Sceglie la voce JMdict: stessa lettura, stessa famiglia grammaticale, voce comune."""
    cands = {e["id"]: e for e in index.get(row["lemma"], []) + index.get(row["reading"], [])}.values()
    best, best_score = None, -1
    for e in cands:
        score = 0
        if row["lemma"] in e["keb"] or row["lemma"] in e["reb"]:
            score += 2
        if row["reading"] in e["reb"]:
            score += 4
        tags = {t for s in e["senses"][:2] for t in s["pos"]}
        family = JM_FAMILY.get(row["pos"], ())
        if any(t == p or (p == "v" and t.startswith("v") and t not in ("vt", "vi", "vs", "vz")) for t in tags for p in family):
            score += 3
        if e["pri"]:
            score += 1
        if score > best_score:
            best, best_score = e, score
    return best if best_score >= 4 else None


def main(bccwj_path, jmdict_path):
    rows = read_bccwj(bccwj_path)
    wanted = {r["lemma"] for r in rows} | {r["reading"] for r in rows}
    index = read_jmdict(jmdict_path, wanted)
    out_rows, used = [], {}
    for r in rows:
        entry = pick_entry(r, index)
        r["entry"] = entry
        out_rows.append(r)
    out_rows = out_rows[:TOTAL]
    with (DATA / "core_5000_ja.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "lemma", "reading", "term", "pos", "jm_pos", "jmdict_id", "uk", "english",
                    "freq_rank", "level", "source", "category"])
        for n, r in enumerate(out_rows, 1):
            e = r["entry"]
            first = e["senses"][0] if e else None
            uk = bool(first and "uk" in first["misc"])
            term = r["reading"] if uk and r["lemma"] != r["reading"] else r["lemma"]
            jm_pos = ",".join(first["pos"]) if first else ""
            english = "; ".join("/".join(s["gloss"][:2]) for s in e["senses"][:3]) if e else ""
            if e:
                used[e["id"]] = e
            w.writerow([n, r["lemma"], r["reading"], term, r["pos"], jm_pos, e["id"] if e else "", int(uk), english,
                        r["rank"], f"Core-{(n - 1) // 1000 + 1}000", "bccwj" + ("+jmdict" if e else ""),
                        category_for(r, e, n)])
    with (DATA / "jmdict_core5000_ja.jsonl").open("w", encoding="utf-8") as f:
        for e in used.values():
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    matched = sum(1 for r in out_rows if r["entry"])
    print(f"{len(out_rows)} parole, {matched} con voce JMdict, {len(out_rows) - matched} senza")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
