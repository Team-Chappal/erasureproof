"""A JSON-lines log handler for the live shop (store S2)."""

import json
import logging
import os
from datetime import UTC, datetime


class JsonLinesHandler(logging.Handler):
    def __init__(self, filename: str) -> None:
        super().__init__()
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        self.filename = filename

    def emit(self, record: logging.LogRecord) -> None:
        try:
            line = json.dumps(
                {
                    "ts": datetime.fromtimestamp(record.created, UTC).isoformat(),
                    "level": record.levelname,
                    "logger": record.name,
                    "module": record.module,
                    "func": record.funcName,
                    "message": record.getMessage(),
                },
                ensure_ascii=False,
            )
            with open(self.filename, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception:  # a log handler must never break the request
            self.handleError(record)
