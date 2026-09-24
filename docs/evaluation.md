# Protokol evaluasi

Dokumen ini menetapkan cara model dinilai, supaya angka di laporan, di README, dan di app berasal
dari aturan yang sama dan bisa diperiksa ulang. Protokolnya dijalankan oleh
`notebooks/experiments.ipynb`; angkanya disimpan sebagai bukti beku di `reports/`; dan hasil
menjalankan ulang notebook dibandingkan dengan bukti itu di `notebooks/verification_diff.md`.

Tiga aturan yang tidak boleh dilanggar:

1. Bias dan temperature hanya disetel di validation. Test dipakai sekali, sesudah semua keputusan
   dibekukan.
2. Model yang dipilih adalah yang macro-F1 validation-nya tertinggi setelah geser bias, bukan yang
   skor test-nya terbaik.
3. Setiap angka yang tidak bisa dihitung ulang di mesin lain diberi kelas reproduksibilitas dan
   dicatat selisihnya, bukan diganti diam-diam.

## 1. Metrik

| Metrik | Definisi | Angka model yang dipakai di app |
|---|---|---|
| Macro-F1 | Rata-rata F1 tiga kelas tanpa pembobotan. Metrik utama untuk memilih model, karena kelas netral kecil dan tidak boleh tenggelam oleh kelas positif yang besar | 0,6678 |
| Accuracy | Porsi baris test yang labelnya benar | 0,8273 |
| F1 per kelas | Precision, recall, dan F1 tiap kelas beserta jumlah barisnya | negatif 0,889 / netral 0,2711 / positif 0,843 |
| Polarity flip | Porsi baris test yang bukan netral tetapi dinilai berkebalikan kutubnya (negatif menjadi positif atau sebaliknya). Salah netral tidak dihitung sebagai flip | 0,0662 |
| Macro-F1 berbobot frekuensi | Macro-F1 dihitung ulang dengan bobot `n` tiap baris, yaitu jumlah ulasan mentah yang diwakilinya, supaya ulasan yang diulang banyak orang lebih berpengaruh | 0,6903 (akurasi 0,8592) |
| Macro-F1 per aplikasi | Macro-F1 dihitung terpisah untuk tiap aplikasi di test, untuk melihat model mana yang paling lemah | BMKG 0,6434, KAI 0,6559, pertamina 0,6532, mobileJKN 0,6609, satusehat 0,6437, JMO 0,6863 |
| Macro-F1 pada baris sepakat | Macro-F1 hanya pada baris yang seluruh ulasan mentahnya setuju satu label (`agree` = 1), yaitu bagian data yang labelnya paling bersih | 0,6675 |
| Biner negatif-positif | Akurasi dan macro-F1 kalau kelas netral dibuang dan hanya dua kutub dibandingkan, untuk memisahkan "salah karena netral" dari "salah karena kutub" | akurasi 0,9108, macro-F1 0,9021 |
| Log loss pada temperature | NLL di validation dan test memakai temperature hasil fit, untuk mengukur kualitas peluang yang ditampilkan app sebagai keyakinan | dilaporkan di `reports/final_selection.json` |
| Matriks konfusi | Tabel 3x3 prediksi versus label asli, disimpan sebagai angka dan sebagai gambar | `reports/confusion_deploy.png` |

Macro-F1 dipakai sebagai metrik utama, bukan accuracy, karena 58,75% baris test berlabel negatif:
model yang selalu menjawab "negatif" sudah mendapat akurasi 58,75% tetapi macro-F1 hanya 0,2467.
Angka itu adalah baseline mayoritas yang selalu ikut dilatih sebagai pembanding.

Kolom "tanpa geser bias" juga selalu dilaporkan (macro-F1 test 0,6122 untuk model yang dipakai),
karena selisih 0,6678 - 0,6122 menunjukkan berapa besar kenaikan skor yang berasal dari penyetelan
ambang, bukan dari model yang lebih paham teks.

## 2. Pembagian tugas train, validation, dan test

| Split | Dipakai untuk |
|---|---|
| train (288.775 baris) | Melatih fitur TF-IDF dan model. Tidak dipakai untuk keputusan apa pun |
| validation (36.285 baris) | Memilih model dan set fitur, menyetel bias, menyetel temperature, memilih bobot gabungan model, dan memilih hiperparameter |
| test (36.227 baris) | Satu kali penilaian di akhir, sesudah semua keputusan beku |

Aturan pemakaian test:

- Test tidak dipakai untuk memilih model, bobot gabungan, bias, temperature, atau jumlah epoch.
  Kolom `selected_by` di `reports/final_selection.json` mencatat aturannya: "macro-F1 validation
  setelah geser bias (test tidak dipakai untuk memilih)".
- Test dibaca sekali, sesudah bias dan temperature difit di validation. Notebook menjaga urutan itu
  dengan assertion: nama model, macro-F1 validation 0,6649, macro-F1 test 0,6678, akurasi 0,8273,
  F1 netral 0,2711, bias, temperature, dan polarity flip rate harus sama dengan angka beku. Kalau
  ada langkah yang memakai test lebih awal, assertion ini gagal.
- Melihat test lalu mengubah sesuatu dan menilai ulang membuat angka test tidak lagi bisa
  dilaporkan. Kalau itu terjadi, satu-satunya jalan keluar adalah menyatakannya dan membuat split
  baru, bukan menyetel sampai angkanya bagus.
- Gabungan model hanya boleh dibentuk dari model dengan set fitur yang sama, bobotnya dipilih di
  validation, dan model yang boleh dipakai di app dibatasi pada model linear yang bisa dijalankan
  di server kecil.

## 3. Bias dan temperature

Keduanya adalah bagian dari artefak model, bukan penyetelan di app. Nilainya ditulis ke
`model/meta.json`, dan app hanya membaca.

| Hal | Aturan |
|---|---|
| Bias | Vektor tiga angka yang ditambahkan ke skor kelas sebelum argmax. Kelas negatif dan netral dicari, kelas positif tetap 0 sebagai acuan |
| Pencarian bias | Kisi koordinat -3 sampai 3 dengan langkah 0,25, lalu dipertajam di sekitar nilai terbaik dengan langkah 0,05 dan 0,01. Tujuannya macro-F1 validation |
| Hasil bias | `[-0,04; 0,72; 0]` |
| Temperature | Satu angka pembagi skor sesudah bias. Dicari dengan meminimalkan NLL validation pada batas exp(-4) sampai exp(4) |
| Hasil temperature | 0,4333 |
| Kegunaan temperature | Mengubah skor menjadi peluang, `softmax((skor + bias) / temperature)`, untuk kolom keyakinan di app, untuk peluang di `tests/parity_samples.json`, dan untuk log loss |

Bias menaikkan ambang netral sebesar 0,72 karena tanpa itu model hampir tidak pernah menjawab
netral pada 3 bintang. Karena ambangnya digeser, angka tanpa geser bias selalu ikut dilaporkan
sebagai pembanding, dan geseran ini hanya boleh disetel di validation; menyetelnya di test akan
menaikkan skor test tanpa model yang lebih baik.

Temperature tidak mengubah label, hanya keyakinannya. Karena itu ia diuji lewat log loss dan lewat
uji paritas: app harus menghasilkan peluang yang sama dengan notebook untuk 3.018 teks, dengan 0
beda label.

## 4. Bootstrap

| Hal | Aturan |
|---|---|
| Sampel | 1.000 resampel test dengan pengembalian, masing-masing sepanjang 36.227 baris |
| Seed | 7, satu set indeks untuk semua model (paired) |
| Selang | Persentil 2,5 dan 97,5 dari macro-F1 tiap resampel |
| Yang dihitung | Selang macro-F1 tiap model, dan selang selisih macro-F1 antar model pada resampel yang sama |

Selang yang dilaporkan:

| Model atau selisih | Selang 95% |
|---|---|
| Linear SVM (dipakai di app) | 0,6616 - 0,6743 |
| Linear SVM kata saja | 0,6598 - 0,6718 |
| Multinomial Naive Bayes | 0,6455 - 0,6568 |
| Complement Naive Bayes | 0,6305 - 0,6407 |
| SVM dikurangi Naive Bayes | 0,0117 - 0,0221 |
| SVM dikurangi SVM kata saja | -0,0010 - 0,0048 |
| SVM dikurangi Complement NB | 0,0270 - 0,0375 |

Cara membacanya:

- Selisih hanya boleh diklaim kalau selangnya tidak memuat nol. SVM mengalahkan Naive Bayes
  (0,0117 - 0,0221, tidak memuat nol), tetapi tidak bisa dibedakan dari SVM kata saja
  (-0,0010 - 0,0048, memuat nol), jadi memilih yang fiturnya lebih mahal tidak terbukti berguna.
- Karena resampelnya berpasangan, selang selisih jauh lebih sempit daripada selang masing-masing
  model. Membandingkan dua selang model secara tumpang tindih adalah cara yang salah.
- Lebar selang macro-F1 sekitar 0,013, sehingga selisih di bawah 0,01 macro-F1 tidak bisa
  dipercaya. Ini alasan laporan tidak mengklaim perbedaan antar model linear sebagai temuan.
- Bootstrap hanya mengukur ketidakpastian sampel test. Ia tidak mengukur variasi karena melatih
  ulang, yang untuk model linear deterministik memang nol, tetapi untuk solver iteratif tidak.
  Karena itu model iteratif punya toleransi sendiri di bagian 5.

## 5. Tiga kelas reproduksibilitas

Setiap angka di `reports/` diberi satu kelas. Kelasnya dicatat di `notebooks/verification_diff.md`
bersama nilai jalankan ulang dan selisihnya.

| Kelas | Arti | Perlakuan |
|---|---|---|
| EXACT | Jalankan ulang menghasilkan angka yang sama persis, tanpa toleransi | Diuji dengan assertion di notebook. Kalau gagal, ada perubahan metodologi |
| ENVIRONMENT-SENSITIVE | Angka bergerak sedikit karena jalur numerik solver di mesin lain | Selisih dicatat, tidak ditambal, dan tidak dijadikan alasan mengubah metodologi |
| FROZEN-ONLY | Angka tidak bisa dihitung ulang di mesin ini karena butuh artefak Colab, internet, atau berkas masukan yang belum ada | Angka beku tetap satu-satunya bukti, dan barisnya ditandai sebagai tidak diverifikasi |

Contohnya, diambil dari `notebooks/verification_diff.md`:

| Kelas | Contoh |
|---|---|
| EXACT | Jumlah baris mentah 617.722, duplikat 234.107, baris siap latih 361.287, split 288.775 / 36.285 / 36.227; fitur TF-IDF 254.358 kata + 89.612 karakter = 343.970; model yang dipakai di app (validation 0,6649, test 0,6678, akurasi 0,8273, F1 netral 0,2711, bias dan temperature); Naive Bayes 0,6510; matriks konfusi; selang bootstrap SVM; analisis cosine A, B, dan C untuk SVM dan Naive Bayes |
| ENVIRONMENT-SENSITIVE | Keluarga Logistic Regression: test 0,6628 menjadi 0,6609 (selisih -0,0019), bias `[0,08; 1,19; 0]` menjadi `[-0,01; 1,11; 0]`, temperature 0,9572 menjadi 0,9672; selang selisih SVM dikurangi Logistic Regression 0,0013 - 0,0094 menjadi 0,0032 - 0,0110; cosine SVM versus Logistic Regression 0,9541 menjadi 0,9514; `coef_svm.f32` berbeda di digit terakhir (selisih terbesar 2,6e-06) dan `coef_logreg.f32` berbeda sampai 3,44; peluang Logistic Regression di `tests/parity_samples.json` bergeser sampai 0,257 |
| FROZEN-ONLY | IndoBERTweet 0,6921, versi int8 0,6837, dan gabungan IndoBERTweet dengan SVM 0,6906, semuanya butuh artefak Colab; uji 60 kalimat buatan 0,75 sampai 0,8333, butuh `test_data/daily_language_test.csv` yang disiapkan tim; uji ulasan baru 2026 (12.298 baris, akurasi 0,862, macro-F1 0,6385), butuh internet dan `google-play-scraper`; kappa anotasi manusia, butuh lembar terisi di `annotation/results/` |

Aturan turunannya:

- Pembanding iteratif (Logistic Regression dan model yang memakai lbfgs atau sparse_cg) diberi
  toleransi 0,005 macro-F1. Penyimpangan terbesar yang terukur 0,0045, jadi masih di dalam
  toleransi; model yang dipakai di app tidak masuk kelas ini.
- Penyebab selisih ENVIRONMENT-SENSITIVE selalu jalur solver, bukan data. Buktinya, semua lapisan
  deterministik di atasnya (split, matriks TF-IDF, idf, label, bobot Naive Bayes) cocok persis,
  jadi yang bergerak hanyalah titik henti solver.
- Kalau mengekspor ulang model mengubah `model/` atau peluang di `tests/parity_samples.json`,
  hasil ekspor itu tidak dikirim. `model/` dan `tests/parity_samples.json` tetap memakai artefak
  beku, dan selisihnya dilaporkan. Mengirimnya akan mengubah prediksi yang dilihat pengguna, dan
  itu perubahan produk, bukan pemeliharaan.

## 6. Peta bagian notebook

`notebooks/experiments.ipynb` dijalankan dari atas ke bawah. Bagian yang butuh artefak tambahan
melewati dirinya sendiri dengan satu baris "section ... skipped", jadi notebook tetap selesai di
mesin tanpa Colab, tanpa internet, atau tanpa dataset tambahan.

| Bagian | Isi | Keluaran |
|---|---|---|
| 1 - Setup and constants | Path, daftar label, konfigurasi fitur (kata 1-2 gram, karakter 2-5 gram, `min_df`), daftar model yang dipakai di app, kalimat uji yang sulit | Folder run dibuat |
| 2 - Data audit, clean, dedupe, split | Normalisasi, kunci teks, label mayoritas, pembuangan kunci seri, split MD5, assertion angka audit | `igar_prepared.parquet`, `data_audit.json` |
| 3 - TF-IDF features | Membangun matriks kata, kata tanpa slang, dan kata+karakter; assertion 254.358 / 89.612 / 343.970 | `feats/*.npz`, `y.npz`, featurizer |
| 4 - Train candidate models | 25 percobaan: Linear SVM, Logistic Regression, Ridge, SGD, Complement NB, Multinomial NB, LightGBM, dummy mayoritas, dengan tiga set fitur | `runs.jsonl`, `scores/*.npy`, model `.joblib` |
| 5 - Label-noise ceiling | Plafon label dari teks yang diulang dan contoh teks dengan bintang campur | `label_noise.json` |
| 6 - IndoBERT scores (guarded) | Menyelaraskan skor IndoBERTweet dan versi int8 dengan urutan baris data siap latih | Skor transformer, kalau artefak Colab ada |
| 7 - Select model, tune bias and temperature, test once | Memilih model dari macro-F1 validation, menyetel bias dan temperature, menilai test sekali, menghitung metrik tambahan, menulis contoh galat | `final_selection.json`, `confusion_deploy.png`, `confusion_best.png` |
| 8 - Export model and the parity fixture | Menyusun `vocab_word.txt`, `vocab_char.txt`, `idf.f32`, koefisien, `meta.json`, dan fixture 3.018 teks | `model_export/`, `parity_samples.json` |
| 9 - Dirty-label examples | Contoh teks berulang yang labelnya paling bertabrakan, disaring dari kata kasar, nama, dan nomor | `label_dirty_examples.json` |
| 10 - Bootstrap intervals | 1.000 resampel test, selang tiap model dan selang selisih | `bootstrap_ci.json` |
| 11 - 60-sentence language test (guarded) | Menguji model pada kalimat buatan per kategori (typo, slang, negasi, sarkasme, campuran, netral, pendek, emoji) | `language_test.json` |
| 12 - External comparison and VADER (guarded) | Mereplikasi baseline makalah IGAR per aplikasi dan membandingkan label bintang dengan VADER (kappa 0,3338, kecocokan 0,5865) | `external_comparison.json` |
| 13 - Cosine analysis | Kemiripan antar pusat kelas, tetangga terdekat di ruang TF-IDF, profil nada per aplikasi, dan kesepakatan antar model | `cosine.json`, `cosine_class.png`, `cosine_app.png` |
| 14 - 2026 new-review run (guarded) | Mengambil ulasan 30 hari terakhir keenam aplikasi, membandingkan prediksi dengan bintang | `new_reviews.json` |
| 15 - Human annotation sheets and kappa (guarded) | Menyusun lima lembar anotasi 300 ulasan test dan menghitung kappa antar anotator | `annotation_sheets/`, kappa di `annotation/` |
| Ship artifacts | Membandingkan hasil ekspor dengan `model/` dan `tests/parity_samples.json` yang dikirim | `export_diff.json`, `export_log.json` |

Bagian 1 sampai 5 dan 7 sampai 10 harus selesai tanpa bahan tambahan; bagian 6, 11, 12, 14, dan 15
melewati dirinya sendiri kalau bahannya tidak ada. Baris yang tidak bisa dihitung masuk kelas
FROZEN-ONLY di bagian 5.

## 7. Bukti di `reports/`

| Berkas | Isi |
|---|---|
| `data_audit.json` | Semua angka audit dan split, dipakai oleh `docs/data_audit.md` |
| `label_noise.json` | Plafon label dan contoh teks dengan bintang campuran |
| `runs.jsonl` | Satu baris per percobaan: set fitur, detik latih, metrik validation |
| `results.md` | Tabel 25 percobaan, sudah diurutkan macro-F1 validation, plus analisis model yang dipakai |
| `final_selection.json` | Aturan pemilihan, model terbaik, model yang dipakai, bias, temperature, dan metrik tambahan |
| `bootstrap_ci.json` | Selang 95% tiap model dan tiap selisih |
| `cosine.json` | Analisis cosine A sampai D |
| `external_comparison.json` | Replikasi baseline makalah dan perbandingan VADER |
| `language_test.json` | Hasil uji 60 kalimat per model dan per kategori |
| `new_reviews.json` | Hasil uji ulasan baru 2026 |
| `label_dirty_examples.json` | Dua belas contoh label paling bertabrakan |
| `confusion_deploy.png`, `confusion_best.png`, `cosine_class.png`, `cosine_app.png` | Gambar yang dipakai laporan |
| `speed.json` | Waktu klasifikasi per ulasan |

Bukti ini beku. Menjalankan ulang notebook menulis ke folder run notebook, bukan ke `reports/`,
dan perbandingannya dicatat di `notebooks/verification_diff.md`.
