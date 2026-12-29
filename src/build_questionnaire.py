#!/usr/bin/env python3
"""
build_questionnaire.py
======================
Generates `protocol/QUESTIONNAIRE.md` from `data/codebook.json`. Run it after any
change to the codebook.

Usage
-----
    python src/build_questionnaire.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import satisfaction_analysis as sa          # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

DEMOGRAPHICS = ["Density", "Location", "Gender", "AgeGroup", "Marital",
                "Persons", "HomeRental", "HouseType", "EducationLevel",
                "Employment", "MonthlyIncome", "BEFOREElectricityCost",
                "AFTERElectricity"]

# Section titles use the construct names of the manuscript. The SPSS source file
# carries older header labels for the same blocks. These are given in the text so
# that the two can be matched.
SECTIONS = [
    ("Section 2. Consumer satisfaction", "ConsumerSatisfaction",
     "Satisfaction with price, supply and service quality since the tariff "
     "increase. Source-file header: `ConsumersSatisfaction`."),
    ("Section 3. Post-subsidy removal behaviour", "AnovaP",
     "Changes in household electricity use since the tariff increase. "
     "Source-file header: `PostRemovalBehavior`."),
    ("Section 4. Perceived impact", "AnovaPI",
     "Perceived effect of the tariff increase on household welfare and "
     "expenditure. Source-file header: `PercievedImpact`."),
    ("Section 5. Renewable-energy perceptions, intentions and uptake readiness",
     "AnovaR",
     "Perceptions of, intentions towards, and readiness to adopt solar PV and "
     "battery storage. We analyse this block as a formative index, not a "
     "reflective scale (α = .625), and report each facet separately in "
     "`table23_renewable_index_sensitivity.csv`. Source-file header: "
     "`RenewableUptake`."),
]


def build(codebook_path: Path) -> str:
    cb = json.loads(codebook_path.read_text(encoding="utf-8"))
    vl, lab = cb["value_labels"], cb["variable_labels"]
    L = []

    L += ["# Survey Instrument: Item Bank\n",
          "we generate this file from `data/codebook.json` with "
          "`src/build_questionnaire.py`",
          "and regenerate it after any change to the codebook.\n",
          "> **Scope.** Metering is outside the scope of this study.",
          "> The `MeteringSystem` variable is not part of the instrument as we "
          "analyse it.\n",
          "> **Fixed items.** In later surveys, we do not",
          "> renumber or reword an existing item code or response scale; new "
          "items append",
          "> with new codes. See `protocol/PROTOCOL.md`.\n",
          "---\n",
          "## Section 1. Household and dwelling characteristics\n",
          "Single response per item.\n"]

    for v in DEMOGRAPHICS:
        L.append(f"**{v}**\n")
        opts = vl.get(v, {})
        for k in sorted(opts, key=float):
            L.append(f"- `{int(float(k))}`: {opts[k]}")
        L.append("")

    scale = vl.get("C1", {})
    scale_line = ", ".join(f"`{int(float(k))}` {scale[k]}"
                           for k in sorted(scale, key=float))

    for title, comp, blurb in SECTIONS:
        items = sa.ITEMS[comp]
        L += [f"## {title}\n", f"{blurb}\n",
              f"Response scale (all {len(items)} items): {scale_line}\n",
              f"Composite score `{comp}` = mean of the {len(items)} item "
              "responses.\n",
              "| Code | Item |", "|---|---|"]
        for it in items:
            L.append(f"| `{it}` | {lab.get(it, '').strip()} |")
        L.append("")
        if comp == "AnovaPI":
            L += ["> **Note.** `PI7` does not exist. The block runs PI1–PI6 and "
                  "PI8–PI11", "> (10 items). The numbering gap originates in the "
                  "instrument, not in", "> data loss.\n"]
        if comp == "AnovaP":
            L += ["> **Note.** `P6` references a pre-paid meter. We retain it "
                  "because it", "> measures a consumption-limiting behaviour. The "
                  "meter appears only as", "> the mechanism. It is the sole "
                  "remaining reference to metering.\n"]

    L += ["---\n", "## Items collected but excluded from analysis\n",
          "- **`S1`–`S10` (Support Instruments):** a ten-item block on policy "
          "support",
          "  measures. 302 of 309 respondents (97.7%) left the entire block "
          "blank, so it",
          "  is unusable as a construct and we drop it at ingestion. Before we "
          "reinstate it in a",
          "  future survey, we need to establish why it was "
          "not answered.",
          "- **`MeteringSystem`:** outside the scope of this study.\n"]
    return "\n".join(L)


if __name__ == "__main__":
    text = build(ROOT / "data" / "codebook.json")
    out = ROOT / "protocol" / "QUESTIONNAIRE.md"
    out.write_text(text, encoding="utf-8")
    print(f"{out.relative_to(ROOT).as_posix()} written ({len(text.splitlines())} lines)")
