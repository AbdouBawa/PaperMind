"""Erfundene Stapel: Liste von Dokumenten, jedes eine Liste von Seiten. Eine leere Seite ist eine leere Rückseite."""

ERIKA = "Frau Erika Mustermann\nMusterweg 1\n12345 Musterstadt"
MAX = "Herrn Max Mustermann\nMusterweg 1\n12345 Musterstadt"

STROM = [
    f"""Stadtwerke Musterstadt GmbH, Kraftwerkstraße 5, 12345 Musterstadt
{ERIKA}
Musterstadt, 02.12.2026
Jahresabrechnung Strom, Rechnung SW-2026-4711
Sehr geehrte Frau Mustermann,
für die Zeit vom 01.12.2025 bis 30.11.2026 haben Sie 2.410 kWh verbraucht.
Rechnungsbetrag 890,00 EUR, gezahlte Abschläge 960,00 EUR.
Die genaue Aufstellung finden Sie auf den nächsten Seiten.
Seite 1 von 3""",
    """Stadtwerke Musterstadt GmbH
Rechnung SW-2026-4711
Zählerstände: alt 45.120 kWh, neu 47.530 kWh
Arbeitspreis 2.410 kWh x 0,32 EUR = 771,20 EUR
Grundpreis 12 Monate x 9,90 EUR = 118,80 EUR
Seite 2 von 3""",
    """Stadtwerke Musterstadt GmbH
Rechnung SW-2026-4711
Ihr neuer Abschlag beträgt ab 01.01.2027 monatlich 75,00 EUR.
Das Guthaben von 70,00 EUR überweisen wir auf Ihr Konto.
Seite 3 von 3""",
]
KITA = [
    """Kita Sonnenschein, Gartenstraße 9, 12345 Musterstadt
Musterstadt, 05.01.2027
Liebe Eltern,
am 14.01.2027 findet um 19:00 Uhr der Elternabend im Gruppenraum statt.
Herzliche Grüße
Ihr Kita-Team"""
]
MIETE = [
    f"""Hausverwaltung Beispiel & Söhne KG, Am Markt 2, 12345 Musterstadt
{MAX}
Musterstadt, den 14. November 2026
Betriebskostenabrechnung 2025
Sehr geehrter Herr Mustermann,
anbei erhalten Sie die Abrechnung der Betriebskosten für Ihre Wohnung.
Die Verteilung der einzelnen Kosten entnehmen Sie bitte der folgenden
Aufstellung. Bitte überweisen Sie die Nachzahlung bis 15.12.2026 auf das""",
    """Ihnen bekannte Konto bei der Sparkasse Musterstadt.
Kostenart        Gesamt        Ihr Anteil
Heizkosten       7.348,80      612,40 EUR
Wasser           2.797,20      233,10 EUR
Müll             1.176,00       98,00 EUR
Summe 943,50 EUR, Vorauszahlungen 780,00 EUR, Nachzahlung 163,50 EUR
Mit freundlichen Grüßen
Beate Muster""",
]
KASSE = [
    f"""Gesundheitskasse Musterland, Postfach 100, 12340 Musterstadt
{ERIKA}
03.12.2026
Ihre neue Gesundheitskarte
Sehr geehrte Frau Mustermann,
mit diesem Brief erhalten Sie Ihre neue Karte. Die alte ist ab sofort ungültig.
Bitte schicken Sie uns das beiliegende Formular ausgefüllt zurück."""
]
MAHNUNG = [
    f"""Buchhandlung Seitenweise, Lange Straße 7, 12345 Musterstadt
{MAX}
10.12.2026
Mahnung zur Rechnung 2026-118
Guten Tag Herr Mustermann,
der Betrag von 34,90 EUR ist noch offen. Bitte zahlen Sie bis zum 20.12.2026."""
]
VERSICHERUNG = [
    f"""Musterland Versicherung AG, Ringstraße 40, 12349 Musterstadt
{MAX}
Musterstadt, 28.11.2026
Beitragsanpassung Ihrer Hausratversicherung HR 55-1290
Sehr geehrter Herr Mustermann,
zum 01.01.2027 ändert sich Ihr Beitrag auf 118,40 EUR im Jahr.
Seite 1/2""",
    """Versicherungsnummer HR 55-1290
Sie können den Vertrag innerhalb eines Monats nach Zugang kündigen.
Widerspruch und Kündigung richten Sie bitte schriftlich an uns.
Mit freundlichen Grüßen, Musterland Versicherung AG
Seite 2/2""",
]
ZAHNARZT = [
    f"""Zahnarztpraxis Dr. Muster, Marktplatz 3, 12345 Musterstadt
{ERIKA}
Musterstadt, 03.12.2026
Ihr Termin zur Vorsorge
Wir erwarten Sie am Dienstag, 19.01.2027 um 14:30 Uhr in unserer Praxis."""
]
STEUER = [
    f"""Finanzamt Musterstadt, Amtsweg 1, 12345 Musterstadt
{ERIKA}
Bescheid für 2025 über Einkommensteuer
Datum 01.12.2026, Steuernummer 99/123/45678
Festgesetzt werden 4.210,00 EUR, vom Lohn einbehalten 4.655,00 EUR.
Erstattung 445,00 EUR""",
    """Steuernummer 99/123/45678
Besteuerungsgrundlagen
Einkünfte aus nichtselbständiger Arbeit 38.400 EUR
Werbungskosten 1.230 EUR, Sonderausgaben 3.115 EUR
- 2 -""",
    """Erläuterungen zur Festsetzung
Die Aufwendungen für das Arbeitszimmer konnten nicht anerkannt werden.
Rechtsbehelfsbelehrung: Sie können gegen diesen Bescheid Einspruch einlegen.
Die Frist beträgt einen Monat.
- 3 -""",
]
SCHULE = [
    """Grundschule am Park, Parkallee 12, 12345 Musterstadt
Musterstadt, 11.12.2026
Ausflug der Klasse 3b in den Zoo
Liebe Eltern,
wir fahren am 02.02.2027 in den Zoo. Bitte füllen Sie den Abschnitt auf der
nächsten Seite aus und geben Sie ihn bis 25.01.2027 ab.""",
    """Rückmeldung zum Ausflug in den Zoo, Klasse 3b
Name des Kindes: ______________________
[ ] Mein Kind darf mitfahren.   [ ] Mein Kind ist Vegetarier.
Datum, Unterschrift: ______________________""",
]
INTERNET = [
    f"""Telefon Beispiel GmbH, Kabelweg 8, 12345 Musterstadt
{MAX}
01.12.2026
Ihre Rechnung für Dezember 2026
Internet und Telefon 39,99 EUR. Der Betrag wird am 08.12.2026 abgebucht."""
]
INTERNET_JANUAR = [
    f"""Telefon Beispiel GmbH, Kabelweg 8, 12345 Musterstadt
{MAX}
01.01.2027
Ihre Rechnung für Januar 2027
Internet und Telefon 39,99 EUR. Der Betrag wird am 08.01.2027 abgebucht."""
]
QUITTUNG = [
    """Baumarkt Musterstadt
Kassenbon 0041 08.12.2026 16:12
Pinsel 4,99
Wandfarbe weiß 10 l 32,95
Summe EUR 37,94
Bar 40,00 Rückgeld 2,06"""
]
ANWALT = [
    f"""Rechtsanwältin Petra Paragraf, Gerichtsstraße 4, 12345 Musterstadt
{ERIKA}
Musterstadt, 09.12.2026
Vollmacht in der Sache Mustermann gegen Beispiel
Sehr geehrte Frau Mustermann,
in der Anlage übersende ich Ihnen die Vollmacht. Bitte unterschreiben Sie diese.
Mit freundlichen Grüßen
Petra Paragraf, Rechtsanwältin
Anlage: Vollmacht""",
    """VOLLMACHT
Rechtsanwältin Petra Paragraf wird in der Sache Mustermann gegen Beispiel
Vollmacht zur außergerichtlichen und gerichtlichen Vertretung erteilt.
Ort, Datum: ____________  Unterschrift: ____________""",
]
SPERRMUELL = [
    """Abfallwirtschaft Musterstadt
Abfuhrkalender 2027
Restmüll: jeden zweiten Montag. Papier: erster Dienstag im Monat.
Sperrmüll nur nach Anmeldung unter 0123 456789."""
]
LEER = ""

# Der erste Stapel hat 12 Dokumente und ist der Maßstab aus der Funktionsdatei. Der zweite ist beidseitig gescannt
STAPEL: dict[str, list[list[str]]] = {
    "einseitig": [
        STROM,
        KITA,
        MIETE,
        KASSE,
        MAHNUNG,
        VERSICHERUNG,
        ZAHNARZT,
        STEUER,
        SCHULE,
        INTERNET,
        INTERNET_JANUAR,
        QUITTUNG,
    ],
    "beidseitig": [[*ANWALT[:1], LEER, *ANWALT[1:], LEER], [*KITA, LEER], MIETE, [*SPERRMUELL, LEER], [*MAHNUNG, LEER]],
}
