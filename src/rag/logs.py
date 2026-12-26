"""One JSON object per log line, so that AWS can search and count them.

Never log a question, an answer, a title or a token. IDs, counts, times and costs are fine.
"""

import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path

trace: ContextVar[str | None] = ContextVar("trace", default=None)
"""The question being answered. Every line logged on its behalf carries it."""


class JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        line = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": record.getMessage(),
            "trace": trace.get(),
        }
        if record.exc_info and record.exc_info[0]:
            # Only the type: a message could hold document text.
            line["error"] = record.exc_info[0].__name__
        return json.dumps(line | getattr(record, "fields", {}), default=str)


def event(log: logging.Logger, name: str, level: int = logging.INFO, **fields: object) -> None:
    log.log(level, name, extra={"fields": fields})


def start_logging(file: Path | None = None) -> None:
    """On AWS the lines go to CloudWatch. On the laptop they also go to a file, for `rag stats`."""
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if file is not None:
        file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(logging.FileHandler(file))
    for handler in handlers:
        handler.setFormatter(JsonLines())
    logging.basicConfig(handlers=handlers, force=True)
    logging.getLogger("rag").setLevel(logging.INFO)
