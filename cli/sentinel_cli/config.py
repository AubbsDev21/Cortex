import configparser
from pathlib import Path

CONFIG_DIR = Path.home() / ".sentinel"
CONFIG_FILE = CONFIG_DIR / "config"

_SECTION = "default"
_DEFAULT_BASE_URL = "http://localhost:8080"


def init_config() -> None:
    """Create ~/.sentinel/config with defaults if it does not exist."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    if CONFIG_FILE.exists():
        return
    cp = configparser.ConfigParser()
    cp.add_section(_SECTION)
    cp.set(_SECTION, "base_url", _DEFAULT_BASE_URL)
    with CONFIG_FILE.open("w") as f:
        cp.write(f)


def _load() -> configparser.ConfigParser:
    cp = configparser.ConfigParser()
    cp.read(CONFIG_FILE)
    return cp


def get_base_url() -> str | None:
    return _load().get(_SECTION, "base_url", fallback=None)


def set_base_url(url: str) -> None:
    cp = _load()
    if not cp.has_section(_SECTION):
        cp.add_section(_SECTION)
    cp.set(_SECTION, "base_url", url)
    with CONFIG_FILE.open("w") as f:
        cp.write(f)
