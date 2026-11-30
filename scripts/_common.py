"""Shared helpers for the data scripts: make the API package importable from /scripts."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
EVAL = DATA / "eval"

sys.path.insert(0, str(ROOT / "api"))
for d in (RAW, PROCESSED, EVAL):
    d.mkdir(parents=True, exist_ok=True)
