"""Logging configuration for vo2viz."""

import logging
import os
import sys
from typing import Optional


def setup_logging(level: Optional[str] = None) -> None:
    """Configure logging for vo2viz.

    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR). Uses VO2VIZ_LOG_LEVEL env var if not specified.
    """
    if level is None:
        level = os.environ.get("VO2VIZ_LOG_LEVEL", "INFO")

    # Parse level string
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # Configure root logger for vo2viz
    logger = logging.getLogger("vo2viz")
    logger.setLevel(numeric_level)

    # Avoid duplicate handlers
    if logger.handlers:
        return

    # Console handler
    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(numeric_level)

    # Format
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)

    # Quiet down noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("googleapiclient").setLevel(logging.WARNING)
    logging.getLogger("whisper").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    """Get a logger for a vo2viz module.

    Args:
        name: Module name (will be prefixed with 'vo2viz.')

    Returns:
        Configured logger instance
    """
    if not name.startswith("vo2viz"):
        name = f"vo2viz.{name}"
    return logging.getLogger(name)
