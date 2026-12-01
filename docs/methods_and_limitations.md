# Research design, hypotheses, and limitations

**Primary period:** 1990–2019 (30 annual observations); 2020–2021 shown separately as pandemic-disruption comparisons. The archived extract also has only January–September of 2022, so 2022 is not treated as a full year.

## Hypotheses

- **H0₁:** the linear coefficient on year for the fixed 2019 top-ten gateways' share of national international flight segments is zero.
- **Ha₁:** the coefficient differs from zero.
- **H0₂:** the linear coefficient on year for the annual airport-level HHI is zero.
- **Ha₂:** the coefficient differs from zero.

Primary OLS trend models are calculated as `share_t ~ (year_t - 1990)` and `HHI_t ~ (year_t - 1990)` with Newey–West HAC standard errors (lag 2). Report coefficient estimates, 95% confidence intervals, p-values, and Holm adjustment for the pair of primary tests. A nonsignificant test does not prove the absence of any changes.

## Main findings

- Fixed top-ten share approximately **60.03% (1990)** vs. **59.50% (2019)**. Primary trend **−0.0238 percentage points/year** (95% CI −0.0843 to 0.0368; *p* = .428): **fail to reject H0₁**.
- Airport-level HHI approximately **660.94 (1990)** vs. **455.75 (2019)**. Primary trend **−8.443 points/year** (95% CI −10.583 to −6.304; *p* < .001): **reject H0₂ under the primary specification**.
- The HHI slope was not statistically significant in the 2000–2019 or 2003–2019 tests, or with an exploratory AR(1) error model. Those differences limit any claim of a uniform decline.

## Data quality and responsible interpretation

1. **Historical coverage and the 2002 reporting-rule change.** More U.S. airports appear in later years, in part because reporting standards have changed. The introduction of small-aircraft reporting from October 2002 can especially affect low-volume gateways. The 2003–2019 sensitivity comparison helps assess how much the broad-period result depends on early years.
2. **Consistent airports and missing observations.** Keep `usg_apt_id` as the key; airport codes and reference lookup tables can change. Verify year/month coverage, but do not interpret a missing record as proof that no flight occurred. Missing carrier codes do not automatically invalidate a gateway's segment count. The literal carrier code `NA` must not be treated as a missing value.
3. **Autocorrelation and nonlinear change.** The annual concentration series are persistent; Newey–West HAC changes standard errors but cannot fix misspecified trends. Results should be checked with alternative windows and a model that explicitly allows AR(1) residual structure.
4. **Official data titles and unit of measurement.** `Total` is the count of reported international nonstop flight **segments at U.S. gateways**, covering both inbound and outbound activity. It is not passenger demand, available seats, unique itineraries, or automatically evidence of competitiveness.
5. **Same-source cross-checks.** Python and SQLite totals come from the same archived DOT export. Agreement identifies transcription or aggregation errors but does not validate underlying reporting independently.
6. **Privacy, ethics, and reproducibility.** The released records are aggregated operational statistics rather than personal passenger records. Maintain source provenance and clear denominators; report contradictory sensitivity tests; avoid attributing cause to policy or airline strategy without causal research; do not publicly upload confidential airport or traveler records.

For the full discussion and references, see the final paper.
