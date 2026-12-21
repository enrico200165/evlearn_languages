#!/usr/bin/env python3
"""Lista Core 5000 tedesca: voci Goethe B1 completate con la lista di frequenza.

Richiede pdftotext (poppler-utils). Uso: python3 build_core_5000.py
"""
import collections, csv, html, re, subprocess
from pathlib import Path

DATA = next(p for p in Path(__file__).resolve().parents if (p / "data").is_dir()) / "data"
PDF = DATA / "Goethe/Goethe-Zertifikat_B1_Wortliste.pdf"
FREQ = DATA / "git-repository_fercho111-5000-wordlist-de/german_vocab_5009.csv"
OUT = DATA / "core_5000_de.csv"
TOTAL = 5000
SKIP = {"SPD", "CDU", "CSU", "FDP", "AfD", "SPÖ", "DDR", "BGB", "HGB"}  # partiti e codici
ALIAS = {"jeder": "jede", "welcher": "welch", "drin": "darin"}  # stessa parola, grafie diverse


def headword(word):
    """'gern, gerne' -> 'gern'; 'bewerben (sich)' -> 'bewerben'."""
    word = re.sub(r"\(.*?\)", "", word).split(",")[0].strip()
    return ALIAS.get(word, word)


def b1_entries():
    xml = subprocess.run(["pdftotext", "-bbox", str(PDF), "-"], capture_output=True,
                         text=True, check=True).stdout
    for pno, page in enumerate(xml.split("<page ")[1:], 1):
        if pno < 16:  # la lista alfabetica inizia a pagina 16
            continue
        words = [(float(x), float(y), html.unescape(t)) for x, y, t in re.findall(
            r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="[\d.]+" yMax="[\d.]+">([^<]*)<', page)]
        words = [w for w in words if 70 < w[1] < 790]
        nums = collections.Counter(round(x) for x, _, t in words if re.fullmatch(r"\d\.", t))
        for lo, hi in ((0, 297), (297, 600)):  # due colonne per pagina
            cols = [n for n in nums if lo <= n < hi]
            if not cols:
                continue
            num = min(sorted(cols, key=lambda n: -nums[n])[:2])
            start = 0 if lo == 0 else num - 105
            lines = collections.defaultdict(list)
            for x, y, t in words:
                if start <= x < num - 3:
                    lines[round(y)].append((x, t))
            prev, block = -99, []
            for y in sorted(lines):
                if y - prev > 14 and block:
                    yield block
                    block = []
                block.append(" ".join(t for _, t in sorted(lines[y])))
                prev = y
            if block:
                yield block


def b1_words():
    found = {}
    for block in b1_entries():
        is_verb = bool(re.search(r"\b(hat|ist) \w", " ".join(block)))
        heads = [block[0]] + [l for l in block[1:] if re.match(r"(der|die|das) ", l)]
        for head in heads:
            # voci solo austriache o svizzere
            if re.search(r"\((A|CH|A, ?CH)\)", head):
                continue
            head = re.sub(r"\(.*?\)|→.*", "", head).strip()
            m = re.match(r"((?:der|die|das)(?:/(?:der|die|das))?) +([^,;]+)", head)
            art, lemma = (m.group(1), m.group(2)) if m else ("", re.split(r"[,;/]", head)[0])
            lemma = re.sub(r"^sich ", "", lemma.strip()).strip(" .!?")
            lemma = re.sub(r" (D|nimmt fest|Per-)$", "", lemma).strip()
            if len(lemma) < 2 or not re.fullmatch(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß\- ]*", lemma):
                continue
            if lemma.endswith("-"):  # "ander-", "heraus-": forme non autonome
                continue
            pos = "noun" if art else "verb" if is_verb and lemma.endswith("n") else ""
            found.setdefault(headword(lemma), (art, pos))
    # femminili in -in quando esiste già il maschile
    umlaut = str.maketrans("ÄäÖöÜü", "AaOoUu")
    males = {l.translate(umlaut) for l in found}
    return {l: v for l, v in found.items()
            if not (v[0] == "die" and l.endswith("in") and
                    ({l[:-2].translate(umlaut), l[:-2].translate(umlaut) + "e"} & males))}


def main():
    freq = {}
    with FREQ.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            word = headword(r["word"])
            if word not in SKIP:
                freq.setdefault(word, r)  # prima occorrenza: rango migliore
    b1 = b1_words()
    ranked = sorted(freq, key=lambda w: int(freq[w]["id"]))
    extra = [w for w in ranked if w not in b1][:TOTAL - len(b1)]
    rank = lambda w: int(freq[w]["id"]) if w in freq else 10**6
    # le voci B1 senza rango restano entro le prime 3000
    fill = max(3000 - len(b1), 0)
    first = sorted(list(b1) + extra[:fill], key=lambda w: (rank(w), w.lower()))
    words = first + extra[fill:]
    with OUT.open("w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["n", "lemma", "article", "pos", "english", "freq_rank", "level", "source"])
        for n, w in enumerate(words, 1):
            r = freq.get(w, {})
            art, pos = b1.get(w, ("", ""))
            art = art or r.get("gender", "")
            source = "B1+freq" if w in b1 and r else "B1" if w in b1 else "freq"
            out.writerow([n, w, art, r.get("pos") or pos, r.get("translation", ""),
                          r.get("id", ""), f"Core-{(n - 1) // 1000 + 1}000", source])
    c = collections.Counter("B1+freq" if w in b1 and w in freq else "B1" if w in b1 else "freq" for w in words)
    print(len(words), len(set(words)), dict(c), "B1:", len(b1))


if __name__ == "__main__":
    main()
