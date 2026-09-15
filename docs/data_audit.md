# Audit data dan aturan pembersihan

Dokumen ini mencatat keadaan dataset IGAR v3 sebelum dipakai melatih model, temuan saat
memeriksanya, dan aturan pembersihan yang dibekukan. Semua angka di bawah berasal dari
`reports/data_audit.json` dan `reports/label_noise.json`, yang dihasilkan ulang oleh
`notebooks/experiments.ipynb` bagian 2 (audit, bersihkan, dedupe, split) dan bagian 5 (batas label
noise).

Aturan di dokumen ini beku. Mengubah satu langkah, misalnya cara menyusun kunci teks atau batas
bucket split, akan mengubah isi split, fitur TF-IDF, dan seluruh angka di `reports/`. Perubahan
seperti itu bukan perbaikan kecil; ia harus diikuti pelatihan ulang dan pembaruan README, `reports/`,
dan `model/`.

## 1. Isi berkas masukan

| Hal | Nilai |
|---|---|
| Berkas | `dataset/Rating_labeled.csv` (tidak ikut di repo) |
| Baris mentah | 617.722 |
| Kolom | `Unnamed: 0`, `app`, `content`, `translation`, `score`, `at`, `appVersion`, `labelScoreBase` |
| Tanggal paling awal | 11 Mei 2012, 17:18:48 |
| Tanggal paling akhir | 26 Maret 2023, 01:32:45 |

Hanya empat kolom yang dipakai: `app` untuk profil per aplikasi, `content` sebagai teks ulasan,
`score` untuk bintang, dan `labelScoreBase` untuk label. `translation` (7.775 kosong),
`appVersion` (90.403 kosong), dan `Unnamed: 0` (indeks baris) tidak dipakai; `translation` sengaja
dibiarkan karena isinya terjemahan mesin, bukan tulisan pengulas, sehingga tidak boleh ikut dinilai
sebagai bahasa pengguna. Kolom lain tidak punya nilai kosong, kecuali `content` yang kosong di 26
baris.

Sebaran baris mentah per aplikasi:

| Aplikasi | Baris |
|---|---|
| JMO | 200.000 |
| satusehat | 190.696 |
| mobileJKN | 122.103 |
| pertamina | 96.291 |
| KAI | 7.311 |
| BMKG | 1.321 |

Data tidak seimbang: dua aplikasi menyumbang 63% baris, sementara Info BMKG dan Access by KAI
bersama hanya 1,4%. Skor per aplikasi di `reports/` karena itu selalu dilaporkan bersama jumlah
barisnya; aplikasi dengan sedikit data punya selang kepercayaan paling lebar.

Label mentah: positif 336.449, negatif 246.898, netral 34.375.

## 2. Aturan label dari bintang

| Bintang | Label | Baris |
|---|---|---|
| 1 | negatif | 216.959 |
| 2 | negatif | 29.939 |
| 3 | netral | 34.375 |
| 4 | positif | 45.280 |
| 5 | positif | 291.169 |

Aturannya: 1-2 bintang negatif, 3 netral, 4-5 positif. Dataset tidak punya label dari anotator
manusia; label diwarisi dari bintang yang dipilih pengulas. Dua akibatnya penting. Pertama, kelas
netral hanya berisi ulasan 3 bintang, yaitu 5,6% baris. Kedua, tidak ada ulasan 4 bintang yang
dianggap netral, padahal banyak ulasan 4 bintang berisi pujian bercampur keluhan; inilah sumber
noise terbesar dan dibahas di bagian 5.

## 3. Kunci teks, dedupe, dan baris siap latih

Urutan langkahnya, persis seperti notebook:

1. `content` kosong diisi string kosong, lalu dinormalisasi: NFKC, huruf kecil, alamat web dibuang,
   huruf yang diulang lebih dari dua kali dipendekkan menjadi dua.
2. Kunci teks adalah token hasil normalisasi yang disambung spasi, tanpa perluasan slang. Emoji ikut
   menjadi token, jadi ulasan yang hanya berisi emoji tidak dianggap kosong.
3. Baris dengan kunci kosong dibuang.
4. Semua baris dikelompokkan per kunci teks, lalu dihitung jumlah tiap label.
5. Kunci yang labelnya seri, yaitu dua label atau lebih berbagi jumlah tertinggi, dibuang. Kunci
   seperti itu tidak punya label yang lebih benar, dan memilih salah satunya akan membuat hasil
   bergantung pada urutan baris.
6. Sisa kunci diberi label mayoritas. Satu kunci menjadi satu baris siap latih: teks yang disimpan
   adalah varian tulisan yang paling sering muncul, `n` adalah jumlah baris mentahnya, `agree`
   adalah porsi label mayoritas, `app` adalah aplikasi yang paling sering muncul, `at_min` adalah
   tanggal paling awal, dan `score_mean` adalah rata-rata bintang.

| Langkah | Jumlah |
|---|---|
| Baris mentah | 617.722 |
| Baris dengan isi persis sama dengan baris sebelumnya (duplikat mentah) | 234.107 |
| Kunci kosong setelah normalisasi | 148 |
| Kunci teks unik | 362.292 |
| Kunci yang labelnya bertabrakan | 3.260 |
| Kunci dibuang karena seri | 1.005 |
| Baris mentah di kunci yang seri | 2.290 |
| Baris siap latih | 361.287 |
| Baris mentah yang terwakili | 615.284 |

Pemeriksaan angkanya sederhana: 617.722 - 148 kunci kosong - 2.290 baris di kunci seri = 615.284
baris terwakili, dan 362.292 kunci unik - 1.005 kunci seri = 361.287 baris siap latih.

Dedupe mengubah bentuk data lebih banyak daripada yang terlihat dari jumlah baris, karena ulasan
pendek berulang ribuan kali. Label sesudah dedupe:

| Label | Baris siap latih |
|---|---|
| negatif | 211.861 |
| netral | 25.547 |
| positif | 123.879 |

Kelas positif menyusut paling banyak (336.449 menjadi 123.879) karena pujian pendek seperti
"mantap" dan "bagus" adalah teks yang paling sering diulang. Kelas netral tetap yang terkecil,
7,1% baris siap latih.

Panjang kunci teks: median 9 token, persentil 90 sebesar 30 token, persentil 99 sebesar 65 token,
dan 1,63% kunci hanya satu token. Ulasan satu kata inilah yang paling sering salah, karena tanpa
konteks tidak ada cara membedakan "mantap" yang tulus dari "mantap" yang sarkastik.

## 4. Split MD5

Split ditentukan oleh kunci teks, bukan oleh urutan baris:

```
bucket = int(md5(kunci.encode("utf-8")).hexdigest(), 16) % 100
bucket < 80        -> train
80 <= bucket < 90  -> val
sisanya            -> test
```

| Split | Negatif | Netral | Positif | Total |
|---|---|---|---|---|
| train | 169.369 | 20.403 | 99.003 | 288.775 |
| val | 21.207 | 2.605 | 12.473 | 36.285 |
| test | 21.285 | 2.539 | 12.403 | 36.227 |
| total | 211.861 | 25.547 | 123.879 | 361.287 |

Perbandingan train / val / test adalah 80 / 10 / 10.

Teks yang sama tidak mungkin masuk dua split, dan alasannya ada di tiga tempat:

- Dedupe sudah menyatukan semua baris dengan kunci sama menjadi satu baris, jadi satu teks muncul
  sekali di data siap latih.
- Split adalah fungsi dari kunci teks saja. Kalau satu teks muncul lagi dengan aplikasi, tanggal,
  atau bintang berbeda, hash-nya tetap sama dan split-nya tetap sama.
- Di dalamnya tidak ada angka acak, urutan baris, tanggal, atau nama aplikasi yang dipakai. Karena
  itu split sama di mesin mana pun tanpa seed, tanpa daftar id yang harus disimpan, dan tanpa
  kemungkinan dua orang mendapat split berbeda.

Akibat yang harus diingat saat membaca hasil: akurasi test tidak bisa naik karena model pernah
melihat teks yang sama di train, tetapi split ini juga bukan split waktu. Ulasan lama dan baru
tercampur di ketiga split, jadi model tetap bisa terlihat lebih baik pada istilah yang sudah dikenal
daripada pada istilah yang muncul setelah 2023. Pemeriksaan di luar data latih karena itu dilakukan
terpisah, dengan ulasan baru yang diambil langsung dari Google Play (bagian 14 notebook).

## 5. Batas label noise

Dedupe menyatukan teks yang identik, tetapi bintang di belakang teks itu tidak selalu sama. Untuk
mengukur seberapa jauh label bisa dipercaya, notebook mengelompokkan ulang berkas mentah dengan
kunci yang sama (tanpa dedupe), memberi setiap kunci label mayoritasnya, lalu membandingkannya
dengan label bintang asli tiap baris. Hasilnya adalah plafon: skor tertinggi yang bisa dicapai
model apa pun yang hanya membaca teks, karena teks identik tidak membawa informasi untuk membedakan
bintang yang berbeda.

| Ukuran | Nilai |
|---|---|
| Kunci yang muncul dua kali atau lebih | 12.988 |
| Baris di kunci tersebut | 268.270 |
| Akurasi plafon di baris tersebut | 0,9453 |
| Macro-F1 plafon di baris tersebut | 0,6701 |
| Baris netral yang teksnya lebih sering diberi bintang lain | 92,36% |

Contoh teks yang paling sering diulang, dengan sebaran bintangnya:

| Teks | Negatif (1-2) | Netral (3) | Positif (4-5) |
|---|---|---|---|
| mantap | 295 | 324 | 19.155 |
| bagus | 483 | 798 | 21.023 |
| ok | 529 | 895 | 25.600 |
| lumayan | 81 | 302 | 631 |
| aplikasi sangat membantu | 1 | 2 | 276 |

Arti plafon 0,6701:

- Macro-F1 0,6701 adalah batas di baris yang teksnya berulang, bukan batas di seluruh test. Model
  yang dipakai di app mencapai macro-F1 0,6678 dan akurasi 82,73% di test, yaitu 0,0023 di bawah
  plafon itu. Kedua angka tidak dihitung di kumpulan baris yang sama, tetapi jarak sekecil itu
  menunjukkan bahwa sisa galat sebagian besar berasal dari label, bukan dari model.
- Bukti pendukungnya ada di `reports/`: mengganti algoritma tidak menolong banyak (Logistic
  Regression 0,6628, Naive Bayes 0,6510, dummy mayoritas 0,2467), dan macro-F1 0,6122 sebelum geser
  bias menunjukkan bahwa sebagian kenaikan skor berasal dari penyetelan ambang, bukan dari
  pemahaman teks yang lebih baik.
- Perbaikan yang masuk akal adalah label yang lebih baik, bukan model yang lebih besar: ulasan
  yang sama dinilai manusia lewat `annotation/`, lalu dibandingkan dengan label bintang memakai
  kappa. Ini juga alasan uji 60 kalimat buatan ada: ia mengukur model pada teks yang labelnya tidak
  berasal dari bintang.
- Kelas netral paling parah. Hampir seluruh baris netral (92,36%) punya teks yang lebih sering
  diberi bintang 1-2 atau 4-5; F1 netral di test hanya 0,2711, jadi prediksi netral harus dibaca
  sebagai "tidak yakin", bukan sebagai penilaian yang tegas.
- Karena itu persen nada di app berguna untuk memantau tren dan membandingkan aplikasi, bukan untuk
  menilai mutu layanan secara absolut. Batas ini ditulis juga di bagian batasan README.

## 6. Yang dibekukan

| Aturan | Nilai beku |
|---|---|
| Normalisasi teks | NFKC, huruf kecil, alamat web dibuang, huruf berulang dipendekkan jadi dua |
| Kunci teks | token normalisasi tanpa perluasan slang, disambung spasi |
| Kunci kosong dibuang | 148 baris |
| Label per kunci | mayoritas; kunci seri dibuang, tidak dipilih acak |
| Split | MD5 kunci modulo 100, batas 80 dan 90 |
| Baris siap latih | 361.287 |

Mengubah satu baris di tabel ini berarti menjalankan ulang notebook dari bagian 2, melatih ulang
semua kandidat, memperbarui `reports/`, mengekspor ulang `model/`, dan memperbarui README. Tanpa
itu, angka di laporan dan angka di app tidak lagi berasal dari data yang sama, dan uji paritas
3.018 teks akan gagal.
