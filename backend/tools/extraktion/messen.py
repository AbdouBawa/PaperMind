"""Misst die KI-Extraktion (Typ und Felder) gegen feste Lösungen. Keine Richter-Tokens, nur das lokale Modell.

Sätze:
- ``muster``: 4 Musterbescheide mit von Hand geprüften Lösungen (``backend/data/privat/musterbescheide/``, privat).
  Bewertung wie im alten Versuch (``LokaleKI/tests/benchmark_muster.py``): je Prüfung richtig/falsch, dazu der Typ.
  Achtung: Die Prompts des alten Versuchs wurden auf genau diese 4 Dokumente abgestimmt, der Satz ist nicht blind.
- ``fatura``: englische Rechnungen (synthetisch), schon gelesen in ``backend/data/messung/lesen/fatura/*.B.json``
  (Weg B, Vision-Modell). Lösungen aus den FATURA-Annotationen: Typ Rechnung, Absender, Datum, Betrag, Rechnungsnummer.

Der Text geht wie in der App durch ``prepare_document`` → ``chunk_document`` → ``pages_from_chunks``.
Gelesene Musterbescheide werden zwischengespeichert, damit ein Modellvergleich nicht neu liest.

Aufruf (vom Projektordner, das Modell muss in LM Studio geladen sein):
    backend/.venv/bin/python backend/tools/extraktion/messen.py --modell google/gemma-4-26b-a4b --satz alle
Ergebnis: Zusammenfassung auf der Konsole, Einzelheiten in ``backend/data/privat/messung/extraktion/<modell>/``.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/ für „app“

from app.config import BACKEND_DIR, get_settings
from app.errors import AppError
from app.features.extraction.model import LmStudioJsonModel
from app.features.extraction.result import extract
from app.features.extraction.text import PageText, pages_from_chunks
from app.features.extraction.values import parse_amount, parse_date
from app.features.search.chunking import chunk_document, prepare_document
from app.features.search.embedding import BgeM3Embedder

MUSTER_DIR = BACKEND_DIR / "data" / "privat" / "musterbescheide"
FATURA_READ = BACKEND_DIR / "data" / "messung" / "lesen" / "fatura"
FATURA_GOLD = BACKEND_DIR / "data" / "testsets" / "fatura" / "annotations"
OUT_DIR = BACKEND_DIR / "data" / "privat" / "messung" / "extraktion"


def doc_pages(doc) -> list[PageText]:
    prepare_document(doc)
    chunks = chunk_document(doc, TOKENIZER)
    return pages_from_chunks([(c.text, c.headings, c.pages) for c in chunks])


# --- Musterbescheide (Bewertung aus benchmark_muster.py übernommen) ----------------------------------------------


def norm(s) -> str:
    s = str(s).lower()
    for a, b in (("ä", "a"), ("ö", "o"), ("ü", "u"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^0-9a-z/.-]", "", s)


def numbers(value) -> list[float]:
    if isinstance(value, (int, float)):
        return [float(value)]
    if isinstance(value, dict):
        return [z for v in value.values() for z in numbers(v)]
    if isinstance(value, list):
        return [z for v in value for z in numbers(v)]
    return [a for s in re.findall(r"\d[\d.,]*", str(value)) if (a := parse_amount(s)) is not None]


def as_old_format(result) -> dict:
    """Ergebnis in die Feldnamen von loesungen.json übersetzen."""
    data = {f.key: f.wert for f in result.fields}
    data["betraege"] = [a["betrag"] for a in result.amounts] + [data.get("gesamtbetrag")]
    data["fristen"] = [
        {"datum": d.faellig_am, "regel": d.regel or "", "aufgabe": d.beschreibung} for d in result.deadlines
    ]
    return data


def check(data: dict, rule: dict) -> bool:
    value = data if rule["feld"] == "*" else data.get(rule["feld"])
    text = norm(json.dumps(value, ensure_ascii=False))
    if rule["art"] == "text":
        return any(norm(s) in text for s in rule["soll"])
    if rule["art"] == "datum":
        return rule["soll"] in json.dumps(value)
    if rule["art"] == "betrag":
        return any(abs(z - rule["soll"]) < 0.01 for z in numbers(value))
    if rule["art"] == "frist_regel":
        parts = [data.get("widerspruchsfrist") or ""] + [f["regel"] + f["aufgabe"] for f in data.get("fristen", [])]
        return any(rule["soll"] in norm(t) for t in parts)
    return False


def read_muster(name: str) -> list[PageText]:
    from docling_core.types.doc import DoclingDocument

    cache = OUT_DIR / "lesen" / f"{name}.json"
    if cache.exists():
        return doc_pages(DoclingDocument.load_from_json(cache))
    from app.features.reading.reader import LmStudioReader

    started = time.perf_counter()
    doc, pages = LmStudioReader(get_settings().reader_model).read(
        (MUSTER_DIR / f"{name}.pdf").read_bytes(), f"{name}.pdf"
    )
    cache.parent.mkdir(parents=True, exist_ok=True)
    doc.save_as_json(cache)
    print(f"   gelesen: {pages} Seiten in {time.perf_counter() - started:.0f} s", flush=True)
    return doc_pages(doc)


def run_muster(model, max_chars: int, out: Path) -> tuple[int, int, int, int]:
    solutions = json.loads((MUSTER_DIR / "loesungen.json").read_text(encoding="utf-8"))
    ok_all = n_all = type_ok_all = docs = 0
    for name, gold in solutions.items():
        if name.startswith("_"):
            continue
        docs += 1
        pages = read_muster(name)
        try:
            result = extract(pages, model, max_chars)
        except AppError as error:
            print(f"❌ {name}: Fehler: {error.detail}", flush=True)
            n_all += len(gold["pruefungen"]) + 1
            continue
        data = as_old_format(result)
        checks = [(rule, check(data, rule)) for rule in gold["pruefungen"]]
        type_ok = result.doc_type == gold["typ"]
        ok = sum(r for _, r in checks) + type_ok
        n = len(checks) + 1
        ok_all, n_all, type_ok_all = ok_all + ok, n_all + n, type_ok_all + type_ok
        unsure = sum(1 for f in result.fields if 0 < f.konfidenz < 0.6)
        print(
            f"{'✅' if ok == n else '⚠️'} {name}: {ok}/{n} in {result.seconds:.0f} s"
            f"{' (gekürzt)' if result.truncated else ''}, {unsure} Felder unsicher",
            flush=True,
        )
        print(f"     {'✓' if type_ok else '✗'} typ = {result.doc_type}" + ("" if type_ok else f" (soll {gold['typ']})"))
        for rule, passed in checks:
            shown = (
                ""
                if passed
                else f"  → ist: {json.dumps(data if rule['feld'] == '*' else data.get(rule['feld']), ensure_ascii=False)[:110]}"
            )
            print(f"     {'✓' if passed else '✗'} {rule['feld']} ({rule.get('info') or rule['soll']}){shown}")
        (out / f"muster_{name}.json").write_text(json.dumps(result.to_json(), ensure_ascii=False, indent=2), "utf-8")
    print(f"Musterbescheide: {ok_all}/{n_all} Prüfungen, Typ {type_ok_all}/{docs}\n", flush=True)
    return ok_all, n_all, type_ok_all, docs


# --- FATURA ------------------------------------------------------------------------------------------------------


def run_fatura(model, max_chars: int, out: Path) -> None:
    from docling_core.types.doc import DoclingDocument

    totals = {"typ": [0, 0], "absender": [0, 0], "datum": [0, 0], "betrag": [0, 0], "nummer": [0, 0]}
    unsure_wrong = unsure_right = sure_wrong = 0
    for path in sorted(FATURA_READ.glob("*.B.json")):
        name = path.name.removesuffix(".B.json")
        gold = json.loads((FATURA_GOLD / f"{name}.json").read_text())
        try:
            result = extract(doc_pages(DoclingDocument.load_from_json(path)), model, max_chars)
        except AppError as error:
            print(f"❌ {name}: Fehler: {error.detail}", flush=True)
            for v in totals.values():
                v[1] += 1
            continue
        fields = {f.key: f for f in result.fields}
        marks = []

        def score(key: str, passed: bool, field_key: str | None) -> None:
            nonlocal unsure_wrong, unsure_right, sure_wrong
            totals[key][0] += passed
            totals[key][1] += 1
            marks.append(f"{'✓' if passed else '✗'}{key}")
            f = fields.get(field_key) if field_key else None
            if f is not None and f.wert is not None:
                if f.konfidenz < 0.6:
                    unsure_wrong += not passed
                    unsure_right += passed
                else:
                    sure_wrong += not passed

        score("typ", result.doc_type == "Rechnung", None)
        if gold.get("SELLER_NAME"):
            score("absender", norm(gold["SELLER_NAME"]["text"]) in norm(fields["absender"].wert or ""), "absender")
        if gold.get("DATE"):
            want = parse_date(gold["DATE"]["text"])
            score("datum", want is not None and fields["dokumentdatum"].wert == want.isoformat(), "dokumentdatum")
        if gold.get("TOTAL"):
            want = parse_amount(gold["TOTAL"]["text"])
            got = parse_amount(fields["gesamtbetrag"].wert)
            score("betrag", want is not None and got is not None and abs(want - got) < 0.01, "gesamtbetrag")
        if gold.get("NUMBER") and "rechnungsnummer" in fields:
            want = norm(gold["NUMBER"]["text"].split()[-1])
            score("nummer", want in norm(fields["rechnungsnummer"].wert or ""), "rechnungsnummer")
        print(f"   {name}: {result.doc_type}, {result.seconds:.0f} s  {' '.join(marks)}", flush=True)
        (out / f"fatura_{name}.json").write_text(json.dumps(result.to_json(), ensure_ascii=False, indent=2), "utf-8")
    print("FATURA: " + ", ".join(f"{k} {ok}/{n}" for k, (ok, n) in totals.items()))
    print(
        f"   falsche Werte: {unsure_wrong} als unsicher markiert, {sure_wrong} als sicher markiert; "
        f"richtige als unsicher markiert: {unsure_right}\n",
        flush=True,
    )


def main() -> None:
    global TOKENIZER
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--modell", default=get_settings().extraction_model)
    parser.add_argument("--satz", choices=["muster", "fatura", "alle"], default="alle")
    parser.add_argument("--max-chars", type=int, default=get_settings().extraction_max_chars)
    args = parser.parse_args()
    TOKENIZER = BgeM3Embedder().chunk_tokenizer()
    model = LmStudioJsonModel(get_settings().lmstudio_url, args.modell)
    out = OUT_DIR / re.sub(r"[^\w.-]", "-", args.modell)
    out.mkdir(parents=True, exist_ok=True)
    print(f"Modell: {args.modell}, höchstens {args.max_chars} Zeichen Text\n", flush=True)
    started = time.perf_counter()
    if args.satz in ("muster", "alle"):
        run_muster(model, args.max_chars, out)
    if args.satz in ("fatura", "alle"):
        run_fatura(model, args.max_chars, out)
    print(f"Gesamtzeit: {time.perf_counter() - started:.0f} s. Einzelheiten: {out}")


TOKENIZER = None

if __name__ == "__main__":
    main()
