"""Passwort setzen oder entfernen, vom Nutzer selbst im Terminal ausgeführt.

``npm run passwort`` setzt es, ``npm run passwort -- entfernen`` nimmt es weg. ``pruefen`` und ``sitzung`` nutzt
``scripts/papermind.sh``: Ist ein Passwort gesetzt, und eine Sitzung für zwei Minuten zum Auswerfen der Modelle.
"""

import argparse
import getpass
import sys
from datetime import timedelta

from app.config import get_settings
from app.db.session import create_db_engine, create_session_factory, init_db
from app.errors import AppError
from app.features.auth.service import AuthService

SCRIPT_SESSION = timedelta(minutes=2)


def _set_password(service: AuthService) -> str:
    # Ohne Anzeige und nicht als Argument, sonst stünde es im Verlauf der Shell
    password = getpass.getpass("Neues Passwort: ")
    if getpass.getpass("Noch einmal: ") != password:
        raise AppError("Die beiden Eingaben sind verschieden. Es wurde nichts geändert.")
    service.set_password(password)
    return "Passwort gesetzt. Alle Geräte müssen sich neu anmelden."


def _run(action: str, service: AuthService) -> str:
    if action == "setzen":
        return _set_password(service)
    if action == "entfernen":
        service.remove_password()
        return "Passwort entfernt. PaperMind antwortet nur noch auf diesem Rechner."
    if action == "sitzung":
        return service.open_local_session(SCRIPT_SESSION) or ""
    if not service.access(None).password_set:
        raise AppError("Es ist kein Passwort gesetzt. Setzen mit: npm run passwort")
    return "Ein Passwort ist gesetzt."


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="npm run passwort --", description="Passwort für den Zugriff im Heimnetz")
    parser.add_argument("aktion", nargs="?", default="setzen", choices=["setzen", "entfernen", "pruefen", "sitzung"])
    action = parser.parse_args(arguments).aktion
    engine = create_db_engine(get_settings().database_url)
    try:
        init_db(engine)
        sys.stdout.write(_run(action, AuthService(create_session_factory(engine))) + "\n")
    except AppError as error:
        sys.stderr.write(f"{error.detail}\n")
        return 1
    finally:
        engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
