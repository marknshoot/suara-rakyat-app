# Hasil perbandingan model

Dipilih berdasarkan macro-F1 validation. Terbaik: `svc_wordchar_C0.1`. Dideploy ke web: `svc_wordchar_C0.1`.

| Model | Fitur | Val macro-F1 | Test macro-F1 | Test macro-F1 tanpa geser bias | Test accuracy | F1 negatif | F1 netral | F1 positif | Detik latih |
|---|---|---|---|---|---|---|---|---|---|
| svc_wordchar_C0.1 | wordchar | 0.6649 | 0.6678 | 0.6122 | 0.8273 | 0.889 | 0.271 | 0.843 | 54.9 |
| ens[svc_word_C0.1+svc_word_C0.2] | word | 0.6644 | 0.6649 | 0.6093 | 0.8262 | 0.887 | 0.267 | 0.841 | - |
| svc_word_C0.1 | word | 0.6639 | 0.6657 | 0.6087 | 0.8216 | 0.886 | 0.273 | 0.839 | 38.9 |
| ens[svc_wordchar_C0.1+svc_wordchar_C0.05] | wordchar | 0.6639 | 0.6692 | 0.6094 | 0.8233 | 0.886 | 0.277 | 0.845 | - |
| svc_wordchar_C0.05 | wordchar | 0.6635 | 0.6662 | 0.6096 | 0.8293 | 0.889 | 0.265 | 0.844 | 48.1 |
| svc_word_C0.2 | word | 0.6632 | 0.6632 | 0.6144 | 0.8257 | 0.887 | 0.262 | 0.841 | 51.4 |
| svc_wordchar_C0.2 | wordchar | 0.6631 | 0.6650 | 0.6172 | 0.8214 | 0.885 | 0.268 | 0.842 | 60.3 |
| svc_word_C0.05 | word | 0.6617 | 0.6636 | 0.6054 | 0.8221 | 0.885 | 0.267 | 0.839 | 29.8 |
| svc_wordchar_C0.1_bal | wordchar | 0.6615 | 0.6667 | 0.6630 | 0.8079 | 0.875 | 0.285 | 0.840 | 64.6 |
| svc_wordnoslang_C0.1 | word_noslang | 0.6608 | 0.6661 | 0.6069 | 0.8213 | 0.884 | 0.275 | 0.839 | 36.5 |
| svc_wordnoslang_C0.2 | word_noslang | 0.6603 | 0.6647 | 0.6119 | 0.8215 | 0.884 | 0.271 | 0.839 | 51.0 |
| svc_wordchar_C0.4 | wordchar | 0.6589 | 0.6582 | 0.6204 | 0.8177 | 0.881 | 0.255 | 0.839 | 80.5 |
| lgbm_word_chi2k30000 | word | 0.6587 | 0.6579 | 0.6198 | 0.8054 | 0.870 | 0.271 | 0.833 | 1872.2 |
| lr_word_C2.0 | word | 0.6581 | 0.6616 | 0.6228 | 0.8127 | 0.877 | 0.272 | 0.836 | 224.8 |
| lr_wordchar_C2.0 | wordchar | 0.6569 | 0.6609 | 0.6255 | 0.8189 | 0.880 | 0.264 | 0.839 | 700.6 |
| svc_word_C0.5 | word | 0.6555 | 0.6556 | 0.6182 | 0.8156 | 0.879 | 0.251 | 0.836 | 71.0 |
| mnb_word_a0.1 | word | 0.6470 | 0.6510 | 0.6117 | 0.7958 | 0.863 | 0.264 | 0.826 | 0.3 |
| lr_word_C8.0 | word | 0.6469 | 0.6471 | 0.6291 | 0.8157 | 0.876 | 0.236 | 0.829 | 286.4 |
| lr_wordchar_C8.0 | wordchar | 0.6439 | 0.6421 | 0.6281 | 0.8209 | 0.879 | 0.217 | 0.830 | 842.1 |
| sgdhuber_wordchar | wordchar | 0.6438 | 0.6447 | 0.6280 | 0.8236 | 0.880 | 0.221 | 0.833 | 114.2 |
| ridge_wordchar_a3.0 | wordchar | 0.6431 | 0.6463 | 0.5796 | 0.7971 | 0.875 | 0.227 | 0.837 | 127.0 |
| ridge_wordchar_a1.0 | wordchar | 0.6390 | 0.6403 | 0.5768 | 0.7960 | 0.871 | 0.212 | 0.838 | 212.4 |
| ridge_word_a1.0 | word | 0.6359 | 0.6371 | 0.5769 | 0.8026 | 0.871 | 0.200 | 0.841 | 10.7 |
| cnb_word_a0.1 | word | 0.6323 | 0.6356 | 0.6206 | 0.7832 | 0.868 | 0.232 | 0.807 | 0.3 |
| cnb_word_a0.3 | word | 0.6305 | 0.6341 | 0.6177 | 0.7934 | 0.867 | 0.221 | 0.814 | 0.3 |
| cnb_word_a1.0 | word | 0.6245 | 0.6275 | 0.6032 | 0.7863 | 0.863 | 0.207 | 0.812 | 0.3 |
| dummy_majority | word | 0.2459 | 0.2467 | 0.2467 | 0.5875 | 0.740 | 0.000 | 0.000 | 0.0 |

## Model deploy: analisis tambahan (test)
```json
{
  "test_weighted_by_frequency": {
    "macro_f1": 0.6903,
    "accuracy": 0.8592
  },
  "test_by_app": {
    "BMKG": 0.6434,
    "JMO": 0.6863,
    "KAI": 0.6559,
    "mobileJKN": 0.6609,
    "pertamina": 0.6532,
    "satusehat": 0.6437
  },
  "test_agree_1": 0.6675,
  "polarity_flip_rate": 0.0662,
  "binary_neg_pos": {
    "accuracy": 0.9108,
    "macro_f1": 0.9021
  },
  "label_noise_ceiling": {
    "keys_seen_2plus": 12988,
    "rows_in_those_keys": 268270,
    "oracle_accuracy_on_duplicated_rows": 0.9453,
    "oracle_macro_f1_on_duplicated_rows": 0.6701,
    "neutral_rows_whose_text_majority_is_not_neutral": 0.9236,
    "example_mixed": {
      "mantap": {
        "negative": 295,
        "neutral": 324,
        "positive": 19155
      },
      "bagus": {
        "negative": 483,
        "neutral": 798,
        "positive": 21023
      },
      "ok": {
        "negative": 529,
        "neutral": 895,
        "positive": 25600
      },
      "lumayan": {
        "negative": 81,
        "neutral": 302,
        "positive": 631
      },
      "aplikasi sangat membantu": {
        "negative": 1,
        "neutral": 2,
        "positive": 276
      }
    }
  }
}
```