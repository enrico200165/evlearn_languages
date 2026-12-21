"""Assegnazione delle categorie funzionali A-F alle parole di core_5000_de.csv.

Regole (vedi 00_concetti-e-info/010_linguistica/metriche-studio_3.md):
  A funzionale e strutturale     B interazione sociale
  C vita professionale generale  D vita quotidiana e servizi
  E media, attualità e società   F apprendimento e metalinguaggio
  X specialistico: da rimandare a liste successive
Le liste sono assegnazioni a giudizio; ciò che non è elencato prende il valore
di default in assign() (build_core_5000_categories.py).
"""

LISTS = {}


def add(cat, text):
    LISTS.setdefault(cat, set()).update(w.replace("_", " ") for w in text.split())


# ---------------------------------------------------------------- ranghi 1-1000
add("B", """sprechen fragen Frage Antwort antworten erzählen glauben meinen scheinen erklären rufen bitten
bitte danke lachen lächeln lieben Liebe freuen Freund Gefühl fühlen Angst hoffen wünschen Meinung Idee
Gespräch reden reagieren Reaktion Herr Frau Mann Kind Junge Mädchen Gast Stimme Kritik schweigen
wichtig interessant schön toll schlimm lieb natürlich okay Mensch Mutter Vater Eltern Sohn Tochter
Bruder Schwester Familie Mama Dame Leute Glück erinnern Erinnerung Traum Sorge Interesse interessieren
überraschen gefallen persönlich Gedanke Name Person helfen Hilfe vorstellen Beziehung ach oh na""")
add("C", """Arbeit arbeiten Unternehmen Firma Kollege Mitarbeiter Chef Projekt Team Aufgabe Problem Lösung Ziel
Ergebnis Entscheidung entscheiden planen Plan Betrieb Geschäft Kunde Angebot Vertrag Produkt Produktion
Methode Verfahren Leistung Erfolg erfolgreich Entwicklung entwickeln Prozess Programm Phase Einsatz
einsetzen Information Daten Analyse Risiko Gewinn Vorteil Anteil Angabe angeben Bereich Funktion Stelle
erreichen ermöglichen liefern unterstützen verwenden nutzen bieten anbieten beschäftigen aufbauen
übernehmen leisten berichten mitteilen beteiligen erhöhen fordern erfüllen verdienen Verbindung""")
add("F", """Wort Satz Beispiel Text Sprache Regel Begriff Bedeutung bedeuten lernen Lehrer Schüler Schule
Universität Professor studieren Vorlesung Kapitel Abschnitt Tabelle Abbildung Thema lesen schreiben
verstehen Buch Aussage Fehler falsch richtig Wintersemester Vergleich vergleichen Darstellung darstellen
beschreiben Folie Einführung Studie bezeichnen nennen wiederholen Absatz Beziehungsweise""")
add("D", """Haus Wohnung Zimmer Tür Fenster Tisch Bett Straße Stadt Auto Zug Hotel Reise reisen fahren kaufen
essen trinken Wasser Geld Preis Uhr Stunde Tag Woche Monat Nacht Abend Morgen Minute Sekunde Zeit Jahr
Mal Hand Kopf Auge Arm Bein Fuß Haar Mund Gesicht Blut Herz Körper Arzt Patient Doktor Ort Platz Dorf
Boden Luft Licht Sonne Himmel Meer Berg Hund Tier Brief Foto Film Musik Zeitung Internet Sonntag Freitag
März April Sommer wohnen schlafen holen schicken öffnen laufen sitzen warten besuchen Bank Glas
Kosten kosten zahlen bezahlen verkaufen Auto Tochter Kilometer Hälfte Tisch Platz Feier feiern bauen""")
add("E", """Deutschland Europa USA EU Bayern Österreich Schweiz Russland Frankreich China Türkei Deutsche deutsch
französisch russisch amerikanisch englisch europäisch politisch international sozial wirtschaftlich
national Staat Regierung Politik Partei Präsident Gesellschaft Krieg Gesetz Polizei Flüchtling Markt
Wirtschaft Euro Dollar Million Milliarde Prozent Kunst Kultur Kirche Gott Tod sterben tot Energie Medien
Interview Verein Sport Spiel spielen Spieler Trainer Tor öffentlich Bürger Natur Gefahr Sicherheit
Freiheit Literatur medizinisch Institut Welt Land Struktur Element Faktor Temperatur Gas Erde""")
add("X", "Molekül Elektron Atom Protein Zelle Chemie chemisch Ferse Bindung")

# --------------------------------------------------------------- ranghi 1001-2000
add("A", """total nötig ernst jeweilig riesig regelmäßig typisch extrem eindeutig leise komplett bereit vorhanden
lauten herrschen überlegen umfassen heben wechseln einstellen einfallen ausreichen brechen fassen entfernen
auffallen verteilen nachdenken genügen schieben abnehmen vertreten stoßen umgehen verlaufen abhängen
eintreten festhalten beenden festlegen hinweisen wenden behalten ausfallen ausmachen abgeben zurück
Abstand Schluss Ansatz Rest Inhalt Ereignis Gebiet Summe Gang Zeichen Gegensatz Spur Rand Augenblick Zweck
Fläche Gegenteil Tatsache Länge Dauer Ausnahme Gelegenheit Alternative Detail Art Teil Fall Form Sache Ding
Punkt Seite Ende Anfang Weise Mitte Reihe Menge Zahl Größe Zustand Höhe Lage Wert Stück Unterschied Grund
Möglichkeit Anzahl Meter Hälfte Zeitpunkt Voraussetzung Ursache Wirklichkeit Aufnahme Gegenstand""")
add("B", """glücklich Wunsch Hoffnung Besuch Spaß Freude nett freundlich herzlich traurig lustig wütend müde froh
stolz zufrieden Ahnung Verständnis ehrlich danken einladen Einladung grüßen küssen vertrauen versprechen
behaupten schreien weinen hassen fürchten Tante Onkel Oma Opa Nachbar Partner Freundschaft Verwandte
Geschenk Geburtstag Party heiraten Überraschung Streit streiten entschuldigen Entschuldigung verabschieden
Abschied begrüßen willkommen hübsch süß schade peinlich komisch seltsam merkwürdig neugierig verrückt
verliebt vermissen hallo Mut loben Ärger ärgern aufregen enttäuschen erschrecken beruhigen zustimmen
widersprechen Lust Zweifel Vorwurf Vorschlag vorschlagen empfehlen raten ablehnen akzeptieren
bedanken wunderbar perfekt super schrecklich unglaublich angenehm einsam dankbar nervös erzählen
Erzählung Witz Streit Lächeln Träne Kuss Schreck Sympathie sympathisch Mama Papa""")
add("C", """Maßnahme Beitrag Kontrolle Organisation Behörde Unterstützung Herausforderung Qualität Bericht Forderung
Auftrag Aktivität Experte Praxis Wettbewerb Service Dienst Büro Arbeitsplatz Karriere Beruf Ausbildung
Zusammenarbeit Verantwortung verantwortlich zuständig Vertreter Kommunikation Handel Konkurrenz Industrie
Anbieter Hersteller Käufer Verkäufer Gehalt Lohn Personal Verwaltung Abteilung Termin Leitung Führung
Bedarf Planung Statistik Vorschrift Antrag Kandidat Gewerkschaft Arbeitslosigkeit herstellen organisieren
gründen leiten präsentieren fördern verbessern reduzieren einführen starten realisieren erstellen
finanzieren beraten Beratung bestellen vereinbaren verschieben veröffentlichen kontrollieren besprechen
erledigen testen Test Ausgabe Einnahme selbstständig flexibel finanziell Unternehmer Meister Chef
Beschäftigung Auftritt Vertrag arbeitslos Bewerbung Sitzung Konferenz Mitarbeiterin Praktikant
Arbeiter Angestellte Jobs Job Ausstellung Veranstaltung Teilnehmer teilnehmen Vortrag Zugang
Technik Technologie Maschine Netzwerk Gerät Material Hersteller Produzent Fortschritt Änderung ändern""")
add("D", """Küche Montag Mai Januar September Schulter Finger Haut Garten Papier Wagen Schiff Bier Kaffee Nase Hals Zahn
Ohr Knie Bauch Brust Lippe Knochen Muskel Magen Atem Schmerz Krankheit krank gesund heiß warm kalt kochen
tanzen schwimmen wandern klettern Restaurant Flughafen Krankenhaus Bus Bahnhof Bahn Fahrrad Flug Flugzeug
Koffer Strand Urlaub Kino Telefon Handy Fernseher Fernsehen Radio Schlüssel Tasche Kleid Hose Hemd Mantel
Hut Brille Schuh Kleidung Brot Fleisch Milch Zucker Salz Tee Wein Ei Eis Fett Lebensmittel Frühstück
Flasche Messer Stuhl Decke Treppe Dach Keller Flur Wohnzimmer Bad Gebäude Hof Ecke Laden Kasse Rechnung
Karte Adresse Post Wetter Regen Schnee Wind Wolke Sturm Feuer Strom Zigarette Alkohol rauchen Pause
Freizeit Hunger Schlaf Unfall Medikament Klinik Operation Verletzung verletzen Gesundheit Ware
einkaufen Kauf günstig billig teuer sparen Schulden Koffer Kamera Video Foto Musik singen Lied Konzert
Theater Museum Park Bibliothek Pflanze Blume Baum Wald Stein Fluss See Küste Tal Hügel Gras Wiese Sand
Garten waschen Hemd Kaffee Geld Bett Tür Fenster Küche Bad Schlüssel Zelt Hütte Hafen Brücke Mauer
Gast Hotel Zimmer anrufen anziehen ausziehen aufstehen aufwachen einsteigen einziehen abholen packen
bedienen klingeln Brief Paket Gepäck Bahn Autobahn Verkehr Fahrzeug Fahrer Tourist Reise Ausflug
Geburt Geburtstag Frühstück Hunger Mittagessen Abendessen Gewicht Fieber Husten Zahn Hand Fuß Bein""")
add("F", """Definition Theorie Titel Roman Beschreibung Erklärung Artikel Übung Prüfung Unterricht Student Studium
Seminar Buchstabe Übersetzung übersetzen Übersetzer Gedicht Zeile Grafik Zusammenfassung zusammenfassen
definieren zeichnen beantworten aussprechen korrigieren markieren üben prüfen auswählen ergänzen Liste
Note Lehre Schrift Fach Wissenschaft Wissenschaftler Forschung Aussage mündlich schriftlich korrekt
verständlich Begründung begründen Beweis beweisen Diskussion Kapitel Inhalt Zitat Quelle Lektüre""")
add("E", """Westen Opfer Bevölkerung Volk Wald Insel Sieg König Mannschaft Politiker Generation Wahrheit Haushalt
Fußball Integration Gericht Kultur Vergangenheit Konflikt Krise Journalist Presse Steuer Rente Kredit
Einkommen Gewalt Krieg Katastrophe Virus Klima Umwelt Landwirtschaft Tourismus Religion Protest Reform
Richter Urteil Gefängnis Strafe Täter Auswanderung Migrant Ausländer Flucht Heimat Grenze Staat""")
add("X", "Metall Nerv Vitamin Flüssigkeit Molekül elektronisch parallel senkrecht waagerecht")

# --------------------------------------------------------------- ranghi 2001-3000
# (default D: vita quotidiana, per le voci B1)
add("A", """auseinander durcheinander geradeaus rauf raus voraus vorn vorwärts rückwärts aufwärts abwärts gleichfalls
meinetwegen möglichst sämtliche selber so_viel wie_viel vor_allem noch_mal ein_bisschen jedes_Mal mal lange
nah paar recht wert heim als_ob jederzeit hinterher nebenbei nirgendwo umsonst neulich soviel inklusive
einschließlich Reihenfolge Ersatz Breite vorläufig minimal gültig dauernd nirgends nebenan vorhin
anfangs extra fertig folgend original sonst""")
add("B", """fröhlich Humor treu Laune Unglück Hobby Abenteuer Kompromiss Enttäuschung Geduld Lüge Rücksicht Gruß
höflich verzeihen Verzeihung Prost Glückwunsch Gratulation gratulieren Heimweh Kuss Cousine Cousin Neffe
Nichte Enkel Geschwister Ehepaar Ehefrau Hochzeit beleidigen schimpfen weigern umarmen amüsieren begeistert
mutig gemütlich optimistisch zuverlässig furchtbar fantastisch prima klasse einverstanden gespannt zweifeln
Bitte Vergnügen vergnügt vergnügen Langeweile ärgerlich erschöpft verliebt verabredet Verabredung bekannt
hässlich schuldig Schuld Wunsch bewerben""")
add("C", """Architekt Ingenieur Dokument Zahlung Unterschrift unterschreiben Qualifikation Konferenz Versicherung
Fabrik Praktikum Besprechung Bewerbung Vermittlung Eröffnung Präsentation Betreuung kündigen Kündigung
beantragen Frist Lieferung Spezialist Sekretär Meldung Recherche Beleg Kopie kopieren Arbeitserlaubnis
Arbeitsstelle Aushilfe Betriebsrat Fachmann Fachfrau Fachleute Fortbildung Weiterbildung Teilzeit Vollzeit
Lehrling Lehrstelle Lebenslauf Vorstellungsgespräch Visitenkarte Kenntnisse Zertifikat Diplom Überstunde
Mahnung Zinsen Mehrwertsteuer Rabatt Sonderangebot Garantie Reklame Prospekt Katalog Formular Stempel
Quittung Unterlagen Terminkalender Praktikant Kursleiter Angestellte Betreuer Pfleger Handwerker Mechaniker
Hausmeister Verkäufer Serviceangestellte Berufstätig berufstätig Sozialarbeiter Aufforderung Anleitung
Bedienungsanleitung Gebrauchsanweisung Bestätigung Anmeldung Vertretung Beratung Verwaltung""")
add("F", """Aussprache buchstabieren Wörterbuch Lexikon Muttersprache Zweitsprache Fremdsprache nachschlagen
Klassenarbeit Hausaufgabe Referat Intensivkurs Nachhilfe Alphabet Schrift Heft Tafel Abitur Zeugnis
unterrichten Biologie Rätsel Quiz Bleistift Kugelschreiber Stift Kuli notieren aufschreiben vorlesen
Wiederholung Überschrift Lerner Studierende Ausfüllen ausfüllen Muttersprache stilistisch""")
add("E", """Asyl Migration Minderheit Infektion Verbrecher Dieb Einbrecher Einbruch festnehmen verhaften Täter Polizist
bestrafen Kriminalpolizei Krimi Streik streiken Protest Rathaus Kraftwerk Metropole Denkmal Burg Ozean Oper
Orchester Galerie Magazin Reportage Reporter Hörer Zuhörer Sportart Profisportler Tennis Basketball
Volleyball Golf Rekord Sieger siegen Verlierer Umweltschutz Import Fabrik Wirt Kompromiss Droge Zone""")

# --------------------------------------------------------------- ranghi 3001-4000
# (default E; i verbi senza altra indicazione prendono A, vedi assign())
add("X", """organisch Substanz physikalisch Gleichung Gleichgewicht konstant linear Teilchen Effekt Verteilung Welle
Enzym Wahrscheinlichkeit Gehirn Objekt Formel spezifisch Bakterie Komponente Ion Schicht Experiment
Potenzial Variable Volumen DNA Gen Aminosäure Matrix Organismus Chromosom Mittelwert Schwingung Vektor
Sauerstoff Winkel Base Spektrum Frequenz Materie Differenz Faser Rezeptor Strahlung Dichte Proton Parameter
Wellenlänge Gewebe Membran Synthese Hormon Säure Kohlenstoffdioxid Wechselwirkung Ableitung Mathematik
Physik Soziologie Gefäß Niere Leber Organ Kilogramm Milliliter Zentimeter Millimeter Milligramm Liter
Berechnung Messung empirisch mathematisch genetisch optisch magnetisch experimentell funktionell
Koordination Mechanismus Masse Kern Aktiengesellschaft Bruttoinlandsprodukt Zentralbank Fraktion""")
add("B", """Papa hey äh naja ah aha Leid Wut Ironie ironisch Seele flüstern grinsen seufzen nicken murmeln Schönheit
Stille blöd Scheiße verzweifeln zittern ehren Ehre Spannung beeindrucken faszinieren""")
add("C", """Job Konzern Umsatz Management Marketing Manager Investition investieren Investor Kapital Aktie Vermögen
Dienstleistung Strategie Konzept Initiative Kompetenz Kooperation Aufwand Bilanz Verbraucher Konsument
Branche Arbeitgeber Arbeitnehmer Arbeitsmarkt Vorstand Geschäftsführer Auflage Kommentar Engagement
Anforderung Verwendung Nutzung Verkauf Standort Finanzierung Plattform Version Infrastruktur Beschäftigte
durchführen umsetzen betreiben steuern erwerben anpassen erzielen verhandeln Verhandlung zusammenarbeiten
bearbeiten Entwurf Besitzer Konkurrent Nutzer Regelung Sitzung Erwartung Behandlung""")
add("D", """Wochenende Samstag Mittwoch Donnerstag Dienstag Februar Juni Oktober November Dezember Juli August
Nachmittag Mittag Winter Herbst Frühjahr Pferd Katze Fisch Vogel Kuh Computer E-Mail Webseite online Café
Schreibtisch Fahrt gelb braun grau Weile Schuss Laden""")
add("F", """Zitat zitieren Kategorie Kriterium Silbe Klausur Lehrstuhl Hochschule Volkswirtschaftslehre
Betriebswirtschaftslehre Philosophie Bezeichnung benennen sprachlich Dichter Erzähler literarisch
Sommersemester Wintersemester""")
add("A", """vollständig heutig unmittelbar offensichtlich unbekannt rasch real erheblich stabil null enorm weitgehend
gegenseitig vollkommen massiv zeitlich beliebig stetig selbe gelegentlich scheinbar schlicht angemessen
grob momentan derart ausführlich denkbar Grad Maß Mark""")

# --------------------------------------------------------------- ranghi 4001-5000
add("X", """kinetisch analytisch Substitution Fettsäure Wasserstoff Arterie Linse Varianz Symptom Eisen quantitativ
qualitativ symmetrisch asymmetrisch Embryo Muskulatur Vene Kohle Kohlenstoff Magnetfeld Mitochondrium Neuron
Regulation Entropie Gelenk Thermodynamik Substrat Kristall Durchmesser geometrisch Grenzwert thermisch
Beschleunigung Immunsystem Antibiotikum molekular Siedepunkt Eizelle Mutation elektromagnetisch Operator
Nervensystem anorganisch Oberschenkel Algorithmus Rotation Darm Mechanik physiologisch Radius Addition
Lösungsmittel Kreislauf Proband Stichprobe radioaktiv aromatisch Lunge Diagnose Krebs akut chronisch
klinisch Blutdruck Depression proportional operativ variabel Hypothese Informatik Informationssystem
Psychologe Chemiker Infektion""")
add("D", """Weihnachten Schwein Taxi Parkplatz Großmutter Großvater Software Smartphone Maus Haustür Schlafzimmer
T-Shirt Abendessen Vormittag Huhn Album PC Ferien Urlauber Keks Roboter Frühling Container Mitternacht
Gerücht Zaun Grab Feder Schweiß Schlucken""")
add("B", """cool Leidenschaft Sehnsucht Hass Begeisterung Phantasie Kerl tja ha hi tschüss au Unsinn Quatsch Schock
Panik Stolz romantisch lächerlich hilfreich herrlich staunen Trauer unglücklich vermissen bedauern
locken quälen heulen beten Wange Mitgefühl Anerkennung Gerechtigkeit Solidarität Lebewesen""")
add("C", """Anfrage Beschwerde Berater Budget Aufsichtsrat Marktanteil Quote Agentur Kampagne Redaktion Assistent
Auftrag Vorlage Protokoll Zielgruppe Börse Zinssatz Währung Wechselkurs Aktionär Anleger Unternehmung
Haftung Kapazität Rohstoff effizient professionell gewährleisten absolvieren erarbeiten ausstatten
einleiten dokumentieren Bestellung Abkommen Vereinbarung Ertrag Defizit Image Show Marketing Datenbank
Plattform Beteiligung Gründung Gründer Ausgleich Beschluss Ausführung Durchführung beauftragen""")
add("F", """These Skript Adjektiv Lehrbuch Lektüre Gymnasium Examen Universitätsbibliothek Formulierung
Fragestellung Stichwort Gliederung Einleitung Attribut Fazit Bezeichnung Disziplin Dichtung Akademie
akademisch Übersicht Manuskript Kommentar Wörterbuch Protokoll""")
add("A", """ausgeprägt dementsprechend zugehörig sonstig permanent einig stellvertretend unzählig explizit benachbart
gegebenenfalls hintere neutral vordere unsicher mechanisch objektiv sorgfältig einmalig endlos reichlich
jetzig vergleichsweise prinzipiell detailliert unwahrscheinlich bemerkenswert außergewöhnlich regelrecht
gewissermaßen folglich abseits lauter hinzu irgend nunmehr allenfalls binnen""")

# --------------------------------------------------------------- correzioni
add("A", """Weg Paar Recht Bild Geschichte Blick Moment Schritt Sinn System Rolle Raum Richtung Situation Folge
Kraft Chance Druck Erfahrung Grundlage Verhältnis Bedingung Mittel Bewegung Rahmen Einheit Rede Alter
Versuch Ordnung Wahl Region Nummer Ebene Wand Feld Beginn Wirkung Veränderung Untersuchung Prinzip
Kampf Gut Dank Werk Element Autor Eigenschaft Zusammenhang Entwicklung entgegenkommen""")
add("C", "analysieren Entwicklung")
add("E", "protestieren")
