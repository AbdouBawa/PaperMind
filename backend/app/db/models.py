"""Eigene Tabellen von PaperMind.

Die Spalten heißen wie im Konzept (deutsch), die Python-Attribute sind englisch.
Statuswerte werden als Text gespeichert, damit die Tabellen unabhängig vom
Datenbanksystem lesbar bleiben.
"""

from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, LargeBinary, String, Text
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator


def utc_now() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """Zeitpunkt in UTC. SQLite speichert keine Zeitzone, deshalb wird sie beim Lesen ergänzt."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is not None:
            return value.astimezone(UTC)
        return value

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value


class UploadStatus(StrEnum):
    UPLOADED = "hochgeladen"
    PROCESSING = "wird_verarbeitet"
    DONE = "fertig"
    FAILED = "fehler"
    # Mehrseitige Datei, von der noch nicht feststeht, wie viele Dokumente darin sind (F04). Noch nicht in Paperless
    SORTING = "wird_getrennt"
    TO_SPLIT = "trennung_offen"
    # Wurde in Dokumente geteilt, die eigene Uploads sind
    SPLIT = "getrennt"
    # Nachträglich geteilt oder verbunden. Das alte Dokument bleibt in Paperless
    REPLACED = "ersetzt"


class TaskPriority(StrEnum):
    LOW = "niedrig"
    MEDIUM = "mittel"
    HIGH = "hoch"


class TaskStatus(StrEnum):
    OPEN = "offen"
    DONE = "erledigt"


class TaskSource(StrEnum):
    MANUAL = "manuell"
    AI = "ki"


class Base(DeclarativeBase):
    pass


class Upload(Base):
    """Ein Upload-Vorgang samt der vom Nutzer gewählten Einordnung.

    ``chosen_type`` ist die Wahl des Menschen (Musterlösung beim Messen). ``None``: Den Typ bestimmt die KI.
    """

    __tablename__ = "uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column("dateiname", String(255))
    chosen_type: Mapped[str | None] = mapped_column("gewaehlter_typ", String(100))
    # Beim Hochladen von Hand vergeben. Die KI überschreibt ihn nicht
    chosen_title: Mapped[str | None] = mapped_column("eigener_titel", String(128))
    paperless_task_id: Mapped[str | None] = mapped_column(String(64), index=True)
    paperless_doc_id: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default=UploadStatus.UPLOADED.value, index=True)
    error_text: Mapped[str | None] = mapped_column("fehlertext", Text)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now, index=True)
    # SHA-256 der Datei, erkennt dieselbe Datei wieder. ``None`` bei Uploads von vor F01
    checksum: Mapped[str | None] = mapped_column("pruefsumme", String(64), index=True)
    # Name im Scan-Ordner, solange die Datei dort noch liegt. Nach dem Verschieben leer
    scan_file: Mapped[str | None] = mapped_column("scan_datei", String(255))
    # Erster Versuch der Übergabe an Paperless. Gesetzt, aber ohne Aufgaben-ID: Ausgang unbekannt
    handover_since: Mapped[datetime | None] = mapped_column("uebergabe_seit", UtcDateTime)
    # Aus welchem Upload dieses Dokument geschnitten ist und welche Seiten es dort hatte (JSON-Liste)
    stack_id: Mapped[int | None] = mapped_column("stapel_id", Integer, index=True)
    stack_pages: Mapped[str | None] = mapped_column("stapel_seiten", Text)
    # Kiste und Blatt je Seite (``app/places.py``). ``None``: kein Ablageort
    place: Mapped[str | None] = mapped_column("ablageort", Text)


class Box(Base):
    """Eine nummerierte Kiste für das Papier (F02). Höchstens eine ist aktiv, sie bekommt die neuen Blätter."""

    __tablename__ = "kisten"

    number: Mapped[int] = mapped_column("nummer", Integer, primary_key=True)
    active: Mapped[bool] = mapped_column("aktiv", Boolean)
    last_sheet: Mapped[int] = mapped_column("letztes_blatt", Integer, default=0)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)


class Stack(Base):
    """Eine mehrseitige Datei, so wie sie gelesen wurde (F04). Damit müssen ihre Teile nicht neu gelesen werden."""

    __tablename__ = "stapel"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    pages: Mapped[int] = mapped_column("seiten", Integer)
    # ``DoclingDocument`` als JSON. ``None``: Lesen gescheitert
    doc_json: Mapped[str | None] = mapped_column("gelesen", Text)
    # Vorschlag je Seitenwechsel (``PageStart``) und Nummern leerer Seiten, beides JSON
    starts_json: Mapped[str] = mapped_column("trennungen", Text, default="[]")
    blank_json: Mapped[str] = mapped_column("leere_seiten", Text, default="[]")


class ScanNoticeKind(StrEnum):
    KNOWN = "vorhanden"
    FAILED = "fehler"


class ScanNotice(Base):
    """Eine Datei aus dem Scan-Ordner, aus der kein neuer Upload wurde (F01): kaputt oder schon vorhanden."""

    __tablename__ = "scan_meldungen"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    filename: Mapped[str] = mapped_column("dateiname", String(255))
    # Name im Unterordner ``erledigt`` oder ``fehler``
    stored_as: Mapped[str] = mapped_column("abgelegt_als", String(255))
    kind: Mapped[str] = mapped_column("art", String(10))
    text: Mapped[str] = mapped_column(Text)
    # Bei „schon vorhanden“ der frühere Upload
    upload_id: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now, index=True)


class Task(Base):
    """Eine Aufgabe, optional an ein Paperless-Dokument gebunden."""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paperless_doc_id: Mapped[int | None] = mapped_column(Integer, index=True)
    description: Mapped[str] = mapped_column("beschreibung", Text)
    due_date: Mapped[date | None] = mapped_column("faellig_am", Date, index=True)
    priority: Mapped[str] = mapped_column("prioritaet", String(10), default=TaskPriority.MEDIUM.value)
    status: Mapped[str] = mapped_column(String(10), default=TaskStatus.OPEN.value, index=True)
    source: Mapped[str] = mapped_column("quelle", String(10), default=TaskSource.MANUAL.value)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)
    # Ab hier nur für Aufgaben, die die KI aus einer Frist angelegt hat (F07)
    upload_id: Mapped[int | None] = mapped_column(Integer, index=True)
    needs_review: Mapped[bool] = mapped_column("bitte_pruefen", Boolean, default=False)
    explanation: Mapped[str | None] = mapped_column("rechenweg", Text)
    # Was die KI gelesen hat (JSON), daran wird die Frist bei einer neuen Auswertung wiedererkannt
    ai_original: Mapped[str | None] = mapped_column("ki_original", Text)
    # Von einem Menschen angefasst: Die KI ändert die Aufgabe nicht mehr
    touched: Mapped[bool] = mapped_column("bearbeitet", Boolean, default=False)
    # Gelöschtes bleibt gespeichert, sonst käme es bei der nächsten Auswertung wieder
    deleted_at: Mapped[datetime | None] = mapped_column("geloescht_am", UtcDateTime)


class CalendarEvent(Base):
    """Ein Termin: von Hand angelegt oder aus einem Brief gelesen (W02). Aufgaben stehen in ``tasks``.

    ``start``/``end`` sind Uhrzeiten als „HH:MM“ in Ortszeit. Ohne Beginn ist der Termin ganztägig.
    """

    __tablename__ = "termine"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column("titel", Text)
    day: Mapped[date] = mapped_column("tag", Date, index=True)
    start: Mapped[str | None] = mapped_column("beginn", String(5))
    end: Mapped[str | None] = mapped_column("ende", String(5))
    place: Mapped[str | None] = mapped_column("ort", Text)
    note: Mapped[str | None] = mapped_column("notiz", Text)
    source: Mapped[str] = mapped_column("quelle", String(10), default=TaskSource.MANUAL.value)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)
    paperless_doc_id: Mapped[int | None] = mapped_column(Integer)
    # Wie bei ``Task``: nur für Termine, die die KI gelesen hat
    upload_id: Mapped[int | None] = mapped_column(Integer, index=True)
    needs_review: Mapped[bool] = mapped_column("bitte_pruefen", Boolean, default=False)
    explanation: Mapped[str | None] = mapped_column("grund", Text)
    ai_original: Mapped[str | None] = mapped_column("ki_original", Text)
    touched: Mapped[bool] = mapped_column("bearbeitet", Boolean, default=False)
    deleted_at: Mapped[datetime | None] = mapped_column("geloescht_am", UtcDateTime)


class CalendarFeed(Base):
    """Schlüssel im Abo-Link. Es gibt höchstens eine Zeile, ein neuer Link ersetzt sie."""

    __tablename__ = "kalender_abo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column("schluessel", String(64))
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)


class ChangeLogEntry(Base):
    """Platzhalter für „Rückgängig“ in einem späteren Meilenstein.

    ``before`` hält den vollen Stand davor als JSON, damit „Zurücknehmen“ ihn genau wiederherstellt. ``None``: Diese
    Änderung lässt sich nicht zurücknehmen (z. B. Person gelöscht).
    """

    __tablename__ = "aenderungsverlauf"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    upload_id: Mapped[int] = mapped_column(Integer, index=True)
    field: Mapped[str] = mapped_column("feld", String(50))
    old_value: Mapped[str | None] = mapped_column("alter_wert", Text)
    new_value: Mapped[str | None] = mapped_column("neuer_wert", Text)
    source: Mapped[str] = mapped_column("quelle", String(10))
    before: Mapped[str | None] = mapped_column("vorher", Text)
    changed_at: Mapped[datetime] = mapped_column("zeitpunkt", UtcDateTime, default=utc_now)


class DocumentChunk(Base):
    """Ein Textabschnitt eines Dokuments für die Suche (M2).

    ``upload_id`` verweist auf den Eingang (``uploads.id``), denn der Eingang liegt vor Paperless.
    Überschriften, Seiten und Rahmen stehen als JSON-Text da. Der Vektor ist ein normierter float32-Block.
    Zu jedem Chunk gehört eine Zeile in der FTS5-Tabelle ``chunk_fts`` (nur SQLite, siehe ``migrations/``).
    """

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    upload_id: Mapped[int] = mapped_column(Integer, index=True)
    position: Mapped[int] = mapped_column("laufende_nummer", Integer)
    text: Mapped[str] = mapped_column(Text)
    embed_text: Mapped[str] = mapped_column("einbettungstext", Text)
    headings_json: Mapped[str] = mapped_column("ueberschriften", Text, default="[]")
    pages_json: Mapped[str] = mapped_column("seiten", Text, default="[]")
    boxes_json: Mapped[str] = mapped_column("rahmen", Text, default="{}")
    is_contact: Mapped[bool] = mapped_column("ist_kontakt", Boolean, default=False)
    embedding: Mapped[bytes] = mapped_column("vektor", LargeBinary)
    embedding_model: Mapped[str] = mapped_column("modell", String(100))
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)


class ReadStatus(StrEnum):
    WAITING = "wartet"
    READING = "liest"
    DONE = "fertig"
    FAILED = "fehler"


class ReadState(Base):
    """Stand des Lesens (OCR) und Indexierens eines Uploads (M2).

    Fehlt eine Zeile, wurde der Upload nie zum Lesen eingereiht (z. B. aus Meilenstein 1).
    """

    __tablename__ = "lesestand"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(10), default=ReadStatus.WAITING.value, index=True)
    pages: Mapped[int | None] = mapped_column("seiten", Integer)
    chunks: Mapped[int | None] = mapped_column("abschnitte", Integer)
    seconds: Mapped[float | None] = mapped_column("sekunden", Float)
    error_text: Mapped[str | None] = mapped_column("fehlertext", Text)
    updated_at: Mapped[datetime] = mapped_column("geaendert_am", UtcDateTime, default=utc_now, onupdate=utc_now)


class ExtractionStatus(StrEnum):
    # LM Studio war aus oder das Backend endete dazwischen, wird von selbst nachgeholt
    WAITING = "wartet"
    RUNNING = "laeuft"
    DONE = "fertig"
    FAILED = "fehler"


class Extraction(Base):
    """Ergebnis der KI-Extraktion (Typ und Felder) eines Uploads (M2).

    ``uploads.gewaehlter_typ`` bleibt unverändert, er ist
    die Musterlösung. Nach Paperless wird nichts geschrieben. ``ergebnis`` ist JSON (``ExtractionResult.to_json``).
    """

    __tablename__ = "extraktion"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(10), default=ExtractionStatus.RUNNING.value)
    doc_type: Mapped[str | None] = mapped_column("ki_typ", String(100))
    result_json: Mapped[str | None] = mapped_column("ergebnis", Text)
    model_name: Mapped[str | None] = mapped_column("modell", String(100))
    seconds: Mapped[float | None] = mapped_column("sekunden", Float)
    error_text: Mapped[str | None] = mapped_column("fehlertext", Text)
    tasks_created: Mapped[bool] = mapped_column("aufgaben_angelegt", Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column("geaendert_am", UtcDateTime, default=utc_now, onupdate=utc_now)


class Person(Base):
    """Jemand im Haushalt, dem Dokumente gehören (F14). Entsteht aus dem Empfänger oder von Hand."""

    __tablename__ = "personen"
    # Nummern gelöschter Personen nie neu vergeben: Der Verlauf und ein offener Browser-Tab nennen sie noch
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime, default=utc_now)


class PersonSpelling(Base):
    """Eine Schreibweise, die eindeutig zu einer Person gehört, in der vergleichbaren Form (``persons/names.py``)."""

    __tablename__ = "schreibweisen"

    key: Mapped[str] = mapped_column("schreibweise", String(200), primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer, index=True)


class GroupSpelling(Base):
    """Wer gemeint ist, wenn ein Brief an mehrere geht („Familie Mustermann“, W05). Je Person eine Zeile."""

    __tablename__ = "gemeinsame_schreibweisen"

    key: Mapped[str] = mapped_column("schreibweise", Text, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True)


class PersonLinkStatus(StrEnum):
    ASSIGNED = "zugeordnet"
    # Der Name passt nicht eindeutig: Der Mensch entscheidet unter „Prüfen“
    UNCLEAR = "unklar"
    # Kein lesbarer Empfänger
    MISSING = "ohne_angabe"


class ChangeSource(StrEnum):
    AI = "ki"
    HUMAN = "mensch"


class DocumentPerson(Base):
    """Stand der Zuordnung eines Dokuments. Wem es gehört, steht in ``DocumentOwner``.

    ``source`` „mensch“ heißt: Die KI ändert die Zuordnung nie mehr.
    """

    __tablename__ = "dokument_person"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    status: Mapped[str] = mapped_column(String(15), index=True)
    # Empfänger, wie er im Dokument steht. Wird beim Entscheiden als Schreibweise gemerkt
    read_name: Mapped[str | None] = mapped_column("gelesener_name", Text)
    source: Mapped[str] = mapped_column("quelle", String(10), default=ChangeSource.AI.value)
    # Soll die Person auch in Paperless stehen?
    mirrored: Mapped[bool] = mapped_column("in_paperless", Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column("geaendert_am", UtcDateTime, default=utc_now, onupdate=utc_now)


class DocumentOwner(Base):
    """Eine Person, der das Dokument gehört. Ein Brief an mehrere hat mehrere Zeilen (W05)."""

    __tablename__ = "dokument_gehoert"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    person_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)


class RecordField(Base):
    """Eine geltende Angabe zu einem Dokument, z. B. der Absender (F06).

    ``value`` gilt, ``proposal`` ist der letzte Vorschlag der KI. ``open``: Der Mensch muss noch entscheiden.
    ``source`` „mensch“ und nicht offen heißt: Die KI ändert den Wert nie mehr.
    """

    __tablename__ = "angaben"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column("feld", String(50), primary_key=True)
    label: Mapped[str] = mapped_column("beschriftung", String(100))
    # text | date | amount | worded | type
    kind: Mapped[str] = mapped_column("art", String(10))
    position: Mapped[int] = mapped_column("reihenfolge", Integer)
    value: Mapped[str | None] = mapped_column("wert", Text)
    proposal: Mapped[str | None] = mapped_column("vorschlag", Text)
    confidence: Mapped[float] = mapped_column("konfidenz", Float, default=0.0)
    reference: Mapped[str | None] = mapped_column("fundstelle", String(200))
    source: Mapped[str] = mapped_column("quelle", String(10), default=ChangeSource.AI.value)
    open: Mapped[bool] = mapped_column("offen", Boolean, default=False)
    # Soll der Wert auch in Paperless stehen?
    mirrored: Mapped[bool] = mapped_column("in_paperless", Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column("geaendert_am", UtcDateTime, default=utc_now, onupdate=utc_now)


class PaperlessQueueItem(Base):
    """Diese Angabe muss noch nach Paperless. Der Wert steht nicht hier: Beim Eintragen gilt immer der aktuelle."""

    __tablename__ = "paperless_warteliste"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column("feld", String(50), primary_key=True)
    queued_at: Mapped[datetime] = mapped_column("eingereiht_am", UtcDateTime, default=utc_now)
    error_text: Mapped[str | None] = mapped_column("fehlertext", Text)


class PaperlessOriginal(Base):
    """Was in Paperless stand, bevor PaperMind die Angabe zum ersten Mal eintrug (JSON), für „Zurücknehmen“."""

    __tablename__ = "paperless_original"

    upload_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column("feld", String(50), primary_key=True)
    value_json: Mapped[str] = mapped_column("wert", Text)


class AppSetting(Base):
    """Etwas, das in der Oberfläche eingestellt wird und einen Neustart überdauert, z. B. das Sprachmodell."""

    __tablename__ = "einstellungen"

    key: Mapped[str] = mapped_column("schluessel", String(50), primary_key=True)
    value: Mapped[str] = mapped_column("wert", Text)


class LoginPassword(Base):
    """Das eine Passwort für den Zugriff im Heimnetz (N04), nur als Hash. Höchstens eine Zeile."""

    __tablename__ = "passwort"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hash: Mapped[str] = mapped_column(Text)
    set_at: Mapped[datetime] = mapped_column("gesetzt_am", UtcDateTime, default=utc_now)


class LoginSession(Base):
    """Ein angemeldetes Gerät. Gespeichert ist nur der Hash des Schlüssels, der im Cookie steht."""

    __tablename__ = "sitzungen"

    key_hash: Mapped[str] = mapped_column("schluessel_hash", String(64), primary_key=True)
    created_at: Mapped[datetime] = mapped_column("erstellt_am", UtcDateTime)
    expires_at: Mapped[datetime] = mapped_column("gueltig_bis", UtcDateTime)
