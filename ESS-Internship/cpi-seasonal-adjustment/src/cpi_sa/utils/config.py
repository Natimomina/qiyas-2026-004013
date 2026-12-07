"""Project paths, settings and logging.

Settings live in config/settings.toml so naming and thresholds can be changed
without editing code.
"""
from __future__ import annotations

import logging
import tomllib
from functools import lru_cache
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_RAW = PROJECT_ROOT / "data" / "raw" / "ess_bulletins"
DATA_EXTRACTED = PROJECT_ROOT / "data" / "extracted"
DATA_VALIDATED = PROJECT_ROOT / "data" / "validated"
DATA_OUTPUT = PROJECT_ROOT / "data" / "output"
DB_PATH = PROJECT_ROOT / "data" / "cpi.duckdb"
LOG_DIR = PROJECT_ROOT / "logs"
SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.toml"


@lru_cache(maxsize=1)
def load_settings() -> dict:
    with SETTINGS_PATH.open("rb") as fh:
        return tomllib.load(fh)


def get_logger(name: str) -> logging.Logger:
    """Return a logger that writes to logs/cpi_sa.log and the console."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    LOG_DIR.mkdir(exist_ok=True)
    fh = logging.FileHandler(LOG_DIR / "cpi_sa.log", encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    logger.propagate = False
    return logger
