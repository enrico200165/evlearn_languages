---
title: "Produzione delle carte Anki Core 5000 russo: dati, script, regole, risultati e limiti"
tipo: lezev
---

# Produzione delle carte Anki Core 5000 russo: dati, script, regole, risultati e limiti

## Scopo

Stesso processo del tedesco e del giapponese: da una lista di 5000 parole frequenti si ottengono note Anki con i campi compilati, usando **solo fonti e servizi gratuiti**.

## Pipeline

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f3a93','primaryTextColor':'#ffffff','lineColor':'#333333','fontSize':'16px'}}}%%
flowchart TD
    F["Dizionario di frequenza<br/>(Ljaševskaja-Šarov)"] --> L["build_core_5000_ru.py"]
    K["Wiktionary, parole russe<br/>(kaikki.org)"] --> L
    L --> CSV["core_5000_ru.csv<br/>wiktionary_core5000_ru.jsonl"]
    E["Wiktionary inglese<br/>(kaikki.org)"] --> X["extract_wiktionary_ru_it.py"]
    CSV --> X
    T["Tatoeba"] --> P["prepare_tatoeba_ru.py<br/>(pymorphy3)"]
    CSV --> P
    X --> M["translate_glosses_ru.py<br/>(modello locale en-it)"]
    CSV --> N["make_anki_notes_ru.py"]
    X --> N
    M --> N
    P --> N
    G["grammar_it_ru.py"] --> N
    N --> O["audio edge-tts + 5 file .apkg"]
```

## Fonti

| Dato | Fonte | Licenza |
|---|---|---|
| Frequenze | O. N. Ljaševskaja, S. A. Šarov, dizionario di frequenza (2009), `freqrnc2011.csv` in http://dict.ruslang.ru/Freq2011.zip | © degli autori, con richiesta di citazione |
| Significati, accento, flessione | https://kaikki.org/dictionary/Russian/kaikki.org-dictionary-Russian.jsonl (950 MB) | CC BY-SA |
| Traduzioni pivot | https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl (3,4 GB) | CC BY-SA |
| Traduzione automatica | https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-it | CC BY 4.0 |
| Frasi | https://tatoeba.org/it/downloads: `rus_`, `ita_`, `eng_sentences.tsv.bz2`, `links.tar.bz2` | CC BY 2.0 FR |
| Audio | edge-tts, voce `ru-RU-SvetlanaNeural` | servizio non documentato, nessuna licenza di ridistribuzione chiara |

## Scelte specifiche per il russo

- **Accento.** `Term` è la parola senza accento (con la `ё`), `Reading` la forma accentata (`кни́га`), vuota per i monosillabi. L'audio si genera senza il segno di accento.
- **Coniugazioni.** Non sono costruite con regole: vengono dalle tabelle del Wiktionary. Tre note per verbo: presente (futuro per i perfettivi), passato, imperativo. Il futuro composto degli imperfettivi non produce note.
- **Info.** Nomi: genere, animatezza, genitivo singolare, nominativo e genitivo plurale. Verbi: aspetto, partner aspettuale, transitività, riflessività. Aggettivi: comparativo e avverbio.
- **Construction.** Per le preposizioni i casi retti, scritti a mano; per verbi, aggettivi e nomi le reggenze indicate nel Wiktionary (`[with dative]`).
- **Traduzione**, in ordine di priorità: scritta a mano (`tr_hand`), pivot (`tr_pivot`), automatica (`tr_mt`), inglese (`tr_en`). Il pivot vale solo se la parola inglese è anche una delle glosse della parola russa.
- **Esempi.** `pymorphy3` riconduce ogni parola delle frasi alla forma di dizionario. Frasi di 8-70 caratteri, prima quelle collegate direttamente all'italiano, poi quelle di circa 30 caratteri. Le altre hanno il tag `ex_pivot`.
- **Lista.** Una voce per coppia (lemma, parte del discorso); esclusi nomi propri, sigle e parole senza una voce del Wiktionary.

## Contenuti ottenuti

- 5000 parole: 2312 nomi, 1268 verbi, 828 aggettivi, 392 avverbi, 200 altre.
- Traduzioni: 3980 dal pivot, 708 automatiche, 310 a mano, 2 in inglese.
- Esempi: 3963 parole con 5 frasi, 719 con 1-4, 318 senza. 1484 parole hanno almeno un esempio tramite l'inglese.
- 3790 note di coniugazione (1258 verbi con 3 forme, 8 con 2, 2 senza).
- 201 parole con `Construction`.

## Limiti noti

- Il pivot può scegliere un senso secondario o mettere per primo il significato meno comune; la traduzione automatica è fuori contesto. Vanno controllate a campione.
- Le traduzioni scritte a mano non sono state riviste da un madrelingua.
- La lemmatizzazione prende l'analisi più probabile di ogni parola, senza contesto: con gli omografi (`стали`: `сталь` o `стать`) un esempio può appartenere alla parola sbagliata.
- Le categorie A-F e X sono provvisorie: il 68% delle parole è in E.
- Le frequenze vengono da testi del 1950-2007.
- Il campo `Source` non riporta le attribuzioni richieste dalle licenze: vanno aggiunte prima di condividere i mazzi.

## Come rieseguire il lavoro

```
pip install genanki edge-tts pymorphy3 torch transformers sentencepiece
cd lng_russian/build_word_list/src/python
python3 build_core_5000_ru/build_core_5000_ru.py freqrnc2011.csv kaikki.org-dictionary-Russian.jsonl
python3 extract_wiktionary_ru_it.py kaikki.org-dictionary-English.jsonl
python3 prepare_tatoeba_ru.py cartella_tatoeba
cd make_anki_notes_ru
python3 translate_glosses_ru.py
python3 make_anki_notes_ru.py --audio mock --limit 20 --out-dir /tmp/prova_ru   # prova
python3 make_anki_notes_ru.py
```

I file in `lng_russian/data/` sono rigenerabili (circa 17 MB). La cartella `anki_out_ru/` (pacchetti e audio) è ignorata da git.
