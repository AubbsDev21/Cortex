"""
cortex_cli/token_store.py

Handles storing the JWT token securely depending on what kind of
machine the user is on.

On a desktop it uses the OS keychain so the token is encrypted and
never written to disk as plain text. On a headless machine like
Codespaces or an SSH session there is no keychain daemon running so
it falls back to ~/.cortex/config with chmod 600 which is the same
approach the AWS CLI and kubectl use.

Storage by environment:
    macOS                     Keychain via keyring
    Linux desktop (GNOME/KDE) Secret Service via keyring
    Windows PowerShell/CMD    Credential Manager via keyring
    Headless Linux/Codespaces ~/.cortex/config chmod 600

Usage:
    from cortex_cli.token_store import save_token, load_token, delete_token
"""

import os
import configparser

from pathlib import Path
from cortex_cli.core.logger import logger

KEYRING_SERVICE = "cortex-cli"
KEYRING_USERNAME = "cortex-token"

CONFIG_DIR = Path.home() / ".cortex"
CONFIG_FILE = CONFIG_DIR / "config"
_SECTION = "default"


def _keyring_available() -> bool:
    """Checks whether a real keyring backend is actually running.

    Called by save_token, load_token, and delete_token before deciding
    which storage path to take.

    Just importing keyring isn't enough to know if it works. On headless
    machines keyring installs fine but falls back to a dummy backend
    like FailKeyring or NullKeyring when no daemon is running. We check
    the actual backend name to catch that case and use the file fallback
    instead.
    """
    try:
        import keyring

        backend = keyring.get_keyring()
        backend_name = type(backend).__name__

        unsupported = {"FailKeyring", "NullKeyring", "PlaintextKeyring"}
        if backend_name in unsupported:
            logger.debug("No keyring backend available", backend=backend_name)
            return False

        logger.debug("Keyring backend available", backend=backend_name)
        return True

    except Exception:
        return False


def _keyring_save(token: str) -> bool:
    """Writes the token to the OS keychain.

    Called by save_token when _keyring_available returns True.
    Returns True if it worked, False if something went wrong so
    save_token knows to fall back to the config file.

    Args:
        token: Cortex JWT string.
    """
    try:
        import keyring
        keyring.set_password(KEYRING_SERVICE, KEYRING_USERNAME, token)
        logger.debug("Token saved to OS keychain")
        return True
    except Exception as e:
        logger.debug("Keyring save failed", error=str(e))
        return False


def _keyring_load() -> str | None:
    """Reads the token from the OS keychain.

    Called by load_token when _keyring_available returns True.
    Returns the token string or None if nothing was found.
    """
    try:
        import keyring
        token = keyring.get_password(KEYRING_SERVICE, KEYRING_USERNAME)
        if token:
            logger.debug("Token loaded from OS keychain")
        return token
    except Exception as e:
        logger.debug("Keyring load failed", error=str(e))
        return None


def _keyring_delete() -> bool:
    """Removes the token from the OS keychain.

    Called by delete_token regardless of where the token was originally
    saved so logout always does a full cleanup.
    Returns True if it worked, False if nothing was there or it failed.
    """
    try:
        import keyring
        keyring.delete_password(KEYRING_SERVICE, KEYRING_USERNAME)
        logger.debug("Token deleted from OS keychain")
        return True
    except Exception as e:
        logger.debug("Keyring delete failed", error=str(e))
        return False


def _file_save(token: str) -> None:
    """Writes the token to ~/.cortex/config with chmod 600.

    Called by save_token when no keyring backend is available.
    This is the fallback for headless Linux, Codespaces, and SSH.

    Args:
        token: Cortex JWT string.
    """
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(CONFIG_DIR, 0o700)

    cp = configparser.ConfigParser()
    cp.read(CONFIG_FILE)

    if not cp.has_section(_SECTION):
        cp.add_section(_SECTION)

    cp.set(_SECTION, "token", token)

    with CONFIG_FILE.open("w") as f:
        cp.write(f)

    os.chmod(CONFIG_FILE, 0o600)
    logger.debug("Token saved to ~/.cortex/config with chmod 600")


def _file_load() -> str | None:
    """Reads the token from ~/.cortex/config.

    Called by load_token as a fallback when keyring is unavailable
    or came back empty. Returns the token string or None if not found.
    """
    cp = configparser.ConfigParser()
    cp.read(CONFIG_FILE)
    token = cp.get(_SECTION, "token", fallback=None)
    if token:
        logger.debug("Token loaded from ~/.cortex/config")
    return token


def _file_delete() -> None:
    """Removes the token from ~/.cortex/config.

    Called by delete_token regardless of where the token was originally
    saved so logout always does a full cleanup.
    """
    cp = configparser.ConfigParser()
    cp.read(CONFIG_FILE)

    if cp.has_option(_SECTION, "token"):
        cp.remove_option(_SECTION, "token")
        with CONFIG_FILE.open("w") as f:
            cp.write(f)
        os.chmod(CONFIG_FILE, 0o600)
        logger.debug("Token deleted from ~/.cortex/config")


def save_token(token: str) -> None:
    """Saves the JWT to the most secure place available.

    Called by set_token in config.py after a successful login.

    Tries the OS keychain first. If that's not available or fails it
    writes to ~/.cortex/config with chmod 600 instead.

    Args:
        token: Cortex JWT string returned after login.
    """
    if _keyring_available() and _keyring_save(token):
        logger.debug("Token saved", location="OS keychain")
    else:
        _file_save(token)
        logger.debug("Token saved", location="~/.cortex/config (chmod 600)")


def load_token() -> str | None:
    """Gets the stored JWT so the CLI can make authenticated requests.

    Called by get_token in config.py before every authenticated command.

    Checks the OS keychain first then falls back to the config file.
    The fallback matters because someone might have saved the token on
    a machine without keyring or switched environments since login.
    Returns None if the user hasn't logged in yet.
    """
    if _keyring_available():
        token = _keyring_load()
        if token:
            return token

    return _file_load()


def delete_token() -> None:
    """Removes the JWT from everywhere it might be stored.

    Called by clear_token in config.py when the user runs cortex logout.
    Clears both the OS keychain and the config file so the token is
    fully gone regardless of where it ended up when it was saved.
    """
    _keyring_delete()
    _file_delete()
    logger.debug("Token deleted", location="all storage locations")