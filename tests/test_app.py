from datetime import date, datetime, timedelta

import pandas as pd
import pytest

from app import label_counts, prepare_reviews, review_table, reviews_csv, star_agreement, top_words, trend_table, unreadable_count
from model import load_model, predict_reviews
from scraper import fetch_reviews, wib

ANALYSIS_TEXTS = [
    "aplikasi error terus gak bisa login",
    "otp tidak masuk, error terus",
    "mantap sangat membantu",
    "mantap terima kasih",
    "⭐⭐⭐",
    "nik saya 3171234567890001 tidak terdaftar",
]

NEWEST = datetime(2026, 10, 16, 12, 0, tzinfo=wib)


def fake_source(n, step_hours=6, page=200):
    items = [
        {
            "reviewId": f"r{i}",
            "userName": "Nama Asli",
            "userImage": "https://foto",
            "content": f"ulasan {i}",
            "score": 1 + i % 5,
            "thumbsUpCount": 0,
            "appVersion": "1.0",
            "at": (NEWEST - timedelta(hours=step_hours * i)).astimezone().replace(tzinfo=None),
            "replyContent": "terima kasih" if i % 3 == 0 else None,
        }
        for i in range(n)
    ]
    calls = []

    def fetch(app_id, token):
        start = token or 0
        calls.append(start)
        nxt = start + page if start + page < n else None
        return items[start : start + page], nxt

    return fetch, calls


@pytest.fixture(scope="module")
def analysis():
    t0 = datetime(2026, 10, 16, 9, tzinfo=wib)
    df = pd.DataFrame(
        {
            "review_id": [f"r{i}" for i in range(len(ANALYSIS_TEXTS))],
            "at": [t0 - timedelta(days=i) for i in range(len(ANALYSIS_TEXTS))],
            "score": [1, 1, 5, 5, 3, 1],
            "content": ANALYSIS_TEXTS,
            "app_version": "1.0",
            "thumbs_up": 0,
            "replied": [True, False, False, False, False, False],
        }
    )
    load_model()
    preds = predict_reviews(ANALYSIS_TEXTS)
    return {"frame": prepare_reviews(df, preds), "preds": preds}


def test_counts_exclude_unreadable(analysis):
    c = label_counts(analysis["frame"])
    assert sum(c.values()) == 5 and unreadable_count(analysis["frame"]) == 1
    assert c["positive"] == 2


def test_personal_numbers_are_masked(analysis):
    assert not analysis["frame"]["content"].str.contains("3171234567890001").any()
    assert analysis["frame"]["content"].str.contains(r"\[angka\]").any()


def test_star_agreement_between_0_and_1(analysis):
    assert 0 <= star_agreement(analysis["frame"]) <= 1


def test_table_filter_and_csv(analysis):
    assert set(review_table(analysis["frame"], "negative")["nada"]) == {"Negatif"}
    csv = reviews_csv(analysis["frame"]).decode("utf-8-sig")
    assert csv.splitlines()[0] == "tanggal,bintang,nada,keyakinan,disukai,dibalas,ulasan"
    assert "Tidak terbaca" in csv


def test_trend_daily(analysis):
    assert trend_table(analysis["frame"])["jumlah"].sum() == 5


def test_top_words_skip_short_and_digits(analysis):
    words = top_words(analysis["preds"], "negative")
    assert len(words) > 0
    assert all(len(w) >= 3 and not w.isdigit() for w in words["kata"])


def test_only_reviews_inside_range_are_kept():
    fetch, _ = fake_source(1000)
    res = fetch_reviews("x", date(2026, 10, 10), date(2026, 10, 12), page_fetcher=fetch)
    at = res["reviews"]["at"]
    assert len(res["reviews"]) == 12
    assert at.min() >= datetime(2026, 10, 10, tzinfo=wib)
    assert at.max() < datetime(2026, 10, 13, tzinfo=wib)


def test_stops_after_passing_start_date():
    fetch, calls = fake_source(5000, step_hours=1)
    fetch_reviews("x", date(2026, 10, 15), date(2026, 10, 16), page_fetcher=fetch)
    assert len(calls) == 1


def test_hit_limit_is_reported():
    fetch, _ = fake_source(5000, step_hours=0.1)
    res = fetch_reviews("x", date(2026, 1, 1), date(2026, 10, 16), page_fetcher=fetch, limit=400)
    assert res["hit_limit"] and res["fetched"] == 400


def test_all_reviews_exhausted_is_not_a_limit():
    fetch, _ = fake_source(300)
    res = fetch_reviews("x", date(2020, 1, 1), date(2026, 10, 16), page_fetcher=fetch)
    assert not res["hit_limit"] and len(res["reviews"]) == 300


def test_reviewer_identity_is_not_kept():
    fetch, _ = fake_source(50)
    res = fetch_reviews("x", date(2026, 10, 1), date(2026, 10, 16), page_fetcher=fetch)
    assert "userName" not in res["reviews"].columns and "userImage" not in res["reviews"].columns
    assert res["reviews"]["replied"].sum() == 17
