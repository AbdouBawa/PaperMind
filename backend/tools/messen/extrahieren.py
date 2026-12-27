"""Extraktion für das Messskript: ein Aufruf an das lokale Modell (LM Studio, Port 1234).

Gleiche Einstellungen wie die getestete Pipeline: Temperatur 0, reasoning_effort "none",
heutiges Datum im Prompt, kein `pattern` im JSON-Schema (hängt in LM Studio).
Für Weg A und Weg B ist der Aufruf identisch, nur der Text kommt aus dem jeweiligen Leseweg.
"""

import json
import subprocess
import time
from datetime import date
from pathlib import Path

import httpx

URL = "http://localhost:1234/v1/chat/completions"
MODEL = "google/gemma-4-26b-a4b"
LMS = str(Path.home() / ".lmstudio/bin/lms")

PROMPT = """Heute ist der {heute}. Lies den folgenden Dokumenttext und gib für jedes Feld des JSON-Schemas
den Wert und ein wörtliches Zitat aus dem Text an, in dem der Wert steht.

Regeln:
- Übernimm Werte genau so, wie sie im Text stehen. Erfinde nichts, rechne nichts aus.
- Steht der Wert nicht im Text, schreibe "leer" als Wert und als Zitat.
- Das Zitat muss Zeichen für Zeichen im Text vorkommen (höchstens eine Zeile lang).
{frage}
Dokumenttext:
\"\"\"
{text}
\"\"\""""


def schema_for(keys: list[str]) -> dict:
    field = {
        "type": "object",
        "properties": {"wert": {"type": "string"}, "zitat": {"type": "string"}},
        "required": ["wert", "zitat"],
    }
    return {"type": "object", "properties": dict.fromkeys(keys, field), "required": keys}


def start_model() -> None:
    subprocess.run([LMS, "server", "start"], capture_output=True)
    subprocess.run([LMS, "load", MODEL, "--context-length", "32768", "-y"], capture_output=True, timeout=600)


def unload_model() -> None:
    subprocess.run([LMS, "unload", "--all"], capture_output=True)


def extract(text: str, keys: list[str], question: str = "") -> tuple[dict, float]:
    """Gibt {feld: {wert, zitat}} und die Sekunden zurück."""
    prompt = PROMPT.format(
        heute=date.today().isoformat(), text=text[:60000], frage=f"\nFrage: {question}\n" if question else ""
    )
    payload = {
        "model": MODEL,
        "temperature": 0,
        "reasoning_effort": "none",
        "max_tokens": 2000,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "antwort", "strict": True, "schema": schema_for(keys)},
        },
    }
    t = time.time()
    r = httpx.post(URL, json=payload, timeout=600)
    r.raise_for_status()
    content = r.json()["choices"][0]["message"].get("content") or "{}"
    return json.loads(content), time.time() - t
