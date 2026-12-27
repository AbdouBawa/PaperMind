# Betriebsanleitung

Einrichten und erster Start stehen in der [README](../README.md#schnellstart).

- [Starten und beenden](#starten-und-beenden)
- [Einstellungen](#einstellungen)
- [Sprachmodelle](#sprachmodelle)
- [Scan-Ordner](#scan-ordner)
- [Zugriff im Heimnetz](#zugriff-im-heimnetz)
- [Daten und Sicherung](#daten-und-sicherung)
- [Docker Compose](#docker-compose)
- [Wenn etwas nicht geht](#wenn-etwas-nicht-geht)

## Starten und beenden

| Befehl | Wirkung |
|---|---|
| `npm start` | Backend (Port 8001) und Oberfläche (Port 5174) im Hintergrund, Paperless bei Bedarf |
| `npm start -- heimnetz` | zusätzlich im eigenen WLAN erreichbar, siehe [unten](#zugriff-im-heimnetz) |
| `npm run restart` | Neustart, die Modelle bleiben geladen |
| `npm run status` | zeigt, was läuft |
| `npm stop` | wirft die Modelle aus, beendet Backend und Oberfläche. Paperless bleibt an |
| `npm run stop -- keep` | beendet, lässt die Modelle geladen |
| `npm run stop -- all` | beendet zusätzlich Paperless |

Das Skript beendet nur Prozesse, die es selbst gestartet hat. Ist ein Port schon belegt, meldet es das. Prozessnummern und
Logs liegen in `.run/`.

Paperless startet es nur, wenn es nicht schon läuft: mit Docker, aus dem Ordner in `PAPERLESS_DIR`. Dessen `docker-compose.yml` muss
die Dienste `redis` und `paperless` enthalten.

Ohne Skript geht es in zwei Terminals:

```bash
backend/.venv/bin/uvicorn app.main:app --port 8001 --app-dir backend
npm --prefix frontend run dev
```

## Einstellungen

Alle Werte stehen in `backend/.env`. Nur der Token ist Pflicht. Nach einer Änderung das Backend neu starten.

| Variable | Bedeutung | Standard |
|---|---|---|
| `PAPERLESS_API_TOKEN` | API-Token aus Paperless | leer |
| `PAPERLESS_URL` | Adresse von Paperless | `http://localhost:8000` |
| `PAPERLESS_TIMEOUT_SECONDS` | so lange wartet das Backend auf Paperless | `30` |
| `PAPERLESS_AUTO_WRITE` | sichere Angaben der KI ohne Klick in Paperless eintragen. Vorher [die Fehlerquote](messungen.md) lesen | `false` |
| `MAX_UPLOAD_MB` | Höchstgröße je Datei | `50` |
| `UPLOAD_TITLE_PREFIX` | Präfix für Titel neuer Uploads, z. B. `"[PaperMind-Test] "` | leer |
| `SCAN_FOLDER` | überwachter Ordner (vollständiger Pfad), leer = aus | leer |
| `SCAN_DUPLEX` | `true`, wenn der Scanner Vorder- und Rückseite liefert. Zwei Seiten zählen dann als ein Blatt. Der Scanner darf leere Seiten nicht weglassen | `false` |
| `READ_AFTER_UPLOAD` | neue Dokumente lesen und durchsuchbar machen | `true` |
| `EXTRACT_AFTER_READ` | nach dem Lesen auswerten | `true` |
| `EXTRACTION_MAX_CHARS` | so viel Text geht höchstens in die Auswertung | `36000` |
| `LMSTUDIO_URL` | Adresse von LM Studio | `http://127.0.0.1:1234` |
| `READER_MODEL` | Modell zum Lesen | `lightonocr-3-0.8b` |
| `CHAT_MODEL`, `EXTRACTION_MODEL` | Modell für Chat und Auswertung, bis in der App eines gewählt wird | `google/gemma-4-26b-a4b` |
| `CHAT_CONTEXT_LENGTH` | Kontext in Tokens, mit dem das Sprachmodell geladen wird | `16384` |
| `CHAT_TOP_K` | so viele gefundene Abschnitte bekommt der Chat (1 bis 20) | `5` |
| `MODEL_IDLE_MINUTES` | Modelle nach so vielen Minuten ohne Arbeit auswerfen, 0 = nie | `30` |
| `RERANKER_MODEL` | Modell zum Sortieren der Treffer, leer = aus | `BAAI/bge-reranker-v2-m3` |
| `DATABASE_URL` | eigene Datenbank | SQLite in `backend/data/` |
| `INBOX_DIR` | Ordner für angenommene Dateien | `backend/data/eingang` |
| `FRONTEND_DIST` | gebaute Oberfläche, die das Backend im Heimnetz ausliefert | `frontend/dist` |

## Sprachmodelle

PaperMind lädt beide Modelle selbst in LM Studio, sobald sie gebraucht werden, mit dem passenden Kontext. Nach 30 Minuten
ohne Arbeit gibt es den Speicher wieder frei. Ist LM Studio aus, warten neue Dokumente und werden später nachgeholt.

Unter „Einstellungen → Sprachmodell“ lässt sich LM Studio starten und ein anderes Modell für Chat und Auswertung wählen. Die Wahl bleibt
gespeichert und geht vor `CHAT_MODEL` und `EXTRACTION_MODEL`. Gemessen ist nur Gemma 4 26B-A4B.

## Scan-Ordner

Was in diesem Ordner landet, verarbeitet PaperMind ohne Klick. Fertige Dateien wandern nach `erledigt`, unbrauchbare nach
`fehler`. Gelöscht wird nichts, andere Unterordner bleiben unbeachtet.

1. Einen eigenen Ordner anlegen und als `SCAN_FOLDER` eintragen, z. B. `/Users/name/Scans`. **Nicht den `consume`-Ordner von
   Paperless**, sonst greifen beide nach derselben Datei.
2. Den Ordner im Netz freigeben. Auf dem Mac: Systemeinstellungen → Allgemein → Teilen → Dateifreigabe → Info-Knopf. Ordner hinzufügen,
   dem Benutzer für den Scanner „Lesen & Schreiben“ geben und unter „Optionen“ SMB für ihn einschalten.
3. Das Gerät einrichten:
   - **Scanner:** „Scan an Netzwerkordner“ (SMB), Pfad `smb://<name-des-macs>.local/Scans`, Format PDF
   - **iPhone:** „Dateien“ → ••• → „Mit Server verbinden“ → `smb://<name-des-macs>.local`, dort „Dokumente scannen“
   - **Android:** eine Scan-App, die in SMB-Ordner speichert

Der Rechner muss an und im selben Netz sein. Läuft daneben Paperless-AI, ändern zwei KIs dieselben Titel und Schlagwörter,
darum besser ausschalten. Mit einem echten Scanner ist die Anleitung noch nicht geprüft.

## Zugriff im Heimnetz

Normalerweise ist PaperMind nur auf dem eigenen Rechner erreichbar, ohne Anmeldung. Fürs WLAN braucht es ein Passwort:

```bash
npm run passwort               # mindestens 8 Zeichen, gilt sofort
npm run restart -- heimnetz    # oder: npm start -- heimnetz
```

Danach nennt das Skript die Adresse fürs Handy (`http://<IP dieses Rechners>:8001`). Fragt macOS, ob Python eingehende
Verbindungen annehmen darf: erlauben. `npm run restart` ohne Zusatz nimmt die Freigabe zurück.

- **Ein Passwort für alle**, auch auf diesem Rechner. Ein Gerät bleibt 30 Tage angemeldet. Nach 5 falschen Versuchen ist das Anmelden
  für 60 Sekunden gesperrt.
- **Ändern:** `npm run passwort` noch einmal ausführen, alle Geräte müssen sich neu anmelden.
  **Abschalten:** `npm run passwort -- entfernen`.
- **Kein HTTPS:** Wer im selben WLAN mitliest, kann Passwort und Dokumente sehen. Nur im eigenen, verschlüsselten WLAN nutzen,
  ein eigenes Passwort nehmen und keinen Port am Router öffnen.
- **Ohne Passwort bleibt alles zu.** Auch mit `uvicorn --host 0.0.0.0` lehnt das Backend dann jede Anfrage von außen ab.
- **Port 5174 bleibt lokal.** Im Heimnetz liefert das Backend die gebaute Oberfläche selbst aus. Einen Proxy davor nur mit gesetztem
  Passwort betreiben, denn das Backend sieht dann nur noch dessen Adresse.

## Daten und Sicherung

| Ort | Inhalt |
|---|---|
| `backend/data/papermind.db` | Angaben, Aufgaben, Termine, Personen, Suchindex |
| `backend/data/papermind-sicherung-<Zeit>.db` | Kopie vor jeder Umstellung der Datenbank |
| `backend/data/eingang/` | jede angenommene Datei |
| Paperless | die Dokumente selbst |

PaperMind löscht Sicherungen und Dateien im Eingang nie. Beide enthalten Inhalte der Dokumente und lassen sich bei Bedarf von
Hand entfernen. Eine Umstellung der Datenbank lässt sich nur über die Kopie zurücknehmen. Mit PostgreSQL legt die App keine Kopie an.

## Docker Compose

**Ungetestet:** Die Dateien sind geschrieben, die Container wurden noch nicht gebaut und gestartet.

```bash
docker compose up --build
docker compose exec backend python -m app.features.auth.command   # Passwort setzen
```

Danach http://localhost:8080. Ohne Passwort lehnt das Backend dort jede Anfrage ab, weil sie aus dem Netz der Container kommt.

## Wenn etwas nicht geht

| Anzeichen | Abhilfe |
|---|---|
| „backend/.env fehlt“ | `cp .env.example backend/.env` und den Token eintragen |
| „Paperless-Ordner nicht gefunden“ | Paperless selbst starten oder `PAPERLESS_DIR` setzen |
| „Port … ist von einem fremden Prozess belegt“ | das andere Programm beenden. Oder für die Oberfläche `FRONTEND_PORT` setzen, z. B. `FRONTEND_PORT=5180 npm start` |
| Oben steht „KI ist aus“ | LM Studio öffnen oder unter „Einstellungen → Sprachmodell“ starten |
| Ein Dokument bleibt bei „wartet“ | Paperless und LM Studio müssen laufen, dann geht es von selbst weiter |
| Etwas anderes | `.run/backend.log` und `.run/frontend.log` ansehen |
