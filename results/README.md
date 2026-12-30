# Guide to the tables and figures

This page shows which file belongs to which table or figure in the article, and
whether it is in the main text or the supplementary material.

**File numbers are not article numbers.** Files are numbered in the order in which
the analysis produces them. For example, `fig4_construct_correlations` is Fig. 1 in
the article. Please use the lists below to find an item.

## Main text

### Figures

Each figure is available as PNG (400 dpi) and as vector SVG.

| Article | Content | File |
|---|---|---|
| **Fig. 1** | Correlations among the four components | [`fig4_construct_correlations`](figures/fig4_construct_correlations.png) |
| **Fig. 2** | Item-level response distributions by construct | [`fig2_likert_distributions`](figures/fig2_likert_distributions.png) |
| **Fig. 3** | Construct means with 95% confidence intervals | [`fig3_construct_summary`](figures/fig3_construct_summary.png) |
| **Fig. 4** | Regression coefficients with 95% confidence intervals | [`fig6_forest_grid`](figures/fig6_forest_grid.png) |
| **Fig. 5** | Electricity expenditure as a share of household income | [`fig8_energy_burden`](figures/fig8_energy_burden.png) |

### Tables

| Article | Content | File |
|---|---|---|
| **Table 1** | Sample size by neighbourhood | Not produced by the analysis code |
| **Table 2** | Survey items by construct | [`protocol/QUESTIONNAIRE.md`](../protocol/QUESTIONNAIRE.md), and the wording column of [`table5_item_descriptives.csv`](tables/table5_item_descriptives.csv) |
| **Table 3** | Household characteristics by residential density | [`table21_sample_characteristics_by_density.csv`](tables/table21_sample_characteristics_by_density.csv) |
| **Table 4** | Model fit and assumption diagnostics | [`table9_diagnostics.csv`](tables/table9_diagnostics.csv), with the number of significant predictors from the `table8_coefficients_*.csv` files |
| **Table 5** | Internal consistency of the four composites | [`table6_reliability.csv`](tables/table6_reliability.csv) |
| **Table 6** | Median income, expenditure and electricity burden | [`table20_affordability_summary.csv`](tables/table20_affordability_summary.csv) |

## Supplementary material

### Figures

| Article | Content | File |
|---|---|---|
| Fig. S1 | Sample profile | [`fig1_sample_profile`](figures/fig1_sample_profile.png) |
| Fig. S2 | Variance inflation factors | [`fig5_collinearity_vif`](figures/fig5_collinearity_vif.png) |
| Fig. S3 | Regression diagnostics | [`fig7_diagnostics`](figures/fig7_diagnostics.png) |

### Tables

| Article | Content | File |
|---|---|---|
| Table S1 | Data provenance | [`table0_data_provenance.csv`](tables/table0_data_provenance.csv) |
| Table S2a | Coefficients: consumer satisfaction | [`table8_coefficients_ConsumerSatisfaction.csv`](tables/table8_coefficients_ConsumerSatisfaction.csv) |
| Table S2b | Coefficients: post-subsidy removal behaviour | [`table8_coefficients_AnovaP.csv`](tables/table8_coefficients_AnovaP.csv) |
| Table S2c | Coefficients: perceived impact | [`table8_coefficients_AnovaPI.csv`](tables/table8_coefficients_AnovaPI.csv) |
| Table S2d | Coefficients: renewable-energy index | [`table8_coefficients_AnovaR.csv`](tables/table8_coefficients_AnovaR.csv) |
| Table S3 | Validation report | [`table1_validation_report.csv`](tables/table1_validation_report.csv) |
| Table S4 | Pre-test of neighbourhood against density | [`table2_redundancy_pretest.csv`](tables/table2_redundancy_pretest.csv) |
| Table S5 | Full model diagnostics | [`table9_diagnostics.csv`](tables/table9_diagnostics.csv) |
| Table S6 | Variance inflation factors | [`table3_collinearity_vif.csv`](tables/table3_collinearity_vif.csv) |
| Table S7 | Sample characteristics, all households | [`table4_sample_characteristics.csv`](tables/table4_sample_characteristics.csv) |
| Table S8 | Sample characteristics by residential density | [`table21_sample_characteristics_by_density.csv`](tables/table21_sample_characteristics_by_density.csv) |
| Table S9 | Correlations among the four components | [`table7_component_correlations.csv`](tables/table7_component_correlations.csv) |
| Table S10 | Item descriptives, all 40 items | [`table5_item_descriptives.csv`](tables/table5_item_descriptives.csv) |
| Table S11 | Item reliability, all 40 items | [`table13_item_reliability.csv`](tables/table13_item_reliability.csv) |
| Table S12 | HC3 robust standard errors | [`table10_robust_se_HC3.csv`](tables/table10_robust_se_HC3.csv) |
| Table S13 | Influence sensitivity | [`table11_influence_sensitivity.csv`](tables/table11_influence_sensitivity.csv) |
| Table S14 | Ordinal predictors treated as categorical | [`table12_ordinal_sensitivity.csv`](tables/table12_ordinal_sensitivity.csv) |
| Table S15 | Income and expenditure, three band schemes | [`table14_income_expenditure.csv`](tables/table14_income_expenditure.csv), with band values in [`table15b_midpoint_schemes.csv`](tables/table15b_midpoint_schemes.csv) |
| Table S16 | Electricity burden, three band schemes | [`table15_electricity_burden.csv`](tables/table15_electricity_burden.csv) |
| Table S17 | Bounds on the share above 10% of income | [`table16_threshold_bounds.csv`](tables/table16_threshold_bounds.csv) |
| Table S18 | Threshold sensitivity, three band schemes | [`table17_threshold_sensitivity.csv`](tables/table17_threshold_sensitivity.csv) |
| Table S19 | Implied consumption, three band schemes | [`table18_implied_consumption.csv`](tables/table18_implied_consumption.csv) |
| Table S20 | Median burden from band edges | [`table19_median_burden_floor.csv`](tables/table19_median_burden_floor.csv) |
| Table S21 | Service-delivery sub-scale reliability | [`table22_subscale_reliability.csv`](tables/table22_subscale_reliability.csv) |
| Table S22 | Renewable-energy index: reversed items and facet models | [`table23_renewable_index_sensitivity.csv`](tables/table23_renewable_index_sensitivity.csv) |
| Table S23 | Neighbourhood clustering | [`table24_neighbourhood_clustering.csv`](tables/table24_neighbourhood_clustering.csv) |
| Table S24 | Coefficients with a neighbourhood random intercept | [`table25_random_intercept_coefficients.csv`](tables/table25_random_intercept_coefficients.csv) |

`table9` and `table21` each supply a main-text table and the fuller supplementary
version. `table5` supplies the item wording for Table 2 and all of Table S10.

## Other files

The four `summary_*.txt` files in `tables/` hold the full regression output of each
model. The article does not cite them.
