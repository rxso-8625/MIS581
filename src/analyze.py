"""Reproduce the MIS581 flight-segment concentration analysis from a DOT CSV.

The historical DOT extract labels rows "Departures", but the Total field represents
reported nonstop international flight segments arriving at or departing from each
U.S. gateway, not outbound-only flights or individual passengers.

Usage:
    python src/analyze.py --source data/raw/International_Report_Departures.csv --output outputs
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.stattools import durbin_watson


def read_and_clean(csv_path: Path) -> tuple[pd.DataFrame, dict]:
    # Retain literal carrier code 'NA' (it is not necessarily a missing value).
    raw = pd.read_csv(csv_path, keep_default_na=False, low_memory=False)
    for col in ('Year', 'Month', 'usg_apt_id', 'Total', 'Scheduled', 'Charter'):
        raw[col] = pd.to_numeric(raw[col], errors='coerce')
    audit = {
        'source_file': csv_path.name,
        'source_rows': int(len(raw)),
        'earliest_year': int(raw.Year.min()),
        'latest_year': int(raw.Year.max()),
        'duplicate_source_rows': int(raw.duplicated().sum()),
        'literal_NA_carrier_records': int((raw.carrier == 'NA').sum()),
        'blank_carrier_records': int((raw.carrier == '').sum()),
        'negative_total_records': int((raw.Total < 0).sum()),
        'scheduled_charter_mismatches': int(((raw.Scheduled + raw.Charter) != raw.Total).sum()),
    }
    ok = (
        raw.Year.between(1990, 2021) & raw.Month.between(1, 12)
        & raw.usg_apt_id.notna() & raw.Total.notna() & raw.Total.ge(0)
        & raw.type.eq('Departures')
    )
    cleaned = raw.loc[ok].copy()
    audit['clean_rows_1990_2021'] = int(len(cleaned))
    audit['reporting_months_per_year'] = {
        str(int(year)): int(months)
        for year, months in cleaned.groupby('Year').Month.nunique().items()
    }
    # Twelve months in an extract do not guarantee complete carrier/airport reporting.
    audit['full_year_observation_qualification'] = (
        'Calendar months present; completeness of every airport/carrier report not guaranteed.'
    )
    if any(count != 12 for count in audit['reporting_months_per_year'].values()):
        raise ValueError('At least one year in 1990–2021 does not contain all 12 months.')
    return cleaned, audit


def aggregate_by_airport(cleaned: pd.DataFrame) -> pd.DataFrame:
    """One row per U.S. gateway identifier and year; sum Total, never count CSV rows."""
    return (cleaned.groupby(['Year', 'usg_apt_id'], as_index=False)
            .agg(segments=('Total', 'sum'), months_reported=('Month', 'nunique')))


def calculate_measures(annual: pd.DataFrame, top_n: int = 10,
                       base_year: int = 2019) -> tuple[pd.DataFrame, list[int]]:
    ranked = annual.loc[annual.Year.eq(base_year)].nlargest(top_n, 'segments')
    if len(ranked) < top_n:
        raise ValueError('Insufficient airports to form requested base-year top group.')
    fixed_ids = ranked.usg_apt_id.astype(int).tolist()
    annual_sum = annual.groupby('Year').segments.sum()
    fixed_sum = annual.loc[annual.usg_apt_id.isin(fixed_ids)].groupby('Year').segments.sum()
    changing_sum = (annual.sort_values('segments', ascending=False)
                    .groupby('Year').head(top_n).groupby('Year').segments.sum())
    pct = annual.assign(share=lambda x: x.segments / x.Year.map(annual_sum) * 100)
    hhi = pct.assign(sq=lambda x: x.share.pow(2)).groupby('Year').sq.sum()
    reporting = annual.loc[annual.segments.gt(0)].groupby('Year').size()
    years = np.arange(int(annual.Year.min()), int(annual.Year.max()) + 1)
    out = pd.DataFrame({
        'year': years,
        'all_segments': annual_sum.reindex(years).to_numpy(),
        'fixed_ten_segments': fixed_sum.reindex(years).to_numpy(),
        'fixed_ten_share_pct': (fixed_sum / annual_sum * 100).reindex(years).to_numpy(),
        'changing_top_ten_share_pct': (changing_sum / annual_sum * 100).reindex(years).to_numpy(),
        'hhi_airport_id': hhi.reindex(years).to_numpy(),
        'reporting_airports': reporting.reindex(years).to_numpy(),
    })
    return out, fixed_ids


def trend_test(data: pd.DataFrame, column: str, maxlags: int = 2) -> dict:
    years = data.year.to_numpy(dtype=float) - 1990
    y = data[column].to_numpy(dtype=float)
    X = sm.add_constant(years)
    base = sm.OLS(y, X).fit()
    result = base.get_robustcov_results(cov_type='HAC', maxlags=maxlags, use_t=True)
    ci = result.conf_int(alpha=0.05)[1]
    return dict(n=len(data), slope=float(result.params[1]), se_hac=float(result.bse[1]),
                t_hac=float(result.tvalues[1]), p=float(result.pvalues[1]),
                ci_low=float(ci[0]), ci_high=float(ci[1]),
                r_squared_ols=float(base.rsquared),
                durbin_watson=float(durbin_watson(base.resid)), lag=maxlags)


def glsar_sensitivity(data: pd.DataFrame, column: str) -> dict:
    X = sm.add_constant(data.year.to_numpy(float) - 1990)
    y = data[column].to_numpy(float)
    model = sm.GLSAR(y, X, rho=1)
    fitted = model.iterative_fit(maxiter=10)
    return dict(n=int(fitted.nobs), slope=float(fitted.params[1]),
                p=float(fitted.pvalues[1]), estimated_rho=float(model.rho[0]))


def create_figures(series: pd.DataFrame, directory: Path) -> None:
    plt.rcParams.update({
        'font.family':'DejaVu Sans', 'font.size':10, 'axes.spines.top':False,
        'axes.spines.right':False, 'figure.facecolor':'white', 'savefig.facecolor':'white'
    })
    def setup(axis, ylabel):
        axis.axvspan(2019.5, 2021.5, color='#e8ebef', alpha=.7)
        axis.set(xlim=(1990,2021), xlabel='Calendar year', ylabel=ylabel)
        axis.grid(axis='y', color='#e2e5e8', lw=.8)
    fig, ax = plt.subplots(figsize=(8.1, 4.2))
    ax.plot(series.year, series.all_segments/1e6, lw=2, label='All U.S. gateways')
    ax.plot(series.year, series.fixed_ten_segments/1e6, lw=2, label='Fixed 2019 top ten')
    setup(ax,'Reported international flight segments (millions)')
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(directory/'figure_1_annual_segments.png',dpi=220); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8.1, 4.2))
    ax.plot(series.year, series.fixed_ten_share_pct, lw=2, label='Fixed 2019 top ten')
    ax.plot(series.year, series.changing_top_ten_share_pct, lw=1.7, ls='--', label='Top ten reselected each year')
    setup(ax,'Share of reported international flight segments (%)')
    ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(directory/'figure_2_top_ten_shares.png',dpi=220); plt.close(fig)
    fig, ax = plt.subplots(figsize=(8.1, 4.2))
    ax.plot(series.year, series.hhi_airport_id, lw=2)
    setup(ax,'Airport-level HHI (0–10,000 scale)')
    fig.tight_layout(); fig.savefig(directory/'figure_3_airport_hhi.png',dpi=220); plt.close(fig)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True, help='Local historical DOT CSV export')
    p.add_argument('--output', type=Path, default=Path('outputs'))
    args = p.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    cleaned, audit = read_and_clean(args.source)
    annual = aggregate_by_airport(cleaned)
    series, fixed_ids = calculate_measures(annual)
    # Use the 2019 reported airport code for each stable U.S. gateway identifier.
    base = annual.loc[annual.Year.eq(2019)].nlargest(10, 'segments').copy()
    codes = (cleaned.loc[cleaned.Year.eq(2019)]
             .groupby('usg_apt_id').usg_apt.agg(lambda x:x.mode().iloc[0]))
    base['code'] = base.usg_apt_id.map(codes)
    base['rank'] = range(1,11)
    base[['rank','code','usg_apt_id','segments']].to_csv(
        args.output/'fixed_2019_top_ten.csv', index=False)
    series.to_csv(args.output/'annual_concentration_1990_2021.csv', index=False)
    pre = series.query('1990 <= year <= 2019')
    tests = {'fixed_ten': trend_test(pre,'fixed_ten_share_pct'),
             'hhi': trend_test(pre,'hhi_airport_id')}
    reject, adj, _, _ = multipletests([tests['fixed_ten']['p'], tests['hhi']['p']],
                                      alpha=.05, method='holm')
    for i, key in enumerate(('fixed_ten','hhi')):
        tests[key]['p_holm'] = float(adj[i])
        tests[key]['reject_h0_holm'] = bool(reject[i])
    pd.DataFrame([{'outcome':k,**v} for k,v in tests.items()]).to_csv(
        args.output/'regression_results.csv', index=False)
    extras = {
        '2000_2019_hhi':trend_test(pre.query('year>=2000'),'hhi_airport_id'),
        '2003_2019_hhi':trend_test(pre.query('year>=2003'),'hhi_airport_id'),
        '1990_2019_changing_top_ten':trend_test(pre,'changing_top_ten_share_pct'),
        '1990_2019_hhi_glsar_ar1':glsar_sensitivity(pre,'hhi_airport_id'),
        'hac_lag_hhi':{str(k):trend_test(pre,'hhi_airport_id', k) for k in (1,3,4)},
    }
    summary = dict(audit=audit, fixed_2019_airport_ids=fixed_ids,
                   hypothesis_tests=tests, sensitivity=extras)
    (args.output/'statistical_results.json').write_text(json.dumps(summary,indent=2))
    create_figures(series,args.output)
    print('Historical DOT input rows:',audit['source_rows'])
    print('Valid rows, full calendar years 1990–2021:',audit['clean_rows_1990_2021'])
    print('2019 top-ten U.S. gateways:', ', '.join(base.code))
    for key,val in tests.items():
        print(key, 'slope',round(val['slope'],4),'p',round(val['p'],5),
              '95% CI',tuple(round(val[k],4) for k in ('ci_low','ci_high')),
              'reject H0:',val['reject_h0_holm'])
    print('Wrote results to',args.output.resolve())


if __name__ == '__main__':
    main()
