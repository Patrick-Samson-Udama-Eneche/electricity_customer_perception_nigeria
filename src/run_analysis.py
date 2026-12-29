#!/usr/bin/env python3
"""
run_analysis.py
===============
Runs the full analysis and writes all tables and figures to `results/`.

Models are defined in `satisfaction_analysis.py`, affordability calculations in
`energy_poverty.py` and figures in `visualization.py`. This script runs the stages
in order and handles input and output. The notebook calls the same modules.

Usage
-----
    python src/run_analysis.py
    python src/run_analysis.py --allow-incomplete     # dev run on incomplete data

Scope note: metering is outside the scope of this study.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

import satisfaction_analysis as sa          # noqa: E402
import visualization as viz                 # noqa: E402
import energy_poverty as ep                 # noqa: E402
import prepare_dataset as prep              # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

INPUT_HELP = """\
Input formats
-------------
The analysis runs on the ingestion CSV. That is the expected input, the one the
protocol is defined against, and the one archived with each release:

    python src/run_analysis.py                       # uses data/data.csv

If you have an SPSS .sav instead - a newly entered survey, for example - it is
accepted too, provided it uses the same column names and codes as the 2026
survey. It is converted to an ingestion CSV first, and that CSV is written next to
the .sav so it can be inspected, committed and archived:

    python src/run_analysis.py --data data/raw/main_dataset_2026.sav

The conversion is the same code as `src/prepare_dataset.py`, so the two routes
produce identical data. Nothing downstream of the conversion ever reads a .sav.
"""


def resolve_input(data_path: Path, codebook_path: Path):
    """
    Return (csv_path, codebook_path) for the analysis.

    A CSV is passed straight through. A .sav is converted to an ingestion CSV
    (and its codebook derived from the embedded SPSS metadata) before anything
    else happens, so the modelling code only ever sees a CSV.
    """
    if data_path.suffix.lower() == ".csv":
        return data_path, codebook_path

    if data_path.suffix.lower() != ".sav":
        raise ValueError(
            f"Unsupported input '{data_path.name}'. Pass the ingestion CSV "
            "(data/data.csv) or an SPSS .sav in the same column/row format.")

    csv_out = data_path.with_suffix(".csv")
    cb_out = data_path.parent / f"{data_path.stem}_codebook.json"
    print(f"[0/8] SPSS source detected: {data_path.name}")
    print("      Converting to an ingestion CSV before analysis "
          "(the analysis itself only reads CSV).")

    df, codebook, prov, source_note = prep.build_dataset(data_path, None)
    df.to_csv(csv_out, index=False)
    with open(cb_out, "w", encoding="utf-8") as fh:
        json.dump(codebook, fh, indent=2, ensure_ascii=False)

    print(f"      {source_note}")
    print(f"      wrote {csv_out.name} "
          f"({df.shape[0]} x {df.shape[1]}, "
          f"{sum(r['action'] == 'dropped' for r in prov)} columns dropped)")
    print(f"      wrote {cb_out.name}")
    return csv_out, cb_out


def main():
    ap = argparse.ArgumentParser(
        description="Customer-perception OLS pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=INPUT_HELP)
    ap.add_argument("--data", default=ROOT / "data/data.csv",
                    help="Analysis input. Normally the ingestion CSV "
                         "(default: data/data.csv). An SPSS .sav in the same "
                         "column/row format is also accepted and is converted "
                         "to a CSV first - see the note below.")
    ap.add_argument("--codebook", default=ROOT / "data/codebook.json",
                    help="Codebook JSON. Ignored when --data is a .sav, which "
                         "carries its own metadata.")
    ap.add_argument("--out", default=ROOT / "results",
                    help="Output directory (default: results/)")
    ap.add_argument("--allow-incomplete", action="store_true",
                    help="Run even if the validation gate finds blocking "
                         "issues. Outputs are stamped PROVISIONAL.")
    args = ap.parse_args()

    out = Path(args.out)
    tables, figures = out / "tables", out / "figures"
    for d in (tables, figures):
        d.mkdir(parents=True, exist_ok=True)

    # ---- Stage 0: resolve the input --------------------------------------- #
    # The expected input is a CSV. A .sav file is first converted to an ingestion
    # CSV, written next to the source. The analysis then reads that CSV.
    data_path, codebook_path = resolve_input(Path(args.data),
                                             Path(args.codebook))

    # ---- Stage 1: load ---------------------------------------------------- #
    print("[1/11] Loading ...")
    df_raw, meta = sa.load_data(data_path, codebook=codebook_path)
    print(f"      {df_raw.shape[0]} respondents x {df_raw.shape[1]} columns")

    # ---- Stage 2: validation gate ----------------------------------------- #
    print("[2/11] Validation gate ...")
    report = sa.validate_data(df_raw, meta, strict=not args.allow_incomplete)
    report.to_csv(tables / "table1_validation_report.csv", index=False)
    blockers = report[report["severity"] == "BLOCKER"]
    provisional = not blockers.empty
    if provisional:
        n_cells = int(blockers["n_cells"].fillna(0).sum())
        print(f"      !! {len(blockers)} blocking finding(s), {n_cells} cells. "
              "Outputs are PROVISIONAL.")
    else:
        print("      passed - data is complete and internally consistent")

    # ---- Stage 3: clean --------------------------------------------------- #
    print("[3/11] Cleaning (documented corrections, recompute composites) ...")
    df = sa.clean_data(df_raw)

    # ---- Stage 4: redundancy pre-test ------------------------------------- #
    print("[4/11] Geographic redundancy pre-test (Location vs Density) ...")
    red = sa.redundancy_report(df, meta)
    red.to_csv(tables / "table2_redundancy_pretest.csv", index=False)
    for _, r in red.iterrows():
        print(f"      {r['scenario']:36s} max VIF = {r['max_VIF']:>12,.2f}  "
              f"{r['verdict']}")

    # ---- Stage 5: design matrix + collinearity ---------------------------- #
    print("[5/11] Design matrix and collinearity ...")
    X = sa.build_design_matrix(df)
    vif = sa.collinearity_report(X, meta)
    vif.to_csv(tables / "table3_collinearity_vif.csv", index=False)
    print(f"      {X.shape[1]} predictors, max VIF = {vif['VIF'].max():.2f} "
          f"({'all below threshold' if vif['VIF'].max() < sa.VIF_THRESHOLD else 'CHECK'})")

    # ---- Stage 6: descriptives + reliability ------------------------------ #
    print("[6/11] Descriptives and reliability ...")
    sa.sample_characteristics(df, meta).to_csv(
        tables / "table4_sample_characteristics.csv", index=False)
    sa.sample_characteristics_by_density(df, meta).to_csv(
        tables / "table21_sample_characteristics_by_density.csv", index=False)
    sa.item_descriptives(df, meta).to_csv(
        tables / "table5_item_descriptives.csv", index=False)
    rel = sa.reliability_report(df, meta)
    rel.to_csv(tables / "table6_reliability.csv", index=False)
    sub = sa.subscale_reliability(df)
    sub.to_csv(tables / "table22_subscale_reliability.csv", index=False)
    for _, r in sub.iterrows():
        print(f"      {r['subscale']:24s} alpha = {r['cronbach_alpha']:.3f} "
              f"({r['n_items']} items, mean = {r['mean_of_item_means']:.3f})")
    for _, r in rel.iterrows():
        print(f"      {r['construct']:24s} alpha = {r['cronbach_alpha']:.3f} "
              f"({r['n_items']} items)")
    sa.component_correlations(df).to_csv(
        tables / "table7_component_correlations.csv")

    # ---- Stage 7: fit ----------------------------------------------------- #
    print("[7/11] Fitting OLS for each component ...")
    diag_rows = []
    for label, col in sa.COMPONENTS.items():
        model, diag = sa.fit_component(df, X, col)
        sa.coefficient_table(model, meta, X=X, y=df[col]).to_csv(
            tables / f"table8_coefficients_{col}.csv", index=False)
        diag_rows.append({"component": label, **diag})
        (tables / f"summary_{col}.txt").write_text(str(model.summary()),
                                                   encoding="utf-8")
        print(f"      {label:24s} R2={diag['r_squared']:.3f} "
              f"adjR2={diag['adj_r_squared']:.3f} DW={diag['durbin_watson']}")
    pd.DataFrame(diag_rows).to_csv(tables / "table9_diagnostics.csv",
                                   index=False)

    # ---- Stage 8: robustness and sensitivity ------------------------------ #
    print("[8/11] Robustness and sensitivity ...")
    sa.robustness_se_table(df, X, meta).to_csv(
        tables / "table10_robust_se_HC3.csv", index=False)
    infl = sa.influence_sensitivity(df, X, meta)
    infl.to_csv(tables / "table11_influence_sensitivity.csv", index=False)
    ordsens = sa.ordinal_sensitivity(df, meta)
    ordsens.to_csv(tables / "table12_ordinal_sensitivity.csv", index=False)
    sa.item_reliability_detail(df, meta).to_csv(
        tables / "table13_item_reliability.csv", index=False)
    # Report both checks over the predictors that are significant in the
    # reported models. Counting all 80 coefficients would mix these with
    # non-significant terms that cross the threshold.
    hc3 = pd.read_csv(tables / "table10_robust_se_HC3.csv")
    sig = hc3[hc3["sig_classical"]]
    print(f"      HC3: {int(sig['sig_HC3'].sum())} of {len(sig)} significant "
          f"predictors stay significant "
          f"({int((~hc3['sig_classical'] & hc3['sig_HC3']).sum())} "
          "non-significant terms gain, mostly in near-empty cells)")
    isig = infl.merge(hc3[["component", "predictor", "sig_classical"]],
                      on=["component", "predictor"], how="left")
    isig = isig[isig["sig_classical"].fillna(False)]
    print(f"      influence: {int(isig['same_direction'].sum())} of {len(isig)} "
          f"keep sign, {int(isig['same_inference'].sum())} of {len(isig)} keep "
          "significance when influential cases are excluded")

    # ---- Stage 9: energy poverty ------------------------------------------ #
    print("[9/11] Income, expenditure and energy poverty ...")
    # The scheme-dependent tables are written under all three midpoint schemes,
    # which give the ranges reported in the manuscript.
    ep.all_schemes(ep.income_expenditure_table, df).to_csv(
        tables / "table14_income_expenditure.csv", index=False)
    ep.all_schemes(ep.burden_table, df).to_csv(
        tables / "table15_electricity_burden.csv", index=False)
    ep.scheme_values().to_csv(tables / "table15b_midpoint_schemes.csv",
                              index=False)
    bounds = ep.threshold_bounds(df)
    bounds.to_csv(tables / "table16_threshold_bounds.csv", index=False)
    ep.threshold_sensitivity(df).to_csv(
        tables / "table17_threshold_sensitivity.csv", index=False)
    ep.all_schemes(ep.consumption_table, df).to_csv(
        tables / "table18_implied_consumption.csv", index=False)
    ep.median_burden_floor(df).to_csv(
        tables / "table19_median_burden_floor.csv", index=False)
    ep.affordability_summary(df).to_csv(
        tables / "table20_affordability_summary.csv", index=False)
    allr = bounds[bounds.residential_density == "All households"].iloc[0]
    print(f"      above 10% of income: before "
          f"{allr.before_definitely_above_pct}-{allr.before_upper_bound_pct}% "
          f"-> after {allr.after_definitely_above_pct}-"
          f"{allr.after_upper_bound_pct}% (bounds, no imputation)")

    # ---- Stage 10: revision analyses -------------------------------------- #
    print("[10/11] Renewable-energy facets and neighbourhood clustering ...")
    rsens = sa.renewable_index_sensitivity(df, X, meta)
    rsens.to_csv(tables / "table23_renewable_index_sensitivity.csv",
                 index=False)
    clus = sa.neighbourhood_clustering(df, X, meta)
    clus.to_csv(tables / "table24_neighbourhood_clustering.csv", index=False)
    sa.random_intercept_coefficients(df, X, meta).to_csv(
        tables / "table25_random_intercept_coefficients.csv", index=False)
    for _, r in clus.iterrows():
        print(f"      {r['component'][:30]:30s} ICC residual "
              f"{r['icc_ols_residual']:.3f}, ML {r['icc_random_intercept_ML']:.3f}"
              f", REML {r['icc_random_intercept_REML']:.3f}; significant "
              f"{r['n_significant_OLS']} -> {r['n_kept_REML']} under REML")

    # ---- Stage 11: figures ------------------------------------------------ #
    print("[11/11] Rendering figures ...")
    made = viz.render_all(df, X, meta, vif, rel, figures,
                          burden=ep.burden_table(df), bounds=bounds)
    for name in made:
        print(f"      {name}.png / .svg")

    # Show paths relative to the repository so that logs carry no local path.
    shown = (out.resolve().relative_to(ROOT).as_posix()
             if out.resolve().is_relative_to(ROOT) else out.name)
    if provisional:
        (out / "PROVISIONAL.txt").write_text(
            "These outputs were generated with --allow-incomplete.\n"
            "The validation gate reported blocking findings; see "
            "tables/table1_validation_report.csv.\n"
            "Complete the source data and re-run before citing these numbers.\n",
            encoding="utf-8")
        print(f"\nDone - PROVISIONAL. Artefacts in {shown}")
    else:
        (out / "PROVISIONAL.txt").unlink(missing_ok=True)
        print(f"\nDone. Artefacts in {shown}")


if __name__ == "__main__":
    main()
