"""Recalculate annual segment totals in SQLite from the same DOT historical export.

Usage:
  python src/sql_check.py --source data/raw/International_Report_Departures.csv \
      --compare outputs/annual_concentration_1990_2021.csv
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sqlite3
import pandas as pd


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path)
    p.add_argument('--compare',required=True,type=Path)
    p.add_argument('--chunksize',type=int,default=100_000)
    args=p.parse_args()
    con=sqlite3.connect(':memory:')
    first=True
    for chunk in pd.read_csv(args.source, usecols=['Year','Month','usg_apt_id','Total','type'],
                             dtype=str, keep_default_na=False, chunksize=args.chunksize):
        for col in ['Year','Month','usg_apt_id','Total']:
            chunk[col]=pd.to_numeric(chunk[col],errors='coerce')
        chunk.to_sql('source_records',con,if_exists='replace' if first else 'append',index=False)
        first=False
    query=(Path(__file__).resolve().parents[1]/'sql'/'annual_gateway_segments.sql').read_text()
    gateway_totals=pd.read_sql_query(query,con)
    sqlite_yearly=gateway_totals.groupby('year',as_index=False).total_segments.sum()
    python_totals=pd.read_csv(args.compare)[['year','all_segments']]
    check=sqlite_yearly.merge(python_totals,on='year',how='outer')
    check['difference']=check.total_segments-check.all_segments
    max_diff=float(check['difference'].abs().max())
    print('All years match Python annual segment totals:',max_diff==0)
    print('Maximum absolute difference:',max_diff)
    if max_diff!=0 or check['difference'].isna().any():
        raise SystemExit('SQLite and Python values differ; inspect data and transformations.')

if __name__=='__main__':
    main()
