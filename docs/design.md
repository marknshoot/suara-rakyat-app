# Rancangan modul dan kontrak model Suara Rakyat v5

Suara Rakyat v5 terdiri dari tiga modul Python yang saling bergantung satu arah dan satu direktori
data hasil latihan. Setiap modul punya satu pekerjaan yang jelas, sehingga bagian yang berubah kalau
model diganti, bagian yang berubah kalau Google Play berubah, dan bagian yang berubah kalau tampilan
berubah tidak saling menimpa.

| Modul | Pekerjaan | Boleh menyentuh | Tidak boleh menyentuh |
|---|---|---|---|
| `scraper.py` | mengambil ulasan dan info aplikasi dari Google Play | jaringan, `pandas` | Streamlit, model |
| `model.py` | memuat `model/` sekali, mengubah teks menjadi fitur, menghitung nada dan kata penentu | `numpy`, berkas `model/` | Streamlit, jaringan |
| `app.py` | tampilan Streamlit, alur pencarian, tabel, grafik, unduhan CSV | `streamlit`, `altair`, kedua modul di atas | berkas `model/`, jaringan secara langsung |

Arah ketergantungannya hanya `app.py` ke `model.py` dan `app.py` ke `scraper.py`. `model.py` dan
`scraper.py` tidak saling mengimpor, dan keduanya tidak mengimpor `app.py`, sehingga keduanya bisa
diuji tanpa membuka halaman Streamlit.

## 1. Modul `scraper.py`

Modul ini membungkus library `google-play-scraper`. Semua permintaan keluar dari sini, jadi kalau
Google Play berubah atau library-nya berhenti bekerja, hanya berkas ini yang perlu diganti.

Konstanta modul:

| Nama | Isi | Arti |
|---|---|---|
| `wib` | `ZoneInfo("Asia/Jakarta")` | satu-satunya zona waktu yang dipakai, baik saat mengambil maupun saat menampilkan |
| `page_size` | 200 | jumlah ulasan per halaman, batas library |
| `max_fetch` | 10000 | batas ulasan terbaru per pencarian |
| `columns` | `review_id`, `at`, `score`, `content`, `app_version`, `thumbs_up`, `replied` | urutan kolom DataFrame hasil, sama untuk semua halaman |

Fungsi publik:

- `fetch_page(app_id, token)` mengambil satu halaman ulasan terbaru berbahasa Indonesia dari toko
  Indonesia, lalu mengembalikan pasangan `(daftar ulasan, token berikutnya)`. Token berikutnya
  bernilai `None` kalau halaman terakhir sudah terlewati. Fungsi ini yang diganti palsu saat uji
  offline, karena hanya di sini ada jaringan.
- `app_info(app_id)` mengambil judul, pengembang, ikon, dan jumlah ulasan aplikasi. Kalau
  `google-play-scraper` menjawab aplikasinya tidak ada (`NotFoundError`), fungsi ini mengembalikan
  `None` dan bukan melempar galat, supaya halaman bisa membedakan "aplikasi tidak ada" dari
  "Google Play tidak bisa dihubungi". Galat lain dibiarkan naik ke pemanggil.
- `fetch_reviews(app_id, start, end, on_progress=None, page_fetcher=None, limit=None)` mengambil
  halaman demi halaman sampai salah satu dari empat hal terjadi: halaman kosong, ulasan tertua yang
  terlihat sudah lebih tua dari `start`, token habis, atau jumlah ulasan yang diambil mencapai
  `limit` (bawaannya `max_fetch`). Hanya ulasan dengan tanggal `start` sampai sebelum `end + 1 hari`
  (WIB) yang disimpan, lalu dibuang duplikatnya menurut `review_id`. Hasilnya satu kamus:

  | Kunci | Isi |
  |---|---|
  | `reviews` | DataFrame dengan kolom `columns`, `at` bertipe waktu berzona WIB, `replied` bertipe `bool` |
  | `fetched` | jumlah ulasan yang benar-benar diunduh, termasuk yang di luar rentang |
  | `hit_limit` | `True` kalau pengambilan berhenti karena batas, bukan karena rentangnya habis |
  | `oldest_seen` | tanggal ulasan tertua yang terlihat, dipakai untuk memberi tahu sampai mana data masuk |

  `on_progress(fetched, oldest_seen)` dipanggil setiap halaman selesai, dan `page_fetcher` bisa
  diganti untuk uji. Keduanya adalah satu-satunya kaitan modul ini ke tampilan; modul tidak tahu
  apa pun tentang progress bar.

## 2. Modul `model.py`

Modul ini memegang seluruh jalur teks ke nada. Bobotnya dibaca sekali dari `model/` dan disimpan di
variabel modul, sehingga pencarian berikutnya tidak membaca ulang 16 MB berkas.

Bagian publik yang dipakai modul lain dan tes:

| Fungsi | Masukan | Keluaran | Dipakai untuk |
|---|---|---|---|
| `normalize(text)` | teks apa pun | teks NFKC, huruf kecil, URL dibuang, karakter berulang dirapatkan | langkah pertama semua jalur teks |
| `tokens(text, use_slang=True)` | teks | daftar token, kata gaul diganti bentuk bakunya lewat `slang_id.json` | kata dan fitur kata |
| `word_ngrams(toks, n_max=2)` | daftar token | unigram lalu bigram | fitur kata |
| `char_ngrams(toks, n_min=2, n_max=5)` | daftar token | n-gram karakter 2 sampai 5 dari tiap token yang diberi spasi pembatas | fitur karakter |
| `mask_personal(text)` | teks | teks dengan deret angka 6 digit atau lebih menjadi `[angka]` dan alamat surel menjadi `[email]` | tampilan dan CSV |
| `read_vocab(path, expected)` | berkas kosakata dan jumlah baris yang diharapkan | kamus fitur ke nomor kolom | memuat kosakata, sekaligus memeriksa jumlah barisnya |
| `load_model(model_dir="model", model_id=None)` | direktori dan id model | entri model dari `meta.json` | memuat bobot sekali; panggilan kedua dengan kunci yang sama tidak membaca berkas lagi |
| `word_features(toks, first_tok, occ, cols, owners)` | token satu ulasan | mengisi tiga daftar: pasangan kolom dan posisi token, kolom per kemunculan, dan token pemilik tiap fitur | menyusun fitur kata secara renggang |
| `char_features(tok)` | satu token | larik nomor kolom karakter token itu | menyusun fitur karakter, dengan tembolok per token |
| `unique_counts(values)` | larik | nilai unik terurut dan jumlah kemunculannya | menghitung frekuensi fitur per ulasan |
| `predict_reviews(texts)` | daftar teks | daftar kamus per teks: `label`, `confidence`, `probs`, `tokens` | membaca nada satu batch ulasan |

Alur satu batch di `predict_reviews`:

1. Teks dinormalisasi, dipecah menjadi token, lalu kata gaul diganti. Token tiap ulasan disimpan
   berderet dalam satu larik, sehingga satu batch hanya butuh satu kali hitung.
2. Fitur kata (unigram dan bigram) dan fitur karakter (2 sampai 5 gram) dihitung. Fitur karakter
   memakai nomor kolom setelah `n_word`, jadi kedua jenis fitur berbagi satu ruang kolom.
3. Tiap fitur diberi bobot `(1 + ln(jumlah kemunculan)) * idf`. Blok kata dan blok karakter
   dinormalkan terpisah menjadi panjang satu (norma L2 per blok per ulasan), sama seperti dua blok
   TF-IDF yang digabung. Pemisahan blok ini penting: membuang blok karakter tidak mengubah nilai
   blok kata.
4. Kolom yang nomornya di atas lebar model dibuang (lihat aturan `n_cols` di bagian 3). Skor tiap
   kelas adalah `intercept + bias` ditambah jumlah bobot kolom dikali nilai fitur.
5. Skor dibagi suhu model, lalu diubah menjadi peluang dengan softmax. Kelas dengan peluang
   terbesar menjadi label, dan peluangnya menjadi `confidence`.
6. Untuk tiap token dihitung `(bobot kelas terpilih - rata-rata bobot kelas lain) * nilai fitur`,
   lalu bagian tiap fitur dibagi rata ke token yang memunculkannya. Hasilnya `tokens`: pasangan
   token dan besar dorongannya, yang dipakai panel kata penentu dan tes atribusi.
7. Ulasan yang tidak punya satu pun fitur di kolom model (kosong, hanya spasi, hanya tanda baca,
   atau hanya karakter yang tidak ada di kosakata) mengembalikan `label`, `confidence`, dan `probs`
   bernilai `None`, dengan `tokens` tetap berisi tokennya berbobot nol. Halaman menyebut ulasan
   seperti ini "tidak terbaca" dan mengeluarkannya dari persentase nada.

Konfigurasi model, label, dan ukuran kosakata tidak ditulis di kode, melainkan dibaca dari
`meta.json`, sehingga mengganti model tidak mengubah kode.

`load_model` mengisi keadaan modul yang dipakai tes dan fungsi lain tanpa perlu memuat ulang:
`meta`, `info`, `labels`, `config`, `n_word`, `n_char`, `n_feat`, `n_cols`, `word_index`,
`char_index`, `idf`, `coef`, `offset`, dan `temperature`. Sisanya (`slang_path`, pola regex,
`char_cache`, `loaded_key`) adalah urusan dalam modul: `char_cache` menyimpan kolom karakter per
token dan `loaded_key` menandai model mana yang sudah dimuat. Tes paritas membaca keadaan ini
langsung untuk menghitung ulang skor tanpa memanggil `predict_reviews`, jadi nama-namanya ikut
menjadi bagian kontrak.

## 3. Kontrak direktori `model/`

Direktori `model/` adalah keluaran latihan yang dibekukan dan hanya dibaca aplikasi. Isinya tepat
tujuh berkas:

| Berkas | Ukuran | Isi dan tipe |
|---|---|---|
| `meta.json` | 6.141 B | JSON UTF-8: `version`, `labels`, `config`, `n_word`, `n_char`, `default_model`, dan `models` berisi satu entri per model |
| `vocab_word.txt` | 254.358 baris | satu fitur kata per baris, UTF-8, akhir baris LF, nomor kolom = nomor baris mulai 0 |
| `vocab_char.txt` | 89.612 baris | satu n-gram karakter per baris, aturan sama |
| `idf.f32` | 1.375.880 B | 343.970 nilai `float32` little-endian, urutannya sama dengan kolom fitur kata lalu karakter |
| `coef_svm.f32` | 4.127.640 B | 3 x 343.970 nilai `float32` little-endian, baris demi baris |
| `coef_logreg.f32` | 4.127.640 B | 3 x 343.970 nilai `float32` little-endian |
| `coef_nb.f32` | 3.052.296 B | 3 x 254.358 nilai `float32` little-endian |

Entri `models` di `meta.json` pada rilis ini berisi tiga model. Nilai `n_cols` dan `temperature`
di bawah adalah angka persis dari `meta.json`:

| id | Nama | Fitur | `n_cols` | `temperature` |
|---|---|---|---|---|
| `svm` | Linear SVM | kata + karakter | 343970 | 0.4333 |
| `logreg` | Logistic Regression | kata + karakter | 343970 | 0.9572 |
| `nb` | Naive Bayes | kata | 254358 | 1.2743 |

`default_model` bernilai `svm`, sehingga aplikasi memakai Linear SVM kalau tidak diminta lain.

Angka yang mengikat:

- `n_word` = 254.358 dan `n_char` = 89.612, jumlahnya `n_feat` = 343.970 kolom fitur. `n_feat`
  tidak ditulis di `meta.json` karena selalu jumlah keduanya.
- `idf.f32` harus berisi tepat `n_feat` nilai. Kalau tidak, `load_model` menghentikan pemuatan
  dengan `ValueError` yang menyebut nama berkas, jumlah yang ditemukan, dan jumlah yang seharusnya,
  misalnya `idf.f32: 343969 nilai, harusnya 343970`.
- `vocab_word.txt` harus berisi tepat `n_word` baris dan `vocab_char.txt` tepat `n_char` baris.
  Baris kosong terakhir dari akhir berkas tidak dihitung. Kalau jumlahnya beda, `read_vocab`
  berhenti dengan `ValueError` yang menyebut nama berkas dan kedua angka itu.
- Tiap model punya `n_cols` sendiri di `meta.json`: 343.970 untuk Linear SVM dan Logistic
  Regression, 254.358 untuk Naive Bayes. Berkas `coef_<id>.f32` dibaca sebagai
  `np.fromfile(dtype="<f4").reshape(3, n_cols)`, jadi ukuran berkas selalu `3 * n_cols * 4` byte.
- Urutan tiga baris koefisien dan tiga nilai `intercept` serta `bias` mengikuti `labels`, yaitu
  `negative`, `neutral`, `positive`. `temperature` satu nilai per model.

### Aturan `n_cols`: satu jalur fitur untuk model kata saja

Model Naive Bayes hanya dilatih dari fitur kata, sedangkan kosakata dan `idf` dipakai bersama oleh
ketiga model. Supaya model seperti itu tetap bisa dinilai tanpa jalur kode kedua, lebar koefisien
dinyatakan sebagai `n_cols` dan langkah 4 alur di atas membuang kolom yang nomornya `>= n_cols`
sebelum mengalikan dengan koefisien. Konsekuensinya:

- Fitur karakter tetap dihitung dan tetap memakai nomor kolom `n_word` ke atas, tetapi untuk model
  kata saja kolom itu dibuang sebelum skor dihitung. Tidak ada cabang khusus "model ini pakai
  karakter" di kode.
- Pembuangan dilakukan sesudah normalisasi per blok, dan normalisasi kata serta karakter dihitung
  terpisah, sehingga membuang blok karakter tidak menggeser nilai blok kata. Skor model kata saja
  sama dengan skor model yang sejak awal tidak pernah melihat fitur karakter.
- Atribusi token memakai saringan yang sama, jadi panel kata penentu pada model kata saja tidak
  pernah menampilkan bobot karakter.
- Menambah model baru cukup dengan menaruh `coef_<id>.f32` dan satu entri `meta.json` dengan
  `n_cols` yang cocok. Tidak ada kode yang perlu diubah, dan `load_model(model_id=...)` yang
  memilih model.

Nilai `intercept`, `bias`, dan `temperature` juga datang dari `meta.json`, bukan dari kode. Yang
dipakai saat menilai adalah `intercept + bias` sebagai satu vektor offset, lalu skor dibagi
`temperature`. `bias` dan `temperature` disetel hanya di data validasi, bukan di data uji.

## 4. Modul `app.py`

Modul ini satu-satunya yang memanggil Streamlit. Isinya tiga lapis: pembantu format dan tabel yang
murni, satu fungsi pencarian, dan satu fungsi tampilan.

Pembantu murni (bisa diuji tanpa halaman):

| Fungsi | Gunanya |
|---|---|
| `parse_app_id(raw)` | mengambil `id=` dari tautan Google Play, atau memakai teks apa adanya |
| `format_number(value)` | angka dengan titik ribuan, misalnya `1.234` |
| `format_percent(value)` | persen satu desimal dengan koma, misalnya `82,7%` |
| `prepare_reviews(reviews, preds)` | menempelkan `label` dan `confidence` ke DataFrame, lalu menyamarkan data pribadi di kolom `content` |
| `readable(frame)` | hanya baris yang punya label |
| `label_counts(frame)` | jumlah tiap nada, selalu tiga kunci |
| `unreadable_count(frame)` | jumlah baris tanpa label |
| `star_label(score)` | nada menurut bintang: 1-2 negatif, 3 netral, 4-5 positif |
| `star_agreement(frame)` | porsi ulasan yang nada modelnya sama dengan nada bintangnya |
| `is_weekly(frame)` | `True` kalau rentang data lebih dari 62 hari |
| `trend_table(frame)` | jumlah ulasan per nada per hari, atau per minggu kalau `is_weekly` |
| `top_words(preds, label, n=10)` | kata paling mendorong satu nada, dengan saringan kata umum, kata pendek, dan angka |
| `review_table(frame, label=None)` | tabel tampilan dan CSV: tanggal, bintang, nada, keyakinan, disukai, dibalas, ulasan |
| `reviews_csv(frame)` | CSV UTF-8 dengan BOM supaya terbaca benar di Excel |

Fungsi alur:

- `run_search(app_id, start, end)` memanggil `scraper.app_info`, menampilkan galat yang sesuai kalau
  gagal, lalu di dalam blok status memanggil `scraper.fetch_reviews` dengan `on_progress` yang
  memperbarui progress bar, memuat model, dan memanggil `model.predict_reviews`. Hasilnya disimpan
  di `st.session_state["hasil"]` dengan kunci `info`, `app_id`, `start`, `end`, `res`, `frame`,
  `preds`, dan `taken_at`. Tidak ada berkas atau basis data yang ditulis.
- `show_dashboard(hasil)` menggambar peringatan batas, kotak kosong, empat metrik, kecocokan dengan
  bintang, grafik tren, dua panel kata penentu, tabel ulasan dengan saringan dan urutan, dan tombol
  unduh CSV. Semua angkanya dihitung ulang dari `hasil`, jadi mengganti saringan tidak memanggil
  Google Play lagi.
- `main()` menyusun halaman: judul, pilihan enam aplikasi bawaan atau isian application ID, dua
  tanggal, tombol "Ambil dan baca ulasan", validasi masukan, pemanggilan `run_search`, pemanggilan
  `show_dashboard` kalau sudah ada hasil, dan lipatan "Cara kerja dan batasan".

Konstanta modul: `apps` (enam aplikasi bawaan), `other_app` (label pilihan aplikasi lain),
`app_id_re` (pola application ID), `label_id` (nama nada berbahasa Indonesia), `colors` (warna tetap
per nada), dan `generic_words` (kata umum yang tidak ditampilkan sebagai kata penentu).

## 5. Pesan galat untuk pengguna

Ada lima pesan yang dilihat pengguna, semuanya berbahasa Indonesia dan ditulis apa adanya di
`app.py`. Empat tampil sebagai galat merah, satu tampil sebagai kotak informasi. Isinya tidak
memakai istilah teknis dan selalu menyebut langkah berikutnya.

| No | Kondisi | Tampilan | Teks persis |
|---|---|---|---|
| 1 | tanggal mulai setelah tanggal akhir | galat | `Start date harus sama dengan atau sebelum end date.` |
| 2 | application ID tidak berbentuk `com.contoh.aplikasi` | galat | ``Isi application ID yang valid, misalnya `com.bpjstku`.`` |
| 3 | Google Play tidak bisa dihubungi saat mengambil info aplikasi | galat | `Google Play tidak bisa dihubungi saat ini. Coba lagi beberapa menit lagi.` |
| 4 | application ID valid bentuknya tetapi tidak ada di Google Play Indonesia | galat | ``Application ID `com.contoh.aplikasi` tidak ditemukan di Google Play Indonesia. Cek lagi ejaannya.`` (bagian dalam backtick diisi ID yang diketik pengguna) |
| 5 | tidak ada ulasan di rentang tanggal yang dipilih | informasi | `Tidak ada ulasan di rentang tanggal ini. Kalau rentangnya baru saja dan aplikasinya ramai, bisa jadi Google Play sedang menolak permintaan. Coba lagi beberapa menit lagi.` |

Pesan nomor 1 dan 2 muncul sebelum jaringan disentuh sama sekali. Pesan nomor 3 menangkap semua
kegagalan `scraper.app_info`, sedangkan pesan nomor 4 khusus untuk aplikasi yang dijawab tidak ada.
Pesan nomor 5 bukan galat: pencariannya berhasil, hanya rentangnya kosong, jadi pengguna diberi tahu
kemungkinan penyebabnya dan tidak diminta mengubah masukan.

Selain lima pesan itu ada satu peringatan batas yang bukan galat, karena hasilnya tetap ditampilkan
sebagian: `Pencarian dibatasi 10.000 ulasan terbaru. Ulasan tertua yang terambil bertanggal
06/10/2026, jadi ulasan sebelum tanggal itu belum terbaca. Persempit rentang tanggal supaya semua
ulasan masuk.` Angka 10.000 dan tanggalnya diisi sesuai hasil pengambilan. Peringatan ini memakai
`st.warning`, bukan `st.error`, karena dashboard di bawahnya masih bisa dipakai.

Galat `ValueError` di `model.py` (jumlah baris kosakata atau panjang `idf`) tidak pernah sampai ke
pengguna. Galat itu untuk pengembang yang salah menaruh berkas model, dan muncul saat aplikasi
dimuat, bukan saat pengguna menekan tombol.

## 6. Satu kali pemantauan, dari awal sampai akhir

Cerita berikut adalah pemakaian yang dituju v5: seorang staf layanan di instansi pemerintah ingin
tahu apa yang dikeluhkan pengguna Mobile JKN selama seminggu terakhir.

1. Staf membuka halaman. `main()` menyiapkan halaman lebar dengan judul "Suara Rakyat", pilihan
   aplikasi berisi enam aplikasi bawaan ditambah "Aplikasi lain (isi application ID)", dan dua
   tanggal yang bawaannya seminggu terakhir sampai hari ini. Belum ada permintaan jaringan.
2. Staf memilih "Mobile JKN (BPJS Kesehatan)", membiarkan tanggal bawaannya, lalu menekan "Ambil dan
   baca ulasan". `main()` mengambil `app.bpjs.mobile` dari tabel `apps` dan memeriksa dua hal:
   tanggal mulai tidak setelah tanggal akhir, dan bentuk ID-nya cocok dengan `app_id_re`. Kalau
   salah satu gagal, salah satu dari pesan 1 atau 2 muncul dan tidak ada yang diambil.
3. `run_search` memanggil `scraper.app_info`. Judul dan pengembang aplikasi muncul di blok status.
   Kalau panggilan ini gagal, pesan 3 muncul; kalau aplikasinya tidak ada, pesan 4.
4. `scraper.fetch_reviews` mengambil halaman demi halaman, 200 ulasan per halaman, dari yang
   terbaru. `on_progress` memperbarui progress bar dengan dua ukuran sekaligus: porsi rentang
   tanggal yang sudah tercakup, dan porsi batas 10.000 ulasan, diambil yang lebih besar. Teksnya
   menyebut jumlah ulasan yang sudah diambil dan tanggal tertua yang sudah sampai, misalnya
   "1.200 ulasan diambil, sudah sampai tanggal 02/12/2026". Pengambilan berhenti begitu ulasan
   tertua yang terlihat lebih tua dari tanggal mulai, atau saat 10.000 ulasan tercapai.
5. `model.load_model()` membaca `meta.json`, dua kosakata, `idf.f32`, dan `coef_svm.f32` sekali.
   Panggilan berikutnya dalam proses yang sama tidak membaca ulang berkas.
6. `model.predict_reviews` membaca isi semua ulasan dalam satu batch dan mengembalikan label,
   keyakinan, peluang tiga kelas, dan bobot per token untuk tiap ulasan. Ulasan yang tidak punya
   satu pun fitur dikenal tidak diberi label.
7. `prepare_reviews` menempelkan label dan keyakinan ke DataFrame, lalu menyamarkan deret angka
   panjang dan alamat surel. Hasil lengkapnya masuk ke `st.session_state["hasil"]`, sehingga
   mengganti saringan atau urutan nanti tidak memanggil Google Play lagi.
8. `show_dashboard` menampilkan judul dan keterangan pengambilan, lalu:
   - peringatan batas kalau pengambilan berhenti karena 10.000 ulasan, atau kotak informasi pesan 5
     kalau rentangnya kosong dan tidak ada yang bisa ditampilkan;
   - empat angka: jumlah ulasan yang terbaca, lalu persen dan jumlah ulasan negatif, netral, dan
     positif, dengan catatan berapa ulasan yang tidak terbaca;
   - satu kalimat kecocokan nada model dengan nada bintang, sebagai pembanding dan bukan patokan;
   - grafik batang tren nada per hari, atau per minggu kalau rentangnya lebih dari 62 hari;
   - dua panel kata penentu, satu untuk negatif dan satu untuk positif, dengan jumlah ulasan tempat
     kata itu muncul;
   - tabel ulasan dengan saringan nada dan tiga urutan (terbaru, paling banyak disukai, keyakinan
     tertinggi), lengkap dengan bintang dan status sudah dibalas.
9. Staf mengunduh CSV lewat tombol "Unduh semua hasil (CSV)". Berkasnya UTF-8 dengan BOM, sehingga
   terbaca rapi di Excel, dan namanya memuat application ID serta kedua tanggal.
10. Staf menutup halaman. Tidak ada yang tersimpan di server: hasilnya hanya ada di sesi peramban
    itu, dan pencarian berikutnya mengambil data baru. Untuk Mobile JKN tujuh hari, satu kali
    pemantauan selesai di bawah 30 detik dan pembacaan nada berjalan di bawah 1 milidetik per
    ulasan.

Kalau Google Play menolak permintaan saat mengambil info aplikasi, pengguna melihat pesan 3 dan
diminta mencoba lagi beberapa menit kemudian. Kalau permintaannya berhasil tetapi rentang tanggalnya
tidak berisi ulasan, pesan 5 menjelaskan kemungkinan penyebabnya dan dashboard tidak digambar. Kalau
rentangnya terlalu lebar, peringatan batas memberi tahu sampai tanggal berapa data masuk, supaya
pengguna mempersempit rentang daripada menyimpulkan tren dari data yang terpotong.
