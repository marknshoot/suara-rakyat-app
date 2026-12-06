# Notebook eksperimen

Satu notebook berisi seluruh eksperimen penelitian: audit data, pembersihan, pembagian data,
fitur TF-IDF, pelatihan kandidat model, pemilihan model, ekspor bobot, dan evaluasi tambahan.
Tidak ada skrip Python penelitian di repositori ini; notebook ini satu-satunya tempat eksperimen.

## Menjalankan

```bash
jupyter lab notebooks/experiments.ipynb
```

Data mentah tidak ikut repositori. Unduh dataset IGAR v3 dari
https://doi.org/10.17632/7zryc6k76z.3 lalu taruh `Rating_labeled.csv` dan `VADER_labeled.csv`
di `dataset/`. Jalankan notebook dari akar repositori supaya semua path relatif benar.

## Bagian notebook

| Bagian | Isi | Butuh berkas luar |
|---|---|---|
| 1 | setup, konstanta, dan kamus singkatan | - |
| 2 | audit data, pembersihan, penggabungan teks kembar, pembagian MD5 | `dataset/Rating_labeled.csv` |
| 3 | fitur TF-IDF kata 1-2 gram dan karakter 2-5 gram, `score_mean.npz` | bagian 2 |
| 4 | 25 konfigurasi kandidat model | bagian 3 |
| 5 | plafon label berisik | bagian 2 |
| 6 | skor IndoBERTweet | artefak Colab (dilewati bila tidak ada) |
| 7 | pemilihan model, geser bias, temperature scaling, evaluasi test sekali | bagian 4 dan 5 |
| 8 | ekspor `model/` dan fixture paritas | bagian 7 |
| 9 | contoh label bertabrakan | bagian 2 |
| 10 | selang bootstrap | bagian 4 dan 7 |
| 11 | uji 60 kalimat | `test_data/daily_language_test.csv` |
| 12 | pembanding luar dan VADER | `dataset/VADER_labeled.csv` |
| 13 | analisis cosine | bagian 3 dan 4 |
| 14 | ulasan baru 30 hari terakhir | internet |
| 15 | lembar anotasi manusia dan kappa | `annotation/results/` berisi minimal dua lembar terisi |

Bagian yang berkasnya tidak ada akan berhenti dengan satu baris keterangan lalu lanjut ke bagian
berikutnya. Bagian wajib akan berhenti dengan galat.

## Keluaran

Semua keluaran eksperimen ditulis ke `notebooks/verification/`. Berkas yang cukup kecil
(JSON, Markdown, PNG, `runs.jsonl`) ikut di repositori sebagai bukti laporan. Matriks fitur,
model joblib, larik skor, dan ekspor tahap sementara tidak ikut (lihat `.gitignore`) karena
ukurannya lebih dari satu gigabyte dan bisa dibuat ulang dari notebook.

## Catatan

- Notebook ini memverifikasi penelitian; ia tidak menggantikan bobot yang dipakai aplikasi.
  `model/` dan `tests/parity_samples.json` tetap dibekukan, dan `verification_diff.md`
  mencatat perbedaan ekspor baru terhadap berkas beku.
- Teks keluaran yang tersimpan menyebut folder ini sebagai `pr3_implementation/verification`
  karena begitulah nama folder saat notebook dijalankan. Isi dan angkanya tidak berubah.
