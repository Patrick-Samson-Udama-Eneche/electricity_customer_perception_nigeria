#!/usr/bin/env python3
"""
prepare_dataset.py
==================
Builds the single analysis-ready ingestion file `data/data.csv` (plus its
`data/codebook.json`) from the as-received export in `data/raw/`.

This step makes structural changes only: it drops columns that carry no data,
removes the metering variable (outside the study scope), recodes EducationLevel to
an ordered scale and adds identifiers. Data-entry corrections are applied later, in
`satisfaction_analysis.clean_data()`, so that they remain visible in code.

Every column dropped or added is written to the provenance table
`results/tables/table0_data_provenance.csv`.

Usage
-----
    python src/prepare_dataset.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

# --------------------------------------------------------------------------- #
# Column plan for the ingestion file
# --------------------------------------------------------------------------- #

DEMOGRAPHICS = [
    "Density", "Location", "Gender", "AgeGroup", "Marital", "Persons",
    "HomeRental", "HouseType", "EducationLevel", "Employment",
    "MonthlyIncome", "BEFOREElectricityCost", "AFTERElectricity",
]

# Item blocks. Note PI7 does not exist in the instrument: the Perceived-Impact
# block runs PI1-PI6 and PI8-PI11, which is 10 items, not 11.
ITEM_BLOCKS = {
    "ConsumerSatisfaction": [f"C{i}" for i in range(1, 11)],
    "AnovaP": [f"P{i}" for i in range(1, 11)],
    "AnovaPI": ["PI1", "PI2", "PI3", "PI4", "PI5", "PI6",
                "PI8", "PI9", "PI10", "PI11"],
    "AnovaR": [f"R{i}" for i in range(1, 11)],
}

# Dropped, with the reason recorded in the provenance table.
DROP_METERING = ["MeteringSystem"]
DROP_SUPPORT = [f"S{i}" for i in range(1, 11)]
DROP_SECTION_HEADERS = ["ConsumersSatisfaction", "PostRemovalBehavior",
                        "PercievedImpact", "RenewableUptake",
                        "SupportInstrument"]
DROP_SPACERS = ["xx", "xxx", "XXXXX", "XXXXXX", "XXXXXXXXXX"]

DROP_REASONS = {
    **{c: "Project decision: all metering/meterage content removed from the "
          "study. Codes 4 and 5 also occurred in the data with no codebook "
          "label, and code 2 (Post-Paid) never occurred."
       for c in DROP_METERING},
    **{c: "Support-Instrument block: 302 of 309 respondents (97.7%) gave no "
          "response on any S item. Unusable as a construct."
       for c in DROP_SUPPORT},
    **{c: "SPSS section-header column: 100% empty, carries no data."
       for c in DROP_SECTION_HEADERS},
    **{c: "SPSS layout spacer column: no substantive data."
       for c in DROP_SPACERS},
}

# Calendar year of data collection (fieldwork February 2026).
SURVEY_YEAR = "2026"

# The first export of the same survey. The final source file was revised from it
# by the data owner; build_dataset() lists every revised cell in the provenance
# table so the change from one to the other stays traceable.
SUPERSEDED_EXPORT = "data_original.csv"

# Codebook corrections applied to the labels in the source file, for codes that the
# SPSS metadata does not cover. Each is recorded in the provenance table.
#
# Persons: the source labels topped out at 6 = "6 or more Persons", but seven
# respondents are coded 7 - which that label contradicts. The scale is extended
# rather than collapsed, so the 6- and 7-person households stay distinguishable.
# NOTE: this changes a codebook definition the protocol lists as frozen
# (protocol/PROTOCOL.md section 1). It is recorded in the survey log; later surveys must
# use this extended scale, not the original.
CODEBOOK_OVERRIDES = {
    "Persons": {
        "6.0": "6 Persons",
        "7.0": "7 or more Persons",
    },
    "EducationLevel": {
        "6.0": "No formal education",
    },
    "Location": {
        "6.0": "Emene",
    },
}

# Ordinal recodes applied at preparation time so the ingestion file carries a
# coherent ordering. Each is recorded in the provenance table, and the value
# labels move with the codes.
#
# EducationLevel: the source coded 1 = SSCE ... 5 = PhD but 6 = no formal
# education, so the lowest attainment carried the highest score. Any model that
# enters education as an ordinal score therefore ranked respondents with no
# schooling above doctorate holders. Renumbering to 0 = no formal education
# restores monotonicity. No category is merged, dropped or renamed.
ORDINAL_RECODES = {
    "EducationLevel": {6: 0},
}

RECODE_REASONS = {
    "EducationLevel": (
        "Recoded 6 -> 0 so the scale is monotone (0 = no formal education, "
        "1 = SSCE, 2 = OND/NCE, 3 = HND/BSc, 4 = Masters, 5 = PhD). In the "
        "source, 'no formal education' was coded 6, above PhD, which inverts "
        "the ordering for any model entering education as a score. All six "
        "categories are retained; only the numbering changes."),
}

OVERRIDE_REASONS = {
    "Persons": ("Value labels extended: 6 was labelled '6 or more Persons', "
                "which is contradicted by the 7 respondents coded 7. Relabelled "
                "6 = '6 Persons' and 7 = '7 or more Persons' so the scale covers "
                "every code present. Changes a frozen codebook definition; "
                "recorded in the survey log in protocol/PROTOCOL.md."),
    "Location": (
        "Neighbourhood 6 relabelled from 'Asata' to 'Emene'. Fieldwork was "
        "conducted in Emene; the source file carried the wrong neighbourhood "
        "name for this code. Confirmed by the data owner. No record changes "
        "stratum: Emene is a high-density neighbourhood, as Asata was coded."),
    "EducationLevel": (
        "Label 6 renamed from 'None' to 'No formal education'. The literal "
        "string 'None' is parsed as a missing value by pandas and most other "
        "CSV readers, so the category silently vanished from downstream tables "
        "(4 respondents, 1.3%). The rename carries the same meaning and is "
        "unambiguous to both readers and software."),
}


def read_source(raw: Path, raw_codebook: Path | None):
    """
    Read the as-received source, from either the SPSS .sav or the CSV export.

    The .sav is the preferred source because it carries its own metadata: value
    labels, variable labels and measure levels are read straight out of the file,
    so the ingestion CSV and the codebook are generated in one step. The CSV route needs the separate
    JSON codebook to supply the same information.
    """
    if raw.suffix.lower() == ".sav":
        import pyreadstat
        df_raw, meta = pyreadstat.read_sav(str(raw))
        cb_raw = {
            "value_labels": {
                var: {str(float(k)): v for k, v in labels.items()}
                for var, labels in meta.variable_value_labels.items()
            },
            "measure": dict(meta.variable_measure),
            "variable_labels": dict(meta.column_names_to_labels),
        }
        return df_raw, cb_raw, "SPSS .sav (metadata read from the file)"

    df_raw = pd.read_csv(raw)
    if raw_codebook is None or not Path(raw_codebook).exists():
        raise FileNotFoundError(
            f"CSV source {raw.name} needs a JSON codebook; none found at "
            f"{raw_codebook}. Point --raw at the .sav instead, which carries "
            "its own metadata.")
    with open(raw_codebook, encoding="utf-8") as fh:
        cb_raw = json.load(fh)
    return df_raw, cb_raw, f"CSV export + {Path(raw_codebook).name}"


def _item_range(items):
    """'PI1-PI6, PI8-PI11' rather than 'PI1-PI11', which would imply PI7."""
    prefix = items[0].rstrip("0123456789")
    nums = [int(i[len(prefix):]) for i in items]
    runs, start = [], nums[0]
    for a, b in zip(nums, nums[1:] + [None]):
        if b != a + 1:
            runs.append(f"{prefix}{start}" if start == a
                        else f"{prefix}{start}-{prefix}{a}")
            start = b
    return ", ".join(runs)


def source_revisions(final: pd.DataFrame, superseded: Path, columns):
    """
    Provenance rows for every cell that differs between the first export and
    the final source file, counted per column and by kind of change. Returns an
    empty list when the first export is not present.
    """
    if not Path(superseded).exists():
        return []
    first = pd.read_csv(superseded)
    if len(first) != len(final):
        return []
    rows = []
    for col in columns:
        if col not in first.columns or col not in final.columns:
            continue
        a, b = first[col], final[col]
        changed = ~((a == b) | (a.isna() & b.isna()))
        if not changed.any():
            continue
        blank = int((changed & a.isna()).sum())
        zero = int((changed & (a == 0)).sum())
        other = int(changed.sum()) - blank - zero
        parts = []
        if blank:
            parts.append(f"{blank} blank in the first export, now a recorded "
                         "response")
        if zero:
            parts.append(f"{zero} coded 0 (below the 1-5 scale) in the first "
                         "export, now a recorded response")
        if other:
            pairs = (pd.Series(list(zip(a[changed & a.notna() & (a != 0)],
                                        b[changed & a.notna() & (a != 0)])))
                     .value_counts())
            parts.append(f"{other} changed value ("
                         + ", ".join(f"{int(x)} -> {int(y)}"
                                     for (x, y) in pairs.index) + ")")
        rows.append({
            "column": col, "action": "revised at source",
            "cells": int(changed.sum()),
            "reason": "Differs between the first export (data/raw/"
                      f"{Path(superseded).name}) and the final source file: "
                      + "; ".join(parts) + ". Entered by the data owner before "
                      "analysis; the analysis reads the final file."})
    return rows


def build_dataset(raw: Path, raw_codebook: Path | None):
    """Return (dataframe, codebook, provenance_rows, source_note)."""
    df_raw, cb_raw, source_note = read_source(Path(raw), raw_codebook)

    prov = []

    def note(column, action, reason, cells=""):
        prov.append({"column": column, "action": action,
                     "cells_affected": cells, "reason": reason})

    for col in DROP_METERING + DROP_SUPPORT + DROP_SECTION_HEADERS + DROP_SPACERS:
        if col in df_raw.columns:
            note(col, "dropped", DROP_REASONS[col],
                 int(df_raw[col].notna().sum()))

    # ---- assemble in a readable order: ids, demographics, then each construct
    #
    # The composite columns are optional in the source. If the source carries
    # them they are passed through and the validation gate later checks they
    # agree with their items; if it does not, they are computed here as the mean
    # of the items. Either way `clean_data()` recomputes them before modelling,
    # so the analysis is identical in both cases.
    keep = list(DEMOGRAPHICS)
    computed_composites = []
    for composite, items in ITEM_BLOCKS.items():
        keep += items
        if composite in df_raw.columns:
            keep.append(composite)
        else:
            computed_composites.append(composite)

    missing = [c for c in keep if c not in df_raw.columns]
    if missing:
        raise KeyError(f"Expected columns absent from {raw}: {missing}")

    df = df_raw[keep].copy()

    for composite in computed_composites:
        items = ITEM_BLOCKS[composite]
        df[composite] = df[items].mean(axis=1)
        note(composite, "computed",
             f"Not present in the source; computed as the mean of its "
             f"{len(items)} items ({_item_range(items)}). Sources that do "
             "store this column are passed through unchanged and checked "
             "against their items by the validation gate.", len(df))

    df.insert(0, "respondent_id",
              [f"R{i:03d}" for i in range(1, len(df) + 1)])
    note("respondent_id", "added",
         "Sequential surrogate identifier generated from row order. Not "
         "derived from any respondent attribute and not linkable to any "
         "individual; added so that individual records can be "
         "referenced.", len(df))

    df.insert(1, "survey_year", SURVEY_YEAR)
    note("survey_year", "added",
         f"Survey year: {SURVEY_YEAR}, the calendar year of data collection "
         "(fieldwork February 2026).", len(df))

    for row in source_revisions(df_raw, Path(raw).parent / SUPERSEDED_EXPORT,
                                keep):
        note(**row)

    # ---- codebook, filtered in step with the data
    def filt(section):
        return {k: v for k, v in cb_raw.get(section, {}).items()
                if k in df.columns}

    codebook = {
        "value_labels": filt("value_labels"),
        "measure": filt("measure"),
        "variable_labels": filt("variable_labels"),
        "notes": {
            "anonymisation": (
                "The dataset was anonymised prior to deposition. No direct or "
                "indirect personal identifiers were collected or retained; "
                "geographic information is recorded only at neighbourhood "
                "level, and record identifiers are sequential surrogates that "
                "cannot be linked to individual respondents."),
            "PI7": (
                "PI7 does not exist. The Perceived-Impact block comprises "
                "PI1-PI6 and PI8-PI11 (10 items); the numbering gap originates "
                "in the instrument, not in data loss."),
            "metering": (
                "The MeteringSystem variable has been removed from this study "
                "and is not present in this file, in the codebook, or in any "
                "model. Item P6 is retained by design: it measures a "
                "consumption-limiting behaviour, and the pre-paid meter "
                "appears in its wording only as the mechanism by which that "
                "behaviour occurs. P6 is therefore the only remaining "
                "reference to metering anywhere in the dataset."),
            "uncorrected_values": (
                "This file preserves the values as collected. The documented "
                "data-entry corrections (C10 = 13 -> 3; HomeRental = 6 -> 3) "
                "are applied in code by satisfaction_analysis.clean_data(), "
                "not here."),
        },
    }

    # measure levels: the composites are scale, everything else ordinal/nominal
    for composite in ITEM_BLOCKS:
        codebook["measure"][composite] = "scale"

    # apply the documented codebook overrides
    for var, labels in CODEBOOK_OVERRIDES.items():
        if var not in df.columns:
            continue
        before = dict(codebook["value_labels"].get(var, {}))
        codebook["value_labels"].setdefault(var, {}).update(labels)
        changed = {k: v for k, v in labels.items() if before.get(k) != v}
        if changed:
            note(var, "value labels amended", OVERRIDE_REASONS[var],
                 len(changed))

    # apply the documented ordinal recodes LAST, so the label overrides above
    # have already settled, then move the value labels with the codes
    for var, mapping in ORDINAL_RECODES.items():
        if var not in df.columns:
            continue
        n_changed = int(df[var].isin(mapping).sum())
        df[var] = df[var].replace(mapping)
        labels = codebook["value_labels"].get(var, {})
        codebook["value_labels"][var] = {
            str(float(mapping.get(int(float(k)), int(float(k))))): v
            for k, v in sorted(labels.items(),
                               key=lambda kv: mapping.get(int(float(kv[0])),
                                                          int(float(kv[0]))))
        }
        note(var, "recoded", RECODE_REASONS[var], n_changed)

    return df, codebook, prov, source_note


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parent.parent
    ap.add_argument("--raw", default=root / "data/raw/main_dataset_final.sav",
                    help="As-received source: the SPSS .sav (preferred - carries "
                         "its own metadata) or the CSV export.")
    ap.add_argument("--raw-codebook",
                    default=root / "data/raw/codebook_original.json",
                    help="JSON codebook. Required only for the CSV route; "
                         "ignored for .sav.")
    ap.add_argument("--out-csv", default=root / "data/data.csv")
    ap.add_argument("--out-codebook", default=root / "data/codebook.json")
    ap.add_argument("--provenance",
                    default=root / "results/tables/table0_data_provenance.csv")
    args = ap.parse_args()

    df, codebook, prov, source_note = build_dataset(Path(args.raw),
                                                    Path(args.raw_codebook))

    for p in (args.out_csv, args.out_codebook, args.provenance):
        Path(p).parent.mkdir(parents=True, exist_ok=True)

    df.to_csv(args.out_csv, index=False)
    with open(args.out_codebook, "w", encoding="utf-8") as fh:
        json.dump(codebook, fh, indent=2, ensure_ascii=False)
    pd.DataFrame(prov).to_csv(args.provenance, index=False)

    print(f"Source read:            {Path(args.raw).name}  [{source_note}]")
    print(f"Ingestion file written: {Path(args.out_csv).name}")
    print(f"  {df.shape[0]} respondents x {df.shape[1]} columns "
          f"({sum(r['action'] == 'dropped' for r in prov)} columns dropped, "
          "2 added)")
    print(f"Codebook written:       {Path(args.out_codebook).name}")
    print(f"Provenance written:     {Path(args.provenance).name}")


if __name__ == "__main__":
    main()
