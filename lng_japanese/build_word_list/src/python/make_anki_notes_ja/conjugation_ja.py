"""Coniugazione dei verbi giapponesi con regole, a partire dalla classe indicata da JMdict.

Classi (tag JMdict del primo senso del verbo):
  v1, v1-s      ichidan (食べる)
  v5u, v5u-s, v5k, v5k-s, v5g, v5s, v5t, v5n, v5b, v5m, v5r, v5r-i, v5aru   godan (per terminazione)
  vk            来る (si legge きます, こない, ...)
  vs-i, vs-s, vs-c, vz   verbi in する (anche i composti come 勉強する)

conjugate(term, reading, cls, form) restituisce (forma con kanji, forma in kana), oppure None se
la forma non è calcolabile. Le due righe coincidono quando il termine è già scritto in kana.
Forme: masu, te, ta, nai, potential, passive, causative, volitional, imperative, ba.
"""

# per terminazione godan: (stem in i, in a, in e, in o)
GODAN = {
    "う": ("い", "わ", "え", "お"), "く": ("き", "か", "け", "こ"), "ぐ": ("ぎ", "が", "げ", "ご"),
    "す": ("し", "さ", "せ", "そ"), "つ": ("ち", "た", "て", "と"), "ぬ": ("に", "な", "ね", "の"),
    "ぶ": ("び", "ば", "べ", "ぼ"), "む": ("み", "ま", "め", "も"), "る": ("り", "ら", "れ", "ろ"),
}
# terminazioni di て e た
TE_TA = {"う": ("って", "った"), "つ": ("って", "った"), "る": ("って", "った"), "む": ("んで", "んだ"),
         "ぶ": ("んで", "んだ"), "ぬ": ("んで", "んだ"), "く": ("いて", "いた"), "ぐ": ("いで", "いだ"),
         "す": ("して", "した")}

LABELS = {  # etichetta italiana della domanda
    "masu": "forma cortese (ます)", "te": "forma in て", "ta": "passato (た)", "nai": "negativo (ない)",
    "potential": "potenziale", "passive": "passivo", "causative": "causativo", "volitional": "volitivo (よう, おう)",
    "imperative": "imperativo", "ba": "condizionale (ば)",
}
FORMS = tuple(LABELS)


def verb_class(jm_pos):
    """Classe del verbo da una stringa di tag JMdict separati da virgola, o None."""
    for tag in jm_pos.split(","):
        if tag.startswith("v") and tag not in ("vt", "vi", "vs", "vz") or tag in ("vz",):
            return tag
    return None


def _suru(base, form, vs_s=False):
    table = {"masu": "します", "te": "して", "ta": "した", "nai": "さない" if vs_s else "しない", "potential": "できる",
             "passive": "される", "causative": "させる", "volitional": "しよう", "imperative": "しろ", "ba": "すれば"}
    if vs_s:  # verbi come 愛する: 愛せる, 愛そう, 愛せ
        table.update(potential="せる", volitional="そう", imperative="せ")
    return base + table[form]


def _kuru_kana(base, form):
    table = {"masu": "きます", "te": "きて", "ta": "きた", "nai": "こない", "potential": "こられる",
             "passive": "こられる", "causative": "こさせる", "volitional": "こよう", "imperative": "こい", "ba": "くれば"}
    return base + table[form]


def _one(text, cls, form, kana):
    """Una forma di `text` (scritto in kanji o in kana). `kana` indica che il testo è la lettura."""
    if cls in ("vs-i", "vs-s", "vs-c", "vz"):
        if not (text.endswith("する") or text.endswith("ずる")):
            return None
        return _suru(text[:-2], form, vs_s=(cls != "vs-i"))
    if cls == "vk":
        if text.endswith("くる"):                      # lettura: 持ってくる -> もってきます
            return _kuru_kana(text[:-2], form)
        if text.endswith("来る"):                      # kanji: 持って来る -> 持って来ます
            stem = text[:-1]
            suffix = {"masu": "ます", "te": "て", "ta": "た", "nai": "ない", "potential": "られる",
                      "passive": "られる", "causative": "させる", "volitional": "よう", "imperative": "い", "ba": "れば"}
            return stem + suffix[form]
        return None
    if not text or not text.endswith(("る", "う", "く", "ぐ", "す", "つ", "ぬ", "ぶ", "む")):
        return None
    end, stem = text[-1], text[:-1]
    if cls in ("v1", "v1-s"):
        if end != "る":
            return None
        suffix = {"masu": "ます", "te": "て", "ta": "た", "nai": "ない", "potential": "られる", "passive": "られる",
                  "causative": "させる", "volitional": "よう", "imperative": "ろ", "ba": "れば"}
        if cls == "v1-s" and form == "imperative":
            return stem + "れ"
        return stem + suffix[form]
    if not cls.startswith("v5"):
        return None
    i, a, e, o = GODAN[end]
    if cls == "v5r-i" and form == "nai":               # ある -> ない
        return stem[:-1] + "ない" if text.endswith("ある") else None
    if form == "masu":
        return stem + ("い" if cls == "v5aru" else i) + "ます"
    if form in ("te", "ta"):
        if cls == "v5k-s" and end == "く":             # 行く -> 行って
            return stem + ("って" if form == "te" else "った")
        if cls == "v5u-s" and end == "う":             # 問う -> 問うて
            return stem + ("うて" if form == "te" else "うた")
        return stem + TE_TA[end][0 if form == "te" else 1]
    return stem + {"nai": a + "ない", "potential": e + "る", "passive": a + "れる", "causative": a + "せる",
                   "volitional": o + "う", "imperative": e, "ba": e + "ば"}[form]


def conjugate(term, reading, cls, form):
    """(forma con kanji, forma in kana) oppure None."""
    kana_form = _one(reading, cls, form, True)
    if kana_form is None:
        return None
    if term == reading:
        return kana_form, kana_form
    term_form = _one(term, cls, form, False)
    return (term_form, kana_form) if term_form else None
