# Ideen für bessere KI-Ergebnisse

Hier stehen Vorschläge zu Modellen, Prompts, Lesen, Suche und Auswertung. Die KI-Sitzungen **melden** solche Funde hier
und ändern sie nicht von selbst. Der Nutzer entscheidet, danach wird vorher und nachher gemessen.

| Datum | Fund | Beleg | Vorschlag | Entscheidung |
|---|---|---|---|---|
| 2026-12-14 | Chat findet Antworten in Tabellen oft nicht | [messungen.md](messungen.md), Abschnitt 7 | Tabellen beim Zerschneiden anders aufbereiten | offen |
| 2026-12-14 | Fälligkeiten aus Zahlungsplänen und Fristen ohne Datum werden verfehlt | 28 von 34 auf vier Musterbescheiden | Regeln je Dokumenttyp im Prompt | offen |
| 2026-12-14 | „Sicher“ kann täuschen: richtiger Wert im falschen Feld gilt als belegt | README, Bekannte Einschränkungen | erst zählen, wie oft das vorkommt | offen |
| 2026-12-14 | HyDE in der üblichen Form ist nicht gemessen | [messungen.md](messungen.md), Abschnitt 7a | auf ViDoRe messen, 30 bis 45 min | offen |
| 2026-12-27 | Daten ohne Jahr („bis 15.01.“) werden Aufgaben ohne Fälligkeit | Durchsicht F07, nachgestellt | Jahr aus dem Datum des Schreibens ergänzen (nächster solcher Tag), als berechnet markieren | offen |
| 2026-12-27 | Seiten ohne Briefkopf (Kassenbon, Abfuhrkalender) sind beim Trennen immer unsicher | [messungen.md](messungen.md), Abschnitt 11 | Korrekturen des Menschen speichern und der KI als Beispiele mitgeben, vorher und nachher messen | offen |
| 2026-12-27 | Erste Chat-Frage nach dem Start braucht 13 bis 20 s bis zum ersten Wort | [messungen.md](messungen.md), Abschnitt 10 | Suchmodell, Reranker und Sprachmodell beim Öffnen der Chat-Seite vorwärmen | offen |
| 2026-12-27 | Gemma setzt Such-Filter, die niemand verlangt hat (Typ „Vertrag“ bei „Stromvertrag“) | [messungen.md](messungen.md), Abschnitt 10 | Filter nur übernehmen, wenn der Wert in der Frage vorkommt, vorher und nachher messen | offen |
| 2026-12-27 | Der Prompt fragt beim Empfänger nach „der Person“, Briefe an mehrere (W05) brauchen alle Namen | `extraction/fields.py`, Feld `empfaenger`, nicht gemessen. Schreibt das Modell das Adressfeld um („Erika und Max Mustermann“ statt zwei Zeilen), gilt es als nicht belegt und PaperMind fragt | erst an erfundenen Briefen an „Erika und Max Mustermann“ und „Familie Mustermann“ messen, dann „alle Namen, wie sie im Adressfeld stehen“ in den Prompt | offen |
| 2026-12-27 | Ein Vertrag mit AGB, Widerruf und Datenschutz (11 Seiten, eine PDF) wird als vier Dokumente vorgeschlagen, 8 von 10 Wechseln unsicher | Nutzer unter „Prüfen“ | Von Hand Hochgeladenes als ein Dokument behandeln und nur Scans trennen, dazu Anlagen im Prompt nennen, vorher und nachher messen | offen |
