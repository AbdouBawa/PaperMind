# PaperMind

Eigene, zu Paperless-ngx kompatible Dokumenten-App. Uni-Projekt im Modul
„Angewandte LLMs“ (Übungsblatt 02).

**Stand: Meilenstein 1.** Oberfläche und Kernfunktion ohne KI: Dokument hochladen,
Dokumenttyp selbst wählen, an Paperless-ngx weitergeben, Importstatus verfolgen,
Dokumente ansehen.

Die Startanleitung folgt, sobald Backend und Frontend stehen.

## Aufbau

```
backend/    FastAPI-Server (hält den Paperless-Token, eigene SQLite-Datenbank)
frontend/   React-Oberfläche (Vite, TypeScript, Tailwind CSS)
docs/       Architektur, API, Entscheidungen, Testprotokoll
```
