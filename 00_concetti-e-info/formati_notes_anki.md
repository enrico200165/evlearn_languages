# Formati delle note Anki (versione semplificata)

## Regole comuni

- L'ordine dei campi è quello indicato.
- Il primo campo è obbligatorio e Anki lo usa per riconoscere i doppioni.
- I campi audio contengono `[sound:nomefile.mp3]`.
- `Example1` ... `Example5` contengono frase, traduzione ed eventuale audio, separati da `<br>`.
- `Listen`: un valore qualsiasi (es. `y`) attiva la carta di ascolto, se c'è anche l'audio.
- `Hint` compare solo nella domanda di produzione (e nella risposta); `Info` solo nella risposta.
- La risposta di ogni carta mostra tutti i campi compilati, audio compreso.
- Una parola con più significati è una sola nota, con i significati in `Translation`.
- Se due lingue hanno lo stesso primo campo, Anki segnala un doppione: va confermato che sono note distinte.
- Un verbo tedesco va in `EV_lng_verb_overview`, non anche in `EV_lng_word`.
- Argomenti e livelli vanno nei tag; le carte da correggere si marcano con un flag.

## EV_lng_word

Vocaboli, preposizioni e verbi non tedeschi.

1. **Term** (obbligatorio): parola in lingua straniera; i nomi tedeschi con l'articolo. Es. `der Bahnhof`
2. **Translation** (obbligatorio): traduzione in italiano, eventualmente anche in inglese. Es. `la stazione`
3. **Language** (obbligatorio): lingua straniera, visibile nella domanda. Es. `tedesco`
4. **Reading**: trascrizione o lettura (romaji, pinyin, kana). Es. `taberu`
5. **Hint**: suggerimento per la carta di produzione, per distinguere i sinonimi. Es. `registro formale`
6. **Construction**: ciò che la parola richiede: preposizione, caso o entrambi; una riga per costruzione, con il significato se cambia. Es. `auf + Akkusativ`
7. **Info**: parte del discorso, genere, plurale. Es. `sostantivo m.; pl. die Bahnhöfe`
8. **Audio**: pronuncia di Term. Es. `[sound:bahnhof.mp3]`
9. **Listen**: attiva la carta di ascolto. Es. `y`
10. **Example1**: esempio d'uso. Es. `Der Bahnhof ist hier. – La stazione è qui.`
11. **Example2**
12. **Example3**
13. **Example4**
14. **Example5**
15. **Image**: immagine. Es. `<img src="bahnhof.jpg">`
16. **Source**: fonte. Es. `Lezione 5`
17. **Notes**: note libere

Carte:

- Riconoscimento: domanda con Term e Audio.
- Produzione: domanda con Translation, Language e Hint.
- Ascolto: domanda con Audio, se Listen e Audio sono compilati.
- Costruzione: domanda con Term e Translation, se Construction è compilato; risposta con Construction.

## EV_lng_sentence

Frasi di conversazione con varianti.

1. **Sentence** (obbligatorio): frase o breve scambio in lingua straniera. Es. `Wie geht's?`
2. **Translation** (obbligatorio): traduzione. Es. `Come va?`
3. **Language** (obbligatorio): lingua straniera, visibile nella domanda. Es. `tedesco`
4. **Reading**: trascrizione o lettura
5. **Variants**: varianti, una per riga, con traduzione ed eventuale audio. Es. `Wie geht es dir? – Come stai?`
6. **Hint**: suggerimento per la carta di produzione, per distinguere i sinonimi. Es. `registro formale`
7. **Info**: contesto e registro. Es. `colloquiale`
8. **Audio**: audio di Sentence. Es. `[sound:wie_gehts.mp3]`
9. **Listen**: attiva la carta di ascolto. Es. `y`
10. **Image**: immagine o fotogramma della scena. Es. `<img src="scena.jpg">`
11. **Source**: fonte. Es. `Dialogo 2`
12. **Notes**: note libere

Carte:

- Riconoscimento: domanda con Sentence e Audio.
- Produzione: domanda con Translation, Language e Hint.
- Ascolto: domanda con Audio, se Listen e Audio sono compilati.

## EV_lng_verb_overview

Sintesi di un verbo tedesco.

1. **Term** (obbligatorio): infinito, con `sich` se riflessivo. Es. `anfangen`
2. **Translation** (obbligatorio): traduzione. Es. `cominciare`
3. **Hint**: suggerimento per la carta di produzione, per distinguere i sinonimi. Es. `registro formale`
4. **Present**: 3ª persona singolare del presente. Es. `er fängt an`
5. **Preterite**: Präteritum, 3ª persona singolare. Es. `er fing an`
6. **Participle**: Partizip II; attiva la carta delle forme. Es. `angefangen`
7. **Aux**: ausiliare: haben, sein o entrambi. Es. `haben`
8. **Construction**: ciò che la parola richiede: preposizione, caso o entrambi; una riga per costruzione, con il significato se cambia. Es. `mit + Dativ`
9. **Info**: regolare o irregolare, livello, altre caratteristiche. Es. `forte, separabile`
10. **Audio**: pronuncia dell'infinito. Es. `[sound:anfangen.mp3]`
11. **AudioForms**: pronuncia delle forme principali. Es. `[sound:anfangen_forme.mp3]`
12. **Listen**: attiva la carta di ascolto. Es. `y`
13. **Example1**: esempio d'uso. Es. `Der Kurs fängt um neun an. – Il corso comincia alle nove.`
14. **Example2**
15. **Example3**
16. **Example4**
17. **Example5**
18. **Source**: fonte. Es. `Lezione 7`
19. **Notes**: note libere

Carte:

- Riconoscimento: domanda con Term e Audio.
- Produzione: domanda con Translation, Hint e l'indicazione fissa "verbo tedesco".
- Ascolto: domanda con Audio, se Listen e Audio sono compilati.
- Forme: domanda con Term, se Participle è compilato; risposta con forme, ausiliare, Construction e AudioForms.
- Costruzione: domanda con Term e Translation, se Construction è compilato; risposta con Construction.

## EV_lng_verb_conjugation

Un verbo in un dato modo e tempo, per qualsiasi lingua.

1. **Question** (obbligatorio): verbo, modo e tempo. Es. `amare, indicativo futuro`
2. **Answer** (obbligatorio): coniugazione completa, una persona per riga. Es. `io amerò<br>tu amerai<br>lui/lei amerà<br>noi ameremo<br>voi amerete<br>loro ameranno`
3. **Language** (obbligatorio): lingua del verbo, visibile nella domanda. Es. `italiano`
4. **Audio**: coniugazione letta in lingua straniera, nella risposta. Es. `[sound:amare_futuro.mp3]`
5. **Source**: fonte. Es. `Grammatica, cap. 4`
6. **Notes**: note libere

Carte:

- Una sola: domanda con Question e Language, risposta con Answer e Audio.
