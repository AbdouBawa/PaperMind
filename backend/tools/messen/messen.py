"""Messskript: vergleicht Lesewege auf den Testdaten und gibt eine Tabelle aus.

Aufruf (vom Projektordner aus), Pilot mit je 5 Dokumenten:
  backend/.venv/bin/python -m backend.tools.messen.messen --weg A --n 5

Satz 1 realdoc : Fragen mit Soll-Antwort (gold_dict), Felder richtig / erfunden / unsicher
Satz 2 fatura  : Rechnungsfelder (Käufer, Verkäufer, Datum, Summe)
Satz 3 real5   : nur der Leseschritt, Textähnlichkeit zur Musterlösung (kein Modell nötig)
"""

import argparse
import json
import random
import unicodedata
from pathlib import Path

from . import extrahieren, lesen, pruefen

TESTS = Path(__file__).resolve().parents[2] / "data" / "testsets"
RESULT = Path(__file__).resolve().parents[2] / "data" / "messung"
SEED = 42

FATURA_FIELDS = {"BUYER": "buyer", "SELLER_NAME": "seller_name", "DATE": "date", "TOTAL": "total"}


def reference_text(satz: str, name: str, weg: str) -> str:
    """Referenz für die Prüfung auf erfundene Werte: OCR von Weg A plus Textschicht."""
    return lesen.load_text(satz, name, "A") + "\n" + lesen.load_text(satz, name, "schicht")


def pilot_realdoc(n: int) -> list[dict]:
    qa = json.loads((TESTS / "realdoc-bench/subset_qa.json").read_text())
    docs = sorted({q["source_file"] for q in qa["fragen"]})
    chosen = random.Random(SEED).sample(docs, min(n, len(docs)))
    return [
        {
            "name": d,
            "path": TESTS / f"realdoc-bench/docs/{d}.pdf",
            "fragen": [q for q in qa["fragen"] if q["source_file"] == d],
        }
        for d in chosen
    ]


def pilot_fatura(n: int) -> list[dict]:
    images = sorted((TESTS / "fatura/images").glob("*.jpg"))
    chosen = random.Random(SEED).sample(images, min(n, len(images)))
    return [
        {"name": p.stem, "path": p, "gold": json.loads((TESTS / f"fatura/annotations/{p.stem}.json").read_text())}
        for p in chosen
    ]


def pilot_real5(n: int) -> list[dict]:
    gold = json.loads((TESTS / "real5-omnidocbench/subset_loesungen_omnidocbench.json").read_text())
    by_name = {unicodedata.normalize("NFC", g["page_info"]["image_path"]): g for g in gold}
    files = {unicodedata.normalize("NFC", p.name): p for p in sorted((TESTS / "real5-omnidocbench/Skew").glob("*.png"))}
    names = sorted(set(by_name) & set(files))
    chosen = random.Random(SEED).sample(names, min(n, len(names)))
    return [{"name": Path(c).stem, "path": files[c], "gold": by_name[c]} for c in chosen]


def run(weg: str, n: int, sets: list[str]) -> dict:
    reader = lesen.Reader()
    jobs = {"realdoc": pilot_realdoc(n), "fatura": pilot_fatura(n), "real5": pilot_real5(n)}
    jobs = {k: v for k, v in jobs.items() if k in sets}
    reader.warm_up(next(iter(jobs.values()))[0]["path"])
    results: dict = {}
    for satz, items in jobs.items():
        for it in items:
            info = reader.read(satz, it["path"])
            if weg == "B":
                info = {**info, **reader.read_b(satz, it["path"])}
            it["info"] = info
    needs_model = [s for s in jobs if s != "real5"]
    if needs_model:
        extrahieren.start_model()
    try:
        for satz in needs_model:
            results[satz] = score_extraction(satz, jobs[satz], weg)
    finally:
        if needs_model:
            extrahieren.unload_model()
    if "real5" in jobs:
        results["real5"] = score_real5(jobs["real5"], weg)
    return results


def score_extraction(satz: str, items: list[dict], weg: str) -> dict:
    counts = {"richtig": 0, "leer": 0, "falsch": 0, "unsicher": 0, "erfunden": 0}
    flagged = 0
    missing_b = 0
    total = 0
    seconds = 0.0
    for it in items:
        ref = reference_text(satz, it["name"], weg)
        text = lesen.load_text(satz, it["name"], weg)
        seconds += it["info"][f"sekunden_{weg}"]
        missing_b += len(pruefen.values_missing_in_reference(text, ref)) if weg == "B" else 0
        if satz == "realdoc":
            for q in it["fragen"]:
                gold = {k: str(v) for k, v in q["gold_dict"].items()}
                got, sec = extrahieren.extract(text, list(gold), q["question"])
                seconds += sec
                for key, gv in gold.items():
                    total += score_one(counts, got.get(key, {}), gv, ref, pruefen.values_match)
                    flagged += flag_one(got.get(key, {}), ref)
        else:
            gold = {FATURA_FIELDS[k]: it["gold"][k]["text"] for k in FATURA_FIELDS if it["gold"].get(k, {}).get("text")}
            got, sec = extrahieren.extract(text, list(gold))
            seconds += sec
            for key, gv in gold.items():
                total += score_one(counts, got.get(key, {}), gv, ref, pruefen.contains_match)
                flagged += flag_one(got.get(key, {}), ref)
    return {
        "dokumente": len(items),
        "felder": total,
        **counts,
        "markiert_unsicher": flagged,
        "werte_nicht_in_A": missing_b,
        "sekunden_je_dok": round(seconds / max(len(items), 1), 1),
    }


def score_one(counts: dict, got: dict, gold: str, ref: str, match) -> int:
    value, quote = str(got.get("wert", "leer")), str(got.get("zitat", "leer"))
    counts[pruefen.classify_field(value, quote, gold, ref, match=match)] += 1
    return 1


def flag_one(got: dict, ref: str) -> int:
    return int(pruefen.flagged_uncertain(str(got.get("wert", "leer")), str(got.get("zitat", "leer")), ref))


def score_real5(items: list[dict], weg: str = "A") -> dict:
    sims, seconds = [], 0.0
    for it in items:
        gold_text = " ".join(
            d.get("text", "")
            for d in sorted(it["gold"]["layout_dets"], key=lambda d: d.get("order") or 0)
            if d.get("text")
        )
        sims.append(pruefen.text_similarity(lesen.load_text("real5", it["name"], weg), gold_text))
        seconds += it["info"][f"sekunden_{weg}"]
    return {
        "dokumente": len(items),
        "aehnlichkeit": round(sum(sims) / len(sims), 3),
        "sekunden_je_dok": round(seconds / len(items), 1),
    }


def print_table(weg: str, results: dict) -> None:
    print(f"\nWeg {weg} (Pilot)\n")
    for satz, r in results.items():
        if "aehnlichkeit" in r:
            print(
                f"{satz:8} {r['dokumente']} Dok.  Textähnlichkeit {r['aehnlichkeit']:.2f}  {r['sekunden_je_dok']} s/Dok"
            )
        else:
            f = r["felder"]
            print(
                f"{satz:8} {r['dokumente']} Dok.  Felder richtig {r['richtig']}/{f}  erfunden {r['erfunden']}  leer {r['leer']}  "
                f"falsch (Text vorhanden) {r['falsch']}  unsicher {r['unsicher']}  "
                f"in „Prüfen“ {r['markiert_unsicher']}/{f}  {r['sekunden_je_dok']} s/Dok"
            )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weg", default="A")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--satz", nargs="*", default=["realdoc", "fatura", "real5"])
    a = ap.parse_args()
    results = run(a.weg, a.n, a.satz)
    RESULT.mkdir(parents=True, exist_ok=True)
    (RESULT / f"ergebnis_{a.weg}.json").write_text(json.dumps(results, indent=1, ensure_ascii=False))
    print_table(a.weg, results)


if __name__ == "__main__":
    main()
