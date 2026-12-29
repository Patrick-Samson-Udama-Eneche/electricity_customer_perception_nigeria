"""
energy_poverty.py
=================
Expenditure-based analysis of the tariff reform: household income, electricity
expenditure before and after the increase, the share of income this represents,
and the electricity it buys.

The Likert constructs measure what households report about the reform. Income and
electricity expenditure provide a separate, monetary measure of affordability.

Banded data
-----------
Income and expenditure were collected in bands. Three kinds of statistic follow:

1. Medians. The band containing the median observation is identified without
   assuming values within bands.

2. Means and ratios. These need one value per band. They are reported under three
   schemes: lower band edges, midpoints and upper band edges.

3. Threshold shares. Each household's income and expenditure lie in known
   intervals, so its burden does too. A household is classified as definitely
   above a threshold, definitely at or below it, or indeterminate. These bounds
   hold for any values within the bands.

Benchmarks
----------
Implied consumption is compared with two published thresholds. No suitable Nigerian
household average was found. National electricity consumption per capita cannot be converted to
household consumption by multiplying by household size: it covers all sectors
and divides by the whole population, including those without access.

Authors: P.S.U. Eneche and C.C. Okafor
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Band edges, transcribed from the codebook value labels.
# `np.inf` marks an open-ended top band.
# --------------------------------------------------------------------------- #
INCOME_BANDS = {
    1: (0, 100_000), 2: (101_000, 200_000), 3: (201_000, 300_000),
    4: (301_000, 500_000), 5: (500_000, 700_000), 6: (700_000, np.inf),
}
BEFORE_BANDS = {
    1: (0, 10_000), 2: (10_001, 20_000), 3: (20_001, 30_000),
    4: (30_001, 40_000), 5: (40_001, 50_000), 6: (50_000, np.inf),
}
AFTER_BANDS = {
    1: (10_001, 20_000), 2: (20_001, 40_000), 3: (40_001, 60_000),
    4: (60_001, 80_000), 5: (80_001, np.inf),
}

# The open-ended bands read "up to" and "or more", matching the codebook labels
# ("N 100,000 and below", "N 80,001 and above").
BAND_LABELS = {
    "MonthlyIncome": {1: "N100k or less", 2: "N101-200k", 3: "N201-300k",
                      4: "N301-500k", 5: "N500-700k", 6: "N700k or more"},
    "BEFOREElectricityCost": {1: "N10k or less", 2: "N10-20k", 3: "N20-30k",
                              4: "N30-40k", 5: "N40-50k", 6: "N50k or more"},
    "AFTERElectricity": {1: "N10-20k", 2: "N20-40k", 3: "N40-60k",
                         4: "N60-80k", 5: "N80k or more"},
}

DENSITY = {1: "Low density", 2: "Medium density", 3: "High density"}

# Three schemes for the value assigned to each band. "pos" is the position used
# within closed bands (0 = lower edge, 0.5 = midpoint, 1 = upper edge). The other
# entries are assumed values for the open-ended bands and for the lowest income
# band. City-wide, "low" gives the lowest burden and "high" the highest.
MIDPOINT_SCHEMES = {
    "low":     {"income_open": 1_000_000, "income_b1": 100_000,
                "before_open": 55_000, "after_open": 90_000, "pos": 0.0},
    "central": {"income_open": 850_000, "income_b1": 75_000,
                "before_open": 65_000, "after_open": 100_000, "pos": 0.5},
    "high":    {"income_open": 800_000, "income_b1": 50_000,
                "before_open": 80_000, "after_open": 130_000, "pos": 1.0},
}

# Published benchmarks for implied household consumption.
IEA_URBAN_ACCESS_KWH_PC_YR = 100      # IEA access threshold, urban
MEM_HOUSEHOLD_KWH_PC_YR = 300         # Modern Energy Minimum, household share
MEM_TOTAL_KWH_PC_YR = 1_000           # Modern Energy Minimum, incl. non-household

TARIFF_AFTER = 209.50                 # NGN/kWh, Band A from July 2024
TARIFF_BEFORE = 68.00                 # NGN/kWh, Band A before April 2024


def _edges(df, col, bands):
    lo = df[col].map(lambda v: bands[int(v)][0]).astype(float)
    hi = df[col].map(lambda v: bands[int(v)][1]).astype(float)
    return lo, hi


def _midpoint(df, col, bands, scheme, open_key, b1_override=None):
    s = MIDPOINT_SCHEMES[scheme]
    out = []
    for v in df[col]:
        lo, hi = bands[int(v)]
        if np.isinf(hi):
            out.append(s[open_key])
        elif b1_override is not None and lo == 0:
            out.append(s[b1_override])
        else:
            out.append(lo + (hi - lo) * s["pos"] if s["pos"] != 0.5
                       else (lo + hi) / 2)
    return pd.Series(out, index=df.index, dtype=float)


def prepare(df: pd.DataFrame, scheme: str = "central") -> pd.DataFrame:
    """Attach band edges and midpoint values for one scheme."""
    d = df.copy()
    d["density"] = d["Density"].map(DENSITY)
    d["inc_lo"], d["inc_hi"] = _edges(d, "MonthlyIncome", INCOME_BANDS)
    d["bef_lo"], d["bef_hi"] = _edges(d, "BEFOREElectricityCost", BEFORE_BANDS)
    d["aft_lo"], d["aft_hi"] = _edges(d, "AFTERElectricity", AFTER_BANDS)
    d["income"] = _midpoint(d, "MonthlyIncome", INCOME_BANDS, scheme,
                            "income_open", "income_b1")
    d["before"] = _midpoint(d, "BEFOREElectricityCost", BEFORE_BANDS, scheme,
                            "before_open")
    d["after"] = _midpoint(d, "AFTERElectricity", AFTER_BANDS, scheme,
                           "after_open")
    d["burden_before"] = 100 * d["before"] / d["income"]
    d["burden_after"] = 100 * d["after"] / d["income"]
    d["kwh_before"] = d["before"] / TARIFF_BEFORE
    d["kwh_after"] = d["after"] / TARIFF_AFTER
    return d


def all_schemes(table_fn, df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """Stack one table under every midpoint scheme, with the scheme as the first
    column, so that the effect of the assumption can be compared."""
    parts = [table_fn(df, scheme=s, **kwargs).assign(midpoint_scheme=s)
             for s in MIDPOINT_SCHEMES]
    out = pd.concat(parts, ignore_index=True)
    return out[["midpoint_scheme"] + [c for c in out.columns
                                      if c != "midpoint_scheme"]]


def scheme_values() -> pd.DataFrame:
    """The value assigned to each open-ended or lowest band under each scheme,
    and the position used within the closed bands."""
    rows = []
    for s, v in MIDPOINT_SCHEMES.items():
        rows.append({
            "midpoint_scheme": s,
            "closed_bands": {0.0: "lower edge", 0.5: "midpoint",
                             1.0: "upper edge"}[v["pos"]],
            "income_N100k_or_less": v["income_b1"],
            "income_N700k_or_more": v["income_open"],
            "before_N50k_or_more": v["before_open"],
            "after_N80k_or_more": v["after_open"],
        })
    return pd.DataFrame(rows)


def income_expenditure_table(df: pd.DataFrame,
                             scheme: str = "central") -> pd.DataFrame:
    """
    Median band (exact) and midpoint mean for income and for electricity
    expenditure before and after the increase, by residential density.
    """
    d = prepare(df, scheme)
    rows = []
    for dens, g in list(d.groupby("density")) + [("All households", d)]:
        rows.append({
            "residential_density": dens,
            "n": len(g),
            "median_income_band": BAND_LABELS["MonthlyIncome"][
                int(g.MonthlyIncome.median())],
            "mean_income_NGN": round(g.income.mean()),
            "median_before_band": BAND_LABELS["BEFOREElectricityCost"][
                int(g.BEFOREElectricityCost.median())],
            "mean_before_NGN": round(g.before.mean()),
            "median_after_band": BAND_LABELS["AFTERElectricity"][
                int(g.AFTERElectricity.median())],
            "mean_after_NGN": round(g.after.mean()),
        })
    order = ["Low density", "Medium density", "High density", "All households"]
    return (pd.DataFrame(rows).set_index("residential_density")
            .reindex(order).reset_index())


def burden_table(df: pd.DataFrame, scheme: str = "central") -> pd.DataFrame:
    """Electricity expenditure as a percentage of income, by density."""
    d = prepare(df, scheme)
    rows = []
    for dens, g in list(d.groupby("density")) + [("All households", d)]:
        rows.append({
            "residential_density": dens,
            "n": len(g),
            "mean_burden_before_pct": round(g.burden_before.mean(), 1),
            "median_burden_before_pct": round(g.burden_before.median(), 1),
            "mean_burden_after_pct": round(g.burden_after.mean(), 1),
            "median_burden_after_pct": round(g.burden_after.median(), 1),
        })
    order = ["Low density", "Medium density", "High density", "All households"]
    return (pd.DataFrame(rows).set_index("residential_density")
            .reindex(order).reset_index())


def threshold_bounds(df: pd.DataFrame, threshold: float = 0.10) -> pd.DataFrame:
    """
    Share of households spending more than `threshold` of income on electricity,
    bounded by the band edges, without imputation.

    A household is `definitely above` when even its lowest possible expenditure
    exceeds the threshold share of its highest possible income, and `definitely
    at or below` when even its highest possible expenditure does not exceed the
    threshold share of its lowest possible income. Everything else is
    `indeterminate`.
    """
    d = prepare(df)

    def classify(e_lo, e_hi, i_lo, i_hi):
        above = e_lo > threshold * i_hi
        below = (e_hi <= threshold * i_lo) & (i_lo > 0)
        return np.where(above, "above",
                        np.where(below, "below", "indeterminate"))

    d["cls_before"] = classify(d.bef_lo, d.bef_hi, d.inc_lo, d.inc_hi)
    d["cls_after"] = classify(d.aft_lo, d.aft_hi, d.inc_lo, d.inc_hi)

    rows = []
    for dens, g in list(d.groupby("density")) + [("All households", d)]:
        n = len(g)
        row = {"residential_density": dens, "n": n}
        for tag, c in [("before", "cls_before"), ("after", "cls_after")]:
            vc = g[c].value_counts()
            lo = 100 * vc.get("above", 0) / n
            hi = 100 * (vc.get("above", 0) + vc.get("indeterminate", 0)) / n
            row[f"{tag}_definitely_above_pct"] = round(lo, 1)
            row[f"{tag}_upper_bound_pct"] = round(hi, 1)
            row[f"{tag}_indeterminate_pct"] = round(
                100 * vc.get("indeterminate", 0) / n, 1)
        rows.append(row)
    order = ["Low density", "Medium density", "High density", "All households"]
    return (pd.DataFrame(rows).set_index("residential_density")
            .reindex(order).reset_index())


def threshold_sensitivity(df: pd.DataFrame,
                          threshold: float = 0.10) -> pd.DataFrame:
    """
    Point-estimate share above the threshold under each midpoint scheme, with
    the bounds from the band edges for comparison.
    """
    rows = []
    for scheme in MIDPOINT_SCHEMES:
        d = prepare(df, scheme)
        rows.append({
            "midpoint_scheme": scheme,
            "before_above_pct": round(100 * (d.burden_before > 100 * threshold).mean(), 1),
            "after_above_pct": round(100 * (d.burden_after > 100 * threshold).mean(), 1),
        })
    b = threshold_bounds(df, threshold)
    allrow = b[b.residential_density == "All households"].iloc[0]
    rows.append({
        "midpoint_scheme": "bounds (no imputation)",
        "before_above_pct": f"{allrow.before_definitely_above_pct}-{allrow.before_upper_bound_pct}",
        "after_above_pct": f"{allrow.after_definitely_above_pct}-{allrow.after_upper_bound_pct}",
    })
    return pd.DataFrame(rows)


def consumption_table(df: pd.DataFrame, household_size: float = 5.06,
                      scheme: str = "central") -> pd.DataFrame:
    """
    Electricity purchased, implied by expenditure and the Band A unit rate, and
    compared against published per-capita thresholds.

    The implied figures are an **upper bound** on consumption: any VAT, fixed
    charge or arrears repayment included in the reported amount buys no energy,
    so the true kWh is at or below these values.
    """
    d = prepare(df, scheme)
    rows = []
    for dens, g in list(d.groupby("density")) + [("All households", d)]:
        kwh_mo = g.kwh_after.mean()
        kwh_yr = kwh_mo * 12
        rows.append({
            "residential_density": dens,
            "n": len(g),
            "mean_kWh_month_before": round(g.kwh_before.mean()),
            "mean_kWh_month_after": round(kwh_mo),
            "mean_kWh_year_after": round(kwh_yr),
            "kWh_per_capita_year": round(kwh_yr / household_size),
            "vs_IEA_urban_100": "above" if kwh_yr / household_size
                                > IEA_URBAN_ACCESS_KWH_PC_YR else "below",
            "vs_MEM_household_300": "above" if kwh_yr / household_size
                                    > MEM_HOUSEHOLD_KWH_PC_YR else "below",
        })
    order = ["Low density", "Medium density", "High density", "All households"]
    return (pd.DataFrame(rows).set_index("residential_density")
            .reindex(order).reset_index())


def affordability_summary(df: pd.DataFrame,
                          scheme: str = "central") -> pd.DataFrame:
    """
    The compact main-text table: median income, median electricity expenditure
    before and after, and median burden before and after, by density.

    Combines the income and burden tables into the layout used in the manuscript.
    """
    inc = income_expenditure_table(df, scheme).set_index("residential_density")
    bur = burden_table(df, scheme).set_index("residential_density")
    out = pd.DataFrame({
        "n": inc["n"],
        "median_income_band": inc["median_income_band"],
        "median_expenditure_before_band": inc["median_before_band"],
        "median_expenditure_after_band": inc["median_after_band"],
        "median_burden_before_pct": bur["median_burden_before_pct"],
        "median_burden_after_pct": bur["median_burden_after_pct"],
    })
    return out.reset_index()


def median_burden_floor(df: pd.DataFrame) -> pd.DataFrame:
    """
    The minimum burden implied for the median household in each density band,
    computed from band edges alone: lowest expenditure in the median
    expenditure band, over the highest income in the median income band.

    No imputation is used.
    """
    d = prepare(df)
    rows = []
    for dens, g in list(d.groupby("density")) + [("All households", d)]:
        inc_hi = INCOME_BANDS[int(g.MonthlyIncome.median())][1]
        inc_hi = inc_hi if np.isfinite(inc_hi) else np.nan
        bef_lo = BEFORE_BANDS[int(g.BEFOREElectricityCost.median())][0]
        aft_lo = AFTER_BANDS[int(g.AFTERElectricity.median())][0]
        rows.append({
            "residential_density": dens,
            "median_income_band": BAND_LABELS["MonthlyIncome"][
                int(g.MonthlyIncome.median())],
            "median_before_band": BAND_LABELS["BEFOREElectricityCost"][
                int(g.BEFOREElectricityCost.median())],
            "min_burden_before_pct": round(100 * bef_lo / inc_hi, 1)
            if inc_hi == inc_hi else np.nan,
            "median_after_band": BAND_LABELS["AFTERElectricity"][
                int(g.AFTERElectricity.median())],
            "min_burden_after_pct": round(100 * aft_lo / inc_hi, 1)
            if inc_hi == inc_hi else np.nan,
        })
    order = ["Low density", "Medium density", "High density", "All households"]
    return (pd.DataFrame(rows).set_index("residential_density")
            .reindex(order).reset_index())
