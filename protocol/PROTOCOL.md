# Annual Re-Deployment Protocol

This protocol sets out how we repeat the survey each year so that the results
remain comparable. It covers the fixed elements of the instrument, sampling, fieldwork
timing, data processing, comparison between years and archiving.

## Purpose

- **Monitoring.** Annual measurement allows changes in household responses to be
  estimated against tariff decisions, and located by area and household type.
- **Use in other franchise areas.** Another distribution company can apply the
  protocol by replacing the sampling frame (section 2) and keeping the other
  elements fixed. Results are then comparable across areas as well as years.
- **Model extension.** The current specification uses demographic and dwelling
  characteristics only (R² of .24–.46). New predictors are added to the design
  matrix without altering existing items, and checked with the collinearity
  pre-test. We treat each addition as a **minor** version change and record it in
  the survey log (section 7). The priority addition is direct supply measurement
  (section 2a), followed by appliance stock and informal-sector income.

---

## 1. Fixed elements

We keep the following fixed from year to year:

| Element | Reason |
|---|---|
| **Item codes** (`C1`–`C10`, `P1`–`P10`, `PI1`–`PI6`/`PI8`–`PI11`, `R1`–`R10`) | Renumbering an item invalidates comparisons between years |
| **Item wording** | A reworded item may measure something different |
| **The 1–5 response scale** and its labels | Means are only comparable on the same scale |
| **Demographic categories and their codes** | Recoded categories cannot be pooled across years |
| **Composite definitions** (mean of the listed items) | Each component must be computed identically in every survey |

**To add a new question, we append it with a new code.** We never renumber, never
reword and never reuse a retired code. `protocol/QUESTIONNAIRE.md` is the
authoritative item bank. We regenerate it from the codebook with
`python src/build_questionnaire.py`.

If we must retire an item, we leave its code permanently unused and record the
retirement in this file with the survey year and the reason.

---

## 2. Sampling

- **Frame:** the Enugu metropolis, stratified by residential density
  (low / medium / high), with two neighbourhoods drawn from each stratum.
- **Neighbourhoods:** Trans Ekulu and GRA (low density), New Haven and Maryland
  (medium density), Abakpa and Emene (high density).
- **Target n:** at least the 309 we achieved in 2026. Below about 250, the
  smaller demographic categories become too sparse for the regression.

We keep the stratification and the neighbourhoods identical every year. If we have
to substitute a neighbourhood, we record it here as a break in the series.

**Small categories.** In the 2026 survey, `Employment: Students` had only 2
respondents and `Marital: Widowed` only 11. Dummies built on cells that small give
very wide confidence intervals and cannot support inference. Where quota control is
feasible, we aim for at least 10 respondents in every category we intend to report.

**Neighbourhood clustering.** We sample households within six neighbourhoods, so we
check every survey for within-neighbourhood dependence
(`table24_neighbourhood_clustering.csv` and
`table25_random_intercept_coefficients.csv`). We report the residual intraclass
correlation and refit each model with a neighbourhood random intercept, estimated
by both ML and REML. With only two neighbourhoods per stratum, density and
neighbourhood are close to confounded, so we read those two tables before we
interpret a density contrast.

---

## 2a. Priority addition for the next survey: direct supply measurement

The 2026 survey records electricity supply only as **perceived agreement**: item
`C4` asks whether the respondent agrees that they receive up to twenty hours of
supply per day. It does not record how many hours they received. This is the main
gap in the instrument, for three reasons.

1. **The Band A tariff is defined by hours of supply.** Assessing the twenty-hour
   obligation requires measured hours. In 2026 only 21.0% of respondents
   agreed that they receive the contracted supply and 59.2% disagreed, but this is
   not a measured shortfall.
2. **The supply items currently sit inside the dependent variable.** `C3`–`C7` are
   part of the consumer satisfaction composite, so perceived supply is part of the
   outcome. A measured supply variable could enter the model as a predictor.
3. **Supply is likely to be a strong predictor.** The ordinal proxy `C4`
   correlates r = +.603 with consumer satisfaction, −.377 with post-subsidy removal
   behaviour and −.358 with perceived impact. The first is inflated because `C4` is one of the ten satisfaction items.

### Proposed items

We append these with **new codes** and renumber or reword nothing that exists
(section 1). Suggested block prefix `SUP`:

| Code | Item | Response |
|---|---|---|
| `SUP1` | On a typical day in the past seven days, how many hours of electricity supply did your household receive? | Numeric, 0-24 |
| `SUP2` | On how many of the past seven days did your household receive at least 20 hours of supply? | Numeric, 0-7 |
| `SUP3` | How many separate power outages did your household experience in the past seven days? | Numeric |
| `SUP4` | What was the longest single outage in the past 30 days? | Hours, numeric |
| `SUP5` | Which tariff band is your household on? | Band A / B / C / D / E / Not known |

`SUP5` records the tariff band reported by the household, as a check on the Band A
classification used in sampling.

**Analysis note.** We enter `SUP1`–`SUP4` as scale predictors and check their VIF
against `Density` before we interpret them. Density may partly reflect differences in
supply quality, and measured supply would allow this to be tested. We record the
result in the survey log.

---

## 3. Field window

We run fieldwork in the **same calendar window every year** (February in 2026). Electricity experience is seasonal (rainy-season outages, harmattan
load, holiday demand), so a survey fielded in a different month is not comparable
to the previous one.

---

## 4. Processing a repeat survey

1. **Enter the data** into a copy of the SPSS file, keeping identical column names
   and codes. Save it as `data/raw/main_dataset_<year>.sav`.

2. **Set the survey year and convert to the ingestion CSV.** The CSV is always the
   analysis input, and the `.sav` is only the source we generate it from. Before
   converting, we set `SURVEY_YEAR` at the top of `src/prepare_dataset.py` to the calendar
   year of fieldwork (currently `"2026"`).

   ```bash
   python src/prepare_dataset.py \
       --raw data/raw/main_dataset_<year>.sav \
       --out-csv data/survey_<year>.csv \
       --out-codebook data/codebook.json
   ```

3. **Resolve validation findings.** We run the analysis. If validation reports blocking
   findings, we correct them at source against the completed questionnaires and
   regenerate the file. We do not fill gaps in code. In the first export of the 2026
   data, blank items had been counted as zero, which lowered three of the four
   composites. Every difference between a first export and the final source file is
   logged as "revised at source" in `table0_data_provenance.csv`.

   ```bash
   python src/run_analysis.py --data data/survey_<year>.csv --out results/<year>/
   ```

4. **Check reliability before interpreting.** `table6_reliability.csv` reports
   Cronbach's α per component. If a component's α falls sharply from the previous
   survey, we read that as a signal about the instrument or the fieldwork, not as a
   finding about households. In 2026 the renewable-energy block sat at α = .625,
   so we treat it as a formative index rather than a reflective scale and report its
   facets separately (`table23_renewable_index_sensitivity.csv`).

5. **Check neighbourhood clustering** (section 2) before interpreting any density
   contrast.

6. **Archive the survey** (section 6).

### File layout for repeat surveys

From the second survey onwards, each survey year has its own CSV. The 2026 survey is stored as
`data/data.csv` with outputs directly under `results/`, and will be renamed to this
layout when a second survey is added:

```
data/
├── survey_2026.csv      # current data/data.csv
├── survey_2027.csv
└── codebook.json        # shared, frozen
results/
├── 2026/
└── 2027/
```

Separate files ensure that each release archives the data behind that year's results
and that later corrections do not alter an earlier published dataset.

---

## 5. Comparing survey years

Before we interpret a difference between two years as a change, we report:

- **a confidence interval on the difference** between years. Comparing two separate
  intervals for overlap is not an equivalent test.
- **a test of the year × predictor interaction**, which shows whether an effect
  changed and for which households.

The code for these comparisons will be added with the second survey.

---

## 6. Release and archive

We publish each survey year as a **new tagged release**, archived by Zenodo under the same
concept DOI, [10.5281/zenodo.25754347](https://doi.org/10.5281/zenodo.25754347), which
always resolves to the newest version. Papers cite the DOI of the version whose results
they report. Version 1.0.4 is
[10.5281/zenodo.25754348](https://doi.org/10.5281/zenodo.25754348).

| Survey | Tag | What the archive holds |
|---|---|---|
| 2026 | `v1.0.4` | `data/data.csv`, code, `results/` |
| Next survey (for example 2027) | `v2.0.0` | the CSV of each year, code, results for each year |

We bump the **major** version for a new survey year, the **minor** for a methodological
change to the pipeline, and the **patch** for corrections and documentation.

Before tagging, we confirm:

- [ ] Validation passes with no blocking findings (no `results/PROVISIONAL.txt`)
- [ ] `python src/build_questionnaire.py` re-run if the codebook changed
- [ ] Notebook re-executed and its parity cell passes
- [ ] No unresolved `<<PLACEHOLDER>>` tokens (`grep -rn "<<" --include="*.md" --include="*.cff" .`)
- [ ] `CITATION.cff` version and `date-released` updated, and the new version DOI added after archiving

---

## 7. Survey log

We record every survey here, including anything that broke comparability.

| Year | Field window | n | Notes |
|---|---|---|---|
| 2026 | February 2026 | 309 | `MeteringSystem` excluded by scope decision, `S1`–`S10` unusable (97.7% blank). Renewable-energy index α = .625, analysed as a formative index. |

### Changes to frozen definitions

Section 1 lists demographic categories as frozen. We made the changes below in the
2026 survey, and **later surveys use the amended scales, not the originals**. Each is
applied in `src/prepare_dataset.py` and logged in `table0_data_provenance.csv`.

| Year | Variable | Change | Reason |
|---|---|---|---|
| 2026 | `Persons` | `6` relabelled from "6 or more Persons" to "6 Persons", and `7` added as "7 or more Persons" | Seven respondents were coded `7`, which the original "6 or more" label contradicts. We extended the scale rather than collapsing it, so 6- and 7-person households stay distinguishable. |
| 2026 | `EducationLevel` | Label of code `6` renamed from "None" to "No formal education", then the code recoded `6` → `0` | CSV readers parse the string "None" as missing, so 4 respondents were omitted from downstream tables. Coding "no formal education" as 6, above PhD, also inverted the ordering; the recode makes the scale monotone (0 = no formal education … 5 = PhD). All six categories are kept. Only the numbering changes. |
| 2026 | `Location` | Code `6` relabelled from "Asata" to "Emene" | Fieldwork took place in Emene, but the source file carried the wrong neighbourhood name for this code. No record changes stratum: Emene is high density, as the code was already classified. |

These changes were made in the 2026 survey, so they do not affect comparability. The
amended labels are the baseline for later surveys. We record any further change to a frozen
definition here before the data are released.
