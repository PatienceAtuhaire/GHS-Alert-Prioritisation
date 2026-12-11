"""Password safety: passwords are never stored, only a salted one-way hash.

We use PBKDF2-HMAC-SHA256 from Python's standard library (no extra package needed). A stored value looks like
`pbkdf2_sha256$<iterations>$<salt>$<hash>`, so the settings travel with the hash and can be raised later.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets

ITERATIONS = 240_000          # slows down guessing; raise over time as computers get faster
MIN_LENGTH = 10


def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    """Return a salted hash for `password`. Raises ValueError if the password is too short."""
    if len(password) < MIN_LENGTH:
        raise ValueError(f"Password must be at least {MIN_LENGTH} characters long")
    # a random salt makes two identical passwords produce different hashes
    salt = secrets.token_hex(16)
    # PBKDF2 repeats the hashing many times to slow down guessing
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations).hex()
    return f"pbkdf2_sha256${iterations}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    """True if `password` matches the stored hash. Never raises for a malformed stored value."""
    try:
        # a stored value has four parts separated by $
        scheme, iterations, salt, digest = stored.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        # hash the typed password the same way and compare the results
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations)).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(candidate, digest)      # constant-time compare, so timing reveals nothing
