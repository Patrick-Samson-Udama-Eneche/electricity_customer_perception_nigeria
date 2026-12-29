# Electricity Customer Perception in Enugu, Southeast Nigeria

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25754347.svg)](https://doi.org/10.5281/zenodo.25754347)

We analyse household perceptions of the April 2024 Band A electricity tariff
increase, using a survey of **309 households in six Enugu neighbourhoods**
(fieldwork February 2026), and every step can be reproduced from this
repository.

We model four components separately by OLS: **consumer satisfaction**,
**post-subsidy removal behaviour**, **perceived impact**, and **renewable-energy
perceptions, intentions and uptake readiness** (the renewable-energy index, for
short). We also estimate how much of their income households spend on
electricity, from the income and expenditure bands the survey recorded.

## Purpose

Tariffs in Nigeria are reviewed regularly, but household responses to them are
rarely measured on a regular basis. We designed this survey for annual
repetition, so that changes in household responses can be estimated from year to
year and located by area and household type.

- **Comparability.** The item bank, response scale and demographic codes are
  fixed in [`protocol/PROTOCOL.md`](protocol/PROTOCOL.md). The protocol also sets
  out how we will compare survey years: a confidence interval on the difference
  between years, and a test of the year × predictor interaction. The repository
  holds the 2026 survey only, so these comparisons are not yet implemented in the
  code.
- **Transferability.** The instrument and pipeline can be applied in another
  distribution company's franchise area by changing the sampling frame. The
  results reported here apply to the six surveyed neighbourhoods.
- **Extension.** The models use demographic and dwelling characteristics only and
  explain 24–46% of the variance. Candidate additions are measured supply hours,
  appliance stock and informal-sector income.

> **Scope.** Metering is outside the scope of this study. The `MeteringSystem`
> variable is not in the analysis file, its codebook or any model. It remains only
> in the unmodified source files in `data/raw/`. We keep item `P6`, which mentions a
> pre-paid meter but measures consumption-limiting behaviour.

> **Anonymisation.** We anonymised the dataset before deposit. The survey collected
> no direct or indirect personal identifiers, it records geography only at
> neighbourhood level, and the record identifiers are sequential surrogates that
> cannot be linked to individual respondents.

---

## Reproduce

### Get the files

```bash
git clone https://github.com/Patrick-Samson-Udama-Eneche/electricity_customer_perception_nigeria.git
cd electricity_customer_perception_nigeria
```

Without Git, use **Code > Download ZIP** on the repository page and open a terminal in
the extracted folder. Then follow one of the routes below.

### Recommended route: `uv`

`uv.lock` pins every package, including indirect dependencies, with hashes:

```bash
uv sync --no-dev
uv run python src/run_analysis.py        # data/data.csv -> results/tables + results/figures
```

`uv` installs the interpreter if needed, creates the environment and installs the
locked dependencies.

### Alternative route: `venv` + `pip`

This route installs the same direct dependencies at the same versions and needs
Python 3.12:

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python src/run_analysis.py
```

**Use one route or the other, not both in the same directory.** `uv sync` manages
`.venv` itself and will take over a pip-managed one. To keep both side by side,
point `uv` at its own directory first:

```bash
export UV_PROJECT_ENVIRONMENT=.venv-uv      # PowerShell: $env:UV_PROJECT_ENVIRONMENT=".venv-uv"
```

Both routes install the same six pinned packages: `pyproject.toml` and
`requirements.txt` carry the same versions, and `uv.lock` adds the transitive
closure (Python 3.12.3, pandas 3.0.2, NumPy 2.4.4, statsmodels 0.15.0,
SciPy 1.17.1, Matplotlib 3.10.8, pyreadstat 1.3.6).

### Conda users

Create a separate environment for this repository and install the pinned packages in
it. An existing conda environment with other package versions may give a failed
parity check.

```bash
conda create -n enugu-band-a --override-channels -c conda-forge python=3.12.3 pip
conda activate enugu-band-a
pip install -r requirements.txt -r requirements-dev.txt
python src/run_analysis.py
```

### The notebook

[`notebooks/Satisfaction_Analysis.ipynb`](notebooks/Satisfaction_Analysis.ipynb)
presents the same analysis with its interpretation. To run it from the `pip`
environment, activate the environment and then:

```bash
pip install -r requirements-dev.txt
python src/run_analysis.py
cd notebooks
python -m nbconvert --to notebook --execute --inplace Satisfaction_Analysis.ipynb
```

With `uv`, run `uv sync --extra dev` first and prefix the `python` commands with
`uv run`. In the conda environment, activate it and use the same commands.

To run it in VS Code or Jupyter instead, open the notebook and select the environment
created above as its kernel (in VS Code: **Select Kernel**, then **Python
Environments**).

The first code cell compares the installed package versions with
`requirements.txt` and stops with an explanation if they differ, for example when
Jupyter has started the kernel of another environment.

**Agreement between script and notebook.** Both call the same modules. The notebook's
final cell re-reads the script's output tables and runs **19 parity checks**
across collinearity, reliability (construct, per-item and sub-scale), diagnostics,
all four coefficient tables, the sample by density, HC3 standard errors, influence
sensitivity, ordinal sensitivity, the affordability bounds, the burden and
consumption tables under all three band schemes, the renewable-energy facets and
the neighbourhood-clustering models.

### What the analysis expects as input

**The ingestion CSV, `data/data.csv`.** This is the expected input and the only data
file needed to reproduce the results.

**SPSS `.sav` files.** The pipeline also accepts a `.sav` file with the same column
names and codes as the 2026 survey, and converts it to CSV first:

```bash
python src/run_analysis.py --data data/raw/main_dataset_2027.sav
```

The converted CSV is written next to the source file, and the analysis reads that
CSV. The modelling code never reads a `.sav` directly.

`src/prepare_dataset.py` rebuilds `data/data.csv`, the codebook and the provenance
table (`table0`) from the source file:

```bash
python src/prepare_dataset.py --raw data/raw/main_dataset_final.sav
```

If a dataset contains missing or out-of-range values, the validation step reports the
affected columns and cell counts (see below).

---

## Layout

| Path | What it holds |
|---|---|
| `data/data.csv` | Analysis input: 309 respondents × 59 numeric columns |
| `data/codebook.json` | Value labels, measure levels, verbatim item wording |
| `data/raw/` | The final SPSS source file, and the first export with its codebook. Kept unmodified. |
| `src/prepare_dataset.py` | Builds the ingestion file from `data/raw/` and logs every change |
| `src/satisfaction_analysis.py` | Modelling: validation, cleaning, pre-tests, reliability, OLS, robustness, renewable-energy facets, neighbourhood clustering |
| `src/energy_poverty.py` | Income, expenditure and affordability from banded data |
| `src/visualization.py` | Every figure |
| `src/run_analysis.py` | Pipeline entry point |
| `src/build_questionnaire.py` | Regenerates `protocol/QUESTIONNAIRE.md` from the codebook |
| `notebooks/` | Annotated analysis that calls the same modules |
| `results/tables/` | `table0`–`table25`: 30 CSV files plus 4 per-model `summary_*.txt` |
| `results/figures/` | `fig1`–`fig8`, 400 dpi PNG and vector SVG |
| `protocol/` | Frozen item bank, the instrument as administered, and the survey protocol |

We keep the `.sav` for provenance. SPSS is not needed to reproduce the results.

### Where the supplementary tables come from

| Manuscript | File in `results/tables/` |
|---|---|
| Table S1: data provenance | `table0_data_provenance.csv` |
| Tables S2a–S2d: coefficients | `table8_coefficients_*.csv` |
| Table S3: validation report | `table1_validation_report.csv` |
| Table S15: income and expenditure, three band schemes | `table14_income_expenditure.csv`, with band values in `table15b_midpoint_schemes.csv` |
| Table S16: electricity burden, three band schemes | `table15_electricity_burden.csv` |
| Table S17: threshold bounds | `table16_threshold_bounds.csv` |
| Table S18: threshold sensitivity | `table17_threshold_sensitivity.csv` |
| Table S19: implied consumption, three band schemes | `table18_implied_consumption.csv` |
| Table S21: service-delivery sub-scale | `table22_subscale_reliability.csv` |
| Table S22: renewable-energy index: R6/R9 reversed, and facet models | `table23_renewable_index_sensitivity.csv` |
| Table S23: neighbourhood clustering | `table24_neighbourhood_clustering.csv` |
| Table S24: coefficients with a neighbourhood random intercept | `table25_random_intercept_coefficients.csv` |

---

## Data preparation

`prepare_dataset.py` takes the 74-column SPSS source down to 59 analysis columns
and records every decision in `results/tables/table0_data_provenance.csv`:

- **`MeteringSystem` dropped:** outside the scope of this study.
- **`S1`–`S10` dropped:** 302 of 309 respondents (97.7%) left the entire
  Support-Instrument block blank, so it cannot serve as a construct.
- **10 layout columns dropped:** five empty SPSS section headers and five spacer
  columns.
- **`respondent_id` and `survey_year` added:** `survey_year` is 2026, the year of
  data collection.
- **Revisions at source, listed column by column.** The final SPSS file was
  revised from the first export (`data/raw/data_original.csv`) before analysis:
  69 item cells that were blank and 34 that were coded 0 (15 in R5, 19 in R8) now
  carry a recorded response, and 2 tenure codes changed.

We do **not** alter values here. The two documented data-entry corrections
(`C10` = 13 and `HomeRental` = 6, both to 3) are applied in `clean_data()`, so the
ingestion file stays a faithful record and every correction is visible in code.

### Validation

`validate_data()` runs before any modelling and reports missing responses,
out-of-range values, unlabelled category codes, and whether each stored composite
equals the mean of its items. In the first export, composites were stored as
*sum ÷ k* with blank items counted as zero, which lowers the score of any
respondent with a missing item, so we recompute all composites from the items.

Every finding is written to `results/tables/table1_validation_report.csv`,
graded `BLOCKER` (must be fixed at source), `EXPECTED` (a documented correction
applied in code) or `PLACEHOLDER`. If blockers remain, `--allow-incomplete` runs
anyway and stamps the outputs `PROVISIONAL`.

The 2026 data have no blocking findings.

---

## Analysis design

Two pre-tests determine the predictor set.

*1. Geographic redundancy.* `Location` (six neighbourhoods) and `Density` (three
density classes) are near-perfectly dependent (Cramér's V = 0.99) but **not**
perfectly nested: 20 Trans Ekulu respondents are coded low density and 2 high
density. We compare the three possible specifications:

| Specification | Max VIF | Verdict |
|---|---|---|
| Both entered | ~1 × 10¹⁵ | rank-deficient, not estimable |
| **`Density` only** | **4.14** | **adopted** |
| `Location` only | 5.95 | breaches threshold |

*2. Economic collinearity.* `MonthlyIncome`, `BEFOREElectricityCost` and
`AFTERElectricity` intercorrelate at ρ = .82–.91. Entering all three lifts the
maximum VIF to 8.16. We keep `MonthlyIncome` as the single economic indicator.

**Method.** OLS with classical standard errors, fitted separately for each
component. The outcomes are means of ten five-point items and are close to
continuous. The data
are cross-sectional and observational, so we read every coefficient as a
conditional association, not a causal effect.

**Separate models.** The four components correlate weakly to moderately, with
different signs, so we model them separately.

**Reliability.** Cronbach's α: consumer satisfaction .829, perceived impact .810,
post-subsidy removal behaviour .688, renewable-energy index **.625**. We compute
corrected item–total correlations and alpha-if-item-deleted for all 40 items
(`table6_reliability.csv`, `table13_item_reliability.csv`). Two items depress the
internal consistency of their own scale: P2 (r = −.017, α .688 → .709 if deleted)
and R1 (r = .050, α .625 → .648 if deleted). We remove neither, because
deleting items to maximise α in one sample capitalises on chance and would
reduce comparability with later surveys. No item is reverse-scored. We treat
consumer satisfaction and perceived impact as reflective scales, and the behaviour
and renewable-energy composites as formative indices. That classification is post
hoc, and for a formative index α is descriptive only. The one sub-scale the
manuscript quotes separately (the five service-delivery items, α = .788) is in
`table22_subscale_reliability.csv`.

**The renewable-energy index, facet by facet.** The index combines beliefs,
installation intentions, reported installation since the increase, perceived cost
barriers and willingness to borrow. Because agreeing that upfront cost is a
barrier (R6, R9) raises the index as scored, we refit the model with those two
items reverse-scored, and fit the same model to each facet
(`table23_renewable_index_sensitivity.csv`). The negative income association keeps
its direction when R6 and R9 are reversed. It is strongest for willingness to
borrow, reported installation and cost barriers, and absent for installation
intentions.

**Robustness.** Heteroscedasticity is present in all four models
(Breusch–Pagan p = .028, .005, < .001, < .001), so we refit every model with HC3
and compare coefficient by coefficient. Of 27 significant predictors, 26 remain significant.
Refitting without the cases above the 4/n Cook's-distance screen keeps 27 of 27
signs and 25 of 27 significances, and we retain the influential cases in all
reported models. A fully categorical refit of the four ordinal predictors leaves
the main conclusions unchanged but fits better in every model, which we report as a
limitation.

**Neighbourhood clustering.** Density varies only between neighbourhoods, and each
density class has two of them, so we check how much variance lies between
neighbourhoods and refit every model with a neighbourhood random intercept
(`table24_neighbourhood_clustering.csv`,
`table25_random_intercept_coefficients.csv`). The OLS residuals show almost no
clustering, and the ML random-intercept fits reproduce the OLS results. Under
REML, the medium-density contrast for satisfaction and the high-density contrast
for perceived impact lose significance. The between-neighbourhood variance is
poorly identified with six neighbourhoods, so we report both estimators.

**Affordability.** Income and expenditure were recorded in bands. We report median
bands, which need no assumption about values within bands. We report burdens, means
and implied consumption under three band schemes (lower edges, midpoints, upper
edges). We report the share of
households above 10% of income as bounds from the band edges, which need no
imputation (`table14`–`table20`). The bounds do not overlap (12.6–66.7% of
households before the increase, 76.7–99.4% after), so the rise holds whatever the
true values within the bands.

---

## Citation

We archive data and code together in **one Zenodo deposit, typed as a Dataset**,
so that the data stay with the exact code version that produced the reported
results.

- **Authors:**
  - Patrick Samson Udama Eneche ([ORCID 0000-0002-0504-9677](https://orcid.org/0000-0002-0504-9677)),
    Faculty of Geo-Information Science and Earth Observation, University of Twente,
    Enschede, The Netherlands
  - Chukwuebuka C. Okafor ([ORCID 0000-0002-7753-4751](https://orcid.org/0000-0002-7753-4751)),
    Center for Excellence in Environmental Management and Green Energy (CEMAGE),
    University of Nigeria, 410001, Enugu, Nigeria
- **Survey year:** 2026 (fieldwork February 2026)
- **Repository:** <https://github.com/Patrick-Samson-Udama-Eneche/electricity_customer_perception_nigeria>

- **DOI, all versions:** <https://doi.org/10.5281/zenodo.25754347> (resolves to the latest)
- **DOI, version 1.0.4:** <https://doi.org/10.5281/zenodo.25754348>

To cite the data and code behind the reported results, use the DOI of the version you
used:

> Eneche, P. S. U., & Okafor, C. C. (2026). *Household perceptions of the 2024 Band A
> electricity tariff reform in Enugu, Southeast Nigeria: survey data and analytical
> script* (Version v1.0.4) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25754348

## Licence

Code: MIT. Data: CC-BY-4.0. See [`LICENSE`](LICENSE).
