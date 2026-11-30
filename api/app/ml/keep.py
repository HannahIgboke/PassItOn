"""Loads the trained 'stays on next year's list' model saved by notebooks/01_passiton_models.ipynb."""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

from .features import FEATURES, BookRecord, featurise

log = logging.getLogger(__name__)
MODEL_DIR = Path(__file__).resolve().parents[2] / "models"
MODEL_FILE = MODEL_DIR / "keep_model.joblib"
CARD_FILE = MODEL_DIR / "keep_model.json"


@lru_cache(maxsize=1)
def load():
    """(pipeline, model card) or (None, None) when no trained model is present."""
    if not MODEL_FILE.exists():
        return None, None
    try:
        import joblib
        import pandas  # noqa: F401  (the pipeline expects a DataFrame)
        return joblib.load(MODEL_FILE), json.loads(CARD_FILE.read_text()) if CARD_FILE.exists() else {}
    except Exception:
        log.exception("Could not load %s; falling back to the frequency model", MODEL_FILE)
        return None, None


def predict(records: list[BookRecord]) -> list[float] | None:
    model, _ = load()
    if model is None or not records:
        return None
    import pandas as pd
    X = pd.DataFrame(featurise(records))[FEATURES]
    return [float(p) for p in model.predict_proba(X)[:, 1]]


def card() -> dict | None:
    return load()[1]


# ---------------------------------------------------------------------------
# Why: per-book explanations. For each book, each feature is set back to a typical value (the batch median, or the
# most common subject group) and the change in the predicted chance is measured. The two biggest changes are the
# main reasons for that book's score (a simple, model-agnostic attribution).
# ---------------------------------------------------------------------------
BINARY = {
    "is_series": ("Part of a numbered series (Book 1, 2, 3)", "Not part of a numbered series"),
    "has_year": ("Edition year given on the list", "No edition year on the list"),
    "is_major_publisher": ("From a major publisher", "From a smaller publisher"),
    "has_publisher": ("Publisher named on the list", "No publisher named on the list"),
    "is_core": ("A core subject", "Not a core subject"),
    "curriculum_changed": ("Subject changed in the new national curriculum", "Subject not changed by the new curriculum"),
    "is_language": ("A language book", "Not a language book"),
    "is_religion": ("A religious studies book", "Not a religious studies book"),
    "is_literature": ("A literature text", "Not a literature text"),
    "is_senior": ("A senior-class book", "A junior-class book"),
    "says_new_edition": ("Marked as a new or revised edition", "Not marked as a new edition"),
    "is_workbook": ("A workbook", "Not a workbook"),
}


def describe(f: str, value, rec: BookRecord) -> str:
    """Plain words for this book's value of feature f."""
    if f in BINARY:
        return BINARY[f][0 if int(value) else 1]
    v = value
    if f == "edition_age":
        return f"Edition is {int(v)} years old" if int(v) else "Edition year not given"
    if f == "class_no":
        return f"A {rec.class_level[:-1]} {rec.class_level[-1]} book"
    if f == "books_in_slot":
        return "The only book listed for this subject" if int(v) <= 1 else f"{int(v)} books listed for this subject"
    if f == "title_words":
        return "A long, specific title" if int(v) >= 8 else "A short, general title"
    if f == "family_group":
        return f"Subject group: {str(v).replace('_', ' ')}"
    return f


def explain(records: list[BookRecord], top: int = 2) -> list[list[dict]] | None:
    """For each book: up to `top` reasons [{"text", "effect"}], effect = change in chance (+0.12 = 12 points up)."""
    model, _ = load()
    if model is None or not records:
        return None
    import pandas as pd
    X = pd.DataFrame(featurise(records))[FEATURES]
    base = model.predict_proba(X)[:, 1]
    deltas = {}
    for f in FEATURES:
        typical = X[f].median() if pd.api.types.is_numeric_dtype(X[f]) else X[f].mode().iloc[0]
        Xt = X.copy()
        Xt[f] = typical
        deltas[f] = base - model.predict_proba(Xt)[:, 1]      # >0: this book's value raises its chance
    out = []
    for i in range(len(records)):
        ranked = sorted(FEATURES, key=lambda f: -abs(deltas[f][i]))
        reasons = []
        for f in ranked[:top]:
            d = float(deltas[f][i])
            if abs(d) < 0.03:
                continue
            reasons.append({"text": describe(f, X.iloc[i][f], records[i]), "effect": round(d, 2), "feature": f})
        out.append(reasons)
    return out
