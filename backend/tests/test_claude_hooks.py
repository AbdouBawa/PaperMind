"""Die Hooks für Claude Code: Sie bekommen den Werkzeugaufruf als JSON und sperren mit Exit-Code 2."""

import json
import subprocess
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _run_hook(name: str, tool_input: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["/bin/bash", str(ROOT / "scripts/hooks" / name)],
        input=json.dumps({"tool_input": tool_input}),
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "command",
    [
        "git commit --no-verify -m x",
        "git add . && git commit -m x --no-verify",
        "git commit -n -m x",
        "git commit -nm x",
        "git commit -a -n -m x",
        "git push --no-verify",
        "git -c core.hooksPath=/dev/null commit -m x",
        "git config core.hookspath /tmp",
        "git config --unset core.hooksPath",
    ],
)
def test_ueberspringen_der_git_hooks_ist_gesperrt(command):
    result = _run_hook("befehl-pruefen.sh", {"command": command})
    assert result.returncode == 2
    assert "Gesperrt" in result.stderr


@pytest.mark.parametrize(
    "command",
    [
        "git commit -m 'Name und Nummer'",
        "git commit -am x",
        "git push -u origin m3-leitplanken",
        "git log -n 3",
        "npm run setup",
        "ls -n",
    ],
)
def test_normale_befehle_gehen_durch(command):
    assert _run_hook("befehl-pruefen.sh", {"command": command}).returncode == 0


def test_saubere_datei_geht_durch():
    assert _run_hook("datei-pruefen.sh", {"file_path": str(ROOT / "backend/app/errors.py")}).returncode == 0


def test_fehlerhafte_datei_wird_sofort_gemeldet():
    # Der Hook prüft nur Dateien des Projekts. backend/data überspringt der Ruff-Lauf, der gleichzeitig läuft.
    with tempfile.TemporaryDirectory(dir=ROOT / "backend/data") as folder:
        probe = Path(folder) / "probe.py"
        probe.write_text("import os\n", encoding="utf-8")
        result = _run_hook("datei-pruefen.sh", {"file_path": str(probe)})
    assert result.returncode == 2
    assert "F401" in result.stderr


def test_andere_dateien_werden_ignoriert():
    assert _run_hook("datei-pruefen.sh", {"file_path": str(ROOT / "README.md")}).returncode == 0
    assert _run_hook("datei-pruefen.sh", {}).returncode == 0
