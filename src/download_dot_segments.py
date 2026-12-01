"""Download a dated 1990–2021 extract from the public DOT dataset.

This script creates a gzip-compressed CSV retaining all 16 dataset fields and
a manifest with row coverage, provenance, and a SHA-256 checksum.

Example:
    python src/download_dot_segments.py --output data/raw

The current DOT portal is not guaranteed to match the project's older archived
snapshot. The GitHub copy and original thesis summary may therefore differ.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import urllib.error
import urllib.parse
import urllib.request

ID = "innc-gbgc"
SOURCE_PAGE = "https://data.transportation.gov/Aviation/International_Report_Departures/" + ID
LEGACY_EXPORT = "https://data.transportation.gov/api/views/" + ID + "/rows.csv?accessType=DOWNLOAD"
SODA_EXPORT = "https://data.transportation.gov/resource/" + ID + ".csv"
FIELDS = ["data_dte", "Year", "Month", "usg_apt_id", "usg_apt", "usg_wac",
          "fg_apt_id", "fg_apt", "fg_wac", "airlineid", "carrier",
          "carriergroup", "type", "Scheduled", "Charter", "Total"]
START_YEAR, END_YEAR = 1990, 2021
HEADERS = {"User-Agent": "MIS581-capstone-educational-data-archive/1.0",
           "Accept": "text/csv", "Accept-Encoding": "identity"}


def normalize(row):
    lower = {str(k).lower(): v for k, v in row.items() if k is not None}
    missing = set(x.lower() for x in FIELDS) - set(lower)
    if missing:
        raise ValueError("Unexpected source fields: missing " + ", ".join(sorted(missing)))
    return {key: lower[key.lower()] for key in FIELDS}


def relevant(row):
    try:
        year = int(str(row.get("Year") or "").strip())
        month = int(str(row.get("Month") or "").strip())
    except (TypeError, ValueError):
        return False
    return START_YEAR <= year <= END_YEAR and 1 <= month <= 12


def read_url(url, timeout=180):
    request = urllib.request.Request(url, headers=HEADERS)
    return urllib.request.urlopen(request, timeout=timeout)


def stream_full_export(write_record):
    with read_url(LEGACY_EXPORT, timeout=300) as response:
        content_type = response.headers.get("Content-Type", "")
        if "html" in content_type.lower():
            raise RuntimeError("DOT server returned an HTML page instead of a CSV")
        text = io.TextIOWrapper(response, encoding="utf-8-sig", newline="")
        reader = csv.DictReader(text)
        if not reader.fieldnames or "year" not in [v.lower() for v in reader.fieldnames]:
            raise RuntimeError("Unexpected columns in DOT CSV export")
        for source_row in reader:
            row = normalize(source_row)
            if relevant(row):
                write_record(row)
    return LEGACY_EXPORT


def stream_paginated_export(write_record):
    limit = 25000
    offset = 0
    while True:
        params = urllib.parse.urlencode({
            "$where": "year between 1990 and 2021",
            "$order": ":id",
            "$limit": limit,
            "$offset": offset,
        })
        url = SODA_EXPORT + "?" + params
        with read_url(url, timeout=180) as response:
            text = io.TextIOWrapper(response, encoding="utf-8-sig", newline="")
            reader = csv.DictReader(text)
            if not reader.fieldnames:
                raise RuntimeError("Empty or malformed DOT SODA response")
            rows_this_page = 0
            for source_row in reader:
                row = normalize(source_row)
                rows_this_page += 1
                if relevant(row):
                    write_record(row)
        print("Downloaded SODA rows:", offset + rows_this_page, flush=True)
        if rows_this_page < limit:
            break
        offset += limit
    return SODA_EXPORT


def download(output):
    output.mkdir(parents=True, exist_ok=True)
    target = output / "International_Report_Departures_1990_2021.csv.gz"
    manifest_path = output / "manifest.json"
    year_counts = {}
    coverage = {}
    count = 0

    def write_row(row, writer):
        nonlocal count
        writer.writerow(row)
        count += 1
        year = int(row["Year"])
        month = int(row["Month"])
        year_counts[str(year)] = year_counts.get(str(year), 0) + 1
        coverage.setdefault(str(year), set()).add(month)

    with tempfile.TemporaryDirectory() as tempdir:
        temp_file = Path(tempdir) / target.name

        def run_one(method):
            nonlocal count
            count = 0
            year_counts.clear()
            coverage.clear()
            with temp_file.open("wb") as raw:
                with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as zipped:
                    with io.TextIOWrapper(zipped, encoding="utf-8", newline="") as text:
                        writer = csv.DictWriter(text, fieldnames=FIELDS, lineterminator="\n")
                        writer.writeheader()
                        return method(lambda row: write_row(row, writer))

        try:
            source = run_one(stream_full_export)
        except (urllib.error.URLError, ValueError, OSError, RuntimeError) as exc:
            print("Legacy CSV export unavailable, falling back to paginated SODA:", exc, flush=True)
            source = run_one(stream_paginated_export)

        if count < 100000:
            raise RuntimeError("Only " + str(count) + " source rows returned; refusing incomplete export")
        incomplete = [y for y in range(START_YEAR, END_YEAR + 1)
                      if len(coverage.get(str(y), set())) != 12]
        if incomplete:
            raise RuntimeError("Missing months in the following years: " + str(incomplete))
        shutil.copyfile(temp_file, target)

    sha = hashlib.sha256(target.read_bytes()).hexdigest()
    manifest = {
        "dataset": "DOT International Report Departures",
        "source_page": SOURCE_PAGE,
        "download_url": source,
        "downloaded_utc": datetime.now(timezone.utc).isoformat(),
        "filter": "1990 <= Year <= 2021 (all types, all airports, all 16 original columns)",
        "row_count": count,
        "year_counts": year_counts,
        "months_per_year": {k: len(v) for k, v in coverage.items()},
        "csv_gzip": target.name,
        "bytes": target.stat().st_size,
        "sha256_gzip": sha,
        "note": ("Current live DOT data can differ from the archived file used in "
                 "the MIS581 paper; do not assume raw snapshots are identical."),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"rows": count, "size_bytes": target.stat().st_size, "sha256": sha}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=Path("data/raw"))
    download(p.parse_args().output)
