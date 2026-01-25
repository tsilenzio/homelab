import json
import os
import secrets as stdlib_secrets
from base64 import b64encode
from pathlib import Path

SECRETS_FILE = Path(__file__).parent.parent / "secrets" / "homelab.json"


def _load():
    if SECRETS_FILE.exists():
        return json.loads(SECRETS_FILE.read_text())
    return {}


def _save(data):
    SECRETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SECRETS_FILE.write_text(json.dumps(data, indent=2) + "\n")


def get_or_generate(key, generator="token"):
    """Returns existing secret or generates and persists a new one.

    generator options:
      "token":  32-byte URL-safe token (general purpose passwords)
      "hex16":  16-byte hex string (Infisical ENCRYPTION_KEY)
      "base64": 32-byte base64 string (Infisical AUTH_SECRET)
    """
    data = _load()
    if key in data:
        return data[key]

    if generator == "token":
        value = stdlib_secrets.token_urlsafe(32)
    elif generator == "hex16":
        value = stdlib_secrets.token_hex(16)
    elif generator == "base64":
        value = b64encode(stdlib_secrets.token_bytes(32)).decode()
    else:
        raise ValueError(f"unknown generator: {generator}")

    data[key] = value
    _save(data)
    return value
