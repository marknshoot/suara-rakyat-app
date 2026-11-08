import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import model
import scraper
from app import label_counts, prepare_reviews, review_table, reviews_csv, star_agreement, top_words, trend_table, unreadable_count
from model import char_ngrams, load_model, predict_reviews, tokens, word_ngrams
from scraper import fetch_reviews, wib

ANALYSIS_TEXTS = [
    "aplikasi error terus gak bisa login",
    "otp tidak masuk, error terus",
    "mantap sangat membantu",
    "mantap terima kasih",
    "⭐⭐⭐",
    "nik saya 3171234567890001 tidak terdaftar",
]

APP_TEXTS = ["aplikasi error terus gak bisa login", "mantap sangat membantu", "otp tidak masuk masuk", "terima kasih bagus"]

SAMPLES = json.loads((Path(__file__).with_name("parity_samples.json")).read_text(encoding="utf-8"))

NEWEST = datetime(2026, 10, 16, 12, 0, tzinfo=wib)


def fake_pages(n, newest=None, step_hours=3):
    newest = newest or datetime.now(wib)
    items = [
        {
            "reviewId": f"r{i}",
            "userName": "Nama Asli",
            "userImage": "https://foto",
            "content": APP_TEXTS[i % len(APP_TEXTS)],
            "score": [1, 5, 1, 5][i % 4],
            "thumbsUpCount": i % 7,
            "appVersion": "1.0",
            "at": (newest - timedelta(hours=step_hours * i)).astimezone().replace(tzinfo=None),
            "replyContent": None,
        }
        for i in range(n)
    ]

    def fetch(app_id, token):
        start = token or 0
        return items[start : start + 200], (start + 200 if start + 200 < n else None)

    return fetch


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


def reference_contributions(text):
    cfg = model.config
    toks = tokens(text, cfg["use_slang"])
    grams = word_ngrams(toks, cfg["word_ngram_max"])
    owners = [(i,) for i in range(len(toks))] + [(i, i + 1) for i in range(len(toks) - 1)]
    feats = [(model.word_index.get(g), o) for g, o in zip(grams, owners)]
    char = [(model.char_index.get(x), (i,)) for i, t in enumerate(toks) for x in char_ngrams([t], cfg["char_min"], cfg["char_max"])]
    entries = []
    for block, offset in ((feats, 0), (char, model.n_word)):
        counts = {}
        for col, own in block:
            if col is None:
                continue
            e = counts.setdefault(offset + col, [0, set()])
            e[0] += 1
            e[1].update(own)
        vals = {col: (1 + math.log(cnt)) * model.idf[col] for col, (cnt, _) in counts.items()}
        norm = math.sqrt(sum(v * v for v in vals.values()))
        entries += [(col, vals[col] / norm, sorted(own)) for col, (_, own) in counts.items() if col < model.n_cols]
    scores = model.offset + sum(model.coef[:, col] * v for col, v, _ in entries)
    best = int(np.argmax(scores))
    contrib = [0.0] * len(toks)
    for col, v, own in entries:
        w = model.coef[:, col]
        push = (w[best] - (w.sum() - w[best]) / 2) * v
        for o in own:
            contrib[o] += push / len(own)
    return contrib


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


@pytest.fixture
def app(monkeypatch):
    seen = {}

    def info(app_id):
        seen["app_id"] = app_id
        if app_id == "com.tidak.ada":
            return None
        return {"title": "Aplikasi Uji", "developer": "Instansi Uji", "icon": None, "reviews": 100}

    monkeypatch.setattr(scraper, "app_info", info)
    monkeypatch.setattr(scraper, "fetch_page", fake_pages(400))
    at = AppTest.from_file("app.py", default_timeout=120)
    at.seen = seen
    return at.run()


@pytest.fixture(scope="module")
def loaded():
    return load_model()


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


def test_initial_page(app):
    assert app.title[0].value.endswith("Suara Rakyat")
    assert len(app.selectbox[0].options) == 7
    assert app.date_input[1].value - app.date_input[0].value == timedelta(days=6)
    assert not app.exception


def test_start_after_end_is_rejected(app):
    today = app.date_input[1].value
    app.date_input[0].set_value(today)
    app.date_input[1].set_value(today - timedelta(days=3)).run()
    app.button[0].click().run()
    assert any("Start date" in e.value for e in app.error)
    assert "hasil" not in app.session_state


def test_invalid_custom_app_id(app):
    app.selectbox[0].set_value("Aplikasi lain (isi application ID)").run()
    app.text_input[0].set_value("bukan id").run()
    app.button[0].click().run()
    assert any("application ID" in e.value for e in app.error)


def test_play_store_link_is_accepted(app):
    app.selectbox[0].set_value("Aplikasi lain (isi application ID)").run()
    app.text_input[0].set_value("https://play.google.com/store/apps/details?id=com.contoh.app&hl=id").run()
    app.button[0].click().run()
    assert app.seen["app_id"] == "com.contoh.app"
    assert not app.error


def test_unknown_app(app):
    app.selectbox[0].set_value("Aplikasi lain (isi application ID)").run()
    app.text_input[0].set_value("com.tidak.ada").run()
    app.button[0].click().run()
    assert any("tidak ditemukan" in e.value for e in app.error)


def test_successful_search_shows_dashboard(app):
    app.button[0].click().run()
    assert not app.exception and not app.error
    labels = [m.label for m in app.metric]
    assert labels == ["Ulasan dibaca", "Negatif", "Netral", "Positif"]
    shown = app.dataframe[0].value
    assert set(shown["nada"]) == {"Negatif"}
    assert "userName" not in shown.columns
    hasil = app.session_state["hasil"]
    start = datetime.combine(hasil["start"], datetime.min.time(), wib)
    assert hasil["res"]["reviews"]["at"].min() >= start
    assert int(app.metric[0].value.replace(".", "")) == len(hasil["res"]["reviews"])
    assert len(shown) == label_counts(hasil["frame"])["negative"]


def test_filter_positive(app):
    app.button[0].click().run()
    app.radio[0].set_value("Positif").run()
    assert set(app.dataframe[0].value["nada"]) == {"Positif"}


def test_empty_range(app, monkeypatch):
    monkeypatch.setattr(scraper, "fetch_page", fake_pages(50, newest=datetime.now(wib) - timedelta(days=60)))
    app.button[0].click().run()
    assert any("Tidak ada ulasan" in i.value for i in app.info)


def test_limit_warning(app, monkeypatch):
    monkeypatch.setattr(scraper, "fetch_page", fake_pages(3000, step_hours=0.01))
    monkeypatch.setattr(scraper, "max_fetch", 1000)
    app.button[0].click().run()
    assert any("dibatasi 1.000 ulasan" in w.value for w in app.warning)


def test_parity_with_sklearn():
    texts = [s["text"] for s in SAMPLES]
    for model_id in ["svm", "logreg", "nb"]:
        load_model("model", model_id)
        preds = predict_reviews(texts)
        mismatch, max_diff = 0, 0.0
        for s, got in zip(SAMPLES, preds):
            exp = s["probs"][model_id]
            if got["label"] is None:
                continue
            max_diff = max(max_diff, max(abs(a - b) for a, b in zip(got["probs"], exp)))
            mismatch += got["label"] != model.labels[exp.index(max(exp))]
        print(f"model={model_id} samples={len(SAMPLES)} label_mismatch={mismatch} max_prob_diff={max_diff:.2e}")
        assert mismatch == 0
        assert max_diff < 1e-5


def test_contributions_match_reference(loaded):
    texts = [s["text"] for s in SAMPLES[:200]]
    for text, p in zip(texts, predict_reviews(texts)):
        if p["label"] is None:
            continue
        got = [w for _, w in p["tokens"]]
        assert np.allclose(got, reference_contributions(text), atol=1e-9), text


def test_batch_equals_single(loaded):
    texts = ["gk bisa login", "", "mantap", "otp tidak masuk masuk masuk"]
    for single, text in zip(predict_reviews(texts), texts):
        assert single == predict_reviews([text])[0]


def test_unreadable_text_has_no_label(loaded):
    for text in ["", "   ", "!!! ???", "⭐⭐⭐"]:
        p = predict_reviews([text])[0]
        assert p["label"] is None and p["confidence"] is None


def test_obvious_examples(loaded):
    assert predict_reviews(["aplikasi error terus, gak bisa login, otp tidak masuk"])[0]["label"] == "negative"
    assert predict_reviews(["mantap sangat membantu, terima kasih"])[0]["label"] == "positive"


def test_token_contributions_follow_tokens(loaded):
    p = predict_reviews(["gk bisa login"])[0]
    assert [t for t, _ in p["tokens"]] == ["tidak", "bisa", "login"]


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
