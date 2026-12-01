# Dataset provenance

The full **1990–2021 DOT International Report Departures** historical extract is published here in compressed form:

- [`raw/International_Report_Departures_1990_2021.csv.gz`](raw/International_Report_Departures_1990_2021.csv.gz): all reported records from the selected years, all gateways, all original columns.
- [`raw/manifest.json`](raw/manifest.json): source URL, download timestamp, filter, annual record counts, file size, and SHA-256 checksum.
- [`processed/`](processed/): year-level measures and regression results used in the MIS581 capstone.

**The compressed extract has 978,375 records covering all twelve months for each year from 1990 through 2021.**

The source is the [DOT Open Data portal](https://data.transportation.gov/Aviation/International_Report_Departures/innc-gbgc). Despite the dataset's title, `Total` counts reported nonstop international **flight segments arriving at or departing from U.S. gateways**, not passenger journeys or exclusively outbound flights.

The Github extraction was freshly downloaded from DOT. Published summary analyses reflect the archived research snapshot; the two should be compared rather than assumed byte-identical, since DOT may revise records. The matching row count establishes the correct coverage, not independent verification of individual records.

To reproduce:
```bash
python -m pip install -r requirements.txt
python src/analyze.py --source data/raw/International_Report_Departures_1990_2021.csv.gz --output outputs
python src/sql_check.py --source data/raw/International_Report_Departures_1990_2021.csv.gz --compare outputs/annual_concentration_1990_2021.csv
```
