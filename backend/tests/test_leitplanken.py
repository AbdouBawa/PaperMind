"""Hält die Prüfregeln selbst fest.

Ohne diesen Test ließe sich eine Prüfung „bestehen“, indem man sie lockert. Wer hier etwas ändert, ändert die
Regeln des Projekts: Das entscheidet der Mensch, nicht die KI. Die Ausnahmen dürfen nur weniger werden.
"""

import json
import os
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYPROJECT = tomllib.loads((ROOT / "backend/pyproject.toml").read_text(encoding="utf-8"))
RUFF = PYPROJECT["tool"]["ruff"]["lint"]

RUFF_RULES = set(
    """E W F I N UP B BLE A C4 SIM RET PIE PERF C90 PLR0912 PLR0915 S T20 DTZ ASYNC FAST PGH RUF100 TID PLC0415
    ERA PT""".split()
)
RUFF_IGNORED = {"DTZ011", "SIM905"}
RUFF_FILE_EXCEPTIONS = {
    "app/features/search/{chunking,embedding,reranking}.py": {"PLC0415"},
    "app/features/reading/reader.py": {"PLC0415", "S603"},
    "app/db/repositories/chunks.py": {"S608"},
    "tests/**": {"S101", "S105", "S106", "PLC0415", "PT018"},
    "tests/test_claude_hooks.py": {"S603"},
    "tools/**": set("T20 S PLC0415 E402 C90 PLR0912 PLR0915 PERF401 DTZ E501 B023".split()),
}

OXLINT_LIMITS = {"max-lines": 250, "max-lines-per-function": 80, "complexity": 12, "max-depth": 3}
OXLINT_ERRORS = """react/rules-of-hooks react/exhaustive-deps react/forbid-elements typescript/no-explicit-any
    typescript/no-non-null-assertion typescript/ban-ts-comment typescript/no-floating-promises
    typescript/no-misused-promises typescript/no-unnecessary-condition typescript/no-unsafe-assignment
    typescript/no-unsafe-member-access typescript/no-unsafe-call typescript/no-unsafe-return
    typescript/no-unsafe-argument typescript/switch-exhaustiveness-check import/no-cycle no-restricted-globals
    no-console eqeqeq""".split()
OXLINT_OFF = {
    "react/react-in-jsx-scope",
    "jsx-a11y/prefer-tag-over-role",
    "react/iframe-missing-sandbox",
    "typescript/consistent-return",
}
SIZE = {"max-lines", "max-lines-per-function", "complexity"}
OXLINT_FILE_EXCEPTIONS = {
    "src/lib/apiClient.ts": {"no-restricted-globals", "typescript/no-unsafe-type-assertion"},
    "src/features/uploads/api.ts": {"typescript/no-unsafe-type-assertion"},
    "**/*.test.{ts,tsx}": {"max-lines", "max-lines-per-function", "typescript/no-non-null-assertion"},
    "src/test/**": {"typescript/no-unnecessary-condition", "typescript/unbound-method"},
    "*.config.ts": {"import/no-default-export"},
    # Altlasten: Dateien von vor den Regeln. Zeile löschen, sobald die Datei aufgeräumt ist.
    "src/components/ui/DatePicker.tsx": {"max-lines-per-function", "typescript/no-unsafe-type-assertion"},
    "src/components/ui/TypeSelect.tsx": {
        "max-lines-per-function",
        "react/set-state-in-effect",
        "jsx-a11y/role-supports-aria-props",
        "jsx-a11y/no-noninteractive-element-to-interactive-role",
        "typescript/no-unsafe-type-assertion",
    },
    "src/features/uploads/components/UploadRow.tsx": {"max-lines-per-function", "complexity"},
    "src/features/review/components/ReviewFieldRow.tsx": {
        "max-lines-per-function",
        "complexity",
        "jsx-a11y/no-noninteractive-tabindex",
        "jsx-a11y/no-noninteractive-element-interactions",
    },
    "src/features/tasks/components/tasks.tsx": {"complexity"},
    "src/features/chat/components/ModelPicker.tsx": {"max-lines-per-function", "complexity"},
    "src/features/documents/components/DocumentView.tsx": {"max-lines-per-function"},
    "src/features/documents/DocumentsPage.tsx": SIZE,
    "src/features/review/components/ReviewQueue.tsx": {"max-lines-per-function"},
    "src/features/uploads/UploadPage.tsx": {"max-lines-per-function", "complexity"},
}

# Zusammengesetzt, damit diese Datei sich nicht selbst meldet
SUPPRESSIONS = re.compile(
    "|".join(["eslint" + "-disable", "oxlint" + "-disable", "@ts" + "-(ignore|expect-error|nocheck)"])
    + "|#"
    + r"\s*(ruff:\s*)?noqa|#"
    + r"\s*type:\s*ignore|#"
    + r"\s*mypy:|prettier"
    + r"-ignore|#"
    + r"\s*fmt:\s*(off|skip)"
)


def _oxlint() -> dict:
    text = (ROOT / "frontend/.oxlintrc.json").read_text(encoding="utf-8")
    return json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))


def _level(rule: object) -> object:
    return rule[0] if isinstance(rule, list) else rule


def _switched_off(rules: dict) -> set[str]:
    return {name for name, rule in rules.items() if _level(rule) != "error"}


def test_ruff_regeln_sind_nicht_gelockert():
    assert set(RUFF["select"]) >= RUFF_RULES
    assert set(RUFF["ignore"]) <= RUFF_IGNORED
    assert RUFF["mccabe"]["max-complexity"] <= 10
    assert RUFF["pylint"]["max-branches"] <= 12
    assert RUFF["pylint"]["max-statements"] <= 50
    assert PYPROJECT["tool"]["ruff"]["line-length"] <= 120
    assert PYPROJECT["tool"]["ruff"]["extend-exclude"] == ["data"]
    assert not {"extend-ignore", "extend-per-file-ignores", "exclude"} & (
        RUFF.keys() | PYPROJECT["tool"]["ruff"].keys()
    )
    for files, rules in RUFF["per-file-ignores"].items():
        assert set(rules) <= RUFF_FILE_EXCEPTIONS.get(files, set()), f"Neue Ausnahme für {files}"


def test_mypy_bleibt_streng():
    mypy = PYPROJECT["tool"]["mypy"]
    assert mypy["strict"] is True
    assert mypy["files"] == ["app"]
    assert set(mypy) == {"python_version", "files", "strict", "plugins", "overrides"}
    modules = [module for entry in mypy["overrides"] for module in entry["module"]]
    assert set(modules) <= {"docling.*", "docling_core.*", "pypdfium2.*"}


def test_schichten_des_backends_sind_festgelegt():
    contracts = PYPROJECT["tool"]["importlinter"]["contracts"]
    assert [contract["type"] for contract in contracts[:2]] == ["layers", "layers"]
    assert contracts[1]["exhaustive"] is True
    protected = {name for contract in contracts for name in contract.get("protected_modules", [])}
    assert protected >= {"fastapi", "starlette", "app.features.*.routes", "app.features.*.schemas", "app.web"}
    assert any("httpx" in contract.get("forbidden_modules", []) for contract in contracts)
    exceptions = {"ignore_imports", "ignored_imports", "exhaustive_ignores"}
    assert not any(exceptions & contract.keys() for contract in contracts)


def test_oxlint_regeln_sind_nicht_gelockert():
    config = _oxlint()
    rules = config["rules"]
    assert config["categories"] == {"correctness": "error", "suspicious": "error"}
    assert set(config["ignorePatterns"]) == {"dist/**", "node_modules/**"}
    assert [name for name in OXLINT_ERRORS if _level(rules.get(name)) != "error"] == []
    assert _switched_off(rules) <= OXLINT_OFF
    for name, limit in OXLINT_LIMITS.items():
        level, option = rules[name]
        assert level == "error"
        assert (option["max"] if isinstance(option, dict) else option) <= limit, f"Grenze für {name} angehoben"


def test_ausnahmen_im_frontend_werden_nur_weniger():
    for entry in _oxlint()["overrides"]:
        for files in entry["files"]:
            allowed = OXLINT_FILE_EXCEPTIONS.get(files, set())
            # Eine Ausnahme schaltet ab. Eigene, höhere Grenzen je Datei sind genauso eine Lockerung.
            loosened = _switched_off(entry["rules"]) | (entry["rules"].keys() & OXLINT_LIMITS.keys())
            assert loosened <= allowed, f"Neue Ausnahme für {files}: {loosened - allowed}"
            if "*" not in files:
                assert (ROOT / "frontend" / files).exists(), f"{files} gibt es nicht mehr, Ausnahme löschen"


def test_jedes_thema_der_oberflaeche_hat_eine_grenze():
    """Ein Block ohne Verbot fremder Themen, der Seiten oder relativer Wege wäre eine offene Tür."""
    groups = {
        files: set(entry["rules"]["no-restricted-imports"][1]["patterns"][0]["group"])
        for entry in _oxlint()["overrides"]
        if "no-restricted-imports" in entry["rules"]
        for files in entry["files"]
    }
    themen = {f"src/features/{path.name}/**" for path in (ROOT / "frontend/src/features").iterdir() if path.is_dir()}
    assert themen | {"src/features/**", "src/components/**", "src/hooks/**", "src/lib/**"} <= groups.keys()
    for files, group in groups.items():
        assert group >= {"@/features/**", "@/app/**", "../**"}, files


def test_typescript_bleibt_streng():
    options = json.loads((ROOT / "frontend/tsconfig.json").read_text(encoding="utf-8"))["compilerOptions"]
    for name in ("strict", "noUnusedLocals", "noUnusedParameters", "noImplicitReturns", "noFallthroughCasesInSwitch"):
        assert options[name] is True, name


def test_keine_regel_wird_im_code_abgeschaltet():
    folders = ["backend/app", "backend/tests", "backend/tools", "frontend/src"]
    files = [path for folder in folders for path in (ROOT / folder).rglob("*") if path.suffix in {".py", ".ts", ".tsx"}]
    assert len(files) > 100
    found = [
        f"{path.relative_to(ROOT)}:{number}"
        for path in files
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if SUPPRESSIONS.search(line)
    ]
    assert found == [], "Ursache beheben statt Regel abschalten"


def test_alle_stationen_nutzen_dieselbe_pruefung():
    """Claude-Hooks, Git-Hooks und GitHub: Fehlt eine Station, fällt es hier auf."""
    check = (ROOT / "scripts/check.sh").read_text(encoding="utf-8")
    for tool in ("oxlint", "prettier", "tsc", "ruff", "mypy", "lint-imports", "vitest", "vite", "pytest"):
        assert f'/{tool}"' in check, tool
    for name in (".githooks/pre-commit", ".githooks/pre-push"):
        hook = ROOT / name
        assert os.access(hook, os.X_OK), f"{name} ist nicht ausführbar"
        assert "scripts/check.sh" in hook.read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/pruefung.yml").read_text(encoding="utf-8")
    assert "run: bash scripts/check.sh\n" in workflow
    assert "continue-on-error" not in workflow
    settings = json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8"))
    assert "datei-pruefen.sh" in json.dumps(settings["hooks"]["PostToolUse"])
    assert "befehl-pruefen.sh" in json.dumps(settings["hooks"]["PreToolUse"])
