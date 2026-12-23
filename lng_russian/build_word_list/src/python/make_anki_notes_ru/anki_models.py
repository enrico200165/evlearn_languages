"""Tipi di nota Anki (genanki) per le liste di vocabolario.

Campi e carte seguono 00_concetti-e-info/formati_notes_anki.md:
EV_lng_word, EV_lng_verb_overview, EV_lng_verb_conjugation.
Il tipo EV_lng_sentence non è definito qui: la lista di parole non produce frasi.

Gli id dei modelli sono fissi: reimportare un .apkg aggiorna i tipi di nota
invece di duplicarli.
"""
import genanki

CSS = """
.card { font-family: Arial, sans-serif; font-size: 20px; text-align: center; color: #222; background: #fff; }
.term { font-size: 32px; font-weight: bold; }
.tr { font-size: 26px; }
.lang, .src { font-size: 14px; color: #888; }
.hint { font-size: 16px; color: #a60; font-style: italic; }
.info, .constr, .forms { font-size: 18px; color: #345; margin-top: 8px; }
.ex { font-size: 17px; text-align: left; margin: 10px 8% 0 8%; }
.notes { font-size: 15px; color: #555; margin-top: 8px; }
.answer-lines { text-align: left; display: inline-block; font-size: 22px; }
"""

EXAMPLES = "".join(
    "{{#Example%d}}<div class=ex>{{Example%d}}</div>{{/Example%d}}" % (i, i, i) for i in range(1, 6)
)
TAIL = (
    "{{#Image}}<div>{{Image}}</div>{{/Image}}"
    "{{#Notes}}<div class=notes>{{Notes}}</div>{{/Notes}}"
    "{{#Source}}<div class=src>{{Source}}</div>{{/Source}}"
)
HR = "{{FrontSide}}<hr id=answer>"


def _fields(*names):
    return [{"name": n} for n in names]


EXAMPLE_FIELDS = ["Example%d" % i for i in range(1, 6)]

WORD = genanki.Model(
    1739100001,
    "EV_lng_word",
    fields=_fields("Term", "Translation", "Language", "Reading", "Hint", "Construction", "Info",
                   "Audio", "Listen", *EXAMPLE_FIELDS, "Image", "Source", "Notes"),
    templates=[
        {
            "name": "Riconoscimento",
            "qfmt": "<div class=term>{{Term}}</div>{{#Reading}}<div class=lang>{{Reading}}</div>{{/Reading}}{{Audio}}",
            "afmt": HR + "<div class=tr>{{Translation}}</div>{{#Info}}<div class=info>{{Info}}</div>{{/Info}}"
                    "{{#Construction}}<div class=constr>{{Construction}}</div>{{/Construction}}" + EXAMPLES + TAIL,
        },
        {
            "name": "Produzione",
            "qfmt": "<div class=tr>{{Translation}}</div><div class=lang>{{Language}}</div>"
                    "{{#Hint}}<div class=hint>{{Hint}}</div>{{/Hint}}",
            "afmt": HR + "<div class=term>{{Term}}</div>{{#Reading}}<div class=lang>{{Reading}}</div>{{/Reading}}{{Audio}}"
                    "{{#Info}}<div class=info>{{Info}}</div>{{/Info}}"
                    "{{#Construction}}<div class=constr>{{Construction}}</div>{{/Construction}}" + EXAMPLES + TAIL,
        },
        {
            "name": "Ascolto",
            "qfmt": "{{#Listen}}{{#Audio}}{{Audio}}<div class=lang>{{Language}}</div>{{/Audio}}{{/Listen}}",
            "afmt": HR + "<div class=term>{{Term}}</div><div class=tr>{{Translation}}</div>"
                    "{{#Info}}<div class=info>{{Info}}</div>{{/Info}}" + EXAMPLES + TAIL,
        },
        {
            "name": "Costruzione",
            "qfmt": "{{#Construction}}<div class=term>{{Term}}</div><div class=tr>{{Translation}}</div>{{/Construction}}",
            "afmt": HR + "<div class=constr>{{Construction}}</div>" + EXAMPLES + TAIL,
        },
    ],
    css=CSS,
)

VERB_OVERVIEW = genanki.Model(
    1739100002,
    "EV_lng_verb_overview",
    fields=_fields("Term", "Translation", "Hint", "Present", "Preterite", "Participle", "Aux",
                   "Construction", "Info", "Audio", "AudioForms", "Listen", *EXAMPLE_FIELDS, "Source", "Notes"),
    templates=[
        {
            "name": "Riconoscimento",
            "qfmt": "<div class=term>{{Term}}</div>{{Audio}}",
            "afmt": HR + "<div class=tr>{{Translation}}</div>{{#Info}}<div class=info>{{Info}}</div>{{/Info}}"
                    "{{#Construction}}<div class=constr>{{Construction}}</div>{{/Construction}}" + EXAMPLES + TAIL,
        },
        {
            "name": "Produzione",
            "qfmt": "<div class=tr>{{Translation}}</div><div class=lang>verbo tedesco</div>"
                    "{{#Hint}}<div class=hint>{{Hint}}</div>{{/Hint}}",
            "afmt": HR + "<div class=term>{{Term}}</div>{{Audio}}"
                    "{{#Info}}<div class=info>{{Info}}</div>{{/Info}}" + EXAMPLES + TAIL,
        },
        {
            "name": "Ascolto",
            "qfmt": "{{#Listen}}{{#Audio}}{{Audio}}<div class=lang>verbo tedesco</div>{{/Audio}}{{/Listen}}",
            "afmt": HR + "<div class=term>{{Term}}</div><div class=tr>{{Translation}}</div>" + EXAMPLES + TAIL,
        },
        {
            "name": "Forme",
            "qfmt": "{{#Participle}}<div class=term>{{Term}}</div><div class=lang>forme principali</div>{{/Participle}}",
            "afmt": HR + "<div class=forms>{{Present}}<br>{{Preterite}}<br>{{#Aux}}{{Aux}} {{/Aux}}{{Participle}}</div>"
                    "{{#Construction}}<div class=constr>{{Construction}}</div>{{/Construction}}{{AudioForms}}" + TAIL,
        },
        {
            "name": "Costruzione",
            "qfmt": "{{#Construction}}<div class=term>{{Term}}</div><div class=tr>{{Translation}}</div>{{/Construction}}",
            "afmt": HR + "<div class=constr>{{Construction}}</div>" + EXAMPLES + TAIL,
        },
    ],
    css=CSS,
)

VERB_CONJUGATION = genanki.Model(
    1739100003,
    "EV_lng_verb_conjugation",
    fields=_fields("Question", "Answer", "Language", "Audio", "Source", "Notes"),
    templates=[
        {
            "name": "Coniugazione",
            "qfmt": "<div class=term>{{Question}}</div><div class=lang>{{Language}}</div>",
            "afmt": HR + "<div class=answer-lines>{{Answer}}</div><br>{{Audio}}"
                    "{{#Notes}}<div class=notes>{{Notes}}</div>{{/Notes}}"
                    "{{#Source}}<div class=src>{{Source}}</div>{{/Source}}",
        },
    ],
    css=CSS,
)
