"""
satisfaction_analysis.py
========================
Reproducible OLS pipeline modelling four customer-perception components from the
Enugu electricity subsidy-removal survey (n = 309).

Functions take data as arguments and return objects. None writes files or uses
hard-coded paths. The script (`run_analysis.py`) and the notebook call the same
functions.

Pipeline stages
---------------
1.  load_data            - read the ingestion CSV + codebook
2.  validate_data        - checks on ranges, labels and composite scores
3.  clean_data           - documented data-entry corrections, recompute composites
4.  redundancy_report    - the Location/Density pre-test
5.  build_design_matrix  - dummy-code nominals, assemble the predictor matrix
6.  collinearity_report  - VIF table (the pre-test that trims the IV set)
7.  reliability_report   - Cronbach's alpha + item-total correlations
8.  fit_component        - OLS for one component, with diagnostics
9.  fit_all              - loop over the four components

Scope note: metering is outside the scope of this study. Item P6 is retained (see the codebook `notes.metering` entry).

Authors: P.S.U. Eneche and C.C. Okafor
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

# --------------------------------------------------------------------------- #
# Model specification
# --------------------------------------------------------------------------- #

# Dependent variables: display label -> composite column. The labels are the
# construct names used in the manuscript, so tables, figures and text share one
# terminology.
COMPONENTS = {
    "Consumer satisfaction": "ConsumerSatisfaction",
    "Post-subsidy removal behaviour": "AnovaP",
    "Perceived impact": "AnovaPI",
    "Renewable-energy perceptions, intentions and uptake readiness": "AnovaR",
}

# Named item sub-blocks the manuscript reports separately from the four
# construct scales. Service delivery is the five satisfaction items that ask
# about delivered supply rather than price or willingness to pay: supply
# duration, the contracted twenty hours, outage frequency, outage duration and
# overall quality.
SUBSCALES = {
    "Service delivery": ["C3", "C4", "C5", "C6", "C7"],
}

# The items behind each composite. PI7 does not exist in the instrument.
ITEMS = {
    "ConsumerSatisfaction": [f"C{i}" for i in range(1, 11)],
    "AnovaP": [f"P{i}" for i in range(1, 11)],
    "AnovaPI": ["PI1", "PI2", "PI3", "PI4", "PI5", "PI6",
                "PI8", "PI9", "PI10", "PI11"],
    "AnovaR": [f"R{i}" for i in range(1, 11)],
}

# Nominal predictors -> dummy-coded (k levels give k-1 dummies).
# The reference level is the lowest value present, dropped via drop_first=True.
NOMINAL = ["Density", "Gender", "Marital", "HomeRental", "HouseType",
           "Employment"]

# Ordinal predictors entered as scale (evenly spaced, treated linearly).
ORDINAL = ["AgeGroup", "Persons", "EducationLevel", "MonthlyIncome"]

# Excluded after the two pre-tests in stages 4 and 6. See redundancy_report().
EXCLUDED_BY_REDUNDANCY = ["Location"]
EXCLUDED_BY_COLLINEARITY = ["BEFOREElectricityCost", "AFTERElectricity"]

LIKERT_MIN, LIKERT_MAX = 1, 5
VIF_THRESHOLD = 5.0

# Documented data-entry corrections, applied by clean_data(). Each entry is
# (column, wrong value, correct value). They are held here rather than edited
# into the source file so that every correction remains visible in code.
#
#   C10 = 13   -> 3   impossible on a 1-5 Likert item (1 cell)
#   R5  = 0    -> 3   below the Likert floor
#   R8  = 0    -> 3   below the Likert floor
#       These two rules change no cell in the 2026 data. The zero codes (15 in
#       R5, 19 in R8) occur in the first export, data/raw/data_original.csv. The
#       final source file, data/raw/main_dataset_final.sav, carries a recorded
#       1-5 response in every one of those cells, and the provenance table lists
#       them as revised at source. The rules stay as a guard for later surveys.
#   HomeRental = 6 -> 3 ("Others")
#       Row 50 was coded 6, which is not a defined category (1 = Own, 2 = Rent,
#       3 = Others). Confirmed as an "Others" response. Left uncorrected it forms
#       a single-observation dummy whose leverage is exactly 1, which makes
#       Cook's distance undefined for that case.
CORRECTIONS = [("C10", 13, 3), ("R5", 0, 3), ("R8", 0, 3),
               ("HomeRental", 6, 3)]


# --------------------------------------------------------------------------- #
# Stage 1 - load
# --------------------------------------------------------------------------- #
class Meta:
    """Metadata container: value labels, measure levels and variable labels,
    kept separate from the dataframe so figure labelling never depends on the
    data file format."""

    def __init__(self, value_labels=None, measure=None, variable_labels=None,
                 notes=None):
        self.variable_value_labels = value_labels or {}
        self.variable_measure = measure or {}
        self.variable_labels = variable_labels or {}
        self.notes = notes or {}


def load_data(path, codebook=None):
    """
    Load the ingestion CSV and its codebook.

    Returns
    -------
    (pandas.DataFrame, Meta)
    """
    path = Path(path)
    if path.suffix.lower() != ".csv":
        raise ValueError(
            f"Unsupported format: {path.name}. The analysis entry point is "
            "data/data.csv; the .sav in data/raw/ is archival provenance only.")

    df = pd.read_csv(path)

    if codebook is None:
        return df, Meta()

    with open(codebook, encoding="utf-8") as fh:
        cb = json.load(fh)
    value_labels = {
        var: {float(k): v for k, v in labels.items()}
        for var, labels in cb.get("value_labels", {}).items()
    }
    return df, Meta(value_labels=value_labels,
                    measure=cb.get("measure", {}),
                    variable_labels=cb.get("variable_labels", {}),
                    notes=cb.get("notes", {}))


# --------------------------------------------------------------------------- #
# Stage 2 - validation gate
# --------------------------------------------------------------------------- #
def validate_data(df: pd.DataFrame, meta: Meta = None, strict: bool = True):
    """
    Check the ingestion file before anything is modelled. Returns a dataframe of
    findings. Raises ValueError when `strict` and any BLOCKER is present.

    Findings are graded:
      * BLOCKER     - must be fixed at source before the numbers can be cited
      * EXPECTED    - a documented correction that clean_data() applies
      * PLACEHOLDER - an unresolved <<TOKEN>> still in the data

    The composite check is needed because the scores originally stored by
    SPSS were computed as sum / k with blank items counted as zero, which deflated
    the score for any respondent who skipped an item. A source that stores its own
    composites is checked against its items here. A source that omits them has
    them computed from the items at preparation time instead.
    """
    findings = []

    def add(severity, check, detail, n=None):
        findings.append({"severity": severity, "check": check,
                         "detail": detail, "n_cells": n})

    all_items = [i for items in ITEMS.values() for i in items]

    # -- expected corrections are not yet applied at this point, so exclude them
    known = {(c, bad) for c, bad, _ in CORRECTIONS}

    for col in all_items:
        blanks = int(df[col].isna().sum())
        if blanks:
            add("BLOCKER", "missing item response",
                f"{col}: {blanks} blank cell(s)",
                blanks)
        bad = df[col].dropna()
        oob = bad[(bad < LIKERT_MIN) | (bad > LIKERT_MAX)]
        for value, count in oob.value_counts().items():
            sev = "EXPECTED" if (col, int(value)) in known else "BLOCKER"
            add(sev, "value outside the 1-5 Likert range",
                f"{col}: {count} cell(s) coded {int(value)}"
                + (" - corrected by clean_data()" if sev == "EXPECTED" else ""),
                int(count))

    for col in NOMINAL + ORDINAL:
        blanks = int(df[col].isna().sum())
        if blanks:
            add("BLOCKER", "missing predictor value",
                f"{col}: {blanks} blank cell(s)", blanks)
        if meta and col in meta.variable_value_labels:
            labelled = set(meta.variable_value_labels[col])
            present = set(df[col].dropna().unique())
            for value in sorted(present - labelled):
                n = int((df[col] == value).sum())
                if (col, int(value)) in known:
                    add("EXPECTED", "code with no codebook label",
                        f"{col}: {n} cell(s) coded {int(value)} - corrected by "
                        "clean_data()", n)
                else:
                    add("BLOCKER", "code with no codebook label",
                        f"{col}: {n} cell(s) coded {int(value)} appear in the "
                        "data but have no label in the codebook", n)

    # -- composite integrity: stored vs recomputed
    for composite, items in ITEMS.items():
        if composite not in df.columns:
            continue
        recomputed = df[items].mean(axis=1)
        delta = (recomputed - df[composite]).abs()
        off = delta > 1e-9
        n_off = int(off.sum())
        if not n_off:
            continue

        # Two different faults can cause a disagreement.
        # If the disagreeing rows still contain blank items, the stored value was
        # computed as sum / k with the blank counted as zero. If they are now
        # complete, the items were edited but the stored composite was never
        # recomputed.
        n_with_blanks = int((off & df[items].isna().any(axis=1)).sum())
        if n_with_blanks == n_off:
            cause = ("Blank items were counted as zero when the composite was "
                     "stored (sum / k rather than a mean).")
        elif n_with_blanks == 0:
            cause = ("Items were edited but the stored composite was not "
                     "recomputed - the stored value is stale. Re-run the SPSS "
                     f"COMPUTE using MEAN(...), not SUM(...)/{len(items)}.")
        else:
            cause = (f"{n_with_blanks} row(s) still contain blank items "
                     f"(counted as zero when stored); the remaining "
                     f"{n_off - n_with_blanks} are stale stored values that "
                     "were not recomputed after the items were edited.")

        add("BLOCKER", "stored composite disagrees with its items",
            f"{composite}: {n_off} respondent(s), max deviation "
            f"{delta.max():.3f}. {cause} The analysis is unaffected - "
            "clean_data() recomputes every composite from its items - but the "
            "source file itself is inconsistent.", n_off)

    if ("survey_year" in df.columns
            and df["survey_year"].astype(str).str.contains("<<").any()):
        add("PLACEHOLDER", "unresolved placeholder",
            "survey_year still holds <<SURVEY_YEAR>>; replace with the calendar "
            "year of data collection before release.", len(df))

    report = pd.DataFrame(findings, columns=["severity", "check", "detail",
                                             "n_cells"])
    blockers = report[report["severity"] == "BLOCKER"]
    if strict and not blockers.empty:
        raise ValueError(
            f"Validation gate failed with {len(blockers)} blocking finding(s). "
            f"Affected cells: {int(blockers['n_cells'].fillna(0).sum())}. "
            "Complete the source data and re-run, or pass "
            "--allow-incomplete to run anyway with PROVISIONAL outputs.\n"
            + blockers.to_string(index=False))
    return report


# --------------------------------------------------------------------------- #
# Stage 3 - clean
# --------------------------------------------------------------------------- #
def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply the documented data-entry corrections and recompute every composite
    from its items. Returns a corrected copy. The input is untouched.

    Corrections (all confirmed correct value = 3):
      * C10 == 13 -> 3         (impossible on a 1-5 Likert item, 1 cell)
      * HomeRental == 6 -> 3   (undefined code, confirmed as "Others", 1 cell)
      * R5, R8 == 0 -> 3       (guards only: no 2026 cell is affected, because
                                the final source file already replaced the zero
                                codes of the first export with recorded responses)

    All four composites are recomputed as the mean of their items. The source
    file stores three of them as sum / k with blanks counted as zero, so
    recomputing them makes the four outcomes consistent.
    """
    df = df.copy()
    for col, wrong, right in CORRECTIONS:
        df.loc[df[col] == wrong, col] = right
    for composite, items in ITEMS.items():
        df[composite] = df[items].mean(axis=1)
    return df


# --------------------------------------------------------------------------- #
# Helper - readable predictor labels
# --------------------------------------------------------------------------- #
def pretty_label(col: str, meta=None) -> str:
    """Turn 'Density_3.0' into 'Density: High-Density Layouts' when possible."""
    if meta is None or "_" not in col:
        return col
    base, val = col.rsplit("_", 1)
    try:
        lab = meta.variable_value_labels.get(base, {}).get(float(val))
        return f"{base}: {lab}" if lab else col
    except (ValueError, AttributeError):
        return col


# --------------------------------------------------------------------------- #
# Stage 4 - redundancy pre-test (Location vs Density)
# --------------------------------------------------------------------------- #
def cramers_v(a: pd.Series, b: pd.Series):
    """Cramer's V for two categorical series. 1.0 = perfect dependency."""
    ct = pd.crosstab(a, b)
    chi2 = stats.chi2_contingency(ct).statistic
    n = ct.values.sum()
    return float(np.sqrt(chi2 / (n * (min(ct.shape) - 1)))), float(chi2), ct


def redundancy_report(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """
    Geographic pre-test.

    `Location` and `Density` are near-perfectly dependent but NOT perfectly
    nested: 20 Trans Ekulu respondents fall in Low-Density and 2 in
    High-Density. This function fits the three candidate specifications and
    reports the maximum VIF of each:

      (a) both entered      -> design matrix is rank-deficient
      (b) Density only      -> max VIF comfortably below the threshold
      (c) Location only     -> max VIF breaches the threshold

    Density is therefore the only single-variable specification that passes.
    """
    scenarios = {
        "(a) Location + Density": (NOMINAL + ["Location"], ORDINAL),
        "(b) Density only [adopted]": (NOMINAL, ORDINAL),
        "(c) Location only": ([n for n in NOMINAL if n != "Density"]
                              + ["Location"], ORDINAL),
        "(d) Density + economic variables": (NOMINAL,
                                             ORDINAL + EXCLUDED_BY_COLLINEARITY),
    }
    rows = []
    for name, (nom, orl) in scenarios.items():
        X = build_design_matrix(df, nominal=nom, ordinal=orl)
        Xc = sm.add_constant(X).astype(float)
        # Scenario (a) is singular by construction, so its warnings are expected.
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            vifs = [variance_inflation_factor(Xc.values, i)
                    for i, c in enumerate(Xc.columns) if c != "const"]
        rows.append({
            "scenario": name,
            "n_predictors": len(vifs),
            "max_VIF": round(max(vifs), 2),
            "verdict": ("rank-deficient / not estimable" if max(vifs) > 1e6
                        else "pass" if max(vifs) < VIF_THRESHOLD
                        else "breaches threshold"),
        })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- #
# Stage 5 - design matrix
# --------------------------------------------------------------------------- #
def build_design_matrix(df: pd.DataFrame, nominal=None, ordinal=None):
    """
    Assemble the predictor matrix: ordinal columns entered directly, nominal
    columns dummy-coded with the lowest level as reference. No constant is added
    here - add_constant is applied at fit time so VIF and OLS see the same matrix.
    """
    nominal = NOMINAL if nominal is None else nominal
    ordinal = ORDINAL if ordinal is None else ordinal
    X = pd.DataFrame(index=df.index)
    for v in ordinal:
        X[v] = df[v]
    for v in nominal:
        dummies = pd.get_dummies(df[v], prefix=v, drop_first=True).astype(float)
        X = pd.concat([X, dummies], axis=1)
    return X


# --------------------------------------------------------------------------- #
# Stage 6 - collinearity pre-test (VIF)
# --------------------------------------------------------------------------- #
def build_design_matrix_categorical(df: pd.DataFrame, nominal=None,
                                   ordinal=None) -> pd.DataFrame:
    """
    Alternative design matrix in which the ordinal predictors are dummy-coded
    rather than entered as scores, so every predictor is categorical.

    Entering an ordinal variable as a score imposes two assumptions: that the
    categories are equally spaced, and that the effect is linear across them.
    Neither is guaranteed for age bands, household size, education or income
    bands. This specification relaxes both, at the cost of spending many more
    degrees of freedom, and is used as a sensitivity check.
    """
    nominal = NOMINAL if nominal is None else nominal
    ordinal = ORDINAL if ordinal is None else ordinal
    X = pd.DataFrame(index=df.index)
    for v in list(nominal) + list(ordinal):
        dummies = pd.get_dummies(df[v], prefix=v, drop_first=True).astype(float)
        X = pd.concat([X, dummies], axis=1)
    return X


def ordinal_sensitivity(df: pd.DataFrame, meta=None,
                        components=None) -> pd.DataFrame:
    """
    Compare the reported specification (ordinal predictors as scores) with one
    in which every predictor is categorical. Reports fit for each model and
    whether the significant-predictor set is preserved.
    """
    components = COMPONENTS if components is None else components
    X_score = build_design_matrix(df)
    X_cat = build_design_matrix_categorical(df)
    rows = []
    for label, col in components.items():
        rows.append({"component": label, **_fit_summary(df, X_score, col,
                                                        "ordinal scores")})
        rows.append({"component": label, **_fit_summary(df, X_cat, col,
                                                        "all categorical")})
    return pd.DataFrame(rows)


def _fit_summary(df, X, col, spec):
    Xc = sm.add_constant(X).astype(float)
    m = sm.OLS(df[col], Xc, missing="drop").fit()
    sig = [p for p in m.params.index if p != "const" and m.pvalues[p] < 0.05]
    return {
        "specification": spec,
        "n_terms": int(X.shape[1]),
        "r_squared": round(m.rsquared, 3),
        "adj_r_squared": round(m.rsquared_adj, 3),
        "f_pvalue": m.f_pvalue,
        "n_significant": len(sig),
    }


def collinearity_report(X: pd.DataFrame, meta=None) -> pd.DataFrame:
    """Variance Inflation Factors for every predictor (the constant is included
    in the computation but excluded from the report)."""
    Xc = sm.add_constant(X).astype(float)
    rows = []
    for i, name in enumerate(Xc.columns):
        if name == "const":
            continue
        vif = variance_inflation_factor(Xc.values, i)
        rows.append({
            "predictor": pretty_label(name, meta),
            "VIF": round(vif, 2),
            "flag": ">= threshold" if vif >= VIF_THRESHOLD else "",
        })
    return (pd.DataFrame(rows).sort_values("VIF", ascending=False)
            .reset_index(drop=True))


# --------------------------------------------------------------------------- #
# Stage 7 - scale reliability
# --------------------------------------------------------------------------- #
def cronbach_alpha(items: pd.DataFrame) -> float:
    """Cronbach's alpha for a set of items (listwise on the item block)."""
    d = items.dropna()
    k = d.shape[1]
    if k < 2:
        return float("nan")
    var_sum = d.var(axis=0, ddof=1).sum()
    var_tot = d.sum(axis=1).var(ddof=1)
    return float((k / (k - 1)) * (1 - var_sum / var_tot))


def subscale_reliability(df: pd.DataFrame) -> pd.DataFrame:
    """
    Alpha and mean for the named item sub-blocks that the manuscript quotes
    separately from the four construct scales.

    The service-delivery block is the only sub-scale reported in the text.
    """
    rows = []
    for name, items in SUBSCALES.items():
        block = df[items]
        rows.append({
            "subscale": name,
            "items": " ".join(items),
            "n_items": len(items),
            "n_cases": int(block.dropna().shape[0]),
            "cronbach_alpha": round(cronbach_alpha(block), 3),
            "mean_of_item_means": round(float(block.mean().mean()), 3),
            "scale_mean": round(float(block.mean(axis=1).mean()), 3),
        })
    return pd.DataFrame(rows)


def reliability_report(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """Alpha per construct, with the lowest corrected item-total correlation."""
    rows = []
    for label, composite in COMPONENTS.items():
        items = df[ITEMS[composite]].dropna()
        alpha = cronbach_alpha(items)
        corrected = {
            c: items[c].corr(items.drop(columns=[c]).sum(axis=1))
            for c in items.columns
        }
        worst = min(corrected, key=corrected.get)
        alpha_wo_worst = cronbach_alpha(items.drop(columns=[worst]))
        rows.append({
            "construct": label,
            "n_items": len(items.columns),
            "n_cases": len(items),
            "cronbach_alpha": round(alpha, 3),
            "lowest_item": worst,
            "lowest_item_total_r": round(corrected[worst], 3),
            "alpha_if_lowest_deleted": round(alpha_wo_worst, 3),
            "scale_improves_without_it": bool(alpha_wo_worst > alpha),
        })
    return pd.DataFrame(rows)


def item_reliability_detail(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """
    Per-item reliability diagnostics: corrected item-total correlation and
    alpha-if-item-deleted, for every item in every construct.

    A construct-level alpha can hide an item that is unrelated to the rest of the
    scale. An item whose corrected item-total correlation approaches zero is
    not measuring what the other items measure, and an alpha-if-deleted above
    the scale's own alpha identifies items whose removal would improve
    internal consistency.
    """
    rows = []
    for label, composite in COMPONENTS.items():
        items = df[ITEMS[composite]].dropna()
        alpha_all = cronbach_alpha(items)
        for c in items.columns:
            rest = items.drop(columns=[c])
            rows.append({
                "construct": label,
                "item": c,
                "wording": (meta.variable_labels.get(c, "") if meta else ""),
                "mean": round(items[c].mean(), 3),
                "sd": round(items[c].std(), 3),
                "corrected_item_total_r": round(items[c].corr(rest.sum(axis=1)), 3),
                "alpha_if_deleted": round(cronbach_alpha(rest), 3),
                "alpha_scale": round(alpha_all, 3),
                "improves_if_deleted": bool(cronbach_alpha(rest) > alpha_all),
            })
    return pd.DataFrame(rows)


def item_descriptives(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """Mean, SD, n and wording for every item, grouped by construct."""
    rows = []
    for label, composite in COMPONENTS.items():
        for item in ITEMS[composite]:
            s = df[item]
            rows.append({
                "construct": label,
                "item": item,
                "wording": (meta.variable_labels.get(item, "")
                            if meta else ""),
                "n": int(s.notna().sum()),
                "mean": round(s.mean(), 3),
                "sd": round(s.std(), 3),
                "min": s.min(),
                "max": s.max(),
            })
    return pd.DataFrame(rows)


def sample_characteristics(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """Frequency table for every demographic, with labels and percentages."""
    rows = []
    for var in NOMINAL + ORDINAL + EXCLUDED_BY_REDUNDANCY:
        counts = df[var].value_counts().sort_index()
        for value, n in counts.items():
            lab = (meta.variable_value_labels.get(var, {}).get(float(value))
                   if meta else None)
            rows.append({
                "variable": var,
                "code": value,
                "category": lab or str(value),
                "n": int(n),
                "percent": round(100 * n / len(df), 1),
            })
    return pd.DataFrame(rows)


def sample_characteristics_by_density(df: pd.DataFrame, meta=None) -> pd.DataFrame:
    """
    Every demographic cross-tabulated by residential density, as column
    percentages, in the column order the manuscript table uses
    (high / medium / low / city-wide).

    `sample_characteristics()` gives the city-wide distribution only. This adds
    the density breakdown, which is what the main-text sample table reports, and
    it returns one row per category, including small categories.
    """
    density_labels = (meta.variable_value_labels.get("Density", {})
                      if meta else {})
    columns = [(3.0, "high_density"), (2.0, "medium_density"),
               (1.0, "low_density"), (None, "city_wide")]
    variables = ([v for v in NOMINAL if v != "Density"] + ORDINAL
                 + EXCLUDED_BY_REDUNDANCY + EXCLUDED_BY_COLLINEARITY)

    rows = []
    for var in variables:
        for value in sorted(df[var].dropna().unique()):
            lab = (meta.variable_value_labels.get(var, {}).get(float(value))
                   if meta else None)
            row = {"variable": var, "code": value,
                   "category": lab or str(value),
                   "n_total": int((df[var] == value).sum())}
            for code, name in columns:
                sub = df if code is None else df[df["Density"] == code]
                row[f"n_{name}"] = int((sub[var] == value).sum())
                row[f"pct_{name}"] = round(
                    100 * (sub[var] == value).sum() / len(sub), 1)
            rows.append(row)
    out = pd.DataFrame(rows)
    out.attrs["density_labels"] = density_labels
    return out


# --------------------------------------------------------------------------- #
# Stage 8 - fit one component
# --------------------------------------------------------------------------- #
def fit_component(df: pd.DataFrame, X: pd.DataFrame, dv_col: str):
    """
    Fit OLS for a single component. Returns (fitted_model, diagnostics_dict).

    Standard errors are the classical OLS ones. `fit_component_robust` refits the
    same specification with HC3 for comparison. Diagnostics cover normality of
    residuals, homoscedasticity, independence and influence.

    Breusch-Pagan gives a formal test for non-constant variance and motivates the
    HC3 refit.
    """
    y = df[dv_col]
    Xc = sm.add_constant(X).astype(float)
    model = sm.OLS(y, Xc, missing="drop").fit()

    resid = model.resid
    sw_W, sw_p = stats.shapiro(resid)
    bp_stat, bp_p, _, _ = het_breuschpagan(resid, model.model.exog)
    cooks = model.get_influence().cooks_distance[0]

    diagnostics = {
        "n": int(model.nobs),
        "r_squared": round(model.rsquared, 3),
        "adj_r_squared": round(model.rsquared_adj, 3),
        "f_statistic": round(model.fvalue, 3),
        "f_pvalue": model.f_pvalue,
        "shapiro_W": round(sw_W, 3),
        "shapiro_p": round(sw_p, 4),
        "breusch_pagan_LM": round(bp_stat, 3),
        "breusch_pagan_p": round(bp_p, 4),
        "durbin_watson": round(durbin_watson(resid), 3),
        "n_influential_cooks": int((cooks > 4 / len(cooks)).sum()),
    }
    return model, diagnostics


def fit_component_robust(df: pd.DataFrame, X: pd.DataFrame, dv_col: str):
    """Refit one component with HC3 heteroscedasticity-consistent standard
    errors. Point estimates and R-squared are identical to the classical fit.
    Only standard errors, confidence intervals and p-values differ."""
    y = df[dv_col]
    Xc = sm.add_constant(X).astype(float)
    return sm.OLS(y, Xc, missing="drop").fit(cov_type="HC3")


def robustness_se_table(df: pd.DataFrame, X: pd.DataFrame, meta=None,
                        components=None) -> pd.DataFrame:
    """
    Classical versus HC3 inference for every predictor in every model.

    `changed` flags predictors that cross the 0.05 threshold between the two.
    """
    components = COMPONENTS if components is None else components
    rows = []
    for label, col in components.items():
        m = sm.OLS(df[col], sm.add_constant(X).astype(float),
                   missing="drop").fit()
        r = fit_component_robust(df, X, col)
        for p in m.params.index:
            if p == "const":
                continue
            rows.append({
                "component": label,
                "predictor": pretty_label(p, meta),
                "B": round(m.params[p], 3),
                "SE_classical": round(m.bse[p], 3),
                "p_classical": round(m.pvalues[p], 4),
                "SE_HC3": round(r.bse[p], 3),
                "p_HC3": round(r.pvalues[p], 4),
                "sig_classical": m.pvalues[p] < 0.05,
                "sig_HC3": r.pvalues[p] < 0.05,
                "changed": (m.pvalues[p] < 0.05) != (r.pvalues[p] < 0.05),
            })
    return pd.DataFrame(rows)


def influence_sensitivity(df: pd.DataFrame, X: pd.DataFrame, meta=None,
                          components=None) -> pd.DataFrame:
    """
    Refit each model excluding observations above the 4/n Cook's-distance
    screen, and report whether coefficients remain directionally and
    inferentially stable.

    The influential cases are retained in the reported models. This is a
    sensitivity check only.
    """
    components = COMPONENTS if components is None else components
    Xc = sm.add_constant(X).astype(float)
    rows = []
    for label, col in components.items():
        full = sm.OLS(df[col], Xc, missing="drop").fit()
        cooks = full.get_influence().cooks_distance[0]
        keep = cooks <= 4 / len(cooks)
        # Employment: Students has n = 2. When both cases are screened out the
        # dummy is constant and the refit is rank-deficient. Its p-value is NaN.
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore", message="The design matrix is rank-deficient")
            red = sm.OLS(df[col][keep], Xc[keep], missing="drop").fit()
        for p in full.params.index:
            if p == "const":
                continue
            b_f, b_r = full.params[p], red.params[p]
            rows.append({
                "component": label,
                "predictor": pretty_label(p, meta),
                "B_full": round(b_f, 3),
                "p_full": round(full.pvalues[p], 4),
                "B_excl_influential": round(b_r, 3),
                "p_excl_influential": round(red.pvalues[p], 4),
                "same_direction": bool(np.sign(b_f) == np.sign(b_r)),
                "same_inference": bool((full.pvalues[p] < 0.05)
                                       == (red.pvalues[p] < 0.05)),
            })
    return pd.DataFrame(rows)


def coefficient_table(model, meta=None, X: pd.DataFrame = None,
                      y: pd.Series = None) -> pd.DataFrame:
    """Tidy coefficient table: B, SE, 95% CI, p, standardised beta, sig flag."""
    ci = model.conf_int()
    rows = []
    for p in model.params.index:
        if p == "const":
            continue
        beta = ""
        if X is not None and y is not None and p in X.columns:
            sx, sy = X[p].std(), y.std()
            if sy:
                beta = round(model.params[p] * sx / sy, 3)
        rows.append({
            "predictor": pretty_label(p, meta),
            "B": round(model.params[p], 3),
            "SE": round(model.bse[p], 3),
            "CI_low": round(ci.loc[p, 0], 3),
            "CI_high": round(ci.loc[p, 1], 3),
            "beta": beta,
            "p": round(model.pvalues[p], 4),
            "sig": model.pvalues[p] < 0.05,
        })
    return pd.DataFrame(rows).sort_values("p").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Stage 9 - fit all four
# --------------------------------------------------------------------------- #
def fit_all(df: pd.DataFrame, X: pd.DataFrame, components=None):
    """Fit every component. Returns dict: label -> (model, diagnostics)."""
    components = COMPONENTS if components is None else components
    return {label: fit_component(df, X, col)
            for label, col in components.items()}


def component_correlations(df: pd.DataFrame) -> pd.DataFrame:
    """Correlations among the four components."""
    cols = list(COMPONENTS.values())
    corr = df[cols].corr().round(3)
    corr.index = list(COMPONENTS)
    corr.columns = list(COMPONENTS)
    return corr


# --------------------------------------------------------------------------- #
# Stage 10 - the renewable-energy index, facet by facet
# --------------------------------------------------------------------------- #
# The index combines five facets that need not move together. A household can
# believe solar is cost-effective, intend to install it, and still report the
# upfront cost as a barrier.
RENEWABLE_FACETS = {
    "Beliefs about cost-effectiveness and reliability (R1-R3)": ["R1", "R2", "R3"],
    "Installation intentions (R5, R8)": ["R5", "R8"],
    "Reported installation since the tariff increase (R4, R7)": ["R4", "R7"],
    "Perceived cost barriers (R6, R9)": ["R6", "R9"],
    "Willingness to borrow (R10)": ["R10"],
}

# Agreeing with R6 or R9 means agreeing that upfront cost is a major challenge.
# As scored, that agreement raises the index score.
COST_BARRIER_ITEMS = ["R6", "R9"]


def renewable_index_sensitivity(df: pd.DataFrame, X: pd.DataFrame,
                                meta=None) -> pd.DataFrame:
    """
    The renewable-energy model refitted on seven outcomes: the index as scored,
    the index with the cost-barrier items R6 and R9 reverse-scored, and each of
    the five facets on its own. Every outcome uses the same predictors as the
    reported model, so the coefficients are directly comparable.
    """
    reversed_items = df.copy()
    reversed_items[COST_BARRIER_ITEMS] = (LIKERT_MAX + LIKERT_MIN
                                          - reversed_items[COST_BARRIER_ITEMS])
    items = ITEMS["AnovaR"]
    outcomes = [("Index as scored", df, items),
                ("Index with R6 and R9 reverse-scored", reversed_items, items)]
    outcomes += [(f"Facet: {name}", df, facet_items)
                 for name, facet_items in RENEWABLE_FACETS.items()]

    Xc = sm.add_constant(X).astype(float)
    tables = []
    for outcome, source, outcome_items in outcomes:
        y = source[outcome_items].mean(axis=1)
        model = sm.OLS(y, Xc).fit()
        t = coefficient_table(model, meta, X=X, y=y)
        alpha = (round(cronbach_alpha(source[outcome_items]), 3)
                 if len(outcome_items) > 1 else np.nan)
        t.insert(0, "outcome", outcome)
        t.insert(1, "items", ", ".join(outcome_items))
        t.insert(2, "cronbach_alpha", alpha)
        t.insert(3, "outcome_mean", round(y.mean(), 2))
        t.insert(4, "r_squared", round(model.rsquared, 3))
        tables.append(t)
    return pd.concat(tables, ignore_index=True)


# --------------------------------------------------------------------------- #
# Stage 11 - neighbourhood clustering
# --------------------------------------------------------------------------- #
# Residential density is a neighbourhood characteristic, and each density class
# is represented by only two neighbourhoods. The clustering check therefore asks
# how much of each outcome, and of each model's residual, lies between
# neighbourhoods, and whether the coefficients survive a random intercept for
# neighbourhood. With six clusters the between-neighbourhood variance is poorly
# identified, so both ML and REML estimates are reported.
CLUSTER = "Location"


def _icc(result) -> float:
    tau = float(np.asarray(result.cov_re)[0, 0])
    return tau / (tau + float(result.scale))


def _random_intercept(y, exog, groups, reml: bool):
    # L-BFGS stops on a singular Hessian with these data. Powell converges, and
    # Nelder-Mead reaches the same optimum, so Powell is used throughout.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return sm.MixedLM(pd.Series(y, dtype=float), exog,
                          groups=groups).fit(reml=reml, method="powell",
                                             maxiter=5000)


def _clustering_fits(df: pd.DataFrame, X: pd.DataFrame, col: str):
    groups = df[CLUSTER].astype(int).values
    Xc = sm.add_constant(X).astype(float)
    ones = pd.DataFrame({"const": 1.0}, index=df.index)
    ols = sm.OLS(df[col], Xc).fit()
    return {
        "ols": ols,
        "outcome": _random_intercept(df[col], ones, groups, reml=True),
        "residual": _random_intercept(ols.resid, ones, groups, reml=True),
        "ML": _random_intercept(df[col], Xc, groups, reml=False),
        "REML": _random_intercept(df[col], Xc, groups, reml=True),
    }


def neighbourhood_clustering(df: pd.DataFrame, X: pd.DataFrame,
                             meta=None) -> pd.DataFrame:
    """
    One row per component: the intraclass correlation by neighbourhood for the
    outcome itself, for the OLS residual, and within random-intercept models
    fitted by ML and by REML, and how many of the predictors significant under
    OLS stay significant under each random-intercept fit.
    """
    rows = []
    for label, col in COMPONENTS.items():
        f = _clustering_fits(df, X, col)
        sig_ols = f["ols"].pvalues.drop("const") < 0.05
        row = {
            "component": label,
            "n_neighbourhoods": int(df[CLUSTER].nunique()),
            "icc_outcome": round(_icc(f["outcome"]), 3),
            "icc_ols_residual": round(_icc(f["residual"]), 3),
            "icc_random_intercept_ML": round(_icc(f["ML"]), 3),
            "icc_random_intercept_REML": round(_icc(f["REML"]), 3),
            "n_significant_OLS": int(sig_ols.sum()),
        }
        for fit in ("ML", "REML"):
            p = f[fit].pvalues.reindex(sig_ols.index)
            kept = sig_ols & (p < 0.05)
            row[f"n_kept_{fit}"] = int(kept.sum())
            row[f"lost_under_{fit}"] = "; ".join(
                pretty_label(t, meta) for t in sig_ols.index[sig_ols & ~kept])
        rows.append(row)
    return pd.DataFrame(rows)


def random_intercept_coefficients(df: pd.DataFrame, X: pd.DataFrame,
                                  meta=None) -> pd.DataFrame:
    """Every coefficient under OLS and under random-intercept models (ML and
    REML) with neighbourhood as the grouping factor."""
    rows = []
    for label, col in COMPONENTS.items():
        f = _clustering_fits(df, X, col)
        for term in X.columns:
            row = {"component": label, "predictor": pretty_label(term, meta)}
            for fit in ("ols", "ML", "REML"):
                tag = "OLS" if fit == "ols" else fit
                row[f"B_{tag}"] = round(float(f[fit].params[term]), 3)
                row[f"SE_{tag}"] = round(float(f[fit].bse[term]), 3)
                row[f"p_{tag}"] = round(float(f[fit].pvalues[term]), 4)
            rows.append(row)
    return pd.DataFrame(rows)
