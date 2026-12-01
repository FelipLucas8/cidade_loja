"""Senha e sessão sem dependências extras: scrypt (da biblioteca padrão) e token assinado (itsdangerous)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

_N, _R, _P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_b64, dk_b64 = stored.split("$")
        if scheme != "scrypt":
            return False
        salt, expected = base64.b64decode(salt_b64), base64.b64decode(dk_b64)
        dk = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=len(expected))
        return hmac.compare_digest(dk, expected)
    except Exception:
        return False


class SessionSigner:
    def __init__(self, secret: str, max_age_seconds: int):
        self._s = URLSafeTimedSerializer(secret, salt="dever-session")
        self.max_age = max_age_seconds

    def make(self, user_id: int) -> str:
        return self._s.dumps({"u": user_id})

    def read(self, token: str) -> int | None:
        try:
            return int(self._s.loads(token, max_age=self.max_age)["u"])
        except (BadSignature, SignatureExpired, KeyError, ValueError, TypeError):
            return None


def new_token(nbytes: int = 12) -> str:
    return secrets.token_urlsafe(nbytes)
