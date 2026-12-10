"""Password hashing and JWT tokens.

- Passwords: hashed with Argon2 (pwdlib). Like Laravel's Hash::make / Hash::check.
- Tokens: a JWT is a signed note saying "this is user 7, valid until 14:30".
  Anyone can READ it, but only our SECRET_KEY can SIGN it, so it can't be forged.
"""
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings

ALGORITHM = "HS256"
password_hash = PasswordHash.recommended()        # Argon2 with sensible settings

# Used to spend the same time on "unknown email" as on "wrong password" (see api/auth.py)
DUMMY_HASH = password_hash.hash("timing-attack-dummy")


def hash_password(plain: str) -> str:
    return password_hash.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return password_hash.verify(plain, hashed)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Make a signed token. `subject` is the user id AS A STRING (JWT rule for "sub")."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_token(token: str) -> str:
    """Return the user id from a token.

    Raises jwt.InvalidTokenError if the signature is wrong, the token expired,
    or "sub" is missing. (ExpiredSignatureError is a subclass of InvalidTokenError.)
    """
    payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])  # checks "exp" too
    sub = payload.get("sub")
    if not sub:
        raise jwt.InvalidTokenError("Token has no subject")
    return sub
