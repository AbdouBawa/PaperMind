"""Die festen Dokumenttypen von PaperMind.

Die Reihenfolge ist die Anzeigereihenfolge in der Oberfläche. Fehlende Typen
werden beim Start in Paperless angelegt (siehe ``paperless/type_registry.py``).
"""

DOCUMENT_TYPES: tuple[str, ...] = (
    "Rechnung",
    "Vertrag",
    "Behördenbescheid",
    "Steuer",
    "Versicherung",
    "Arzt/Gesundheit",
    "Bank/Kontoauszug",
    "Gehaltsabrechnung",
    "Mahnung",
    "Kündigung",
    "Quittung/Beleg",
    "Sonstiges",
)

# Vorauswahl, wenn der Nutzer nichts anderes wählt
DEFAULT_DOCUMENT_TYPE = "Sonstiges"
