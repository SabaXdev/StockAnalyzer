"""Logging setup. Secrets must never be passed to the logger."""

import logging
from logging.config import dictConfig

from app.config import LogLevel

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def configure_logging(level: LogLevel) -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {"standard": {"format": _LOG_FORMAT}},
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                    "stream": "ext://sys.stdout",
                }
            },
            "root": {"level": level.value, "handlers": ["console"]},
            "loggers": {
                "uvicorn": {"level": level.value, "handlers": ["console"], "propagate": False},
                "uvicorn.access": {"level": level.value, "handlers": ["console"], "propagate": False},
            },
        }
    )


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
