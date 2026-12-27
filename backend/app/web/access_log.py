"""Hält Schlüssel aus dem Zugriffslog von uvicorn: Wer den Abo-Link des Kalenders kennt, sieht alle Termine (W02)."""

import logging
import re

SECRET_PATH = re.compile(r"(/calendar/feed/)[^/?\s]+(\.ics)")


class HideSecrets(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(
                SECRET_PATH.sub(r"\1…\2", value) if isinstance(value, str) else value for value in record.args
            )
        return True


def hide_secrets_in_access_log() -> None:
    access = logging.getLogger("uvicorn.access")
    if not any(isinstance(known, HideSecrets) for known in access.filters):
        access.addFilter(HideSecrets())
