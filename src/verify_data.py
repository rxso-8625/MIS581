"""Verify the checked-in DOT gzip extract against its manifest and the study's annual totals.

This does not independently validate DOT's underlying operational reports. It
only checks the integrity and numerical consistency of two copies of the same
historical dataset.
"""
from __future__ import annotations
from collections import defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/raw/International_Report_Departures_1990_2021.csv.gz'
MANIFEST = ROOT / 'data/raw/manifest.json'
ANNUAL = ROOT / 'data/processed/annual_concentration_1990_2021.csv'


def main() -> None:
    m = json.loads(MANIFEST.read_text(encoding='utf-8'))
    checksum = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    assert checksum == m['sha256_gzip'], 'Compressed file checksum differs from manifest'
    counts, sums, months = defaultdict(int), defaultdict(int), defaultdict(set)
    rows = 0
    with gzip.open(SOURCE, 'rt', encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        required = {'Year', 'Month', 'type', 'Total', 'usg_apt_id'}
        assert required.issubset(reader.fieldnames), 'Required DOT columns missing'
        for row in reader:
            year = int(row['Year'])
            assert 1990 <= year <= 2021, 'Out-of-scope year'
            month = int(row['Month'])
            rows += 1
            counts[str(year)] += 1
            months[str(year)].add(month)
            if (row['type'] == 'Departures' and row['usg_apt_id']
                    and int(row['Total']) >= 0):
                sums[year] += int(row['Total'])
    assert rows == m['row_count'], 'Number of rows differs from manifest'
    assert dict(counts) == m['year_counts'], 'Counts by year differ from manifest'
    assert len(counts) == 32
    assert all(len(months[str(y)]) == 12 for y in range(1990, 2022))
    with ANNUAL.open(newline='', encoding='utf-8') as handle:
        expected = {int(r['year']): int(r['all_segments'])
                    for r in csv.DictReader(handle)}
    mismatches = [(y, sums[y], expected.get(y)) for y in range(1990, 2022)
                  if sums[y] != expected.get(y)]
    print('Observed source rows:', rows)
    print('Manifest checksum:', checksum)
    print('Annual totals 1990, 2019, 2021:', [sums[y] for y in (1990, 2019, 2021)])
    print('Mismatches with archived project annual totals:', mismatches)
    if mismatches:
        raise SystemExit('The fresh DOT download differs from the project snapshot. '
                         'The paper numbers should not be represented as rerun from this download.')
    print('PASS: Year-by-year segment counts match archived project results.')


if __name__ == '__main__':
    main()
