"""Offline checks of quotes.py. Run: python research/daytrade/test_quotes.py"""
import tempfile
from pathlib import Path

import numpy as np

import multi
import quotes


def test_times_are_new_york_in_summer_and_winter():
    assert quotes.moment("2024-07-01", 15, 389) == "2024-07-01T13:45:05Z"
    assert quotes.moment("2024-01-03", 389, 389) == "2024-01-03T20:59:02Z"


def test_orders_match_the_paper_trader():
    yes, no = np.r_[-np.ones(14), np.ones(376)], -np.ones(390)
    assert quotes.trades(yes) == [(1, -1.0), (15, 2.0), (389, -1.0)]
    assert quotes.trades(no) == [(1, -1.0), (389, 1.0)]


def test_buys_pay_the_ask_and_sales_get_the_bid():
    r = quotes.session_return([(1, -1.0), (389, 1.0)], [(100.0, 100.1), (98.9, 99.0)], 100.0)
    assert np.isclose(r, (100 - 99 - 100 * multi.SEC - multi.TAF) / 100)


def test_download_skips_one_sided_quotes_and_resumes():
    asked = []

    class Fake:
        def call(self, method, url):
            asked.append(url)
            return {"quotes": [{"bp": 0, "ap": 5}, {"bp": 4, "ap": 5}]}

    with tempfile.TemporaryDirectory() as t:
        quotes.CACHE, quotes.time.sleep = Path(t) / "q.csv", lambda s: None
        quotes.download(Fake(), ["2024-01-03T14:31:05Z"])
        quotes.download(Fake(), ["2024-01-03T14:31:05Z", "2024-01-04T14:31:05Z"])
        assert quotes.load()["2024-01-03T14:31:05Z"] == (4, 5) and len(asked) == 2


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f()
            print("ok", name)
