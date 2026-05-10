import logging
import json
import sys
from datetime import datetime, timezone


class Logger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(self._get_formatter())
            self.logger.addHandler(handler)

    def _get_formatter(self):
        class JsonFormatter(logging.Formatter):
            def format(self, record):
                # base log structure
                log = {
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "level": record.levelname,
                    "module": record.name,
                    "message": record.getMessage()
                }

                # if extra context was passed in merge it into the log
                if hasattr(record, "context"):
                    log.update(record.context)

                return json.dumps(log)
        return JsonFormatter()

    def info(self, message: str, **context):
        self._log(logging.INFO, message, context)

    def error(self, message: str, **context):
        self._log(logging.ERROR, message, context)

    def warning(self, message: str, **context):
        self._log(logging.WARNING, message, context)

    def _log(self, level, message, context):
        extra = {"context": context} if context else {}
        self.logger.log(level, message, extra=extra)