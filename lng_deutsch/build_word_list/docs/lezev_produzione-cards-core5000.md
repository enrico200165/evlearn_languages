---
title: "Produzione delle carte Anki Core 5000 tedesco: dati, script, regole, risultati e limiti"
tipo: lezev
---

# Produzione delle carte Anki Core 5000 tedesco: dati, script, regole, risultati e limiti

## Scopo e risultato

L'obiettivo era ottenere, da una lista di 5000 parole tedesche frequenti nei contesti di uso quotidiano, un insieme di note Anki con tutti i campi compilati: traduzione italiana, informazioni grammaticali, fino a 5 esempi con traduzione, forme e coniugazioni dei verbi, audio. Il vincolo finale, imposto durante il lavoro, è stato **usare solo fonti e servizi gratuiti**.

Risultato dell'esecuzione completa, in `lng_deutsch/data/anki_out/`:  
- 5 pacchetti `.apkg`, uno per livello (`core5000_Core-1000.apkg` ... `core5000_Core-5000.apkg`), circa 842 MB in totale;  
- 9.548 note: 3.659 di tipo parola, 1.180 panoramica del verbo, 4.709 coniugazione;  
- 23.963 file audio mp3 (797 MB) in `lng_deutsch/data/anki_out/media/`;  
- 161 parole scartate perché prive di traduzione;  
- `problems.tsv` con tutte le segnalazioni (2.745 avvisi e 161 scarti).

Tempi: la generazione dei contenuti richiede pochi secondi; la sintesi vocale dei 23.963 file è durata circa un'ora e mezza.

Il lavoro non è stato importato in Anki per una verifica diretta: la correttezza dei pacchetti è stata controllata aprendo il database SQLite contenuto nel `.apkg` (tipi di nota, campi, carte generate per modello, tag, riferimenti audio).

## Panoramica della pipeline

```mermaid
%%{init: {'theme':'base','themeVariables':{'primaryColor':'#1f3a93','primaryTextColor':'#ffffff','lineColor':'#333333','fontSize':'16px','fontFamily':'Arial, Helvetica'},'themeCSS':'background-color:#ffffff;'}}%%
flowchart TD
    G["Goethe B1 Wortliste (PDF)"] --> L["build_core_5000.py"]
    F["Lista di frequenza 5009 parole (CSV)"] --> L
    L --> CSV["core_5000_de.csv"]
    CAT["categories_de.py"] --> C["build_core_5000_categories.py"]
    CSV --> C
    C --> CSV2["core_5000_de.csv<br/>con colonna category"]

    K["Wiktionary tedesco<br/>(kaikki.org, 3,4 GB)"] --> X["extract_wiktionary.py"]
    CSV2 --> X
    X --> W["wiktionary_core5000.jsonl"]

    T["Tatoeba: frasi tedesche,<br/>italiane, inglesi, link"] --> P["prepare_tatoeba.py"]
    P --> TS["tatoeba_de_it.tsv"]

    CSV2 --> M["make_anki_notes.py"]
    W --> FC["free_content.py"]
    TS --> FC
    FC --> M
    M --> A["edge-tts: audio mp3"]
    M --> AM["anki_models.py<br/>+ genanki"]
    A --> AM
    AM --> OUT["5 file .apkg + problems.tsv"]
```

## Dati usati

### Lista di partenza

**Goethe-Zertifikat B1, Wortliste** (PDF in `lng_deutsch/data/Goethe/Goethe-Zertifikat_B1_Wortliste.pdf`). Lista ufficiale del vocabolario del livello B1, pubblicata dal Goethe-Institut insieme alle istituzioni partner dell'esame. Indirizzo di pubblicazione: https://www.goethe.de/pro/relaunch/prf/de/Goethe-Zertifikat_B1_Wortliste.pdf  
Sono state usate solo le voci d'ingresso (le parole), non le frasi di esempio del documento. La cartella contiene anche le liste A1 e A2, non usate.

**Lista di frequenza con 5009 voci** (CSV in `lng_deutsch/data/git-repository_fercho111-5000-wordlist-de/german_vocab_5009.csv`, da un repository GitHub di terzi). Colonne: `id` (rango di frequenza), `word`, `pos`, `gender`, `translation` (inglese), `example_de`, `example_en`, `frequency`, `dispersion`.  
Sono usati il rango, la parte del discorso, il genere (per l'articolo dei sostantivi) e la traduzione inglese. Gli esempi con traduzione inglese del file non sono usati, perché servono esempi con traduzione italiana.  
**Origine delle frequenze e licenza non verificate**: il repository non è stato esaminato per capire da quale corpus provengano i dati.

### Dizionario

**Wiktionary tedesco**, in forma strutturata dal progetto kaikki.org (estratto con lo strumento wiktextract: https://github.com/tatuylonen/wiktextract). Sito: https://kaikki.org  
File scaricato: `kaikki.org-dictionary-Deutsch.jsonl`, circa 3,4 GB, una riga JSON per voce, edizione tedesca di Wiktionary. Licenza dei contenuti: CC BY-SA.  
Per ogni voce contiene, tra l'altro:  
- parte del discorso (`pos`) e genere (`tags`);  
- `forms`: forme flesse con etichette (per esempio `present`, `past`, `participle-2`, `auxiliary`, `imperative`, `nominative plural`);  
- `translations`: traduzioni in molte lingue, tra cui l'italiano (`lang_code` = `it`);  
- `senses`: significati, con etichette (`tags`, `raw_tags`) e `examples` (frasi in tedesco, spesso citazioni letterarie, senza traduzione);  
- suoni, etimologia, sinonimi.

Il file originale non è nel repository (è molto grande); nel repository c'è la sola estrazione per le 5000 parole, `lng_deutsch/data/wiktionary_core5000.jsonl` (66 MB, 6.133 voci per 4.976 delle 5.000 parole).

### Frasi di esempio

**Tatoeba** (https://tatoeba.org/it/downloads), licenza CC BY 2.0 FR con attribuzione agli autori delle frasi. File usati, dalla pagina dei download:  
- `deu_sentences.tsv.bz2`: 789.831 frasi tedesche;  
- `ita_sentences.tsv.bz2`: 997.588 frasi italiane;  
- `eng_sentences.tsv.bz2`: frasi inglesi, usate come ponte;  
- `links.tar.bz2`: il file dei collegamenti di traduzione tra frasi (circa 461 MB scompattato).

Dall'insieme sono state ottenute 167.314 coppie tedesco-italiano, descritte più avanti (27.234 dirette, 140.080 tramite l'inglese), salvate in `lng_deutsch/data/tatoeba_de_it.tsv` (12 MB).

### Audio

**edge-tts** (https://github.com/rany2/edge-tts), libreria Python che usa il servizio di sintesi vocale del browser Microsoft Edge; voce `de-DE-KatjaNeural`. È gratuita e non richiede account, ma è un uso non ufficiale di un servizio di terzi: non ci sono garanzie di continuità, e le condizioni d'uso per la ridistribuzione dell'audio non sono state verificate. L'audio è quindi adatto all'uso personale; per una distribuzione pubblica delle carte va riesaminata la questione.

### File non tracciati in git e dove procurarseli

Questi file servono a produrre le carte ma non sono nel repository, perché grandi o rigenerabili. Per ciascuno: origine, indirizzo di scarico, script che lo produce.

File scaricati (input esterni):  
- `kaikki.org-dictionary-Deutsch.jsonl` (3,4 GB), Wiktionary tedesco: https://kaikki.org/dewiktionary/Deutsch/kaikki.org-dictionary-Deutsch.jsonl  
- `deu_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/deu/deu_sentences.tsv.bz2  
- `ita_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/ita/ita_sentences.tsv.bz2  
- `eng_sentences.tsv.bz2`: https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2  
- `links.tar.bz2`: https://downloads.tatoeba.org/exports/links.tar.bz2  

File derivati non tracciati, rigenerabili:  
- `lng_deutsch/data/wiktionary_core5000.jsonl` (66 MB): prodotto da `extract_wiktionary.py` a partire dal file kaikki.org sopra;  
- `lng_deutsch/data/anki_out/` (circa 1,7 GB): pacchetti `.apkg` e audio, prodotti da `make_anki_notes.py`; l'audio viene dal servizio descritto in "Audio".  

Il file derivato `lng_deutsch/data/tatoeba_de_it.tsv` (12 MB, prodotto da `prepare_tatoeba.py` a partire dai quattro file Tatoeba sopra) è invece nel repository.  

La lista di frequenza di terzi è nel repository; la pagina del progetto è https://github.com/fercho111/5000-wordlist-de e, secondo la sua descrizione, i dati derivano dal Routledge Frequency Dictionary (non verificato oltre la descrizione).

### Dati presenti nel repository e non usati

`lng_deutsch/data/leipzig/` (corpus di notizie dell'Università di Lipsia), `lng_deutsch/data/UT_data/` e `lng_deutsch/data/core_1000_tedesco.md` esistevano prima di questo lavoro e non sono stati usati. Lo stesso vale per `de_wordlist_from_text.py` e `build_de.md`, già presenti nella cartella degli script.

## Script creati

Tutti in `lng_deutsch/build_word_list/src/python/`, scritti in Python 3. I programmi di più file hanno una propria cartella che contiene anche lo script di avvio: `build_core_5000/` (avvio: `build_core_5000.py` e `build_core_5000_categories.py`) e `make_anki_notes/` (avvio: `make_anki_notes.py`). Gli script di un solo file stanno direttamente in `src/python/`. La documentazione è in `lng_deutsch/build_word_list/docs/`. Gli script trovano da soli la cartella `lng_deutsch/data/`, risalendo le cartelle superiori.

**`build_core_5000/build_core_5000.py`** (113 righe)  
Costruisce `lng_deutsch/data/core_5000_de.csv` unendo il PDF B1 e la lista di frequenza. Richiede `pdftotext` (pacchetto `poppler-utils`).

**`build_core_5000/categories_de.py`** (197 righe)  
Dati: elenchi di lemmi assegnati a mano alle categorie funzionali A, B, C, D, E, F, X, con un blocco di correzioni.

**`build_core_5000/build_core_5000_categories.py`** (49 righe)  
Aggiunge al CSV la colonna `category` applicando gli elenchi di `categories_de.py` e regole predefinite.

**`extract_wiktionary.py`** (52 righe, in `src/python/`)  
Legge il file kaikki da 3,4 GB e salva in `wiktionary_core5000.jsonl` solo le voci delle 5000 parole, con i soli campi necessari.

**`prepare_tatoeba.py`** (61 righe, in `src/python/`)  
Costruisce `tatoeba_de_it.tsv` dai file Tatoeba.

**`make_anki_notes/free_content.py`** (355 righe)  
Contiene `FreeGenerator`, che produce per ogni parola il contenuto di una nota partendo da Wiktionary e Tatoeba, senza modelli di linguaggio.

**`make_anki_notes/anki_models.py`** (129 righe)  
Definisce con la libreria genanki (https://github.com/kerrickstaley/genanki) i tre tipi di nota `EV_lng_word`, `EV_lng_verb_overview`, `EV_lng_verb_conjugation`: campi, modelli delle carte, CSS.

**`make_anki_notes/make_anki_notes.py`** (492 righe)  
Programma principale: legge il CSV, chiama il generatore di contenuti, valida, sintetizza l'audio, costruisce note e pacchetti. Contiene anche un percorso alternativo con l'API di Claude (`--source claude`, descritto in "Storia delle scelte"), mai eseguito con credenziali reali.

Documenti prodotti nello stesso lavoro:  
- `00_concetti-e-info/formati_notes_anki.md`: definizione dei campi e delle carte dei tipi di nota;  
- `00_concetti-e-info/010_linguistica/metriche-studio_3.md`: riscritto in forma più breve; contiene le categorie funzionali e le quote usate per la lista.

## Fase 1: la lista Core 5000

### Estrazione delle voci B1 dal PDF

La lista alfabetica del PDF inizia a pagina 16 ed è impaginata su due colonne. `build_core_5000.py` esegue `pdftotext -bbox`, che restituisce ogni parola con le sue coordinate, e usa la coordinata orizzontale per dividere le colonne. Le voci vengono ricomposte per riga; vengono scartate le voci marcate solo austriache o svizzere (A, CH), i femminili in -in duplicati e le voci che sono soltanto prefissi.

### Normalizzazione dei lemmi

La funzione `headword()` riduce una voce al lemma: "bewerben (sich)" diventa "bewerben", "gern, gerne" diventa "gern". Un dizionario di alias unifica grafie diverse della stessa parola (`jeder` e `jede`, `welcher` e `welch`, `drin` e `darin`); un insieme di esclusioni toglie sigle di partiti e codici (SPD, CDU, BGB e simili).

### Composizione delle 5000 voci

- tutte le voci B1 (2.739 lemmi) entrano nei primi 3.000;  
- il resto dei primi 3.000 e le posizioni 3.001-5.000 sono riempiti con le parole più frequenti della lista di frequenza, in ordine di rango;  
- le voci B1 senza rango di frequenza hanno un rango artificiale molto alto e quindi finiscono in coda ai primi 3.000: occupano le posizioni 2.356-3.000, cioè la parte alta di `Core-3000` (posizioni 2.001-3.000);  
- il livello è assegnato per posizione: `Core-1000` per le posizioni 1-1000, e così via fino a `Core-5000`.

Origine delle 5000 voci, colonna `source`: 2.094 `B1+freq` (presenti in entrambe le liste), 645 `B1` (solo nella lista Goethe), 2.261 `freq` (solo nella lista di frequenza).  
Colonne del CSV: `n`, `lemma`, `article`, `pos`, `english`, `freq_rank`, `level`, `source`, `category`. Per i sostantivi l'articolo viene dalla colonna `gender` della lista di frequenza; 121 voci non hanno la parte del discorso.

### Categorie funzionali

Le categorie sono quelle definite in `00_concetti-e-info/010_linguistica/metriche-studio_3.md`: A, B, C, D, E, F e X (specialistiche, da rimandare). Sono assegnate a mano nei file di `categories_de.py` e applicate da `build_core_5000_categories.py` con questa precedenza: X, poi A, B, C, D, E, F. Per le parole non elencate si applicano regole predefinite: le parti del discorso funzionali (articoli, congiunzioni, preposizioni, pronomi, particelle, numerali, interiezioni, avverbi) vanno in A; fino al rango 1000 verbi e aggettivi vanno in A e gli altri in E; le voci provenienti dal B1 vanno in D; negli altri casi i verbi vanno in A e il resto in E.  
Distribuzione finale sulle 5000 voci: A 1.476, D 1.454, E 1.064, C 360, B 302, X 177, F 167. Le quote teoriche della scheda sono state trattate come obiettivo indicativo: per esempio D è circa tre volte la quota prevista nei primi 3.000, perché il B1 contiene molto vocabolario amministrativo e di servizi.  
L'assegnazione è un giudizio e non è stata verificata da una seconda persona; oltre il rango 3.000 è stata rivista solo in modo leggero.

## Fase 2: estrazione dal Wiktionary

`extract_wiktionary.py` legge il file da 3,4 GB riga per riga. Per non analizzare ogni riga JSON, una espressione regolare legge il campo `word` all'inizio della riga e scarta subito le voci che non sono tra le 5000 parole; solo le voci candidate vengono interpretate. Sono mantenute solo le voci in tedesco (`lang_code` = `de`).

Per ogni voce vengono conservati: `word`, `pos`, `tags`, `forms` (forma, etichette, articolo), `it` (traduzioni italiane), `synonyms` (fino a 5), `senses` (glosse, etichette, esempi). Il risultato sono 6.133 voci: una parola può averne più di una (parti del discorso diverse, per esempio "essen" verbo e sostantivo).

## Fase 3: le coppie di frasi Tatoeba

`prepare_tatoeba.py` legge le frasi tedesche, italiane e inglesi e il file dei collegamenti. Costruisce due tipi di coppie:  
- **dirette** (`direct`): la frase tedesca è collegata direttamente a una frase italiana: 27.234 coppie;  
- **tramite l'inglese** (`pivot`): la frase tedesca e quella italiana sono entrambe collegate alla stessa frase inglese, ma non tra loro: 140.080 coppie. La traduzione italiana è corretta rispetto all'inglese, che a sua volta traduce il tedesco, quindi può discostarsi dal senso dell'originale.

Le dirette hanno la precedenza: se una frase ha una traduzione italiana diretta, non si usano le coppie tramite inglese per la stessa frase. Il file ha tre colonne separate da tabulazione: tipo, tedesco, italiano.

## Fase 4: generazione dei contenuti

Il compito è svolto da `FreeGenerator` in `free_content.py`. Per ogni riga del CSV costruisce una voce con gli stessi campi che avrebbe prodotto un modello di linguaggio: `term`, `translation`, `hint`, `info`, `construction`, `examples`, `present`, `preterite`, `participle`, `aux`, `conjugations`, più marcatori interni.

### Scelta della voce del Wiktionary

La parte del discorso del CSV viene tradotta in quella del Wiktionary (per esempio `part` in `particle`, `interj` in `intj`) e si tengono le voci corrispondenti. Se la parte del discorso è vuota si prendono tutte le voci tranne nomi propri, abbreviazioni, suffissi e voci sconosciute. Per i sostantivi con più voci (per esempio "See" maschile e femminile) si sceglie quella il cui articolo al nominativo singolare coincide con l'articolo del CSV.  
Se nessuna voce corrisponde, la parola risulta "assente nel Wiktionary" (175 casi nell'esecuzione).

### Termine, traduzione, informazioni

- **term**: i sostantivi con l'articolo (`der Bahnhof`); i verbi in infinito, preceduti da `sich` solo se **tutti** i significati sono riflessivi; il resto invariato.  
- **translation**: le prime tre traduzioni italiane distinte, nell'ordine in cui le riporta il Wiktionary, separate da virgola. Se non ce ne sono, si usa la traduzione inglese della lista di frequenza con il prefisso `(EN)` e la nota riceve il tag `tr_en`. Se non c'è nemmeno quella, la nota viene scartata.  
- **info**: per i sostantivi il genere e il plurale ("sostantivo m.; pl. die Bahnhöfe", oppure "senza plurale"); per gli aggettivi il comparativo e il superlativo; per i verbi un'indicazione di regolarità, separabilità e riflessività; per le altre parti del discorso il loro nome italiano.  
- **construction**: solo i casi marcati dal Wiktionary (`with-accusative`, `with-dative`, `with-genitive`), per esempio "+ Dativ / + Akkusativ" per `in`. Per i verbi è quasi sempre vuoto, perché il Wiktionary tedesco non ha le reggenze dei verbi in forma strutturata.  
- **hint**: sempre vuoto.

Regola per la regolarità di un verbo: il verbo è "debole (regolare)" se il preterito inizia con la radice dell'infinito e finisce in -te (per esempio `spüren`, `spürte`), altrimenti "irregolare (forte o misto)". È un'euristica: i verbi misti (`rennen`, `rannte`) e i modali risultano irregolari, che è corretto in senso lato, ma la classe precisa non è distinta.

### Forme principali dei verbi

Dalle forme etichettate del Wiktionary si ricavano:  
- il presente: le tre forme `present` (ich, du, er); il campo `present` della nota è "er" + terza persona;  
- il preterito: la forma `past`;  
- il participio II: la forma `participle-2`. Nei verbi modali questa forma coincide con l'infinito (`können`): in quel caso si ricava il participio da "gekonnt haben" (infinito perfetto);  
- l'ausiliare: le forme `auxiliary` con etichetta `perfect` che sono `haben` o `sein`, nell'ordine in cui compaiono; il campo mostra "haben", "sein" oppure "haben/sein";  
- il congiuntivo II, l'imperativo singolare e plurale (tra più varianti dell'imperativo plurale si sceglie la più corta: `wisst` e non `wisset`);  
- il prefisso separabile: se la prima forma del presente ha due parole e l'ultima è l'inizio dell'infinito (`fange an` e `anfangen`), il prefisso è `an`.

### Coniugazioni costruite con regole

Le righe di ciascun tempo, in ordine ich, du, er/sie/es, wir, ihr, sie/Sie, sono costruite così:

**presente**: ich, du, er dalle tre forme del Wiktionary; wir e sie dall'infinito (con prefisso separabile spostato in fondo: `fangen an`); ihr dall'imperativo plurale, altrimenti dalla radice dell'infinito più `t`. Caso speciale `sein`: bin, bist, ist, sind, seid, sind.

**preterito**: si parte dalla forma del preterito, e per le persone si aggiungono desinenze secondo la terminazione:  
- terminazione in -e (verbi deboli e misti: `spürte`): du `+st`, wir `+n`, ihr `+t` (`spürtest`, `spürten`, `spürtet`);  
- terminazione in -t o -d (`fand`): du `+est`, wir `+en`, ihr `+et` (`fandest`, `fanden`, `fandet`);  
- terminazione in -s, -ß, -x, -z (`las`): du `+t`, wir `+en`, ihr `+t` (`last`, `lasen`, `last`);  
- altri casi (`fuhr`): du `+st`, wir `+en`, ihr `+t` (`fuhrst`, `fuhren`, `fuhrt`).  
Il prefisso separabile viene riposizionato dopo la forma.

**perfetto**: ausiliare coniugato (`habe, hast, hat, haben, habt, haben` oppure `bin, bist, ist, sind, seid, sind`) più participio II. Se un verbo ha entrambi gli ausiliari, si usa il primo elencato dal Wiktionary (per `fahren`, `sein`).

**futuro**: `werde, wirst, wird, werden, werdet, werden` più infinito.

**congiuntivo II**: dalla forma del Wiktionary (`ginge`): du `+st`, wir `+n` (se la forma finisce in -e), ihr `+t`; `sein` è trattato a parte (wäre, wärst, wäre, wären, wäret, wären).

**imperativo**: tre righe: du (forma singolare, per esempio `geh!`), ihr (forma plurale, `geht!`), Sie (infinito con "Sie", `gehen Sie!`). Non esiste per i verbi che il Wiktionary non dota di imperativo (per esempio i modali): in quel caso la coniugazione è omessa e segnalata.

**riflessivi**: se il verbo è riflessivo in tutti i significati, il pronome (mich, dich, sich, uns, euch, sich) è inserito dopo il verbo coniugato.

I tempi prodotti per impostazione predefinita sono presente, preterito, perfetto, futuro; con `--tenses` si possono scegliere anche `congiuntivo2` e `imperativo`.

### Scelta degli esempi

Le frasi vengono prese da Tatoeba, non dal Wiktionary, perché solo Tatoeba ha la traduzione italiana. Procedimento:  
1. si costruisce un indice delle frasi (da 3 a 14 parole) per parola, sia con la forma esatta sia in minuscolo;  
2. per ogni parola si raccolgono le sue forme dal Wiktionary, escludendo abbreviazioni, forme obsolete, ausiliari e varianti;  
3. i sostantivi si cercano con la maiuscola esatta (per evitare di confondere "essen" verbo e "Essen" sostantivo); le altre parti del discorso in minuscolo; per i verbi separabili servono sia la radice sia il prefisso nella stessa frase, oppure una forma in una sola parola (`anfangen`, `angefangen`);  
4. i candidati sono ordinati prima per tipo (le coppie dirette prima di quelle tramite l'inglese), poi per vicinanza a 8 parole di lunghezza;  
5. si tolgono i duplicati (stessa frase tedesca o stessa traduzione) e si prendono fino a 5 esempi.

Se tra gli esempi c'è almeno una coppia tramite inglese, la nota riceve il tag `ex_pivot`.

## Fase 5: validazione

`make_anki_notes.py` valida ogni voce prima di creare la nota.  
**Errori che scartano la nota**: il lemma restituito diverso da quello richiesto; termine vuoto; traduzione vuota.  
**Avvisi** (la nota viene creata): il termine non contiene il lemma; meno di 5 esempi; per i verbi forma mancante di presente, preterito, participio o ausiliare; coniugazione incompleta (righe mancanti o vuote), che comporta che quella nota di coniugazione non viene creata; traduzione solo inglese; assenza dal Wiktionary.

Tutto finisce in `problems.tsv`, con tre colonne: lemma, tipo, dettaglio.

## Fase 6: audio

Il programma procede in due passate, per generare ogni file una sola volta e solo se manca:  
1. una passata di registrazione costruisce le note e raccoglie i testi da sintetizzare;  
2. la sintesi produce i file mancanti; un secondo passaggio costruisce poi le note facendo riferimento solo ai file realmente esistenti.

Il nome del file è `de_` più i primi 16 caratteri dello SHA-1 di voce e testo, più `.mp3`: lo stesso testo con la stessa voce dà sempre lo stesso file, e rilanciando il programma ciò che esiste già non viene rigenerato. Le richieste sono parallele (8 contemporanee), ognuna con fino a 4 tentativi e attesa crescente; il file viene scritto con estensione `.part` e rinominato solo a sintesi riuscita, per non lasciare file troncati.

Che cosa viene letto (opzione `--audio-parts`):  
- `term`: il termine, nel campo Audio;  
- `examples`: ogni frase di esempio, inclusa nel campo dell'esempio come `[sound:file.mp3]`;  
- `forms`: presente, preterito e participio, nel campo AudioForms dei verbi;  
- `conjugation`: le sei righe di una coniugazione, unite da punti, nel campo Audio della nota di coniugazione.

Nell'esecuzione completa: 23.963 file, nessun errore di sintesi.

## Fase 7: note e pacchetti

### Tipi di nota e campi

I tipi di nota sono quelli definiti in `00_concetti-e-info/formati_notes_anki.md`, realizzati in `anki_models.py` con identificativi fissi (1739100001, 1739100002, 1739100003).

**`EV_lng_word`** (non verbi): Term, Translation, Language ("tedesco"), Reading (vuoto), Hint (vuoto), Construction, Info, Audio, Listen ("y"), Example1-5, Image (vuoto), Source, Notes (vuoto). Carte: Riconoscimento, Produzione, Ascolto (solo se Listen e Audio sono compilati), Costruzione (solo se Construction è compilato).

**`EV_lng_verb_overview`**: Term, Translation, Hint, Present, Preterite, Participle, Aux, Construction, Info, Audio, AudioForms, Listen, Example1-5, Source, Notes. Carte: Riconoscimento, Produzione, Ascolto, Forme (se Participle è compilato), Costruzione.

**`EV_lng_verb_conjugation`**: Question ("anfangen, indicativo presente (Präsens)"), Answer (sei righe separate da `<br>`), Language, Audio, Source, Notes. Una sola carta per nota.

Ogni esempio è un campo con tre parti separate da `<br>`: frase tedesca, traduzione italiana, riferimento audio. Il campo Source contiene "Core 5000 · livello · cat. X" (per esempio "Core 5000 · Core-1000 · cat. A").

Il tipo `EV_lng_sentence` non è stato prodotto, perché la lista contiene parole e non frasi.

### Tag

`lvl_Core-1000` e simili (livello), `cat_A` (categoria), `pos_noun` (parte del discorso), `src_B1_freq` (origine nella lista), `tempo_presente` (solo note di coniugazione), `tr_en` (traduzione solo inglese), `ex_pivot` (almeno un esempio con traduzione tramite l'inglese). I tag `tr_en` e `ex_pivot` servono a trovare in Anki le note da rivedere.

### Mazzi e riesportazione

Ogni livello è un mazzo `Tedesco::Core 5000::Core-1000` (e analoghi), esportato in un file `.apkg` separato. L'identificativo del mazzo deriva da un hash del nome; l'identificatore di ogni nota (GUID) deriva dal tipo di nota e dal lemma (e dal tempo, per le coniugazioni): importando di nuovo una versione corretta, Anki aggiorna le note esistenti invece di duplicarle.

## Esecuzione e risultati

Parole elaborate: 5.000. Note create:  
- `Core-1000`: 1.973; `Core-2000`: 2.016; `Core-3000`: 1.424; `Core-4000`: 1.990; `Core-5000`: 2.145;  
- per tipo: 3.659 parola, 1.180 panoramica del verbo, 4.709 coniugazione (su 1.180 verbi, quattro tempi ciascuno, meno 11 incompleti).

Segnalazioni in `problems.tsv`:  
- 161 note scartate, tutte nel livello `Core-3000`: sono parole che esistono solo nella lista B1 (nessun rango di frequenza, quindi nessuna traduzione inglese) e che il Wiktionary non traduce in italiano. Tra le prime 25 in ordine alfabetico ci sono termini svizzeri o austriaci o dell'amministrazione e del lavoro (`Abwart`, `Billett`, `Bankomat-Karte`, `Betriebsrat`), espressioni a due parole (`bekannt geben`, `Bescheid geben`) e participi (`ausgebildet`, `befreit`); per parte del discorso sono 85 sostantivi, 25 verbi e 51 voci senza parte del discorso. L'elenco completo si ricava da `problems.tsv` (righe di tipo `scartata`);  
- 845 note con solo la traduzione inglese (tag `tr_en`);  
- 1.656 parole con meno di 5 esempi: 654 senza alcun esempio, 338 con uno, 273 con due, 199 con tre, 192 con quattro;  
- 175 parole assenti dal Wiktionary con la parte del discorso del CSV;  
- 17 verbi senza forma del presente, quindi senza la nota di coniugazione del presente.

## Controlli eseguiti

- **prova a vuoto** (`--mock`): contenuti e audio finti, per verificare la struttura dei pacchetti senza rete;  
- **ispezione del database** dei pacchetti: presenza dei tre tipi di nota, numero di campi (17, 19 e 6), carte per modello (per esempio, per sei parole, 4 carte Riconoscimento, 4 Produzione, 4 Ascolto e 1 Costruzione per le parole, più 8 carte di coniugazione);  
- **verifica a mano delle coniugazioni**: presente, preterito, perfetto e imperativo di `sein`, `haben`, `gehen`, `fahren`, `anfangen`, `können`, `wissen`, `lesen`, `arbeiten`, `nehmen`, `erinnern`; i test hanno fatto correggere cinque difetti (imperativo plurale `wisset`, preterito in -s come `lasest`, participio dei modali, falso positivo nelle reggenze, esempi non pertinenti per ausiliari e verbi separabili);  
- **prova con audio reale** su 6 parole, 38 file;  
- **esecuzione completa** con controllo del log e dei conteggi.

## Limiti noti

- **Ordine dei significati**: la traduzione segue l'ordine del Wiktionary, non la frequenza d'uso. Esempio: `gehen` mostra "camminare, andare, andarsene".  
- **Qualità delle traduzioni**: le traduzioni italiane del Wiktionary non sono state verificate una per una; alcune sono del significato raro (`warten` include "fare la manutenzione").  
- **Esempi**: 654 parole non ne hanno; gli esempi tramite l'inglese possono essere imprecisi (Tatoeba contiene anche frasi con nomi propri e con traduzioni libere); per le parole molto brevi o ambigue la frase può contenere un'altra forma o un altro significato (per `der` compaiono frasi con `das`, perché le forme dell'articolo sono tutte considerate forme della voce).  
- **Reggenze**: il campo Construction è compilato quasi solo per le preposizioni, e nella maggioranza dei verbi è vuoto. La carta "Costruzione" è quindi poco presente.  
- **Verbi**: il tipo di verbo (forte, debole, misto) è un'euristica; `haben` è indicato "anche riflessivo" perché il Wiktionary registra un significato riflessivo; l'ausiliare per verbi con entrambi è il primo elencato.  
- **Verbi mancanti**: i modali non hanno l'imperativo; 17 verbi non hanno il presente nel Wiktionary.  
- **Categorie**: assegnate dal giudizio dell'autore del lavoro, oltre il rango 3.000 solo rivedute in modo leggero; quote non rispettate.  
- **Provenienza della lista di frequenza** e licenza non verificate.  
- **Audio**: voce unica, sintesi automatica, non ascoltata a campione; uso di un servizio non ufficiale.  
- **Attribuzione**: il campo Source non cita Wiktionary né Tatoeba. Per l'uso personale non è un problema, ma la ridistribuzione richiede l'attribuzione richiesta dalle licenze (CC BY-SA per Wiktionary, con condivisione allo stesso modo, e CC BY per Tatoeba, con indicazione degli autori delle frasi).  
- **Importazione**: i pacchetti non sono stati provati in Anki. I pacchetti pesano 128-195 MB ciascuno, per l'audio.

## Come rieseguire il lavoro

Dipendenze: Python 3, `poppler-utils` (solo per `build_core_5000.py`), e i pacchetti Python `genanki` e `edge-tts` (`pip install genanki edge-tts`, preferibilmente in un ambiente virtuale). Per il percorso gratuito non serve alcuna chiave di servizio; `anthropic` serve solo con `--source claude`.

Procedura, con comandi eseguiti da `lng_deutsch/build_word_list/src/python/`:

1. **lista e categorie**: `python3 build_core_5000/build_core_5000.py` poi `python3 build_core_5000/build_core_5000_categories.py`;  
2. **Wiktionary**: scaricare il file dal sito kaikki.org (percorso `dewiktionary/Deutsch/kaikki.org-dictionary-Deutsch.jsonl`, circa 3,4 GB), poi `python3 extract_wiktionary.py <percorso del file>`;  
3. **Tatoeba**: scaricare in una cartella i quattro file elencati nell'intestazione di `prepare_tatoeba.py`, poi `python3 prepare_tatoeba.py <cartella>` (circa un minuto);  
4. **carte**: `python3 make_anki_notes/make_anki_notes.py`, che scrive in `lng_deutsch/data/anki_out/` (l'opzione `--out-dir` permette un'altra cartella).

Opzioni utili di `make_anki_notes/make_anki_notes.py`:  
- `--limit N`, `--offset N`, `--levels Core-1000,Core-2000`: lavorare su una parte;  
- `--tenses presente,preterito,perfetto,futuro,congiuntivo2,imperativo` o `none`;  
- `--audio {edge,mock,none}` e `--audio-parts term,examples,forms,conjugation`: per escludere gli esempi l'audio si genera in una frazione del tempo;  
- `--no-listen`: non attiva le carte di ascolto;  
- `--mock`: prova senza rete.

Il lavoro è riprendibile: i contenuti sono salvati in `<cartella>/cache/content_free.jsonl` e l'audio in `<cartella>/media/`; dopo un'interruzione basta rilanciare il comando.  
Se si modificano le regole di `free_content.py` occorre cancellare la cache dei contenuti (non quella dell'audio) per rigenerare le note.

## Storia delle scelte

1. **Prima versione con un modello di linguaggio a pagamento**: `make_anki_notes.py` nacque per generare traduzione, esempi e coniugazioni con l'API di Claude (modello `claude-opus-5-5`, uscita strutturata in JSON validato, lotti di 6 parole). Il percorso c'è ancora (`--source claude`), ma non è mai stato eseguito con credenziali reali. La stima di costo per le 5000 parole era di circa 40-70 dollari con quel modello, circa la metà con un modello più economico.  
2. **Vincolo di sole fonti gratuite**: ha reso necessario costruire il contenuto da dizionari e corpora liberi. Wiktionary offre dati curati da persone, quindi più affidabili per le forme verbali di un modello di piccole dimensioni.  
3. **Modelli locali**: è stata valutata la traduzione automatica locale con il modello `Helsinki-NLP/opus-mt-de-it` per tradurre gli esempi del Wiktionary. Il modello esiste solo nel vecchio formato `pytorch_model.bin`; caricarlo richiede di disattivare la protezione di PyTorch contro il codice nei file pickle, e quel passaggio non è stato eseguito. Dettagli e alternative nella lezione `00_concetti-e-info/lezev_modelli-ai-locali_hugging-face_gpu.md`.  
4. **Fonte degli esempi**: quindi solo Tatoeba, con il limite sugli esempi visto sopra.

## Miglioramenti possibili

- tradurre in locale gli esempi del Wiktionary per colmare le 654 parole senza esempi;  
- riordinare i significati per frequenza d'uso e limitare la traduzione al senso principale;  
- tradurre o escludere le 161 parole scartate, che sono in parte non standard (Svizzera, Austria);  
- aggiungere le reggenze dei verbi da una fonte strutturata;  
- ascoltare un campione dell'audio e valutare una seconda voce;  
- controllare un campione delle note in Anki con il tag `tr_en` o `ex_pivot` e correggere le regole;  
- aggiungere al campo Source l'attribuzione delle licenze, se i mazzi saranno distribuiti;  
- verificare e documentare la provenienza della lista di frequenza.
