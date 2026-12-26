"""Login support with salted password hashes (PBKDF2-HMAC-SHA256)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from pathlib import Path

from sampath_sales.data_loader import DataLoaderFactory

_ALGORITHM = "pbkdf2_sha256"
DISABLED_PASSWORD_PREFIX = "disabled$"
_DEFAULT_ITERATIONS = 200_000
_MAX_ITERATIONS = 1_000_000
VALID_ROLES = {"admin", "manager", "staff"}
DEFAULT_ROLE = "staff"


def _valid_iterations(iterations: int) -> bool:
    return (
        isinstance(iterations, int)
        and not isinstance(iterations, bool)
        and 1 <= iterations <= _MAX_ITERATIONS
    )


def hash_password(
    password: str, salt: bytes | None = None, iterations: int = _DEFAULT_ITERATIONS
) -> str:
    """Return a salted PBKDF2 hash within the supported iteration policy."""
    if not _valid_iterations(iterations):
        raise ValueError(f"iterations must be between 1 and {_MAX_ITERATIONS}")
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
    """Check an active password hash; disabled accounts never authenticate."""
    if stored.startswith(DISABLED_PASSWORD_PREFIX):
        return False
    try:
        algorithm, iterations_text, salt_b64, hash_b64 = stored.split("$")
        if algorithm != _ALGORITHM:
            return False
        iterations = int(iterations_text)
        if not _valid_iterations(iterations):
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(hash_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, iterations
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def authenticate_user_rows(
    rows, username: str, password: str
) -> str | None:
    """Authenticate against streamed user records and return a least-privilege role."""
    for row in rows:
        if len(row) >= 2 and row[0] == username:
            if not verify_password(password, row[1]):
                return None
            role = row[2].strip().lower() if len(row) >= 3 else DEFAULT_ROLE
            return role if role in VALID_ROLES else DEFAULT_ROLE
    return None


def authenticate_user(
    users_file: str | Path, username: str, password: str
) -> str | None:
    """Return the authenticated user's role, or None when credentials are invalid.

    Legacy two-column rows and unrecognized role values are restricted to the
    read-only ``staff`` role instead of implicitly granting elevated access.
    """
    loader = DataLoaderFactory().create_loader(users_file)
    return authenticate_user_rows(loader.iter_rows(), username, password)


def authenticate(users_file: str | Path, username: str, password: str) -> bool:
    """Return True when the username exists and the password matches."""
    return authenticate_user(users_file, username, password) is not None


def has_users(users_file: str | Path) -> bool:
    """Return True when at least one user account is defined."""
    return any(True for _ in DataLoaderFactory().create_loader(users_file).iter_rows())
