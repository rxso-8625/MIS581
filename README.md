# MIS581: U.S. International Flight Segments and Airport Concentration

This repository contains the code and reproducibility materials for an MIS581 Capstone Project examining U.S. airport concentration during 1990–2019, with pandemic-era comparisons in 2020–2021.

## Important measurement note

The DOT *International Report Departures* dataset's `Total` field represents reported nonstop **international flight segments arriving at or departing from U.S. gateways**. It should not be interpreted as departures only, passenger itineraries, or unique flights counted by rows.

Dataset: https://data.transportation.gov/Aviation/International_Report_Departures/innc-gbgc

## Main findings

- Fixed top-ten group (selected from 2019 gateways): −0.024 percentage points/year; *p* = .428; fail to reject the null of no linear trend.
- Systemwide gateway HHI: −8.44 points/year; *p* < .001 under primary Newey–West/HAC regression; reject the null for that model.
- The HHI conclusion is sensitive to the time window and exploratory AR(1) model. Results do not establish causation.

## Reproducibility

Python is used for cleaning, airport-year aggregation, descriptive statistics, OLS trend regressions and robustness checks. SQLite independently reproduces the aggregation from the **same source** (a computational cross-check, not independent validation).

The repository includes `src/`, `sql/`, `tests/`, `data/processed/`, `figures/`, and `docs/`. The original large DOT CSV is intentionally excluded. See `docs/methods_and_limitations.md` and `data/README.md` for details.

Run the code with `python -m pip install -r requirements.txt`, then `python src/analyze.py --source data/raw/International_Report_Departures.csv --output outputs`.

This is an educational research project; historical reporting rules changed in October 2002, and the data cannot determine route profitability, passenger demand or airline market power.
