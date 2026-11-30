"""Generate notebooks/01_passiton_models.ipynb.  Run:  python scripts/build_notebook.py  (then execute it in Jupyter)."""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
md(r'''# PassItOn: data, evidence and the "stays on next year's list" model

**What this notebook does**
1. Loads the real data: school book lists published online, the FME 2026–2028 approved textbooks list, prices printed on lists.
2. Measures the problem: how many textbooks a school changes between sessions, and what that costs families with younger siblings.
3. Trains and validates the model behind the app's *"Very likely / Likely / At risk"* label: **will this book still be on
   the school's list next session?** A parent should only be told a hand-me-down is worth passing on if the class below
   will actually need it.
4. Saves the model to `api/models/keep_model.joblib` (+ a model card). The API loads it on start-up.
5. Recomputes the impact factors used in the app, with sources.

Features are defined once in `api/app/ml/features.py` and shared by this notebook and the API.'''),
code(r'''import sys, json, platform
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "api"))

import numpy as np, pandas as pd, matplotlib.pyplot as plt, sklearn
from app.models import ListItem
from app.seed import classes_for, item_key
from app.normalize import core_title, subject_family
from app.services.matcher import title_similarity
from app.ml.features import BookRecord, featurise, FEATURES, NUMERIC, CATEGORICAL, is_textbook_title
from app.config import PRICE_ASSUMPTIONS_NGN, IMPACT_ASSUMPTIONS, IMPACT_SOURCES

plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
WINE, BOARD, GOLD, LEAF, INK = "#3567d6", "#2e5d54", "#ffc845", "#2b8a57", "#25324a"
RNG = 42
print("python", platform.python_version(), "| scikit-learn", sklearn.__version__, "| pandas", pd.__version__)'''),
md(r'''## 1. Data
| Dataset | Source | Real or simulated |
|---|---|---|
| School book lists | PDFs/DOCX published by The International School, University of Ibadan (2025/26 and 2026/27) and DSC Technical High School (2025/26); a Grade 9 list with prices | **Real** |
| Approved textbooks | FME *List of Ranked and Approved Textbooks 2026–2028* (176 titles) | **Real** |
| Families, listings, orders, public-school requests | Seeded in the app for the demo | Simulated (flagged `is_demo`) |

Lists were read with the rule-based/Gemini reader (`scripts/ingest_school_lists.py`) into `data/processed/school_lists.json`.'''),
code(r'''lists = json.loads((ROOT / "data/processed/school_lists.json").read_text())
catalogue = pd.read_csv(ROOT / "data/processed/approved_catalogue.csv")

def expand(l):
    """One row per (class, book): a 'JS1 - 3' line becomes three rows; 'Book 2' maps to JSS2."""
    rows = []
    for raw in l["items"]:
        it = ListItem(**raw)
        if not is_textbook_title(it.title, it.subject):
            continue
        for c in classes_for(it):
            rows.append({"school": l["school"], "session": l["session"], "class_level": c, "title": it.title,
                         "subject": it.subject, "publisher": it.publisher, "edition_year": it.edition_year,
                         "price": it.price_ngn, "key": item_key(it.title), "core": core_title(it.title),
                         "family": subject_family(it.subject) or subject_family(it.title),
                         "optional": it.is_supplementary})
    return rows

books = pd.DataFrame([r for l in lists for r in expand(l)])
print(f"{len(catalogue)} approved titles | {len(lists)} school lists | {len(books)} class-book rows")
books.groupby(["school", "session"]).agg(rows=("title", "size"), classes=("class_level", "nunique"), subjects=("family", "nunique"))'''),
md(r'''## 2. The problem in numbers: how much of a school's list changes in a year?
We compare each class's 2025/26 list with its 2026/27 list at The International School, University of Ibadan. A book
"survives" if the same title (allowing for reformatting, e.g. *"NGM Bk 2"* vs *"New General Mathematics Book 2"*) is
required for the same class next session.'''),
code(r'''def survived(row, nxt):
    cands = nxt[nxt.class_level == row.class_level]
    return bool(((cands.key == row.key) | cands.core.apply(lambda c: min(title_similarity(row.core, c), title_similarity(c, row.core)) >= 85)).any())

isi = books[books.school.str.startswith("The International")]
prev, nxt = isi[isi.session == "2025/2026"].copy(), isi[isi.session == "2026/2027"]
prev["survived"] = prev.apply(lambda r: survived(r, nxt), axis=1)
print(f"{prev.survived.mean():.0%} of 2025/26 textbooks were still required in 2026/27 ({prev.survived.sum()} of {len(prev)})")

by_class = prev.groupby("class_level").survived.mean().reindex(["JSS1","JSS2","JSS3","SS1","SS2","SS3"])
ax = by_class.plot.bar(color=BOARD, figsize=(6, 2.8), rot=0)
ax.set_ylim(0, 1); ax.set_ylabel("share still required"); ax.set_xlabel("")
for i, v in enumerate(by_class): ax.text(i, v + 0.02, f"{v:.0%}", ha="center", color=INK)
ax.set_title("Textbooks still on the list a year later, by class", loc="left"); plt.tight_layout()'''),
code(r'''fam = prev.assign(group=prev.family.replace("", "other")).groupby("group").survived.agg(["mean", "size"])
fam = fam[fam["size"] >= 5].sort_values("mean")
ax = fam["mean"].plot.barh(color=[WINE if v < 0.5 else BOARD for v in fam["mean"]], figsize=(6, 0.3 * len(fam) + 1))
ax.set_xlim(0, 1); ax.set_xlabel("share still required next session"); ax.set_ylabel("")
for i, (v, n) in enumerate(zip(fam["mean"], fam["size"])): ax.text(v + 0.01, i, f"{v:.0%} (n={n})", va="center", fontsize=8)
ax.set_title("Survival by subject (subjects with 5+ books)", loc="left"); plt.tight_layout()'''),
md(r'''**What the chart says.** Survival varies a lot by subject. Subjects renamed by the 2025 curriculum revision
(Basic Science → Intermediate Science, Civic Education/Social Studies → Social and Citizenship Studies, Computer
Studies → Digital Technologies) change most. Nigerian-language and literature texts also change with exam cycles. That
variation is what the model learns.'''),
code(r'''# What a family with a younger child pays because books changed (JSS, prices: list price where printed, else JSS median)
jss_price = PRICE_ASSUMPTIONS_NGN["junior_secondary"]
lost = prev[~prev.survived & prev.class_level.str.startswith("JSS") & ~prev.optional]
per_class = lost.groupby("class_level").size()
print("Textbooks a younger sibling can't inherit, per JSS class:", per_class.to_dict())
print(f"≈ ₦{per_class.mean() * jss_price:,.0f} extra per JSS pupil per year at ₦{jss_price:,} a book")'''),
md(r'''### 2b. Are the labels right? A hand check of 60 labels
"Survived" is decided automatically by title matching, so we checked it by hand. We drew 30 books labelled *survived*
and 30 labelled *dropped* (random, seed 7) and, for each, read the closest title on next year's list for the same
class. Verdicts are in `data/processed/label_audit.csv`: **correct**, **wrong**, **unsure** (a judgement call, such as a
revised edition) or **not_a_book** (a heading or stationery that slipped through; the textbook filter was tightened
after this check and those rows are now excluded).'''),
code(r'''audit = pd.read_csv(ROOT / "data/processed/label_audit.csv")
print(audit.human.value_counts().to_string())
books_only = audit[audit.human != "not_a_book"]
strict = (books_only.human == "correct").mean()
lenient = books_only.human.isin(["correct", "unsure"]).mean()
print(f"\nLabel accuracy on real textbooks: {strict:.0%} strict (unsure = wrong), {lenient:.0%} if unsure counts as right")
print("Errors by direction:", books_only[books_only.human == "wrong"].auto_label.map({True: "false 'survived'", False: "false 'dropped'"}).value_counts().to_dict())
still_in = audit[(audit.human == "not_a_book") & audit.title.apply(lambda t: is_textbook_title(t, ""))]
print(f"Non-books still passing the filter: {len(still_in)} of {(audit.human == 'not_a_book').sum()}")
audit[audit.human != "correct"][["class_level", "title", "auto_label", "best_match", "human", "note"]]'''),
md(r'''Every error found is a *false "dropped"*: the matcher is strict, so it sometimes misses a book that was only
retitled. That makes the measured survival rate a slight **under**-estimate, so savings projections built on it
are conservative.'''),
md(r'''## 3. Training data for the model
Each row is a book on a class's 2025/26 list; the label is whether it was still required for that class in 2026/27.
Features come from `featurise()`: subject group, curriculum-changed subject, series ("Book 2"), edition year and age,
publisher, how many books compete in the same class+subject slot, class level, and title cues. Nothing that would only
be known after the fact (e.g. the September 2026 approved list) is used.'''),
code(r'''records = [BookRecord(title=r.title, subject=r.subject, class_level=r.class_level, session=r.session,
                      publisher=r.publisher or "", edition_year=None if pd.isna(r.edition_year) else int(r.edition_year))
           for r in prev.itertuples()]
X = pd.DataFrame(featurise(records))[FEATURES]
y = prev.survived.astype(int).to_numpy()
groups = prev.class_level.to_numpy()
print(f"{len(X)} examples, {y.mean():.0%} positive (survived)")
X.describe().T[["mean", "min", "max"]].round(2)'''),
md(r'''## 4. Models and validation
- **Baseline A:** predict the overall survival rate for every book.
- **Baseline B:** the per-subject survival rate (what the app used before this model), learnt on the training folds.
- **Logistic regression:** one-hot subject group + scaled numeric features, L2-regularised.
- **Gradient boosting:** shallow `HistGradientBoostingClassifier`.

Validation is **repeated stratified 5-fold cross-validation** (5 × 5 = 25 fits), plus a harder check, **leave-one-class-out**,
where the model never sees the class it's scored on. Metrics: ROC AUC (ranking), log loss and Brier score (probability quality).'''),
code(r'''from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut, RepeatedStratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

class Overall(BaseEstimator, ClassifierMixin):
    def fit(self, X, y): self.p_ = y.mean(); self.classes_ = np.array([0, 1]); return self
    def predict_proba(self, X): return np.tile([1 - self.p_, self.p_], (len(X), 1))

class BySubject(BaseEstimator, ClassifierMixin):
    """Per subject-group survival rate, smoothed towards the overall rate (prior weight 4)."""
    def fit(self, X, y):
        d = pd.DataFrame({"g": X["family_group"].values, "y": y}); self.p_ = y.mean(); self.classes_ = np.array([0, 1])
        s = d.groupby("g").y.agg(["sum", "count"]); self.rate_ = ((s["sum"] + 4 * self.p_) / (s["count"] + 4)).to_dict(); return self
    def predict_proba(self, X):
        p = X["family_group"].map(self.rate_).fillna(self.p_).to_numpy(); return np.c_[1 - p, p]

pre = ColumnTransformer([("num", StandardScaler(), NUMERIC), ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)])
models = {
    "Baseline A: overall rate": Overall(),
    "Baseline B: rate by subject": BySubject(),
    "Logistic regression": Pipeline([("pre", pre), ("clf", LogisticRegression(C=0.5, max_iter=2000))]),
    "Gradient boosting": Pipeline([("pre", pre), ("clf", HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=150, min_samples_leaf=15, random_state=RNG))]),
}

def evaluate(model, splitter, **kw):
    scores = []
    for tr, te in splitter.split(X, y, **kw):
        m = clone(model).fit(X.iloc[tr], y[tr]); p = np.clip(m.predict_proba(X.iloc[te])[:, 1], 1e-4, 1 - 1e-4)
        if len(set(y[te])) < 2: continue
        scores.append({"auc": roc_auc_score(y[te], p), "log_loss": log_loss(y[te], p, labels=[0, 1]), "brier": brier_score_loss(y[te], p)})
    return pd.DataFrame(scores).agg(["mean", "std"])

rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=5, random_state=RNG)
cv = {name: evaluate(m, rskf) for name, m in models.items()}
logo = {name: evaluate(m, LeaveOneGroupOut(), groups=groups) for name, m in models.items()}
table = pd.DataFrame({name: {"AUC (5x5 CV)": f"{r.loc['mean','auc']:.3f} ± {r.loc['std','auc']:.3f}",
                             "Log loss": f"{r.loc['mean','log_loss']:.3f}", "Brier": f"{r.loc['mean','brier']:.3f}",
                             "AUC (leave-one-class-out)": f"{logo[name].loc['mean','auc']:.3f}"} for name, r in cv.items()}).T
table'''),
code(r'''best_name = min(["Logistic regression", "Gradient boosting"], key=lambda n: cv[n].loc["mean", "log_loss"])
gain = cv["Baseline B: rate by subject"].loc["mean", "auc"]
print(f"Chosen model: {best_name} (lowest cross-validated log loss).")
print(f"AUC {cv[best_name].loc['mean','auc']:.3f} vs {gain:.3f} for the per-subject baseline the app used before.")'''),
md(r'''## 5. Are the probabilities honest? (calibration) And what drives them?
The app shows *Very likely (≥ 75%)*, *Likely (50–75%)*, *At risk (< 50%)*, so the probabilities themselves must be
trustworthy, not just the ranking. Out-of-fold predictions are binned and compared with what actually happened.'''),
code(r'''from sklearn.model_selection import cross_val_predict, StratifiedKFold
best = models[best_name]
oof = cross_val_predict(best, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=RNG), method="predict_proba")[:, 1]
bins = pd.cut(oof, [0, .5, .75, 1.0], labels=["At risk (<50%)", "Likely (50–75%)", "Very likely (≥75%)"], include_lowest=True)
calib = pd.DataFrame({"band": bins, "y": y, "p": oof}).groupby("band", observed=False).agg(books=("y", "size"), predicted=("p", "mean"), actually_survived=("y", "mean")).round(2)
print(calib)
fig, ax = plt.subplots(figsize=(4.2, 3.6))
q = pd.qcut(oof, 6, duplicates="drop"); c = pd.DataFrame({"p": oof, "y": y}).groupby(q, observed=True).mean()
ax.plot([0, 1], [0, 1], ls="--", color="#999", lw=1); ax.plot(c.p, c.y, marker="o", color=WINE)
ax.set_xlabel("predicted chance it stays"); ax.set_ylabel("share that actually stayed"); ax.set_title("Calibration (out of fold)", loc="left"); plt.tight_layout()'''),
code(r'''from sklearn.inspection import permutation_importance
fitted = clone(best).fit(X, y)
imp = permutation_importance(fitted, X, y, n_repeats=30, random_state=RNG, scoring="roc_auc")
imp = pd.Series(imp.importances_mean, index=FEATURES).sort_values()
imp = imp[imp.abs() > 0.002]
ax = imp.plot.barh(color=BOARD, figsize=(5.5, 0.28 * len(imp) + 1)); ax.set_xlabel("drop in AUC when the feature is shuffled")
ax.set_title("What the model relies on", loc="left"); plt.tight_layout()
if best_name == "Logistic regression":
    names = list(NUMERIC) + list(fitted.named_steps["pre"].named_transformers_["cat"].get_feature_names_out(CATEGORICAL))
    display(pd.Series(fitted.named_steps["clf"].coef_[0], index=names).sort_values().round(2).to_frame("coefficient"))'''),
md(r'''## 6. Save the model for the app
The full dataset is used for the final fit. The model card records the data, metrics and versions so anyone can see
what the app is running.'''),
code(r'''import joblib, datetime
final = clone(best).fit(X, y)
out = ROOT / "api" / "models"; out.mkdir(exist_ok=True)
joblib.dump(final, out / "keep_model.joblib")
card = {
    "name": "PassItOn book-survival model", "model": best_name, "target": "book still required for the same class next session",
    "trained_at": datetime.datetime.now().isoformat(timespec="seconds"),
    "training_data": "The International School, University of Ibadan: 2025/26 list labelled against 2026/27",
    "n_examples": int(len(y)), "positive_rate": round(float(y.mean()), 3), "features": FEATURES,
    "cv": {k: round(float(cv[best_name].loc["mean", k]), 3) for k in ["auc", "log_loss", "brier"]},
    "cv_auc_baseline_by_subject": round(float(cv["Baseline B: rate by subject"].loc["mean", "auc"]), 3),
    "leave_one_class_out_auc": round(float(logo[best_name].loc["mean", "auc"]), 3),
    "bands": calib.reset_index().astype({"band": str}).to_dict("records"),
    "versions": {"scikit-learn": sklearn.__version__, "pandas": pd.__version__, "python": platform.python_version()},
    "limitations": "One school, one year-to-year transition. Retrain as more schools publish two consecutive lists.",
}
(out / "keep_model.json").write_text(json.dumps(card, indent=2))
print("saved", out / "keep_model.joblib"); card["cv"], card["leave_one_class_out_auc"]'''),
md(r'''## 7. Scoring the current lists (what parents see in the app)'''),
code(r'''cur = books[books.session == books.groupby("school").session.transform("max")].copy()
cur_records = [BookRecord(title=r.title, subject=r.subject, class_level=r.class_level, session=r.session,
                          publisher=r.publisher or "", edition_year=None if pd.isna(r.edition_year) else int(r.edition_year))
               for r in cur.itertuples()]
cur["p_stays"] = final.predict_proba(pd.DataFrame(featurise(cur_records))[FEATURES])[:, 1]
cur["label"] = pd.cut(cur.p_stays, [0, .5, .75, 1], labels=["At risk", "Likely", "Very likely"], include_lowest=True)
display(cur.groupby(["school", "label"], observed=False).size().unstack(fill_value=0))
cols = ["class_level", "subject", "title", "p_stays"]
print("Most likely to stay:"); display(cur.nlargest(5, "p_stays")[cols].round(2))
print("Most at risk:"); display(cur.nsmallest(5, "p_stays")[cols].round(2))'''),
md(r'''## 8. Impact factors (with sources) and a scale estimate'''),
code(r'''print("CO2e per new paperback book:", IMPACT_ASSUMPTIONS["kg_co2e_per_book"], "kg")
print("CO2e per kg of new garment:", IMPACT_ASSUMPTIONS["kg_co2e_per_kg_textile"], "kg")
for s in IMPACT_SOURCES: print(" -", s)

LANG, REL = {"hausa", "yoruba", "igbo"}, {"crs", "irs"}
jss = isi[isi.session == "2026/2027"]
per_pupil = []
for c, g in jss[jss.class_level.str.startswith("JSS")].groupby("class_level"):
    f = set(g.family.replace("", "other"))
    per_pupil.append(len(f) - max(0, len(f & LANG) - 1) - max(0, len(f & REL) - 1))   # one core book per subject a pupil takes
books_per_pupil = float(np.mean(per_pupil)); keep_rate = float(prev.survived.mean())
print(f"\nJSS pupil needs ~{books_per_pupil:.0f} core textbooks; {keep_rate:.0%} stay on the list year to year")

def scenario(pupils):
    reused = pupils * books_per_pupil * keep_rate
    return {"pupils with a hand-me-down": pupils, "books reused": round(reused),
            "₦ saved (at ½ new price)": round(reused * PRICE_ASSUMPTIONS_NGN["junior_secondary"] / 2),
            "tonnes of paper": round(reused * IMPACT_ASSUMPTIONS["kg_paper_per_book"]["junior_secondary"] / 1000, 1),
            "tonnes CO2e avoided": round(reused * IMPACT_ASSUMPTIONS["kg_co2e_per_book"] / 1000, 1)}
basis = {"books_per_pupil": round(books_per_pupil, 1), "share_still_on_list": round(keep_rate, 3),
         "median_new_price": PRICE_ASSUMPTIONS_NGN["junior_secondary"], "resale_share": 0.5,
         "kg_paper_per_book": IMPACT_ASSUMPTIONS["kg_paper_per_book"]["junior_secondary"],
         "kg_co2e_per_book": IMPACT_ASSUMPTIONS["kg_co2e_per_book"],
         "source": "Measured from two years of real book lists of a Nigerian secondary school (2025/26 and 2026/27), the lists the demo school uses."}
(ROOT / "api/models/impact_basis.json").write_text(json.dumps(basis, indent=2))   # the app's impact page reads this
pd.DataFrame([scenario(n) for n in (1_000, 10_000, 100_000)])'''),
md(r'''## 9. Limitations
- **Small, single-school training set** (one year-to-year transition). Leave-one-class-out results show how well it
  generalises across classes; generalising across schools needs more schools with two consecutive lists.
  `scripts/download_lists.py` + `scripts/ingest_school_lists.py` collect them; re-run this notebook to retrain.
- Lists published online over-represent private schools.
- Second-hand prices use a transparent rule (condition × demand/supply), not yet learnt from real resale prices.
- Book and garment weights are estimates; CO2e factors are from the cited studies and are conservative.'''),
]

nb = nbf.v4.new_notebook()
nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
out = ROOT / "notebooks" / "01_passiton_models.ipynb"
out.parent.mkdir(exist_ok=True)
nbf.write(nb, out)
print("wrote", out)
