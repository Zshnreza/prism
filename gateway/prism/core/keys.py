"""API-key authentication.

Prism issues *virtual keys* (``sk-prism-…``) that map to a project, an optional
per-key rate limit, and an optional monthly budget. This indirection means you
never hand real provider keys to application teams — you hand them Prism keys you
can rotate, throttle, budget, and observe independently.

For the 1.0 core, keys live in Postgres (see :mod:`prism.db`). The bootstrap
``master_key`` from settings always authenticates and is used to mint the first
virtual keys via the admin API.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass


@dataclass(frozen=True)
class Principal:
    """The authenticated caller behind a request."""

    key_id: str
    project: str
    rpm: int | None = None
    monthly_budget_usd: float | None = None
    is_master: bool = False


def generate_virtual_key() -> tuple[str, str]:
    """Return ``(plaintext_key, sha256_hash)``.

    Only the hash is ever stored; the plaintext is shown to the operator once.
    """
    plaintext = "sk-prism-" + secrets.token_urlsafe(32)
    return plaintext, hash_key(plaintext)


def hash_key(plaintext: str) -> str:
    return hashlib.sha256(plaintext.encode()).hexdigest()


class KeyManager:
    """Validates incoming keys against the master key and the key store.

    The store is any async object exposing ``get_by_hash(hash) -> Principal|None``;
    in tests this is an in-memory stub, in production it is the DB repository.
    """

    def __init__(self, *, master_key: str, store, require_client_key: bool = True):
        self._master_key = master_key
        self._store = store
        self._require = require_client_key

    async def authenticate(self, presented_key: str | None) -> Principal | None:
        if not self._require:
            return Principal(key_id="anonymous", project="default")
        if not presented_key:
            return None
        if self._master_key and secrets.compare_digest(presented_key, self._master_key):
            return Principal(key_id="master", project="admin", is_master=True)
        if self._store is None:
            return None
        return await self._store.get_by_hash(hash_key(presented_key))
