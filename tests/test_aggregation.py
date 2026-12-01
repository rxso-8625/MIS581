"""Simple synthetic tests, requiring only pandas and src.analyze."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import pandas as pd
from analyze import aggregate_by_airport, calculate_measures


def test_aggregation_sums_segments_not_rows():
    d = pd.DataFrame({
        'Year':[2019,2019,2019,2019,2018],
        'Month':[1,2,1,1,1],
        'usg_apt_id':[101,101,202,202,101],
        'usg_apt':['AAA','AAA','BBB','BBB','AAA'],
        'Total':[5,7,3,4,9],
    })
    a = aggregate_by_airport(d)
    assert a[(a.Year==2019)&(a.usg_apt_id==101)].segments.iloc[0]==12
    out,top = calculate_measures(a, top_n=1, base_year=2019)
    assert top[0]==101
    row = out.loc[out.year.eq(2019)].iloc[0]
    assert row.all_segments==19
    assert abs(row.fixed_ten_share_pct - (12/19*100))<1e-10
    assert abs(row.hhi_airport_id - (((12/19*100)**2)+((7/19*100)**2)))<1e-10


if __name__ == "__main__":
    test_aggregation_sums_segments_not_rows()
    print("Synthetic aggregation test passed")
