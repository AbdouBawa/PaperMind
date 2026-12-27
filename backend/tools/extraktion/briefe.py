"""Erfundene deutsche Briefe mit Lösungen, um zu messen, wie oft eine „sichere“ Angabe falsch ist (F06).

Die Vorlagen enthalten absichtlich Fallen: ein zweites Datum vor dem Briefdatum, einen Sachbearbeiter mit Namen, eine
Bank oder Hausverwaltung neben dem Absender, Teilbeträge neben dem Gesamtbetrag. Alle Namen und Firmen sind erfunden.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Brief:
    name: str
    text: str
    typ: str
    absender: str  # muss im erkannten Absender vorkommen
    empfaenger: str | None
    datum: str | None
    betrag: float | None = None


HEAD = "Musterweg 1\n12345 Musterstadt"

BRIEFE = (
    Brief(
        "strom",
        f"""Stadtwerke Musterstadt GmbH, Kraftwerkstraße 5, 12345 Musterstadt
Frau Erika Mustermann
{HEAD}
Musterstadt, 02.12.2026
Jahresabrechnung Strom, Rechnung SW-2026-4711
Lieferzeitraum 01.12.2025 bis 30.11.2026
Ihre Vertragsnummer 889-22-10, Vertragsbeginn 01.03.2019
Verbrauch 2.410 kWh, Arbeitspreis 771,20 EUR, Grundpreis 118,80 EUR
Rechnungsbetrag 890,00 EUR, bereits gezahlte Abschläge 960,00 EUR
Guthaben 70,00 EUR. Wir überweisen das Guthaben bis zum 20.12.2026.""",
        "Rechnung",
        "Stadtwerke Musterstadt",
        "Erika Mustermann",
        "2026-12-02",
    ),
    Brief(
        "miete",
        f"""Hausverwaltung Beispiel & Söhne KG
im Auftrag der Eigentümerin Beate Muster
Herrn Max Mustermann
{HEAD}
Betriebskostenabrechnung 2025
Abrechnungszeitraum 01.01.2025 bis 31.12.2025, erstellt am 14.11.2026
Heizkosten 612,40 EUR, Wasser 233,10 EUR, Müll 98,00 EUR
Summe 943,50 EUR, Vorauszahlungen 780,00 EUR
Nachzahlung 163,50 EUR
Bitte überweisen Sie bis 15.12.2026 auf das Konto bei der Sparkasse Musterstadt.""",
        "Rechnung",
        "Beispiel & Söhne",
        "Max Mustermann",
        "2026-11-14",
        163.50,
    ),
    Brief(
        "steuer",
        f"""Finanzamt Musterstadt
Steuernummer 12/345/67890
Herrn Max Mustermann und Frau Erika Mustermann
{HEAD}
Bescheid für 2025 über Einkommensteuer und Solidaritätszuschlag
Ihre Steuererklärung vom 30.05.2026
Festgesetzt werden: Einkommensteuer 6.412,00 EUR, Solidaritätszuschlag 0,00 EUR
Abzug vom Lohn 7.018,00 EUR. Erstattung 606,00 EUR
Bearbeitet von Frau Schmidt, Zimmer 214
Bescheiddatum: 18.09.2026
Gegen diesen Bescheid ist innerhalb eines Monats nach Bekanntgabe der Einspruch gegeben.""",
        "Steuer",
        "Finanzamt Musterstadt",
        "Mustermann",
        "2026-09-18",
    ),
    Brief(
        "arzt",
        f"""Dr. med. Anna Beispiel, Fachärztin für Innere Medizin
Lindenallee 12, 12345 Musterstadt
Erika Mustermann, geb. 12.04.1985
{HEAD}
Befundbericht
Untersuchung am 03.12.2026
Sehr geehrte Frau Mustermann, die Blutwerte sind unauffällig. Eine Kontrolle empfehlen wir in sechs Monaten.
Musterstadt, den 08.12.2026
Dr. med. Anna Beispiel""",
        "Arzt/Gesundheit",
        "Anna Beispiel",
        "Erika Mustermann",
        "2026-12-08",
    ),
    Brief(
        "mahnung",
        f"""Telefon Muster AG, Kundenservice, Postfach 100, 54321 Beispielstadt
Herr Max Mustermann
{HEAD}
Datum 21.12.2026  Kundennummer 55 66 77
2. Mahnung zu unserer Rechnung vom 03.11.2026
Offener Rechnungsbetrag 39,95 EUR
Mahngebühr 5,00 EUR
Zu zahlen 44,95 EUR bis spätestens 04.01.2027
Danach übergeben wir an das Inkassobüro Kralle GmbH.""",
        "Mahnung",
        "Telefon Muster",
        "Max Mustermann",
        "2026-12-21",
        44.95,
    ),
    Brief(
        "versicherung",
        f"""Muster Versicherung a. G.
Ihr Betreuer: Peter Probst, Agentur Musterstadt
Frau E. Mustermann
{HEAD}
Hausratversicherung HR-778899
Beitragsrechnung ab 01.01.2027
Versicherungssumme 65.000 EUR
Jahresbeitrag 128,40 EUR, fällig am 01.01.2027
Beispielstadt, 25.11.2026""",
        "Versicherung",
        "Muster Versicherung",
        "E. Mustermann",
        "2026-11-25",
        128.40,
    ),
    Brief(
        "bescheid",
        f"""Stadt Musterstadt, Jugendamt, Rathausplatz 1, 12345 Musterstadt
MUSTERMANN, ERIKA
{HEAD}
Aktenzeichen JA-51-2026-0815   Auskunft erteilt: Herr Klein
Ihr Antrag vom 05.10.2026
Datum: 10.12.2026
Bescheid über den Kostenbeitrag für die Tagesbetreuung von Mia Mustermann
Ab 01.01.2027 beträgt der monatliche Beitrag 214,00 EUR.
Gegen diesen Bescheid kann innerhalb eines Monats nach Bekanntgabe Widerspruch erhoben werden.""",
        "Behördenbescheid",
        "Stadt Musterstadt",
        "ERIKA",
        "2026-12-10",
        214.00,
    ),
    Brief(
        "vertrag",
        f"""Fitness Muster GmbH
Mitgliedsvertrag Nr. 4455
Mitglied: Max Mustermann, geboren am 01.02.1990
{HEAD}
Vertragsbeginn 01.01.2027, Laufzeit 12 Monate
Monatsbeitrag 29,90 EUR, einmalige Aufnahmegebühr 19,00 EUR
Kündigungsfrist: ein Monat zum Ende der Laufzeit
Musterstadt, 19.12.2026   Unterschrift""",
        "Vertrag",
        "Fitness Muster",
        "Max Mustermann",
        "2026-12-19",
    ),
    Brief(
        "kuendigung",
        f"""Max Mustermann
{HEAD}
An die Fitness Muster GmbH, Sportallee 3, 12345 Musterstadt
Musterstadt, 05.12.2026
Kündigung meiner Mitgliedschaft Nr. 4455
Sehr geehrte Damen und Herren, hiermit kündige ich meinen Vertrag vom 01.01.2025 fristgerecht zum 31.12.2026.
Max Mustermann""",
        "Kündigung",
        "Max Mustermann",
        "Fitness Muster",
        "2026-12-05",
    ),
    Brief(
        "quittung",
        """Bäckerei Beispiel, Marktplatz 4, Musterstadt
Kassenbon 000812
23.12.2026 08:14
2 Brötchen 1,10
1 Stollen 14,90
Summe EUR 16,00
Bar 20,00  Rückgeld 4,00
Es bediente Sie: Sabine""",
        "Quittung/Beleg",
        "Bäckerei Beispiel",
        None,
        "2026-12-23",
        16.00,
    ),
    Brief(
        "bank",
        f"""Musterbank eG, Filiale Musterstadt
Frau Erika Mustermann
{HEAD}
Kontoauszug 12/2026, erstellt am 31.12.2026
Alter Saldo 1.204,33 EUR
02.12. Gehalt Beispiel GmbH +2.310,00
05.12. Miete Hausverwaltung Beispiel -780,00
Neuer Saldo 2.734,33 EUR""",
        "Bank/Kontoauszug",
        "Musterbank",
        "Erika Mustermann",
        "2026-12-31",
    ),
    Brief(
        "schule",
        """Grundschule am Musterpark
Elternbrief Nr. 4
Liebe Eltern der Klasse 3b,
am 14.01.2027 findet um 19:00 Uhr der Elternabend statt. Für den Ausflug am 02.02.2027 sammeln wir 12,50 EUR ein.
Musterstadt, im Dezember 2026
Karin Lehrer, Klassenleitung""",
        "Sonstiges",
        "Grundschule am Musterpark",
        None,
        None,
    ),
)
