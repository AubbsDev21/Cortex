import configparser
import os
from pathlib import Path
from cortex_cli.token_store import save_token, load_token, delete_token

CONFIG_DIR = Path.home() / ".cortex"
CONFIG_FILE = CONFIG_DIR / "config"

_SECTION = "default"
_DEFAULT_BASE_URL = "http://localhost:8080"


def init_config() -> None:
    """Create ~/.cortex/config with defaults if absent.

    Called by: main.py app callback on every CLI invocation.

    Example:
        >>> init_config()
        # [default]
        # base_url = http://localhost:8080
    """
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(CONFIG_DIR, 0o700)
    if CONFIG_FILE.exists():
        return
    cp = configparser.ConfigParser()
    cp.add_section(_SECTION)
    cp.set(_SECTION, "base_url", _DEFAULT_BASE_URL)
    with CONFIG_FILE.open("w") as f:
        cp.write(f)
    os.chmod(CONFIG_FILE, 0o600)


def _load() -> configparser.ConfigParser:
    """Read ~/.cortex/config. Returns empty parser if file is absent.

    Called by: every get_* / set_* function in this module.

    Returns:
        configparser.ConfigParser

    Example:
        >>> _load().get("default", "base_url", fallback=None)
        'http://localhost:8080'
    """
    cp = configparser.ConfigParser()
    cp.read(CONFIG_FILE)
    return cp


def get_base_url() -> str | None:
    """Return the stored API base URL.

    Called by: main.py _get_base_url() (used by every command).

    Returns:
        str | None — None if key is missing.

    Example:
        >>> get_base_url()
        'http://localhost:8080'
    """
    return _load().get(_SECTION, "base_url", fallback=None)


def set_base_url(url: str) -> None:
    """Save a new API base URL to config.

    Called by: main.py configure command.

    Args:
        url (str): e.g. "https://api.example.com"

    Example:
        >>> set_base_url("https://api.example.com")
    """
    cp = _load()
    if not cp.has_section(_SECTION):
        cp.add_section(_SECTION)
    cp.set(_SECTION, "base_url", url)
    with CONFIG_FILE.open("w") as f:
        cp.write(f)
    os.chmod(CONFIG_FILE, 0o600)


def get_token() -> str | None:
    """Return the stored auth token.

    Called by: main.py whoami command and any authenticated command
    that needs to send the token in the Authorization header.

    Delegates to load_token in token_store.py which checks the OS
    keychain first then falls back to ~/.cortex/config.

    Returns:
        str | None — None if the user hasn't logged in yet.

    Example:
        >>> get_token()
        'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...'
    """
    return load_token()


def set_token(token: str) -> None:
    """Save the auth token securely after a successful login.

    Called by: main.py login command after browser_login or
    device_login returns a token.

    Delegates to save_token in token_store.py which uses OS keychain
    on macOS, Linux desktop, and Windows, and falls back to
    ~/.cortex/config with chmod 600 on headless Linux, Codespaces,
    and SSH sessions.

    Args:
        token (str): JWT returned from the backend after login.

    Example:
        >>> set_token("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...")
    """
    save_token(token)


def clear_token() -> None:
    """Delete the stored auth token on logout.

    Called by: main.py logout command.

    Delegates to delete_token in token_store.py which clears both
    the OS keychain and ~/.cortex/config so the token is fully gone
    regardless of where it was originally saved.

    Example:
        >>> clear_token()
    """
    delete_token()