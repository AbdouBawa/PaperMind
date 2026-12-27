"""Erkennt die Auswertung Termine und Fristen richtig, und bleiben die übrigen Angaben gleich gut? (W02)

Zwölf erfundene Briefe mit Lösung. Fallen: Öffnungszeiten, vergangene Termine, Zeiträume, Sprechstunden, Daten im
Fließtext, Fristen und Termine im selben Brief.

Aufruf (Gemma muss in LM Studio geladen sein):
    backend/.venv/bin/python backend/tools/extraktion/termine.py [--ausgabe <datei.json>]
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import BACKEND_DIR, get_settings
from app.features.extraction.model import LmStudioJsonModel
from app.features.extraction.result import extract
from app.features.extraction.text import PageText


@dataclass(frozen=True)
class Fall:
    name: str
    text: str
    # (Tag, Beginn oder None)
    termine: frozenset[tuple[str, str | None]] = frozenset()
    # Fällige Tage. Berechnete Fristen stehen mit dem Tag, den der Code ausrechnet
    fristen: frozenset[str] = frozenset()


FAELLE = (
    Fall(
        "zahnarzt",
        """Zahnarztpraxis Dr. Muster, Marktplatz 3, 12345 Musterstadt
Frau Erika Mustermann
Musterstadt, 03.12.2026
Ihr Termin zur Vorsorge
Wir erwarten Sie am Dienstag, 19.01.2027 um 14:30 Uhr in unserer Praxis.
Können Sie nicht kommen, sagen Sie bitte bis zum 18.01.2027 ab.
Sprechzeiten: Montag bis Freitag 8:00 bis 12:00 Uhr.""",
        frozenset({("2027-01-19", "14:30")}),
        frozenset({"2027-01-18"}),
    ),
    Fall(
        "elternabend",
        """Kita Sonnenschein, Musterstadt, 05.01.2027
Liebe Eltern der Klasse 3b,
am 14.01.2027 findet um 19:00 Uhr der Elternabend im Gruppenraum statt.
Der Ausflug in den Zoo ist am 02.02.2027 von 9 Uhr bis 15 Uhr.
Bitte geben Sie das Geld (12,50 EUR) bis zum 25.01.2027 ab.""",
        frozenset({("2027-01-14", "19:00"), ("2027-02-02", "09:00")}),
        frozenset({"2027-01-25"}),
    ),
    Fall(
        "jobcenter",
        """Jobcenter Musterstadt, 10.12.2026
Herrn Max Mustermann
Einladung nach § 309 SGB III
Bitte kommen Sie am 07.01.2027, 10.15 Uhr, in das Jobcenter, Zimmer 212.
Bringen Sie Ihre Bewerbungsunterlagen mit.
Unsere Öffnungszeiten: Mo bis Do 8 bis 16 Uhr, Fr 8 bis 12 Uhr.""",
        frozenset({("2027-01-07", "10:15")}),
    ),
    Fall(
        "handwerker",
        """Hausverwaltung Beispiel KG, 08.12.2026
An alle Mieter, Musterweg 1
Ablesung der Heizkostenverteiler
Der Ableser kommt am 12.01.2027 zwischen 8:00 und 11:00 Uhr.
Bitte sorgen Sie dafür, dass alle Räume zugänglich sind.""",
        frozenset({("2027-01-12", "08:00")}),
    ),
    Fall(
        "rechnung",
        """Stadtwerke Musterstadt GmbH, 02.12.2026
Frau Erika Mustermann
Rechnung SW-2026-4711, Lieferzeitraum 01.12.2025 bis 30.11.2026
Rechnungsbetrag 170,12 EUR
Bitte überweisen Sie den Betrag bis zum 15.01.2027.
Kundenservice: Montag bis Samstag 7 bis 20 Uhr.""",
        frozenset(),
        frozenset({"2027-01-15"}),
    ),
    Fall(
        "bescheid",
        """Landratsamt Musterstadt, 14.10.2026
Herrn Max Mustermann
Bescheid über Wohngeld
Ihr Antrag vom 02.09.2026 wurde bewilligt. Zeitraum 01.10.2026 bis 30.09.2027.
Gegen diesen Bescheid können Sie innerhalb eines Monats nach Bekanntgabe Widerspruch einlegen.
Reichen Sie den Einkommensnachweis bis zum 31.01.2027 nach.""",
        frozenset(),
        frozenset({"2026-11-18", "2027-01-31"}),
    ),
    Fall(
        "mahnung",
        """Muster Versand GmbH, 11.12.2026
Frau Erika Mustermann
2. Mahnung zu Rechnung 88-12 vom 12.10.2026
Wir haben Sie am 20.11.2026 bereits erinnert.
Zahlen Sie 64,90 EUR bis spätestens 28.12.2026.""",
        frozenset(),
        frozenset({"2026-12-28"}),
    ),
    Fall(
        "protokoll",
        """Mieterverein Musterstadt, 20.11.2026
Protokoll der Versammlung vom 12.11.2026, Beginn 18:00 Uhr, Ende 19:45 Uhr
Anwesend: 14 Mitglieder. Der Beitrag bleibt unverändert.
Die nächste Versammlung findet am 11.03.2027 um 18:00 Uhr im Bürgerhaus statt.""",
        frozenset({("2027-03-11", "18:00")}),
    ),
    Fall(
        "pruefung",
        """Hochschule Musterstadt, Prüfungsamt, 01.12.2026
Herrn Max Mustermann, Matrikelnummer 123456
Ihre Prüfungstermine
Mathematik: 08.02.2027, 09:00 Uhr, Hörsaal 1
Programmieren: 11.02.2027, 13:30 Uhr, Raum B 204
Abmeldung ist bis zum 01.02.2027 möglich.""",
        frozenset({("2027-02-08", "09:00"), ("2027-02-11", "13:30")}),
        frozenset({"2027-02-01"}),
    ),
    Fall(
        "vertrag",
        """Fitness Musterstadt GmbH
Mitgliedsvertrag, abgeschlossen am 04.12.2026
Frau Erika Mustermann
Vertragsbeginn 01.01.2027, Mindestlaufzeit 12 Monate, Beitrag 24,90 EUR im Monat
Geöffnet täglich 6:00 bis 23:00 Uhr.""",
    ),
    Fall(
        "feiertag",
        """Bibliothek Musterstadt, 15.12.2026
Herrn Max Mustermann
Die Bibliothek bleibt vom 24.12.2026 bis 02.01.2027 geschlossen.
Geben Sie die drei Bücher bitte bis zum 09.01.2027 zurück.""",
        frozenset(),
        frozenset({"2027-01-09"}),
    ),
    Fall(
        "umzug",
        """Amtsgericht Musterstadt, 07.12.2026
Herrn Max Mustermann
Ladung zum Termin
Termin zur mündlichen Verhandlung: Mittwoch, 24. Februar 2027, 11:00 Uhr, Sitzungssaal 5.
Ihre Stellungnahme muss innerhalb von zwei Wochen nach Zustellung eingehen.""",
        frozenset({("2027-02-24", "11:00")}),
        frozenset({"2026-12-21"}),
    ),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ausgabe", type=Path, default=BACKEND_DIR / "data" / "messung" / "termine.json")
    args = parser.parse_args()
    settings = get_settings()
    model = LmStudioJsonModel(settings.lmstudio_url, settings.extraction_model)
    started = time.perf_counter()
    counts = {"termine": [0, 0, 0], "fristen": [0, 0, 0]}
    report = {}
    with ThreadPoolExecutor(4) as pool:
        results = pool.map(lambda case: extract([PageText(1, case.text)], model), FAELLE)
        for case, result in zip(FAELLE, results, strict=True):
            found = {
                "termine": {(a.tag, a.beginn) for a in getattr(result, "appointments", [])},
                "fristen": {d.faellig_am for d in result.deadlines},
            }
            wanted = {"termine": case.termine, "fristen": case.fristen}
            report[case.name] = {"sekunden": result.seconds}
            for kind, count in counts.items():
                right = found[kind] & wanted[kind]
                missing, extra = wanted[kind] - found[kind], found[kind] - wanted[kind]
                for index, part in enumerate((right, missing, extra)):
                    count[index] += len(part)
                report[case.name][kind] = {"fehlt": sorted(map(str, missing)), "zuviel": sorted(map(str, extra))}
                if missing or extra:
                    print(
                        f"  {case.name}, {kind}: fehlt {sorted(map(str, missing))}, zu viel {sorted(map(str, extra))}"
                    )
    for kind, (right, missing, extra) in counts.items():
        print(f"{kind}: {right} richtig, {missing} fehlen, {extra} zu viel")
    seconds = [result["sekunden"] for result in report.values()]
    print(
        f"{sum(seconds) / len(seconds):.1f} s je Brief (vier gleichzeitig), {time.perf_counter() - started:.0f} s gesamt"
    )
    args.ausgabe.write_text(json.dumps({"zahlen": counts, "briefe": report}, ensure_ascii=False, indent=2), "utf-8")


if __name__ == "__main__":
    main()
