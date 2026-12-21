---
title: "Produzione delle carte Anki Core 5000 giapponese: dati, script, regole, risultati e limiti"
tipo: lezev
---

# Produzione delle carte Anki Core 5000 giapponese: dati, script, regole, risultati e limiti

## Scopo e risultato

Il lavoro replica per il giapponese il processo già usato per il tedesco (`lng_deutsch/build_word_list/docs/lezev_produzione-cards-core5000.md`): da una lista di 5000 parole frequenti si ottengono note Anki con tutti i campi compilati. Il vincolo è lo stesso: **solo fonti e servizi gratuiti, nessun modello di linguaggio a pagamento**.

Il giapponese pone problemi che il tedesco non aveva, e le scelte del lavoro nascono da questi:  
- non esiste una lista "Goethe" ufficiale: la lista nasce solo da frequenze d'uso;  
- nessun dizionario gratuito ha glosse italiane: JMdict arriva fino all'inglese;  
- la lettura (come si pronuncia) è un dato a parte rispetto alla grafia, e dipende dalla parola;  
- le frasi non hanno spazi, quindi per trovare gli esempi serve una segmentazione in parole;  
- i verbi si coniugano con regole diverse dal tedesco (ichidan, godan, due verbi irregolari).  

I file prodotti stanno in `lng_japanese/data/`, i programmi in `lng_japanese/build_word_list/src/python/`.

## Panoramica della pipeline

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f3a93','primaryTextColor':'#ffffff','lineColor':'#333333','fontSize':'16px','fontFamily':'Arial, Helvetica'},'themeCSS':'background-color:#ffffff;'}}%%
flowchart TD
    B["BCCWJ: frequenze delle parole<br/>(NINJAL)"] --> L["build_core_5000_ja.py"]
    J["JMdict (EDRDG)"] --> L
    CAT["categories_ja.py"] --> L
    L --> CSV["core_5000_ja.csv"]
    L --> JM["jmdict_core5000_ja.jsonl"]

    K["Wiktionary inglese<br/>(kaikki.org, 3,4 GB)"] --> X["extract_wiktionary_ja_it.py"]
    CSV --> X
    X --> W["wiktionary_ja_it.jsonl"]

    CSV --> M["translate_glosses_ja.py<br/>(modello locale en-it)"]
    JM --> M
    W --> M
    M --> G["glosses_en_it.jsonl"]

    T["Tatoeba: frasi giapponesi,<br/>italiane, inglesi, link, indice"] --> P["prepare_tatoeba_ja.py"]
    P --> TT["tatoeba_ja_it.tsv"]

    CSV --> N["make_anki_notes_ja.py"]
    JM --> N
    W --> N
    G --> N
    TT --> N
    GR["grammar_it_ja.py"] --> N
    CJ["conjugation_ja.py"] --> N
    N --> V["validazione"]
    V --> A["audio edge-tts<br/>ja-JP-NanamiNeural"]
    A --> O["5 file .apkg<br/>anki_out_ja/"]
```

## Dati usati

### Lista di partenza

La fonte è la lista di frequenza delle parole "short unit" del BCCWJ (Balanced Corpus of Contemporary Written Japanese) del NINJAL, gratuita per ricerca e didattica. Il file si scarica dal deposito del NINJAL seguendo il DOI `https://doi.org/10.15084/00003218`; il file è `BCCWJ_frequencylist_suw_ver1_0.zip` e contiene un TSV con 185.136 righe (rango, lettura in katakana, lemma in grafia UniDic, categoria grammaticale, frequenza). L'indirizzo diretto sul sito `clrd.ninjal.ac.jp` non funziona più, il DOI sì.

La grafia UniDic non coincide con quella d'uso: per esempio `為る` per する, `居る` per いる, `其の` per その. Per questo il programma non usa il lemma BCCWJ da solo, ma lo abbina a una voce JMdict (vedi sotto) e decide il termine da mostrare.

### Dizionario

JMdict, file `http://ftp.edrdg.org/pub/Nihongo/JMdict.gz`, licenza CC BY-SA (`https://www.edrdg.org/edrdg/licence.html`). Contiene grafie, letture, categorie grammaticali, glosse in inglese e in poche altre lingue europee, **ma non in italiano**. Dà inoltre il tag `uk` (usually written in kana), la classe di coniugazione dei verbi (`v1`, `v5k`, `vs-i`...), transitività e settore specialistico.

### Traduzioni italiane

Due fonti gratuite, usate in sequenza:  
- il Wiktionary inglese (kaikki.org, `https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl`, 3,4 GB, CC BY-SA). Le sue tabelle di traduzione elencano, per ogni significato di una parola inglese, le traduzioni in molte lingue. Dove sotto lo stesso significato compaiono sia il giapponese sia l'italiano, le due parole si collegano tramite l'inglese ("pivot"). Esempio: sotto "dictionary" compaiono 辞書 e dizionario.  
- un modello di traduzione locale inglese-italiano, `Helsinki-NLP/opus-mt-tc-big-en-it` (`https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-it`, licenza CC BY 4.0), che traduce le glosse inglesi di JMdict. I pesi sono in formato safetensors, quindi si caricano senza eseguire codice.  

Per le parole grammaticali (particelle, ausiliari, congiunzioni) né il pivot né la traduzione automatica servono: le glosse sono spiegazioni di funzione ("indicates sentence topic") che vanno rese a mano. Sono in `grammar_it_ja.py`, circa 70 voci da rivedere.

### Frasi di esempio

Tatoeba (`https://tatoeba.org/it/downloads`, CC BY 2.0 FR): frasi giapponesi, italiane, inglesi, i collegamenti fra frasi e il file `jpn_indices.tar.bz2` (`https://downloads.tatoeba.org/exports/jpn_indices.tar.bz2`). Quest'ultimo segmenta ogni frase giapponese in parole di dizionario nel formato `forma_di_dizionario(lettura)[senso]{forma_nella_frase}`, per esempio `為る(する){する}`. È la chiave per cercare gli esempi senza un analizzatore morfologico.

### Audio

`edge-tts` (`https://github.com/rany2/edge-tts`), che usa le voci neurali del servizio di sintesi di Microsoft Edge. Voce: `ja-JP-NanamiNeural`. Il servizio non è documentato come API pubblica: è gratuito ma senza garanzia di continuità né di licenza di ridistribuzione.

### File non tracciati in git e dove procurarseli

Input esterni da scaricare (nessuno è nel repository):  
- BCCWJ, lista di frequenza delle short unit: pagina https://clrd.ninjal.ac.jp/bccwj/en/freq-list.html, DOI https://doi.org/10.15084/00003218, file `BCCWJ_frequencylist_suw_ver1_0.zip` da https://repository.ninjal.ac.jp/record/3234/files/BCCWJ_frequencylist_suw_ver1_0.zip (dentro lo zip c'è il TSV);  
- JMdict: http://ftp.edrdg.org/pub/Nihongo/JMdict.gz  
- Wiktionary inglese (3,4 GB): https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl  
- `jpn_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/jpn/jpn_sentences.tsv.bz2  
- `ita_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/ita/ita_sentences.tsv.bz2  
- `eng_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2  
- `links.tar.bz2`: https://downloads.tatoeba.org/exports/links.tar.bz2  
- `jpn_indices.tar.bz2`: https://downloads.tatoeba.org/exports/jpn_indices.tar.bz2  
- pesi del modello di traduzione, scaricati da Hugging Face alla prima esecuzione: https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-it  

Non tracciati e rigenerabili: la cartella `lng_japanese/data/anki_out_ja/` (circa 670 MB, pacchetti `.apkg` più audio, prodotta da `make_anki_notes_ja.py`).

I cinque file derivati `core_5000_ja.csv`, `jmdict_core5000_ja.jsonl`, `wiktionary_ja_it.jsonl`, `glosses_en_it.jsonl` e `tatoeba_ja_it.tsv` sono invece nel repository, perché piccoli (circa 10 MB in tutto), e si rigenerano con gli script di "Come rieseguire il lavoro".

## Script creati

Tutti in `lng_japanese/build_word_list/src/python/`. I programmi a più file stanno nella propria cartella con lo script di avvio.

- `build_core_5000_ja/build_core_5000_ja.py`: legge BCCWJ e JMdict, produce la lista e le voci JMdict dei 5000 lemmi.  
- `build_core_5000_ja/categories_ja.py`: assegna la categoria funzionale (A-F, X).  
- `extract_wiktionary_ja_it.py`: estrae dal Wiktionary inglese le coppie giapponese-italiano.  
- `prepare_tatoeba_ja.py`: costruisce `tatoeba_ja_it.tsv` con frasi giapponesi, traduzione italiana e parole di ogni frase.  
- `make_anki_notes_ja/translate_glosses_ja.py`: traduce in italiano le glosse inglesi con il modello locale.  
- `make_anki_notes_ja/make_anki_notes_ja.py`: programma di avvio che genera note, audio e pacchetti.  
- `make_anki_notes_ja/free_content_ja.py`: genera i contenuti di ogni voce.  
- `make_anki_notes_ja/conjugation_ja.py`: coniugazioni con regole.  
- `make_anki_notes_ja/grammar_it_ja.py`: spiegazioni italiane delle parole grammaticali.  
- `make_anki_notes_ja/anki_models.py`: copia identica dei tipi di nota del tedesco.  

## Fase 1: la lista Core 5000

Si leggono le righe BCCWJ in ordine di frequenza e si scartano: simboli, nomi propri (tranne i nomi di paese), lemmi con caratteri non giapponesi, duplicati dello stesso lemma con la stessa lettura. Ogni riga ha una categoria grammaticale UniDic, che il programma riduce a una sigla (nome, verbo, aggettivo in -い, aggettivo in -な, avverbio, particella, ausiliare, congiunzione, pronome, prenominale, interiezione, suffisso, prefisso, numerale).

Per ogni lemma si cerca la voce JMdict più adatta con un punteggio: la grafia coincide, la lettura coincide, la categoria grammaticale è compatibile, la voce è contrassegnata come comune. Serve un punteggio minimo; sotto, la parola resta senza voce.

**Il termine da mostrare**: se il primo significato JMdict ha il tag `uk` la parola si scrive di norma in kana, e il termine è la lettura (per esempio ある, なる, ください); altrimenti è il lemma con i kanji. Il campo `Reading` contiene sempre la lettura in kana.

I livelli sono Core-1000, Core-2000, ..., Core-5000 per posizione di frequenza.

Risultato: 5000 parole, 4993 con voce JMdict. Per categoria grammaticale: nomi 3419, verbi 699, suffissi 207, avverbi 151, aggettivi in -な 124, aggettivi in -い 108, numerali 59, particelle 55, prefissi 42, pronomi 35, interiezioni 34, ausiliari 31, prenominali 21, congiunzioni 15. Le 7 parole senza voce JMdict (二千, 六千, うー, さっ, 各号, ル, ぱっ) vengono scartate in fase di validazione.

### Categorie funzionali

Le categorie A-F e X sono assegnate in modo molto più grezzo che per il tedesco: X se i settori specialistici delle prime due accezioni JMdict sono tecnici, poche liste a mano per B, C, D, F, A per le parole grammaticali e per i verbi e gli aggettivi nelle prime 2000 posizioni, E per il resto. Sono da considerare provvisorie e da rivedere prima di usarle per filtrare.

## Fase 2: il pivot dal Wiktionary inglese

`extract_wiktionary_ja_it.py` scorre le 1,5 milioni di voci del dump, tiene quelle con traduzioni sia in giapponese sia in italiano, e per ogni significato abbina ogni parola giapponese della lista alle traduzioni italiane dello stesso significato. Sono tenute solo le parole che compaiono nella lista. Risultato: 1019 coppie.

Il pivot copre quindi poche parole, ma con buona precisione. Si usa una traduzione pivot solo se la lettura è quella principale della parola e la categoria non è grammaticale. Il punteggio di ogni candidata è più alto quando l'inglese del Wiktionary coincide con una glossa JMdict.

## Fase 3: le coppie di frasi Tatoeba

`prepare_tatoeba_ja.py` costruisce due tipi di coppie, come per il tedesco: **dirette** (frase giapponese collegata a una frase italiana) e **pivot** (le due frasi sono collegate alla stessa frase inglese). Tiene le frasi di 4-45 caratteri che hanno una segmentazione nell'indice. Risultato: 5983 coppie dirette, 75.509 pivot, 50.215 righe scritte dopo i filtri.

## Fase 4: generazione dei contenuti

`free_content_ja.py` produce, per ogni voce, termine, lettura, traduzione, informazioni, esempi e coniugazioni.

### Traduzione

In ordine di priorità:  
1. spiegazione scritta a mano per le parole grammaticali (tag `tr_hand`, 72 voci);  
2. traduzione pivot dal Wiktionary inglese (tag `tr_pivot`, 839 voci);  
3. traduzione automatica delle glosse JMdict (tag `tr_mt`, 4047 voci): fino a 3 glosse, le prime due del primo senso e la prima dei sensi successivi, ripulite dal "per" iniziale che il modello aggiunge ai verbi ("to eat" diventa "per mangiare", si toglie "per");  
4. inglese JMdict preceduto da `(EN)` (tag `tr_en`, 35 voci).  

La traduzione automatica è fuori contesto e può scegliere il senso sbagliato di una parola ambigua: per questo ha un tag distinto e va controllata a campione. Esempi di difetti già visti: "court lady" tradotto con "Corte Signora".

### Informazioni

Il campo `Info` descrive in italiano la categoria e i dati utili per l'uso: per i verbi la classe (ichidan, godan con la terminazione, irregolare, in する) e la transitività; per i nomi se sono contatori o se accettano する; "di solito scritto in kana" per le parole con tag `uk`.

### Coniugazioni costruite con regole

`conjugation_ja.py` coniuga tutte le classi di JMdict: ichidan (`v1`), godan per terminazione (`v5u v5k v5g v5s v5t v5n v5b v5m v5r`), le irregolarità (行く in 行って, ある in ない, 問う in 問うて), 来る (si legge きます, こない) e i verbi in する, compresi i composti come 勉強する e quelli come 愛する (愛せる, 愛そう). Le forme disponibili sono: cortese (ます), forma in て, passato (た), negativo (ない), potenziale, passivo, causativo, volitivo, imperativo, condizionale (ば). Per le note si usano di default le prime quattro; con `--forms` si scelgono altre.

Ogni forma restituisce due scritture, con i kanji e in kana, perché la nota di coniugazione mostra entrambe e l'audio è generato dalla scrittura in kana. Il programma è stato provato su 19 verbi di ogni classe, confrontando ogni forma con quella nota.

### Scelta degli esempi

Si cercano nelle frasi Tatoeba quelle che contengono la parola con la sua lettura (`lemma(lettura)` nell'indice) oppure, se è la lettura principale del lemma, senza lettura. Si preferiscono le coppie dirette alle pivot, poi le frasi vicine a 16 caratteri. Si evitano duplicati. Al massimo 5 esempi. Le note con esempi pivot hanno il tag `ex_pivot`.

## Fase 5: validazione

Una voce è scartata se manca il termine o la traduzione. Sono avvisi (scritti in `problems.tsv`, senza scartare): traduzione solo inglese, traduzione automatica, voce assente in JMdict, meno di 5 esempi, forma di coniugazione non calcolabile.

## Fase 6: audio

Tre tipi di audio: il termine (generato dalla **lettura in kana**, perché un kanji isolato può essere letto in più modi dal sintetizzatore), ogni frase di esempio e ogni forma coniugata (dalla scrittura in kana). Il nome del file è `ja_` più i primi 16 caratteri dello SHA-1 di voce e testo, quindi lo stesso testo è sintetizzato una volta sola. Fino a 4 tentativi per file; i fallimenti finiscono in `problems.tsv`. Il lavoro si può riprendere: i file già prodotti non si rifanno.

## Fase 7: note e pacchetti

### Tipi di nota

I tipi di nota sono gli stessi del tedesco, perché il formato è indipendente dalla lingua (`00_concetti-e-info/formati_notes_anki.md`): `EV_lng_word` per ogni parola e `EV_lng_verb_conjugation` per ogni forma di ogni verbo. `EV_lng_verb_overview` è solo per il tedesco e non si usa. Il campo `Language` vale "giapponese", `Reading` la lettura, `Construction` resta vuoto.

### Tag

`lvl_<livello>`, `cat_<categoria>`, `pos_<categoria grammaticale>`, `src_bccwj_jmdict`, più i tag di avviso `tr_hand`, `tr_pivot`, `tr_mt`, `tr_en`, `ex_pivot` e `forma_<forma>` per le note di coniugazione.

### Mazzi e riesportazione

Un file `.apkg` per livello, con mazzo `Giapponese::Core 5000::Core-1000` e così via. L'identificatore di ogni nota deriva da lemma e lettura, quindi una riesportazione aggiorna le note invece di duplicarle.

## Esecuzione e risultati

I contenuti per le 5000 parole si generano in pochi secondi dopo il caricamento dei dati. L'audio richiede ore: 16.902 file da sintetizzare, con 8 richieste in parallelo.

Statistiche dei contenuti generati, prima della validazione:  
- esempi: 2176 parole con 5 esempi, 179 con 4, 235 con 3, 338 con 2, 516 con 1, **1556 senza esempi** (31%);  
- 697 verbi su 699 hanno le 4 forme di coniugazione; 2 non ne hanno;  
- 2843 parole hanno almeno un esempio con traduzione ottenuta tramite l'inglese.  

### Risultati dell'esecuzione completa

Esecuzione del 2026-12-21, in `lng_japanese/data/anki_out_ja/`:  
- 5 file `.apkg` (da 58 a 89 MB ciascuno): Core-1000 1663 note, Core-2000 1535, Core-3000 1508, Core-4000 1535, Core-5000 1540;  
- 7781 note in totale: 4993 note parola e 2788 note di coniugazione;  
- 16.902 file mp3 prodotti, nessun errore audio;  
- 7 parole scartate (le 7 senza voce JMdict, con traduzione vuota);  
- 6921 avvisi in `problems.tsv`, in gran parte "traduzione automatica" e "meno di 5 esempi".

## Limiti noti

- **La lettura compare sul fronte della carta di riconoscimento.** Il modello `EV_lng_word` mostra `Term` e `Reading` sul fronte, quindi per il giapponese la carta "che cosa significa?" svela già la lettura. Va corretto nel modello, cosa che riguarda anche il tedesco e non è stata toccata.  
- **La traduzione automatica è la fonte di 4 note su 5.** Il pivot copre solo 839 parole e la lista è piena di parole comuni dove il Wiktionary ha traduzioni italiane solo di rado. La qualità è sufficiente per parole concrete, discutibile per parole astratte e polisemiche.  
- **Le categorie funzionali sono provvisorie.** Il 73% delle parole è in E per default.  
- **Il 31% delle parole non ha esempi.** Tatoeba ha poche frasi per le parole meno comuni e per le grafie rare; l'indice segmenta secondo la forma di dizionario di Tatoeba, che non sempre coincide con quella BCCWJ.  
- **La voce JMdict scelta può essere sbagliata.** Per le parole grammaticali la voce è irrilevante perché si usa la spiegazione a mano; per le altre, il punteggio può scegliere un'omografia sbagliata. Un caso noto è la particella て, abbinata a una voce con significato di citazione.  
- **Gli esempi tramite pivot hanno una traduzione italiana di una frase inglese.** Possono differire dal giapponese nei dettagli.  
- **I sostantivi con する non producono note di coniugazione**, perché il verbo è un'altra voce; si coniuga solo il verbo se è nella lista.  
- **L'audio di edge-tts non ha una licenza di ridistribuzione chiara** e il servizio può cambiare o limitare l'accesso.  
- **Attribuzione.** JMdict, Wiktionary, Tatoeba, BCCWJ e il modello di traduzione richiedono attribuzione. Il campo `Source` non la riporta ancora; va aggiunta prima di condividere i mazzi.  
- **L'importazione in Anki non è stata provata.** I pacchetti sono stati ispezionati con sqlite, non aperti in Anki.  

## Come rieseguire il lavoro

Dipendenze: `pip install genanki edge-tts`, e per la traduzione automatica `pip install torch transformers sentencepiece` (torch per sola CPU basta).

```
cd lng_japanese/build_word_list/src/python
python3 build_core_5000_ja/build_core_5000_ja.py BCCWJ_frequencylist_suw_ver1_0.tsv JMdict.gz
python3 extract_wiktionary_ja_it.py kaikki.org-dictionary-English.jsonl
python3 prepare_tatoeba_ja.py cartella_tatoeba
cd make_anki_notes_ja
python3 translate_glosses_ja.py
python3 make_anki_notes_ja.py --audio mock --limit 20 --out-dir /tmp/prova_ja
python3 make_anki_notes_ja.py
```

La cartella `cartella_tatoeba` deve contenere `jpn_sentences.tsv.bz2`, `ita_sentences.tsv.bz2`, `eng_sentences.tsv.bz2`, `links.tar.bz2` e `jpn_indices.tar.bz2`. Per provare senza rete si usa `--audio mock`.

I file `core_5000_ja.csv`, `jmdict_core5000_ja.jsonl`, `wiktionary_ja_it.jsonl`, `glosses_en_it.jsonl` e `tatoeba_ja_it.tsv` sono rigenerabili. La cartella `lng_japanese/data/anki_out_ja/` è ignorata da git perché pesa oltre 1 GB.

## Storia delle scelte

- Il primo tentativo di traduzione locale per il tedesco (`opus-mt-de-it`) era bloccato perché i pesi sono in un formato che richiede di eseguire codice al caricamento. Per l'inglese-italiano si è scelto un modello con pesi in safetensors, che non lo richiede.  
- Il pivot dal Wiktionary inglese è stato verificato prima su alcune parole (辞書, 猫, 言葉) e poi applicato a tutte, restringendolo ai casi in cui è affidabile.  
- Le particelle e gli ausiliari sono stati scritti a mano dopo aver visto che né il pivot né la traduzione automatica davano risultati utili.  
- La copia di `anki_models.py` in `lng_japanese` è intenzionale: i due pacchetti non condividono codice, per poter evolvere separatamente.  

## Miglioramenti possibili

- Rivedere a campione la traduzione automatica e correggere le glosse sbagliate più frequenti.  
- Aggiungere un analizzatore morfologico (per esempio Sudachi o MeCab con UniDic) per trovare più esempi e le forme coniugate nelle frasi.  
- Rivedere le categorie funzionali con liste per contesto, come per il tedesco.  
- Spostare la lettura dal fronte al retro nella carta di riconoscimento.  
- Aggiungere le note per i kanji dei termini più frequenti.  
