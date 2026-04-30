import logging
import json
import os
import stat
from datetime import datetime


class Logger:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(self._get_formatter())
            self.logger.addHandler(console_handler)

            # Ensure log files exist with proper permissions
            self._ensure_log_file("app.log")
            self._ensure_log_file("error.log")

            # General log file handler
            file_handler = logging.FileHandler("app.log")
            file_handler.setFormatter(self._get_formatter())
            self.logger.addHandler(file_handler)

            # Error log file handler (only ERROR level)
            error_handler = logging.FileHandler("error.log")
            error_handler.setLevel(logging.ERROR)
            error_handler.setFormatter(self._get_formatter())
            self.logger.addHandler(error_handler)

    def _ensure_log_file(self, filepath: str):
        """Ensure log file exists and has 644 permissions."""
        # Create file if it doesn't exist
        if not os.path.exists(filepath):
            open(filepath, 'a').close()
        # Set permissions to 644 (rw-r--r--)
        os.chmod(filepath, stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IROTH)

    def _get_formatter(self):
        class JsonFormatter(logging.Formatter):
            def format(self, record):
                # base log structure
                log = {
                    "timestamp": datetime.utcnow().isoformat(),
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