"""Wie oft ist eine „sichere“ Angabe falsch? Grundlage für den Schalter ``PAPERLESS_AUTO_WRITE`` (F06).

Gezählt werden nur Angaben, die ohne Klick nach Paperless gingen: Absender, Person, Datum und Betrag.
Zwei Sätze: die erfundenen deutschen Briefe aus ``briefe.py`` und die schon gelesenen englischen FATURA-Rechnungen.

Aufruf (Gemma muss in LM Studio geladen sein):
    backend/.venv/bin/python backend/tools/extraktion/sicher_falsch.py [--ausgabe <datei.json>]
"""

import argparse
import json
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.config import BACKEND_DIR, get_settings
from app.features.extraction.model import LmStudioJsonModel
from app.features.extraction.result import SAFE, ExtractionResult, extract
from app.features.extraction.text import PageText, pages_from_chunks
from app.features.extraction.values import parse_amount, parse_date
from tools.extraktion.briefe import BRIEFE

FATURA_READ = BACKEND_DIR / "data" / "messung" / "lesen" / "fatura"
FATURA_GOLD = BACKEND_DIR / "data" / "testsets" / "fatura" / "annotations"
KEYS = ("absender", "empfaenger", "dokumentdatum", "gesamtbetrag")


def letters():
    """Name, Seiten, Lösung je Angabe. ``None`` heißt: steht nicht im Dokument, jede sichere Angabe ist erfunden."""
    for brief in BRIEFE:
        gold = {
            "typ": brief.typ,
            "absender": brief.absender,
            "empfaenger": brief.empfaenger,
            "dokumentdatum": brief.datum,
        }
        # Ohne eindeutigen Gesamtbetrag zählt der Betrag nicht mit
        if brief.betrag is not None:
            gold["gesamtbetrag"] = brief.betrag
        yield f"brief_{brief.name}", [PageText(1, brief.text)], gold


def invoices():
    from docling_core.types.doc import DoclingDocument

    from app.features.search.chunking import chunk_document, prepare_document
    from app.features.search.embedding import BgeM3Embedder

    tokenizer = BgeM3Embedder().chunk_tokenizer()
    for path in sorted(FATURA_READ.glob("*.B.json")):
        name = path.name.removesuffix(".B.json")
        raw = json.loads((FATURA_GOLD / f"{name}.json").read_text())
        doc = DoclingDocument.load_from_json(path)
        prepare_document(doc)
        pages = pages_from_chunks([(c.text, c.headings, c.pages) for c in chunk_document(doc, tokenizer)])
        gold = {"typ": "Rechnung"}
        if "SELLER_NAME" in raw:
            gold["absender"] = raw["SELLER_NAME"]["text"]
        if "DATE" in raw and (day := parse_date(raw["DATE"]["text"])):
            gold["dokumentdatum"] = day.isoformat()
        if "TOTAL" in raw and (total := parse_amount(raw["TOTAL"]["text"])) is not None:
            gold["gesamtbetrag"] = total
        yield f"fatura_{name}", pages, gold


def squash(text: object) -> str:
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def is_right(key: str, value: str, want: object) -> bool:
    if want is None:
        return False
    if key == "gesamtbetrag":
        got = parse_amount(value)
        return got is not None and abs(got - float(str(want))) < 0.01
    return value == want if key == "dokumentdatum" else squash(want) in squash(value)


def score(result: ExtractionResult, gold: dict) -> tuple[Counter, list[str]]:
    count: Counter = Counter()
    wrong = []
    count["typ_richtig" if result.doc_type == gold["typ"] else "typ_falsch"] += 1
    for field in result.fields:
        if field.key not in KEYS or field.key not in gold:
            continue
        if not field.wert:
            count[f"{field.key}:leer"] += 1
            continue
        right = is_right(field.key, field.wert, gold[field.key])
        certain = field.konfidenz >= SAFE
        count[f"{field.key}:{'sicher' if certain else 'unsicher'}_{'richtig' if right else 'falsch'}"] += 1
        if certain and not right:
            wrong.append(f"{field.key}: „{field.wert}“ statt „{gold[field.key]}“")
    return count, wrong


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--ausgabe", type=Path, default=BACKEND_DIR / "data" / "messung" / "sicher_falsch.json")
    args = parser.parse_args()
    settings = get_settings()
    model = LmStudioJsonModel(settings.lmstudio_url, settings.extraction_model)
    started = time.perf_counter()
    report = {}
    for label, documents in (("deutsche Briefe", list(letters())), ("FATURA", list(invoices()))):
        total: Counter = Counter()
        details = {}
        # LM Studio bearbeitet vier Anfragen gleichzeitig
        with ThreadPoolExecutor(4) as pool:
            results = pool.map(lambda d: extract(d[1], model, settings.extraction_max_chars), documents)
            for (name, _, gold), result in zip(documents, results, strict=True):
                count, wrong = score(result, gold)
                total += count
                details[name] = {"typ": result.doc_type, "sicher_falsch": wrong}
                if wrong or count["typ_falsch"]:
                    print(f"  {name}: Typ {result.doc_type} (soll {gold['typ']}) {'; '.join(wrong)}", flush=True)
        certain_wrong = sum(n for key, n in total.items() if key.endswith(":sicher_falsch"))
        certain = certain_wrong + sum(n for key, n in total.items() if key.endswith(":sicher_richtig"))
        print(f"{label}: {len(documents)} Dokumente, {certain_wrong} von {certain} sicheren Angaben falsch")
        print("  " + ", ".join(f"{key} {n}" for key, n in sorted(total.items())), flush=True)
        report[label] = {"sicher": certain, "sicher_falsch": certain_wrong, "zahlen": total, "dokumente": details}
    args.ausgabe.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{time.perf_counter() - started:.0f} s, Einzelheiten in {args.ausgabe}")


if __name__ == "__main__":
    main()
