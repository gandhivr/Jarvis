"""Local security: API key validation and secret encryption."""

import base64
import hashlib
import os
import secrets

from cryptography.fernet import Fernet

from jarvis.core.config import get_settings

logger_name = "jarvis.core.security"


def generate_api_key() -> str:
    return secrets.token_urlsafe(32)


def hash_api_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _derive_fernet_key() -> bytes:
    """Machine-local key derivation for settings vault."""
    machine_id = os.environ.get("COMPUTERNAME", "jarvis") + os.environ.get("USERNAME", "user")
    digest = hashlib.sha256(machine_id.encode()).digest()
    return base64.urlsafe_b64encode(digest)


def get_fernet() -> Fernet:
    return Fernet(_derive_fernet_key())


def encrypt_secret(value: str) -> bytes:
    return get_fernet().encrypt(value.encode())


def decrypt_secret(token: bytes) -> str:
    return get_fernet().decrypt(token).decode()


def get_api_key_path():
    settings = get_settings()
    return settings.data_dir / ".api_key"


def ensure_api_key() -> str:
    """Return the stable local API key (env > file > generate once)."""
    settings = get_settings()
    if settings.api_key:
        return settings.api_key.strip()

    key_file = get_api_key_path()
    settings.data_dir.mkdir(parents=True, exist_ok=True)

    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored

    key = generate_api_key()
    key_file.write_text(key, encoding="utf-8")
    return key
