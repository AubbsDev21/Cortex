import os
import logging
import json
import httpx
from datetime import datetime, timezone

LOG_PATH = os.path.expanduser("~/.cortex/error.log")
APP_LOG_PATH = os.path.expanduser("~/.cortex/cortex.log")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "module": record.name,
            "message": record.getMessage(),
            **getattr(record, "context", {})
        })


class _Logger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        if not self.logger.handlers:
            level = logging.DEBUG if os.getenv("LOG_LEVEL") == "DEBUG" else logging.INFO
            self.logger.setLevel(level)
            # console handler
            ch = logging.StreamHandler()
            ch.setFormatter(JsonFormatter())
            self.logger.addHandler(ch)
            # ensure the log directory exists before FileHandler tries to create the file
            os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
            # file handler, all levels written to ~/.cortex/cortex.log
            af = logging.FileHandler(APP_LOG_PATH)
            os.chmod(APP_LOG_PATH, 0o640)
            af.setLevel(logging.DEBUG)
            af.setFormatter(JsonFormatter())
            self.logger.addHandler(af)
            # file handler, errors only written to ~/.cortex/error.log
            fh = logging.FileHandler(LOG_PATH)
            os.chmod(LOG_PATH, 0o644)
            fh.setLevel(logging.ERROR)
            fh.setFormatter(JsonFormatter())
            self.logger.addHandler(fh)

    def _log(self, level, message, **context):
        record = self.logger.makeRecord(self.logger.name, level, "", 0, message, (), None)
        record.context = context
        self.logger.handle(record)

    def info(self, message, **context):    self._log(logging.INFO, message, **context)
    def error(self, message, **context):   self._log(logging.ERROR, message, **context)
    def warning(self, message, **context): self._log(logging.WARNING, message, **context)
    def debug(self, message, **context):   self._log(logging.DEBUG, message, **context)


# module level logger used by httpx hooks and main.py
logger = _Logger("cortex.cli")


def set_log_level(level: str) -> None:
    # adjusts the console handler level at runtime — called by the app callback
    mapping = {
        "debug": logging.DEBUG,
        "info": logging.INFO,
        "none": logging.CRITICAL + 1,
    }
    resolved = mapping.get(level.lower())
    if resolved is None:
        return
    logger.logger.setLevel(resolved)
    for h in logger.logger.handlers:
        if isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler):
            h.setLevel(resolved)


def _on_request(request: httpx.Request):
    # debug — logs outgoing request method and url
    logger.debug("request", method=request.method, url=str(request.url))


def _on_response(response: httpx.Response):
    # info — logs response status and url
    logger.info("response", status=response.status_code, url=str(response.url))


# shared httpx client — all commands use this instead of bare httpx.get/post
http_client = httpx.Client(
    event_hooks={
        "request": [_on_request],
        "response": [_on_response]
    }
)
