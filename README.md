# Suara Rakyat

Suara Rakyat reads the tone of Indonesian public-service app reviews on Google Play and turns
them into a dashboard for service managers. The user picks an app and a date range; the app
fetches the reviews, labels each one negative, neutral, or positive with a trained Linear SVM,
and shows the tone share, the daily trend, the words that drive each tone, and the reviews per
tone with a CSV download.

Live app: https://suara-rakyat.streamlit.app

Software Engineering final project. Team: Nehemiah, Marcel, Wilson, Hans, Daniel.

## Apps

Six apps are built in; any other app works through an application id or a full Play Store link.

| App | Application id |
|---|---|
| Mobile JKN | `app.bpjs.mobile` |
| JMO | `com.bpjstku` |
| SATUSEHAT Mobile | `com.telkom.tracencare` |
| MyPertamina | `com.dafturn.mypertamina` |
| Access by KAI | `com.kai.kaiticketing` |
| Info BMKG | `com.Info_BMKG` |

## How to run

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app needs internet for Google Play. Results are not stored; each search fetches fresh.

## How to test

```bash
python -m pytest -q                        # 26 unit and UI tests, no internet

pip install playwright && python -m playwright install chromium   # scenarios only
python tests/run_scenarios.py <url> live   # 14 black-box scenarios
```

## Model

One Linear SVM over TF-IDF word (1-2 gram) and character (2-5 gram) features, trained once and
served read-only from `model/`. On the held-out test set it reaches macro-F1 0.668, accuracy
82.7%, and neutral-class F1 0.271. Class bias and temperature are tuned on validation only.
The app reproduces the research prediction exactly: 0 label differences over 3,018 parity texts.

## Dataset

IGAR v3 (`Rating_labeled.csv`), 617,722 Google Play reviews from six apps (May 2012 - March 2023).
Labels come from star ratings: 1-2 negative, 3 neutral, 4-5 positive. Exact duplicates (234,107)
are merged by normalized text and a majority label. The 361,287 train-ready texts are split by MD5
of the text key into 288,775 train / 36,285 validation / 36,227 test, so the same text never
crosses splits. Raw data is not in the repo; download it and put `Rating_labeled.csv` in `dataset/`.

## Key numbers

| Item | Value |
|---|---|
| Raw reviews | 617,722 |
| Exact duplicates | 234,107 |
| Train-ready texts | 361,287 |
| Split (train / val / test) | 288,775 / 36,285 / 36,227 |
| TF-IDF features | 343,970 |
| Test macro-F1 / accuracy / neutral F1 | 0.6678 / 82.73% / 0.2711 |
| Parity texts / label differences | 3,018 / 0 |
| Unit and UI tests | 26 passing |
| Live scenarios | 14 / 14 |
| 7-day Mobile JKN search | under 30 s |

Every figure above is reproduced from `reports/` by `notebooks/experiments.ipynb`.

## Project structure

```
app.py                Streamlit app: input, fetch, dashboard, CSV
model.py              load model/ and run normalization plus inference
scraper.py            Google Play review fetch
slang_id.json         slang dictionary read by model.py
model/                trained weights (meta, vocab, idf, coef)
requirements.txt      runtime dependencies
pytest.ini            test configuration
dataset/              Rating_labeled.csv (gitignored)
tests/                test_app.py, run_scenarios.py, parity fixture, recorded results
notebooks/            experiments.ipynb, verification_diff.md, run output
reports/              evaluation evidence: JSON, Markdown, PNG
annotation/           human relabel sheets (pending)
test_data/            60-sentence language test
docs/                 requirements_v5.md, data audit, design, evaluation, the two
                      interview guides, diagrams/
```

## Run the experiments

Open `notebooks/experiments.ipynb` and run it top to bottom. It covers data audit,
cleaning and dedupe, MD5 split, TF-IDF features, model training, bias and temperature tuning, test
evaluation, model export, label-noise analysis, bootstrap, the 60-sentence test, external
comparison, cosine analysis, and the 2026 new-review check. Optional sections that need IndoBERT
or the internet are guarded, so a missing artifact or dataset does not break the run.

## Limitations

- Labels come from star ratings, not human annotation. Star labels are noisy.
- The model reads word patterns; sarcasm and long mixed reviews can be misread.
- Training data ends in 2023, so newer terms and features may be unknown.
- Info BMKG and Access by KAI have little data, so their scores are the least stable.
- Only Android reviewers who chose to write are represented, not all citizens.
- Results are a monitoring aid, not an official institutional assessment.
- `google-play-scraper` is not an official Google API and can break if the Play page changes.
- At most 10,000 newest reviews per search; older reviews may be missed.
- No login, no database, no public API; searches are not saved.

## Dataset citation

Isnan, M. and Pardamean, B. (2025). IGAR: Indonesian Government App Review Dataset. Mendeley
Data, V3. https://doi.org/10.17632/7zryc6k76z.3. License CC BY 4.0.

Article: Isnan, M. and Pardamean, B. (2026). IGAR: Indonesian government applications review for
sentiment analysis dataset. Data in Brief, 66, 112708. https://doi.org/10.1016/j.dib.2026.112708
