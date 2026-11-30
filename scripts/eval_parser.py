"""Measure how accurately the book-list reader extracts books from photos.

Needs GEMINI_API_KEY (photos are read with Gemini vision) and the test set from make_eval_set.py.

Metrics, per image quality (clean / phone / poor):
- Title precision / recall / F1: a predicted title counts as correct if it fuzzy-matches (>= 90) a true title
  that hasn't been matched yet (one-to-one).
- Field accuracy on matched books: authors, publisher, class (same class levels after normalisation), year.

Run:  python scripts/eval_parser.py [--limit 20]
Out:  data/eval/report.json (+ printed table). Put these numbers in the deck and README.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict

from rapidfuzz import fuzz

from _common import EVAL

from app.normalize import normalize_party, normalize_title, parse_class_levels  # noqa: E402
from app.services.parser import parse_upload  # noqa: E402


def score(truth: list[dict], pred: list[dict]) -> dict:
    used: set[int] = set()
    pairs = []
    for p in pred:
        best, best_j = 0.0, None
        for j, t in enumerate(truth):
            if j in used:
                continue
            s = fuzz.token_sort_ratio(normalize_title(p["title"]), normalize_title(t["title"]))
            if s > best:
                best, best_j = s, j
        if best_j is not None and best >= 90:
            used.add(best_j)
            pairs.append((p, truth[best_j]))
    tp = len(pairs)
    prec = tp / len(pred) if pred else 0.0
    rec = tp / len(truth) if truth else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0

    def acc(fn) -> float | None:
        vals = [fn(p, t) for p, t in pairs]
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None

    return {
        "precision": prec, "recall": rec, "f1": f1, "n_true": len(truth), "n_pred": len(pred),
        "authors_acc": acc(lambda p, t: None if not t.get("authors") else
                           fuzz.token_set_ratio(normalize_party(p.get("authors")), normalize_party(t["authors"])) >= 80),
        "publisher_acc": acc(lambda p, t: None if not t.get("publisher") else
                             fuzz.token_set_ratio(normalize_party(p.get("publisher")), normalize_party(t["publisher"])) >= 80),
        "class_acc": acc(lambda p, t: None if not t.get("class_text") else
                         parse_class_levels(p.get("class_text")) == parse_class_levels(t["class_text"])),
        "year_acc": acc(lambda p, t: None if not t.get("edition_year") else p.get("edition_year") == t["edition_year"]),
    }


def main() -> None:
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    truth = json.loads((EVAL / "truth.json").read_text(encoding="utf-8"))[:limit]
    per_quality: dict[str, list[dict]] = defaultdict(list)
    for case in truth:
        img = (EVAL / "images" / case["image"]).read_bytes()
        t0 = time.time()
        try:
            parsed = parse_upload(img, "image/jpeg")
            res = score(case["items"], [i.model_dump() for i in parsed.items])
        except Exception as exc:
            print("FAILED", case["image"], exc)
            res = {"precision": 0, "recall": 0, "f1": 0, "error": str(exc)}
        res["seconds"] = round(time.time() - t0, 1)
        res["image"] = case["image"]
        per_quality[case["quality"]].append(res)
        print(f"{case['image']}: F1 {res['f1']:.2f}  ({res.get('n_pred', 0)}/{res.get('n_true', 0)})  {res['seconds']}s")

    def mean(rows, k):
        v = [r[k] for r in rows if r.get(k) is not None]
        return round(sum(v) / len(v), 3) if v else None

    summary = {q: {k: mean(rows, k) for k in ["precision", "recall", "f1", "authors_acc", "publisher_acc",
                                               "class_acc", "year_acc", "seconds"]} | {"images": len(rows)}
               for q, rows in per_quality.items()}
    (EVAL / "report.json").write_text(json.dumps({"summary": summary, "cases": per_quality}, indent=2), encoding="utf-8")
    print("\n quality | images | title P | title R | title F1 | class acc | author acc | sec/img")
    for q, s in summary.items():
        print(f" {q:7} | {s['images']:6} | {s['precision']} | {s['recall']} | {s['f1']} | {s['class_acc']} | {s['authors_acc']} | {s['seconds']}")


if __name__ == "__main__":
    main()
