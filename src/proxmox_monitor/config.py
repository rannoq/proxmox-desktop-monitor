"""Application settings and secure Windows credential storage."""
from __future__ import annotations

import keyring
from PySide6.QtCore import QSettings

SERVICE_NAME = "ProxmoxDesktopMonitor"


def settings():
    return QSettings(SERVICE_NAME, SERVICE_NAME)


def credential_key(url: str, token_id: str) -> str:
    return f"{url.strip().rstrip('/')}|{token_id.strip()}"


def load_token(url: str, token_id: str) -> str:
    """Read the secret from the OS credential vault, never QSettings."""
    if not url or not token_id:
        return ""
    return keyring.get_password(SERVICE_NAME, credential_key(url, token_id)) or ""


def save_token(url: str, token_id: str, secret: str) -> None:
    if secret:
        keyring.set_password(SERVICE_NAME, credential_key(url, token_id), secret)


def delete_token(url: str, token_id: str) -> None:
    if not url or not token_id:
        return
    try:
        keyring.delete_password(SERVICE_NAME, credential_key(url, token_id))
    except keyring.errors.PasswordDeleteError:
        pass
