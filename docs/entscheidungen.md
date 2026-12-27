# Entscheidungen

Kurze Begründungen für Stellen, an denen es mehrere Wege gab.

1. **Paperless bleibt das Archiv.** PaperMind speichert keine Dateien selbst. Vorteil:
   OCR, Volltext und Dateiablage sind erprobt. Nachteil: Ohne Paperless zeigt PaperMind
   keine Dokumente.
2. **Token nur im Backend.** Auch Dateien laufen über das Backend. Das kostet etwas
   Durchsatz, dafür sieht der Browser den Token nie.
3. **Feste API-Version 10.** Der Client schickt `Accept: application/json; version=10`.
   Paperless 3.x hat das Format von `/api/tasks/` geändert (`result_data`,
   `related_document_ids`). Die feste Version schützt vor stillen Änderungen.
4. **Suche über `title_content`.** Der Parameter findet Teilwörter in Titel und Text
   („wohn“ findet „Wohngeld“). `query` (Tantivy) findet nur ganze Wörter.
5. **Typen-Abgleich beim Start, sonst bei Bedarf.** Fehlt Paperless beim Start, läuft das
   Backend trotzdem und holt den Abgleich beim ersten Zugriff nach.
6. **Prüfung im Browser und im Backend.** Der Browser prüft für die schnelle Meldung, das
   Backend prüft verbindlich und zusätzlich die Dateisignatur.
7. **Abgelehnte Dateien erzeugen keinen Upload-Eintrag.** Gespeichert wird erst, wenn die
   Datei gültig ist. Scheitert danach Paperless, bleibt der Eintrag mit Status `fehler`.
8. **„Diese Woche“ = heute plus sechs Tage.** Eine Kalenderwoche würde sonntags fast alles
   als „später“ einstufen. Dieselbe Regel gilt im Backend (`/api/stats`) und in der Oberfläche.
9. **Deutsche Spaltennamen, englische Attribute.** Die Tabellen folgen dem Konzept, der
   Code den Vorgaben zur Benennung. Die Zuordnung steht in `db/models.py`.
10. **Kein Alembic in Meilenstein 1.** `create_all` genügt für drei neue Tabellen.
    Sobald sich ein Schema ändert, braucht es Migrationen.
11. **Upload-Fortschritt über XMLHttpRequest.** `fetch` liefert keinen Fortschritt beim Senden.
12. **Prüfansicht: Tab springt von Feld zu Feld.** Die Knöpfe einer Zeile sind bewusst
    nicht in der Tab-Reihenfolge. Sie sind über Enter, E und Entf auf der Zeile erreichbar.
13. **Titelpräfix per Einstellung.** `UPLOAD_TITLE_PREFIX` kennzeichnet Testuploads
    (`[PaperMind-Test] `), ohne dass der Code einen Testmodus braucht.
14. **Suche: Chunks hängen an der Upload-ID.** Der Eingang liegt vor Paperless. Die Paperless-ID steht
    in `uploads.paperless_doc_id`.
15. **Suche: Vektoren als BLOB mit numpy statt `sqlite-vec`.** Bei wenigen tausend Chunks reicht ein Matrixprodukt,
    `sqlite-vec` ist erst Version 0.1.x. Spalten und API bleiben so, dass ein Wechsel später ohne Umbau geht.
16. **Suche: Vektorsuche und Stichwortsuche gemischt (RRF, k = 60).** FTS5 mit `unicode61` (Umlaute gefaltet), Trigram
    brachte nichts. Die Frage geht nie roh an `MATCH`. Auf dem Mac gemessen: Recall@3 22 von 26 Fragen auf 10 Seiten.
17. **Suche: Reranker eingebaut, aber noch aus.** Erprobt `BAAI/bge-reranker-v2-m3` und `Qwen/Qwen3-Reranker-0.6B`
    (beide Apache 2.0, laden ohne fremden Code). Beide verbessern die blinde Auswertung deutlich, vor allem Alltagsfragen.
    Standard bleibt aus, weil eine Anfrage dann 1,4 bis 4,6 s statt 0,07 s dauert. Wahl offen (siehe `docs/messungen.md`).
18. **Reranker an (Nachtrag zu 17).** Nach der blinden Auswertung und ViDoRe V3 ist `BAAI/bge-reranker-v2-m3` Standard.
    Lädt er nicht, sucht die App ohne ihn weiter, statt mit 500 abzubrechen.
19. **Ein Modell für Chat und Auswertung: Gemma 4 26B-A4B (16.384 Tokens Kontext).** Bestes Ergebnis auf den Musterbescheiden
    (28 von 34) und schneller als qwen3.5-9b; zwei große Modelle passen nicht in 32 GB.
20. **Auswertung: Datum und Betrag rechnet der Code, nicht das Modell.** Ein kleines Modell las „1.234,56“ als 1,234.
    Konfidenz ist eine feste Regel (im Text belegt oder nicht), keine Wahrscheinlichkeit des Modells.
21. **Ungültige KI-Antworten werden nicht still repariert**, sondern als Fehler 502 gemeldet und in `extraktion` gespeichert.
22. **Nichts nach Paperless schreiben, bevor ein Mensch geprüft hat.** Prüfen zeigt Vorschläge, speichert aber noch nicht
    (Meilenstein 3).
23. **HyDE nicht eingebaut.** Eine Probe (drei Fragen, ein Dokument) verschlechterte die Suche deutlich. Die übliche Variante
    wird in Meilenstein 3 gemessen (`docs/messungen.md`, Abschnitt 7a).
24. **`CHAT_TOP_K` als Einstellung, Standard 5.** 10 Stellen halfen in der Stichprobe kaum und kosten Zeit.
25. **Modellwahl im Chat, Auswerfen, Laden mit festem Kontext, nur im Speicher.** Die Liste zeigt alle Chat-Modelle aus
    LM Studio (ohne Lese-, Embedding- und OCR-Modelle). Ein gewähltes, nicht geladenes Modell lädt das Backend selbst mit
    16.384 Kontext (`CHAT_CONTEXT_LENGTH`), sonst lädt LM Studio es womöglich mit zu kleinem Kontext. Das bisherige
    Chat-Modell fliegt vorher raus, zwei große Modelle passen nicht in 32 GB. „Modell auswerfen“ entlädt Chat- und
    Lese-Modell, damit man den Speicher am Ende freigeben kann. Während gelesen oder ausgewertet wird, sind Laden und
    Auswerfen gesperrt (409). Die Wahl gilt für Chat und Auswertung zusammen und geht beim Neustart verloren
    (dann gilt wieder `CHAT_MODEL`/`EXTRACTION_MODEL`).
    Freigeben ohne Ladezeit pro Frage: Die Modelle bleiben geladen, solange die App benutzt wird. Ausgeworfen wird beim
    Beenden (`npm stop`, nicht bei `restart`) und nach `MODEL_IDLE_MINUTES` (Standard 30) ohne Frage, Upload, Lesen und
    Auswerten. Der Leerlauf-Wächter im Backend hält dieselbe Sperre wie Laden und Auswerfen.
26. **Funktionen für Meilenstein 3 festgelegt (Nutzer, 2026-12-27).** Sie stehen je in einer Datei unter
    `docs/features/`. Zwei ältere Entscheidungen gelten nur noch, bis die Datei freigegeben ist: 22 (nichts ungeprüft nach
    Paperless schreiben) wird durch `F06-angaben-speichern.md` abgelöst, der Ort der Modellwahl aus 25 durch
    `U01-seitenaufbau.md`. Weggelassen sind F13 (wöchentliche Zusammenfassung) und die Übernahme direkt aus Paperless.
27. **Ordner nach Themen statt nach Art der Datei (2026-12-27).** Was zu einem Thema gehört (Endpunkte, Formate, Logik,
    Seite, Aufrufe), liegt in einem Ordner unter `features/`, im Backend und in der Oberfläche. Reiner Umzug, Verhalten
    unverändert. Wer wen benutzen darf, prüfen import-linter und oxlint. Zu lange Funktionen sind nicht aufgeteilt, sie
    stehen weiter als Altlasten in `.oxlintrc.json`.
    Offen: Innerhalb eines Themas gibt es keine Grenze mehr. Früher durften `api/` und `lib/` keine Oberfläche und
    Bausteine keine Seite importieren. Für Dateien, die jetzt in `features/` liegen, prüft das keine Regel.
28. **Fünf Reiter und fertige Bausteine aus shadcn (U01, 2026-12-27).** Löst den Ort der Modellwahl aus 25 ab (jetzt
    Einstellungen). Die Bausteine liegen als eigener Quelltext in `components/ui/` und nutzen unsere Farbnamen, weil
    `shadcn init` Farben und Schrift überschrieben hätte. Einstellungen und Kalender liegen vorerst in `src/app/`. Der
    Kalender bekommt mit W02 einen eigenen Themenordner samt Regel in `.oxlintrc.json`.
29. **Alembic mit Sicherung (2026-12-27).** Löst 10 ab. Die Migrationen laufen beim Start des Backends, nicht als eigener
    Befehl, damit niemand sie vergisst. Vor jeder Änderung an einer vorhandenen SQLite-Datei entsteht eine Kopie über die
    SQLite-Sicherung. Migrationen sind von Hand geschrieben, ein Test vergleicht sie mit den Modellen.
30. **Angaben gelten zuerst in PaperMind, Paperless folgt im Hintergrund (F06, 2026-12-27).** Löst 22 ab. Die Warteliste
    merkt sich nur, *welche* Angabe fehlt, eingetragen wird der Wert, der dann gilt. So bleibt nichts Veraltetes liegen, und
    Paperless darf aus sein. Eintragen ohne Klick ist aus, bis der Nutzer die gemessene Fehlerquote kennt und einschaltet.
    Die Musterbescheide sperrt der Paperless-Client selbst, weil jeder Schreibzugriff durch ihn geht.
31. **Fristen sind Aufgaben, wiedererkannt am Gelesenen (F07, 2026-12-27).** Jede Aufgabe aus einer Frist merkt sich, was
    die KI gelesen hat. Eine neue Auswertung vergleicht damit, nicht mit dem heutigen Text. Angefasstes bleibt, Gelöschtes
    bleibt unsichtbar gespeichert, Unberührtes wird aufgefrischt oder entfernt. Grenze: Nennt die KI beim nächsten Mal
    statt der alten eine andere Frist mit demselben Tag oder derselben Regel, gilt sie als dieselbe. Lieber das als doppelte Aufgaben nach jeder Auswertung.
32. **Kalender: alles auf einmal laden, Aufgaben nicht verdoppeln (W02, 2026-12-27).** Aufgaben bleiben in `tasks`, nur
    Termine haben eine eigene Tabelle. Der Kalender zeigt beides, so ändert eine Stelle beide Ansichten. Er lädt alle
    Einträge auf einmal statt je Monat: Für einen Haushalt ist das wenig, und beim Blättern verschwindet nichts. Die
    Bausteine für FullCalendar stammen aus der shadcn-Vorlage (MIT), Aufbau und Export-Dialog sind an die Lernplattform
    angelehnt. Der Abo-Link steht im Klartext in der Datenbank, weil die Oberfläche ihn wieder anzeigen muss.
33. **Die Dokumentliste rechnet mit den Angaben aus PaperMind (F12, 2026-12-27).** Eine Regel für Typ, Absender und Datum: Hat
    PaperMind einen Wert, gilt er, sonst der aus Paperless. Die Person kennt nur PaperMind. Angezeigt, gefiltert, sortiert und
    gruppiert wird immer derselbe Wert, auch auf der Detailseite. Der Titel kommt weiter aus Paperless, dort sucht auch die Textsuche.
    Paperless kann danach nicht filtern: Es kennt die Werte noch nicht und hat keinen Filter „nicht diese IDs“, und lange
    ID-Listen sprengten die Adresse. Darum holt das Backend je Aufruf alle Treffer der Textsuche (nur schlanke Felder, 1000 je
    Anfrage) und filtert selbst. Mit 5000 erfundenen Dokumenten kostet das im Backend unter 0,1 s. Wie lange das echte
    Paperless für die Liste braucht, ist nicht gemessen.
    Nachteil: Wer eine Angabe direkt in Paperless ändert, sieht das in PaperMind nicht, sobald PaperMind einen eigenen Wert hat.
34. **Ein Passwort und eine Middleware statt Anmeldung je Endpunkt (N04, 2026-12-27).** Der Schutz sitzt vor der App, damit
    ein vergessener Endpunkt nicht offen steht. Das Backend erkennt selbst, ob eine Anfrage von diesem Rechner kommt, statt
    sich auf den Startbefehl zu verlassen. Im Heimnetz liefert es die gebaute Oberfläche aus, der Entwicklungsserver bleibt
    lokal. Die Sperre zählt alle Geräte zusammen: Wer im WLAN stört, kann neue Anmeldungen aufhalten, aber nicht durch
    Adresswechsel weiterraten. Angemeldete Geräte betrifft das nicht.
35. **Scan-Ordner durch eigenes Abfragen, Eingang vor Paperless (F01, 2026-12-27).** Alle 2 s nachsehen genügt, geht auch bei
    Netzwerkfreigaben und braucht kein Paket. Die Datei liegt zuerst sicher im Eingang, die Übergabe an Paperless ist ein
    eigener, wiederholbarer Schritt. Darum ist Paperless aus kein Fehler mehr, sondern Warten. Dasselbe gilt für LM Studio.
36. **Typwahl beim Hochladen ist freiwillig (F01, 2026-12-27).** Ohne Wahl gilt der Typ der KI sofort in PaperMind, nach
    Paperless geht er wie jede KI-Angabe nur mit `PAPERLESS_AUTO_WRITE` oder nach Bestätigung. Liste und
    Filter nehmen den Typ aus PaperMind (Nr. 33).
37. **Jedes Dokument eines Stapels ist ein eigener Upload (F04, 2026-12-27).** So gelten Auswertung, Aufgaben und Ablage
    ohne Sonderfälle. Der Stapel wird nur einmal gelesen. Automatisch getrennt wird nur, wenn KI und feste Merkmale im Text
    übereinstimmen, sonst entscheidet der Mensch: Eine falsche Trennung fällt später kaum auf. Preis dafür: Seiten ohne
    Briefkopf (Kassenbon, Kalender) landen meist unter „Prüfen“. Ersetzte Dokumente erkennt man in Paperless am Titel
    `[ersetzt] …`, weil PaperMind dort nichts löscht. Von Hand geänderte Angaben gehen nicht auf die neuen Dokumente über.
38. **Chat: Das Modell wählt Werkzeuge, ändern kann es nichts (F10, 2026-12-27).** Fester Ablauf im eigenen Code statt eines
    Agenten-Frameworks. Die Sitzung des Chats bricht jeden Schreibzugriff ab, „Abhaken“ ist nur ein Vorschlag, den die
    Oberfläche nach „Bestätigen“ über `PATCH /tasks/{id}` ausführt. Damit auch der Vorschlag nicht aus einem Dokument
    kommt, muss der Mensch das Abhaken selbst verlangen (feste Wortliste), und nach dem Lesen eines Dokuments gibt es in
    derselben Antwort keinen mehr. Preis: „Hak die Miete ab, und wie hoch war sie?“ braucht manchmal zwei Nachrichten.
    Aufgaben zeigt die Oberfläche aus dem Werkzeug-Ergebnis, nicht aus dem Modelltext. Die erste Runde erzwingt ein
    Werkzeug, weil Gemma sonst Rückfragen erfunden beantwortete. `POST /chat` bleibt für einfache Fragen bestehen.
39. **Der Ablageort steht je Seite, nicht als Bereich (F02, 2026-12-27).** Jede Seite merkt sich bei der Annahme Kiste und Blatt
    (`uploads.ablageort`, `app/places.py`), angezeigt wird der Bereich. Beim Teilen und Verbinden nehmen die Seiten ihre
    Nummer mit, darum verschiebt sich nie ein anderes Dokument. Gezählt wird in Scanreihenfolge bei der Annahme, zusammen
    mit dem Upload festgeschrieben. Beidseitig ist eine Einstellung (`SCAN_DUPLEX`), weil man es der Datei nicht ansieht.
    Kisten haben nur eine Nummer, keinen Namen: Die Nummer steht auch auf der echten Kiste.
40. **Ein Dokument kann mehreren Personen gehören (W05, 2026-12-27).** Wem es gehört, steht nur in `dokument_gehoert`
    (eine Zeile je Person), `dokument_person` behält Status, Quelle und gelesenen Namen. Antworten zu „Familie …“ liegen in
    einer eigenen Tabelle, damit eine einzelne Schreibweise weiter zu genau einer Person gehört. Zerlegt wird mit festen
    Regeln, und es gilt alle oder keiner: Lässt ein Name zwei Deutungen zu, fragt PaperMind, statt eine falsche Person anzulegen.
    Eine Liste verbreiteter Vornamen trennt „Erika und Max Mustermann“ von „Meier und Schulze Bau“; eine Liste von Gewerben
    allein hätte bei jedem fehlenden Wort falsche Personen angelegt, ein fehlender Vorname führt nur zu einer Frage.
    Nummern gelöschter Personen werden nie neu vergeben, weil der Verlauf sie noch nennt.
    Preis: „Erika Beispiel und Max Mustermann“ ohne Anrede wird beim ersten Mal gefragt. Nach Person gruppiert steht ein
    gemeinsames Dokument unter jeder, geblättert wird deshalb nach Zeilen (`count`), nicht nach Dokumenten (`documents`).
42. **Eine Suche, sichtbarer KI-Zustand, „Alles stimmt“, gespeicherte Modellwahl (Nutzer, 2026-12-27).** Die Suche steht in der
    Kopfzeile und zeigt auf einer Seite Treffer aus Paperless (Wort in Titel oder Text) und passende Stellen nach Bedeutung,
    der Umschalter im Chat entfällt. Die Seite liegt in `app/`, weil sie zwei Themen verbindet. „Alles stimmt“ schickt die
    gezeigten Vorschläge mit: Eine Auswertung, die dazwischenkommt, wird so nie ungesehen bestätigt. Die Modellwahl steht in
    der Tabelle `einstellungen` und ersetzt den Satz „geht beim Neustart verloren“ aus 25.
