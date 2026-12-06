# Experiment notebook: fresh run against the frozen reports

What this file is: the anchor-by-anchor comparison between the frozen evidence in `reports/`
(never overwritten) and the fresh run of `notebooks/experiments.ipynb`, whose output is committed in
`notebooks/verification/`. Only the JSON, JSONL, Markdown and figure files of that run are kept; the
run also writes about 1.0 GB of matrices, feature caches and fitted candidate models, which are not
part of this checkout, so point the notebook's `OUT` constant at `notebooks/verification/` before
re-running it. Produced on 2026-12-05 on the Linux workstation, Python 3.13.5, numpy 2.4.2,
pandas 2.3.3, scipy 1.17.1, scikit-learn 1.8.0, lightgbm 4.6.0, from `dataset/Rating_labeled.csv`
(617,722 rows) and `dataset/VADER_labeled.csv`.

Status vocabulary:

The three reproducibility classes this run reports are:

| Status | Meaning |
|---|---|
| EXACT | the fresh run reproduces the frozen value exactly; no tolerance |
| ENVIRONMENT-SENSITIVE | the fresh value moves; the delta is recorded in this file and is **not** patched |
| FROZEN-ONLY | no fresh value can exist on this machine (Colab artifacts, internet, or an input that is not part of this checkout); the frozen value stays the only evidence |

Deterministic models (split, audit, features, deployed SVM, Multinomial NB, Dummy) are in the EXACT
class and do match exactly, which is what proves the deltas elsewhere are solver noise rather than a
methodology change. The tolerance for iterative comparators is 0.01 macro-F1; the notebook asserts a
tighter 0.005 band, and the worst measured delta is 0.0045.

Methodology freeze: no split key, feature configuration, hyperparameter, bias grid, temperature fit,
metric, seed or sample count was changed for this run. Where a number differs, the difference comes
from the numerical path of a solver on this machine (liblinear dual coordinate descent and lbfgs
reach a marginally different point than on the machine that produced `reports/`), and it is
recorded below rather than tuned away.

## The headline anchors

| Anchor | Fresh run | Frozen reports | Status |
|---|---|---|---|
| raw rows | 617722 | 617722 | EXACT |
| exact duplicate content | 234107 | 234107 | EXACT |
| prepared rows | 361287 | 361287 | EXACT |
| split train / val / test | 288775 / 36285 / 36227 | 288775 / 36285 / 36227 | EXACT |
| test macro-F1 (svc_wordchar_C0.1) | 0.6678 | 0.6678 | EXACT |
| test accuracy | 0.8273 | 0.8273 | EXACT |
| neutral F1 | 0.2711 | 0.2711 | EXACT |

## Full table

| anchor | status | fresh run | frozen reports | note |
|---|---|---|---|---|
| data: raw rows | EXACT | 617722 | 617722 |  |
| data: exact duplicate content | EXACT | 234107 | 234107 |  |
| data: empty after normalize | EXACT | 148 | 148 |  |
| data: unique text keys | EXACT | 362292 | 362292 |  |
| data: keys dropped on tie | EXACT | 1005 | 1005 |  |
| data: rows in tied keys | EXACT | 2290 | 2290 |  |
| data: prepared rows | EXACT | 361287 | 361287 |  |
| data: rows represented | EXACT | 615284 | 615284 |  |
| data: share single token keys | EXACT | 0.0163 | 0.0163 |  |
| data: date_min | EXACT | 2012-05-11 17:18:48 | 2012-05-11 17:18:48 |  |
| data: date_max | EXACT | 2023-03-26 01:32:45 | 2023-03-26 01:32:45 |  |
| data: prepared_label_counts | EXACT | same | same |  |
| data: split_counts | EXACT | same | same |  |
| data: label_counts_raw | EXACT | same | same |  |
| data: app_counts_raw | EXACT | same | same |  |
| data: score_by_label | EXACT | same | same |  |
| data: null_counts | EXACT | same | same |  |
| data: token_len_percentiles | EXACT | same | same |  |
| data: full dict, 20 keys | EXACT | 20 | 20 |  |
| data: split train/val/test | EXACT | {"test": 36227, "train": 288775, "val": 36285} | {"test": 36227, "train": 288775, "val": 36285} | 288775 / 36285 / 36227 |
| features: n_word | EXACT | 254358 | 254358 |  |
| features: n_char | EXACT | 89612 | 89612 |  |
| features: n_features (wordchar) | EXACT | 343970 | 343970 |  |
| label noise: keys seen 2+ | EXACT | same | same |  |
| label noise: rows in those keys | EXACT | same | same |  |
| label noise: oracle accuracy | EXACT | same | same |  |
| label noise: oracle macro-F1 | EXACT | same | same |  |
| label noise: neutral rows outside majority | EXACT | same | same |  |
| label noise: example_mixed (5 words) | EXACT | same | same |  |
| dirty labels: teks_unik | EXACT | same | same |  |
| dirty labels: teks_muncul_ulang | EXACT | same | same |  |
| dirty labels: teks_label_bertabrakan | EXACT | same | same |  |
| dirty labels: baris_di_teks_bertabrakan | EXACT | same | same |  |
| dirty labels: contoh (12) | EXACT | same | same |  |
| selection: deploy name | EXACT | svc_wordchar_C0.1 | svc_wordchar_C0.1 |  |
| selection: SVM val macro-F1 | EXACT | 0.6649 | 0.6649 |  |
| selection: SVM test macro-F1 | EXACT | 0.6678 | 0.6678 |  |
| selection: SVM test accuracy | EXACT | 0.8273 | 0.8273 |  |
| selection: SVM neutral F1 | EXACT | 0.2711 | 0.2711 |  |
| selection: SVM test confusion | EXACT | [[19442, 1207, 636], [1418, 749, 372], [1594, 1031, 9778]] | [[19442, 1207, 636], [1418, 749, 372], [1594, 1031, 9778]] |  |
| selection: SVM bias | EXACT | [-0.04, 0.72, 0.0] | [-0.04, 0.72, 0.0] |  |
| selection: SVM temperature | EXACT | 0.4333 | 0.4333 |  |
| selection: polarity flip rate | EXACT | same | same |  |
| selection: weighted macro-F1 | EXACT | same | same |  |
| selection: per-app macro-F1 | EXACT | same | same |  |
| selection: agree == 1 macro-F1 | EXACT | same | same |  |
| selection: binary neg/pos | EXACT | same | same |  |
| selection: label noise ceiling copy | EXACT | same | same |  |
| selection: 40 error examples | EXACT | same | same |  |
| selection: NB test macro-F1 | EXACT | 0.651 | 0.651 |  |
| selection: NB bias / temperature | EXACT | [[-0.54, 1.22, 0.0], 1.2743] | [[-0.54, 1.22, 0.0], 1.2743] |  |
| selection: LR test macro-F1 | ENVIRONMENT-SENSITIVE | 0.6609 | 0.6628 | delta -0.0019 |
| selection: LR bias / temperature | ENVIRONMENT-SENSITIVE | [[-0.01, 1.11, 0.0], 0.9672] | [[0.08, 1.19, 0.0], 0.9572] | lbfgs path differs on this BLAS |
| selection: best_overall | FROZEN-ONLY | svc_wordchar_C0.1 | ens[indobertweet+svc_wordchar_C0.1] | IndoBERTweet candidates need Colab artifacts |
| selection: IndoBERTweet test macro-F1 | FROZEN-ONLY | null | 0.6921 | needs Colab artifacts |
| selection: IndoBERTweet int8 test macro-F1 | FROZEN-ONLY | null | 0.6837 | needs Colab artifacts |
| selection: ens[indobertweet+svc] test macro-F1 | FROZEN-ONLY | null | 0.6906 | needs Colab artifacts |
| bootstrap: CI svc_wordchar_C0.1 | EXACT | [0.6616, 0.6743] | [0.6616, 0.6743] |  |
| bootstrap: CI lr_wordchar_C2.0 | ENVIRONMENT-SENSITIVE | [0.655, 0.6671] | [0.6568, 0.6688] |  |
| bootstrap: CI mnb_word_a0.1 | EXACT | [0.6455, 0.6568] | [0.6455, 0.6568] |  |
| bootstrap: CI svc_word_C0.1 | ENVIRONMENT-SENSITIVE | [0.6598, 0.6719] | [0.6598, 0.6718] |  |
| bootstrap: CI cnb_word_a0.1 | EXACT | [0.6305, 0.6407] | [0.6305, 0.6407] |  |
| bootstrap: CI indobertweet | FROZEN-ONLY | null | [0.6861, 0.6981] | needs Colab artifacts |
| bootstrap: CI indobertweet_int8 | FROZEN-ONLY | null | [0.6775, 0.6895] | needs Colab artifacts |
| bootstrap: diff indobertweet - svc_wordchar_C0.1 | FROZEN-ONLY | null | [0.0186, 0.0296] | needs Colab artifacts |
| bootstrap: diff indobertweet_int8 - svc_wordchar_C0.1 | FROZEN-ONLY | null | [0.0101, 0.0211] | needs Colab artifacts |
| bootstrap: diff indobertweet - indobertweet_int8 | FROZEN-ONLY | null | [0.0046, 0.0118] | needs Colab artifacts |
| bootstrap: diff svc_wordchar_C0.1 - lr_wordchar_C2.0 | ENVIRONMENT-SENSITIVE | [0.0032, 0.011] | [0.0013, 0.0094] |  |
| bootstrap: diff svc_wordchar_C0.1 - mnb_word_a0.1 | EXACT | [0.0117, 0.0221] | [0.0117, 0.0221] |  |
| bootstrap: diff svc_wordchar_C0.1 - svc_word_C0.1 | ENVIRONMENT-SENSITIVE | [-0.0011, 0.0047] | [-0.001, 0.0048] |  |
| bootstrap: diff svc_wordchar_C0.1 - cnb_word_a0.1 | EXACT | [0.027, 0.0375] | [0.027, 0.0375] |  |
| external: kappa vs VADER | EXACT | 0.3338 | 0.3338 |  |
| external: agreement vs VADER (paper 0.5865) | EXACT | 0.5865 | 0.5865 |  |
| external: VADER on our test split | EXACT | {"accuracy": 0.504, "precision_weighted": 0.6931, "recall... | {"accuracy": 0.504, "precision_weighted": 0.6931, "recall... |  |
| external: paper baseline per app (12 fits) | ENVIRONMENT-SENSITIVE | differs | same numbers | fit_seconds excluded |
| external: paper baseline, all apps | ENVIRONMENT-SENSITIVE | differs | same numbers | fit_seconds excluded |
| cosine: A class means | EXACT | {"jumlah_latih": {"negative": 169369, "neutral": 20403, "... | {"jumlah_latih": {"negative": 169369, "neutral": 20403, "... |  |
| cosine: B nearest neighbours (s) | EXACT | {"sampel_uji": 5000, "seed": 42, "k": 10, "kemiripan_maks... | {"sampel_uji": 5000, "seed": 42, "k": 10, "kemiripan_maks... | detik 115.2 vs 72.3 |
| cosine: C app profile svm | EXACT | same | same |  |
| cosine: C app profile logreg | ENVIRONMENT-SENSITIVE | differs | same |  |
| cosine: C app profile nb | EXACT | same | same |  |
| cosine: C app profile indobert | FROZEN-ONLY | null | 0.996 | needs Colab artifacts |
| cosine: D Linear SVM dan Logistic Regression | ENVIRONMENT-SENSITIVE | 0.9514 | 0.9541 | label agreement |
| cosine: D Linear SVM dan Naive Bayes | EXACT | 0.8934 | 0.8934 | label agreement |
| cosine: D Linear SVM dan IndoBERTweet int8 | FROZEN-ONLY | null | 0.8913 | needs Colab artifacts |
| cosine: D Logistic Regression dan Naive Bayes | ENVIRONMENT-SENSITIVE | 0.8865 | 0.8827 | label agreement |
| cosine: D Logistic Regression dan IndoBERTweet int8 | FROZEN-ONLY | null | 0.8772 | needs Colab artifacts |
| cosine: D Naive Bayes dan IndoBERTweet int8 | FROZEN-ONLY | null | 0.8592 | needs Colab artifacts |
| language test (60 sentences) | FROZEN-ONLY | not produced | 0.75 s.d. 0.8333 per model | no `test_data/daily_language_test.csv` input was present for this run |
| 2026 new-review run | FROZEN-ONLY | not produced | 12298 rows, acc 0.862, macro-F1 0.6385 | needs internet and google-play-scraper |
| annotation kappa | FROZEN-ONLY | not produced | no frozen file (workbook empty) | annotation/results/ is empty |
| export: model/ file identity | ENVIRONMENT-SENSITIVE | ["meta.json", "coef_svm.f32", "coef_logreg.f32"] | [all 7 files identical] | list = files that differ from the shipped copies |
| export: timing-only meta.json fields | EXACT | {} | n/a | fit_seconds is machine timing, not an artifact value |
| export: parity fixture identical | ENVIRONMENT-SENSITIVE | false | true | {"svm": {"max_abs_prob_diff": 3e-06, "texts_changed": 1446}, "logreg": {"max_abs_prob_diff": 0.257039, "texts_changed": 3018}, "nb": {"max_abs_prob_diff": 0.0, "texts_changed": 0}} |
| export: artifacts shipped | ENVIRONMENT-SENSITIVE | false | n/a | false means model/ keeps the frozen copies |


## Exported artifacts (`model/`, `tests/parity_samples.json`)

The notebook stages the export in `notebooks/verification/model_export/` and compares it with the
shipped copies only in its last cell. Result (`notebooks/verification/export_diff.json`,
`shipped: false`):

| File | Bytes identical | Detail |
|---|---|---|
| `vocab_word.txt` | yes | 254,358 lines, byte-equal |
| `vocab_char.txt` | yes | 89,612 lines, byte-equal |
| `idf.f32` | yes | 343,970 float32, byte-equal |
| `coef_nb.f32` | yes | 763,074 float32, byte-equal |
| `coef_svm.f32` | **no** | 967,771 of 1,031,910 values differ, max abs difference 2.6e-06 (float32 last bits of the liblinear solution) |
| `coef_logreg.f32` | **no** | all 1,031,910 values differ, max abs difference 3.44 (lbfgs reaches a different solution here) |
| `meta.json` | **no** | `nb` block identical apart from `fit_seconds`; `svm` block differs in `intercept` last digits and `fit_seconds` (29.1 -> 54.9); `logreg` block differs in `intercept`, `bias` ([0.08, 1.19, 0.0] -> [-0.01, 1.11, 0.0]), `temperature` (0.9572 -> 0.9672), `fit_seconds` (339.6 -> 700.6) and the derived logreg metrics |
| `tests/parity_samples.json` | **no** | 3,018 texts, same texts and same rounding; `nb` probabilities identical (max diff 0.0), `svm` max diff 3e-06 (1,446 texts change at the 6th decimal), `logreg` max diff 0.257 (all 3,018 texts change because the tuned bias and temperature moved) |

Consequence, as decided: **`model/` and `tests/parity_samples.json` were not overwritten.** They
keep the frozen artifacts the application and the parity test load. Shipping this machine's export
would change the shipped Logistic Regression comparator and the parity fixture by up to 0.257 in
probability, which is a product change and not a reproducibility result.

## Frozen-only anchors

| Anchor | Frozen value | Why it cannot be verified here |
|---|---|---|
| `indobertweet` test macro-F1 | 0.6921 | Colab logits and the ONNX int8 model are not on this machine; section 6 printed its skip line |
| `indobertweet_int8` test macro-F1 | 0.6837 | idem |
| `best_overall` `ens[indobertweet+svc_wordchar_C0.1]` | val 0.6868 / test 0.6906 | idem; the fresh run's `best_overall` is `svc_wordchar_C0.1`, the best candidate it can actually build |
| bootstrap CI `indobertweet`, `indobertweet_int8` | 0.6861-0.6981 / 0.6775-0.6895 | idem |
| bootstrap diffs `indobertweet - svc`, `int8 - svc`, `indobertweet - int8` | 0.0186-0.0296 / 0.0101-0.0211 / 0.0046-0.0118 | idem |
| cosine `C_profil_aplikasi.indobert` | 0.996 | idem |
| cosine `D_antar_model` pairs that name IndoBERTweet int8 | 0.8913 / 0.8772 / 0.8592 | idem |
| `language_test.json` (60 handmade sentences) | per model 0.75-0.8333 | the run found no `test_data/daily_language_test.csv`; section 11 guards on that path and printed its skip line |
| `new_reviews.json` (2026 out-of-time run) | 12,298 rows, acc 0.862, macro-F1 0.6385 | needs a live 30-day Google Play window; section 14 printed its skip line because the scraper returned its continuation token as a string |
| annotation kappa | no frozen file exists (workbook still empty) | `annotation/results/` is empty; section 15 wrote the five sheets and the key and printed its skip line for kappa |

## Rows marked ENVIRONMENT-SENSITIVE, in plain words

| Row | Delta | Cause |
|---|---|---|
| Logistic Regression family (`lr_wordchar_C2.0`, `lr_wordchar_C8.0`, `lr_word_C2.0`, `lr_word_C8.0`) | val macro-F1 -0.0025 at worst, test macro-F1 -0.0045 at worst, tuned bias and temperature move in the second decimal | lbfgs on this BLAS converges to a slightly different solution than on the machine that produced the frozen reports; everything upstream of the solver (matrices, idf, split, labels) is byte-identical |
| `svc_word_C0.05` val, `svc_wordnoslang_C0.2` test, `svc_word_C0.5` test | 0.0001, -0.0001, +0.0005 | liblinear dual coordinate descent stops at a marginally different point; `svc_wordchar_C0.1` (the deployed model) is unaffected |
| `ridge_*` | -0.0001 val | sparse_cg tolerance, same cause |
| bootstrap rows that name Logistic Regression | CI shifts by up to 0.0018, the LR-vs-SVM difference interval widens to 0.0032-0.0110 | inherited from the LR predictions above |
| cosine `C_profil_aplikasi.logreg` and the two `D_antar_model` pairs that name Logistic Regression | label agreement 0.9514 vs 0.9541 and 0.8865 vs 0.8827 | inherited from the LR probabilities above |
| external comparison (paper baseline replication) | 4th decimal only: worst is all-app `precision_weighted` 0.8543 vs 0.8557, every other number within 0.0001-0.0005 | `LinearSVC()` defaults are nondeterministic at this granularity on 200k-row TF-IDF matrices; the VADER agreement row (kappa 0.3338, agreement 0.5865) is exact |

Figures (`confusion_deploy.png`, `confusion_best.png`, `cosine_class.png`, `cosine_app.png`) are
regenerated but not byte-compared, because matplotlib renders them differently from the frozen PNGs;
the confusion matrix numbers and the cosine values they draw are compared in the table above.

## Summary

summary {'VERIFIED': 65, 'DIFFERS': 14, 'FROZEN-ONLY': 16}

`VERIFIED` is the notebook's counter name for the EXACT rows, `DIFFERS` for the
ENVIRONMENT-SENSITIVE rows.

Per-candidate deltas (fresh minus frozen), so the reviewer does not have to re-derive them:

```
{'run': 'svc_wordchar_C0.1', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'ens[svc_word_C0.1+svc_word_C0.2]', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_word_C0.1', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'ens[svc_wordchar_C0.1+svc_wordchar_C0.05]', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_wordchar_C0.05', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_word_C0.2', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_wordchar_C0.2', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_word_C0.05', 'd_val': 0.0001, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_wordchar_C0.1_bal', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_wordnoslang_C0.1', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0001, 'bias_same': True}
{'run': 'svc_wordnoslang_C0.2', 'd_val': 0.0, 'd_test': -0.0001, 'd_acc': 0.0, 'bias_same': True}
{'run': 'svc_wordchar_C0.4', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'lgbm_word_chi2k30000', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'lr_word_C2.0', 'd_val': -0.0005, 'd_test': 0.0002, 'd_acc': -0.0052, 'bias_same': False}
{'run': 'lr_wordchar_C2.0', 'd_val': -0.0025, 'd_test': -0.0019, 'd_acc': -0.0018, 'bias_same': False}
{'run': 'svc_word_C0.5', 'd_val': 0.0, 'd_test': 0.0005, 'd_acc': -0.0002, 'bias_same': False}
{'run': 'mnb_word_a0.1', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'lr_word_C8.0', 'd_val': -0.0006, 'd_test': -0.0012, 'd_acc': 0.0131, 'bias_same': False}
{'run': 'lr_wordchar_C8.0', 'd_val': -0.0002, 'd_test': -0.0045, 'd_acc': 0.0258, 'bias_same': False}
{'run': 'sgdhuber_wordchar', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'ridge_wordchar_a3.0', 'd_val': -0.0001, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'ridge_wordchar_a1.0', 'd_val': -0.0001, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'ridge_word_a1.0', 'd_val': -0.0001, 'd_test': 0.0001, 'd_acc': -0.001, 'bias_same': False}
{'run': 'cnb_word_a0.1', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'cnb_word_a0.3', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'cnb_word_a1.0', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
{'run': 'dummy_majority', 'd_val': 0.0, 'd_test': 0.0, 'd_acc': 0.0, 'bias_same': True}
```

The one-line conclusion: the data layer, the feature layer, the label-noise ceiling, the dirty-label
examples, the deployed Linear SVM (val 0.6649, test 0.6678, accuracy 0.8273, neutral F1 0.2711, bias
and temperature) and the cosine angles A, B and C for SVM and Naive Bayes reproduce exactly. The
Logistic Regression comparator, its bootstrap and cosine rows, and the exported `coef_svm.f32` /
`coef_logreg.f32` / `parity_samples.json` do not, because their solvers do not reach the same point
on this machine. Nothing was patched and nothing was overwritten.
