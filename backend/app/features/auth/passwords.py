"""Passwort als Hash (scrypt aus der Standardbibliothek)."""

import hashlib
import hmac
import secrets
import unicodedata

# Rechenaufwand: etwa 32 MB Speicher und unter 0,1 s je Versuch
COST, BLOCK_SIZE, PARALLEL = 2**15, 8, 1
MAX_MEMORY = 64 * 1024 * 1024


def _scrypt(password: str, salt: bytes, cost: int, block_size: int, parallel: int) -> bytes:
    # Handy und Mac schreiben Umlaute verschieden, darum vorher vereinheitlichen
    text = unicodedata.normalize("NFKC", password).encode()
    return hashlib.scrypt(text, salt=salt, n=cost, r=block_size, p=parallel, maxmem=MAX_MEMORY)


def hash_password(password: str) -> str:
    """Form: ``scrypt$n$r$p$salz$hash``. So bleiben alte Hashes lesbar, wenn sich der Aufwand ändert."""
    salt = secrets.token_bytes(16)
    digest = _scrypt(password, salt, COST, BLOCK_SIZE, PARALLEL)
    return f"scrypt${COST}${BLOCK_SIZE}${PARALLEL}${salt.hex()}${digest.hex()}"


def matches(password: str, stored: str) -> bool:
    _, cost, block_size, parallel, salt, digest = stored.split("$")
    actual = _scrypt(password, bytes.fromhex(salt), int(cost), int(block_size), int(parallel))
    return hmac.compare_digest(actual, bytes.fromhex(digest))
