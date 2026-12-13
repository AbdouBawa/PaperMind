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
