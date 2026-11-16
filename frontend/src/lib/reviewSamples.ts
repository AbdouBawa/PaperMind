/**
 * Frei erfundene Beispieldaten für die Prüfansicht.
 * Sie zeigen, wie die Seite mit echten KI-Ergebnissen aussehen wird.
 */

import type { ReviewDocument } from "./review";

export const REVIEW_SAMPLES: ReviewDocument[] = [
  {
    id: "beispiel-1",
    titel: "Stromabrechnung Oktober",
    dateiname: "scan_2026-11-03.pdf",
    vorschau: [
      "Musterwerk Stadtwerke GmbH",
      "Beispielweg 12 · 12345 Musterstadt",
      "",
      "Rechnung Nr. 2026-1042",
      "Rechnungsdatum 03.11.2026",
      "",
      "Strom, Abrechnungszeitraum Oktober 2026",
      "Rechnungsbetrag 84,30 EUR",
      "",
      "Bitte zahlen Sie bis zum 24.11.2026.",
    ],
    felder: [
      { key: "typ", label: "Dokumenttyp", wert: "Rechnung", konfidenz: 0.97, quelle: "Seite 1, Überschrift" },
      { key: "absender", label: "Absender", wert: "Musterwerk Stadtwerke GmbH", konfidenz: 0.94, quelle: "Seite 1, Briefkopf" },
      { key: "datum", label: "Dokumentdatum", wert: "03.11.2026", konfidenz: 0.91, quelle: "Seite 1, Zeile „Rechnungsdatum“" },
      { key: "betrag", label: "Betrag", wert: "84,30 EUR", konfidenz: 0.62, quelle: "Seite 1, Zeile „Rechnungsbetrag“" },
      { key: "rechnungsnummer", label: "Rechnungsnummer", wert: "2026-1042", konfidenz: 0.71, quelle: "Seite 1, Überschrift" },
      { key: "kundennummer", label: "Kundennummer", wert: null, konfidenz: 0, quelle: null },
      { key: "titel", label: "Titel", wert: "Stromabrechnung Oktober 2026", konfidenz: 0.88, quelle: "aus Absender und Zeitraum gebildet" },
    ],
    fristen: [
      { key: "zahlung", beschreibung: "Rechnung über 84,30 EUR bezahlen", faellig_am: "2026-11-24", quelle: "Seite 1, letzter Absatz" },
    ],
  },
  {
    id: "beispiel-2",
    titel: "Bescheid über Abfallgebühren",
    dateiname: "bescheid_abfall.pdf",
    vorschau: [
      "Stadt Musterstadt · Steueramt",
      "Rathausplatz 1 · 12345 Musterstadt",
      "",
      "Bescheid über Abfallgebühren 2027",
      "Datum 28.10.2026",
      "",
      "Festgesetzter Betrag 212,40 EUR",
      "Fällig in vier Raten",
      "",
      "Rechtsbehelf: Widerspruch binnen eines Monats.",
    ],
    felder: [
      { key: "typ", label: "Dokumenttyp", wert: "Behördenbescheid", konfidenz: 0.93, quelle: "Seite 1, Überschrift" },
      { key: "absender", label: "Absender", wert: "Stadt Musterstadt", konfidenz: 0.58, quelle: "Seite 1, Briefkopf" },
      { key: "datum", label: "Dokumentdatum", wert: "28.10.2026", konfidenz: 0.9, quelle: "Seite 1, Zeile „Datum“" },
      { key: "betrag", label: "Betrag", wert: "212,40 EUR", konfidenz: 0.89, quelle: "Seite 1, Zeile „Festgesetzter Betrag“" },
      { key: "aktenzeichen", label: "Aktenzeichen", wert: null, konfidenz: 0, quelle: null },
      { key: "titel", label: "Titel", wert: "Abfallgebühren 2027", konfidenz: 0.86, quelle: "aus der Überschrift gebildet" },
    ],
    fristen: [
      { key: "widerspruch", beschreibung: "Widerspruch einlegen (falls gewünscht)", faellig_am: "2026-11-28", quelle: "Seite 1, Rechtsbehelf" },
      { key: "rate1", beschreibung: "Erste Rate Abfallgebühren zahlen", faellig_am: "2027-02-15", quelle: "Seite 1, Ratenplan" },
    ],
  },
];
