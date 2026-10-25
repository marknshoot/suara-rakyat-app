import json
import re
import unicodedata
from pathlib import Path

import numpy as np

slang_path = Path(__file__).with_name("slang_id.json")
url_re = re.compile(r"(https?://\S+|www\.\S+)")
repeat_re = re.compile(r"(.)\1{2,}")
token_re = re.compile(r"[a-z0-9]+|[☀-➿\U0001f300-\U0001faff]")
digits_re = re.compile(r"\d{6,}")
email_re = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

slang = json.loads(slang_path.read_text(encoding="utf-8"))

meta = None
info = None
labels = []
config = {}
n_word = 0
n_char = 0
n_feat = 0
n_cols = 0
word_index = {}
char_index = {}
idf = np.zeros(0)
coef = np.zeros((0, 0))
offset = np.zeros(0)
temperature = 1.0
char_cache = {}
loaded_key = None


def normalize(text):
    if not isinstance(text, str):
        return ""
    clean = unicodedata.normalize("NFKC", text).lower()
    clean = url_re.sub(" ", clean)
    clean = repeat_re.sub(r"\1\1", clean)
    return clean


def tokens(text, use_slang=True):
    found = token_re.findall(normalize(text))
    if not use_slang:
        return found
    out = []
    for tok in found:
        out.extend(slang.get(tok, tok).split())
    return out


def word_ngrams(toks, n_max=2):
    feats = list(toks)
    for n in range(2, n_max + 1):
        feats.extend(" ".join(toks[i : i + n]) for i in range(len(toks) - n + 1))
    return feats


def char_ngrams(toks, n_min=2, n_max=5):
    feats = []
    for tok in toks:
        wrapped = " " + tok + " "
        length = len(wrapped)
        for n in range(n_min, n_max + 1):
            if n > length:
                break
            feats.extend(wrapped[i : i + n] for i in range(length - n + 1))
    return feats


def mask_personal(text):
    return digits_re.sub("[angka]", email_re.sub("[email]", text))


def read_vocab(path, expected):
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) != expected:
        raise ValueError(f"{path.name}: {len(lines)} baris, harusnya {expected}")
    return {line.rstrip("\r"): i for i, line in enumerate(lines)}


def load_model(model_dir="model", model_id=None):
    global meta, info, labels, config, n_word, n_char, n_feat, n_cols
    global word_index, char_index, idf, coef, offset, temperature, char_cache, loaded_key
    key = (str(model_dir), model_id)
    if loaded_key == key and info is not None:
        return info
    base = Path(model_dir)
    meta = json.loads((base / "meta.json").read_text(encoding="utf-8"))
    info = next(entry for entry in meta["models"] if entry["id"] == (model_id or meta["default_model"]))
    labels = list(meta["labels"])
    config = meta["config"]
    n_word = meta["n_word"]
    n_char = meta["n_char"]
    n_feat = n_word + n_char
    n_cols = info["n_cols"]
    word_index = read_vocab(base / "vocab_word.txt", n_word)
    char_index = read_vocab(base / "vocab_char.txt", n_char)
    idf = np.fromfile(base / "idf.f32", dtype="<f4").astype(np.float64)
    if len(idf) != n_feat:
        raise ValueError(f"idf.f32: {len(idf)} nilai, harusnya {n_feat}")
    coef = np.fromfile(base / f"coef_{info['id']}.f32", dtype="<f4").reshape(len(labels), n_cols).astype(np.float64)
    offset = np.asarray(info["intercept"], dtype=np.float64) + np.asarray(info["bias"], dtype=np.float64)
    temperature = float(info["temperature"])
    char_cache = {}
    loaded_key = key
    return info


def word_features(toks, first_tok, occ, cols, owners):
    grams = word_ngrams(toks, config["word_ngram_max"])
    g = 0
    for n in range(1, config["word_ngram_max"] + 1):
        for i in range(len(toks) - n + 1):
            col = word_index.get(grams[g])
            g += 1
            if col is not None:
                occ.append((col, first_tok + i))
                cols.extend([col] * n)
                owners.extend(range(first_tok + i, first_tok + i + n))


def char_features(tok):
    hit = char_cache.get(tok)
    if hit is None:
        grams = char_ngrams([tok], config["char_min"], config["char_max"])
        hit = np.asarray([n_word + i for g in grams if (i := char_index.get(g)) is not None], dtype=np.int64)
        if len(char_cache) > 200000:
            char_cache.clear()
        char_cache[tok] = hit
    return hit


def unique_counts(values):
    values = np.sort(values)
    if len(values) == 0:
        return values, values
    start = np.flatnonzero(np.concatenate([[True], values[1:] != values[:-1]]))
    return values[start], np.diff(np.append(start, len(values)))


def predict_reviews(texts):
    if not texts:
        return []
    if loaded_key is None:
        load_model()
    n = len(texts)
    toks_all = [tokens(text, config["use_slang"]) for text in texts]
    tok_start = np.concatenate([[0], np.cumsum([len(t) for t in toks_all])]).astype(np.int64)
    n_tok = int(tok_start[-1])
    tok_row = np.repeat(np.arange(n), np.diff(tok_start))

    word_occ = []
    word_cols = []
    word_owner = []
    for row, toks in enumerate(toks_all):
        word_features(toks, int(tok_start[row]), word_occ, word_cols, word_owner)
    word_occ_a = np.asarray(word_occ, dtype=np.int64).reshape(-1, 2)
    word_cols_a = np.asarray(word_cols, dtype=np.int64)
    word_owner_a = np.asarray(word_owner, dtype=np.int64)
    if config["use_char"] and n_tok:
        per_tok = [char_features(tok) for toks in toks_all for tok in toks]
        char_cols = np.concatenate(per_tok)
        char_owner = np.repeat(np.arange(n_tok), [len(x) for x in per_tok])
    else:
        char_cols = np.zeros(0, dtype=np.int64)
        char_owner = np.zeros(0, dtype=np.int64)

    occ_cell = np.concatenate([tok_row[word_occ_a[:, 1]] * n_feat + word_occ_a[:, 0], tok_row[char_owner] * n_feat + char_cols])
    cell, count = unique_counts(occ_cell)
    row = cell // n_feat
    col = cell % n_feat
    val = (1 + np.log(count)) * idf[col]

    group = row * 2 + (col >= n_word)
    norm = np.sqrt(np.bincount(group, weights=val * val, minlength=2 * n))
    val = val / norm[group]

    keep = col < n_cols
    cell = cell[keep]
    row = row[keep]
    col = col[keep]
    val = val[keep]

    weight = coef[:, col]
    scores = offset[:, None] + np.stack([np.bincount(row, weights=weight[k] * val, minlength=n) for k in range(len(labels))])
    z = scores / temperature
    prob = np.exp(z - z.max(axis=0))
    prob /= prob.sum(axis=0)
    best = prob.argmax(axis=0)
    has_feat = np.bincount(row, minlength=n) > 0

    k = len(labels)
    best_weight = weight[best[row], np.arange(len(col))]
    push = (best_weight - (weight.sum(axis=0) - best_weight) / (k - 1)) * val
    col_all = np.concatenate([word_cols_a, char_cols])
    owner_all = np.concatenate([word_owner_a, char_owner])
    used = col_all < n_cols
    span = max(n_tok, 1)
    pair, _ = unique_counts((tok_row[owner_all[used]] * n_feat + col_all[used]) * span + owner_all[used])
    pair_owner = pair % span
    pos = np.searchsorted(cell, pair // span)
    n_owner = np.bincount(pos, minlength=len(cell))
    contrib = np.bincount(pair_owner, weights=push[pos] / n_owner[pos], minlength=n_tok)

    out = []
    for i, toks in enumerate(toks_all):
        weights = contrib[tok_start[i] : tok_start[i + 1]].tolist()
        if not has_feat[i]:
            out.append({"label": None, "confidence": None, "probs": None, "tokens": tuple((tok, 0.0) for tok in toks)})
            continue
        probs = tuple(float(x) for x in prob[:, i])
        out.append({"label": labels[best[i]], "confidence": probs[best[i]], "probs": probs, "tokens": tuple(zip(toks, weights))})
    return out
