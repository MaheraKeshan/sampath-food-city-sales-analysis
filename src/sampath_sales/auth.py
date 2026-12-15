"""Login support with salted password hashes (PBKDF2-HMAC-SHA256)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from pathlib import Path

from sampath_sales.data_loader import DataLoaderFactory

_ALGORITHM = "pbkdf2_sha256"
_DEFAULT_ITERATIONS = 200_000


def hash_password(
    password: str, salt: bytes | None = None, iterations: int = _DEFAULT_ITERATIONS
) -> str:
    """Return ``pbkdf2_sha256$<iterations>$<salt>$<hash>`` for storing in users.csv."""
    salt = salt if salt is not None else os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "$".join(
        [
            _ALGORITHM,
            str(iterations),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(digest).decode("ascii"),
        ]
    )


def verify_password(password: str, stored: str) -> bool:
    """Check a password against a stored hash. Malformed hashes never match."""
    try:
        algorithm, iterations, salt_b64, hash_b64 = stored.split("$")
        if algorithm != _ALGORITHM:
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def authenticate(users_file: str | Path, username: str, password: str) -> bool:
    """Return True when the username exists and the password matches."""
    loader = DataLoaderFactory().create_loader(users_file)
    for row in loader.iter_rows():
        if len(row) >= 2 and row[0] == username:
            return verify_password(password, row[1])
    return False


def has_users(users_file: str | Path) -> bool:
    """Return True when at least one user account is defined."""
    return any(True for _ in DataLoaderFactory().create_loader(users_file).iter_rows())
