# Dokumen dan diagram

Direktori ini menyimpan empat dokumen projek, dua instrumen wawancara, dan tiga gambar metode.
Berkas yang Anda baca ini adalah indeksnya: setiap gambar dan setiap dokumen di bawah menyebut isi
singkatnya dan, untuk gambar, bab laporan yang memakainya.

## Diagram

Ada tepat tiga gambar. Masing-masing disimpan dua kali dengan nama dasar yang sama: `.svg` untuk
laporan dan `.png` untuk Word dan slide. Ketiganya gambar statis yang digambar sekali untuk
metodologi; tidak ada berkas di repositori yang membuatnya ulang, dan tidak ada gambar yang
menggambarkan kode, sehingga kode yang berubah tidak membuat gambar ini usang.

| Berkas | Isi | Dipakai di |
|---|---|---|
| `diagrams/research_framework.svg` dan `.png` | Alur penelitian dari masalah sampai kesimpulan, tahap demi tahap: praproses, pembagian data, fitur, model, evaluasi, aplikasi, lengkap dengan lingkar balik kalau modelnya belum cukup baik | 3.1 Kerangka berpikir |
| `diagrams/preprocessing_flow.svg` dan `.png` | Satu kalimat contoh yang melewati setiap langkah praproses sampai keluaran Linear SVM, dengan nilai antara yang sebenarnya | 3.3 Metode penelitian |
| `diagrams/waterfall.svg` dan `.png` | Enam tahap Waterfall beserta kegiatan tim di tiap tahap, ditambah lima putaran versi (v1 sampai v5) yang diambil dari riwayat commit | 1.6 dan 3.3 Metode pengembangan |

## Dokumen

| Berkas | Isi |
|---|---|
| `requirements_v5.md` | Kebutuhan pengguna v5: pemangku kepentingan, kebutuhan fungsional FR5-01 sampai FR5-09, kebutuhan nonfungsional NFR5-01 sampai NFR5-06, masing-masing dengan kode skenario (SV) atau tes yang mencakupnya, dan cara kebutuhan itu dikumpulkan |
| `data_audit.md` | Audit data mentah IGAR: jumlah baris, duplikat, aturan label dari bintang, dan pembagian data latih, validasi, dan uji dengan hash MD5 teks |
| `design.md` | Rancangan tiga modul (`scraper.py`, `model.py`, `app.py`) beserta fungsi publiknya, kontrak direktori `model/` (tujuh berkas, tipe data, `n_word` 254.358, `n_char` 89.612, aturan `n_cols`), lima pesan galat berbahasa Indonesia, dan alur satu kali pemantauan |
| `evaluation.md` | Protokol evaluasi: metrik yang dipakai, penyetelan bias dan temperature di data validasi, dan rencana notebook eksperimen |

## Instrumen wawancara

| Berkas | Isi |
|---|---|
| `expert_interview_guide.md` | Pedoman wawancara pakar untuk evaluasi subjektif di Bab 4.3: profil narasumber, persiapan, empat bagian pertanyaan, lembar catatan, dan cara mengolah jawaban menjadi tema |
| `user_interview_guide.md` | Pedoman wawancara dan uji pakai pengguna: alur lima belas menit, empat tugas T1 sampai T4, pertanyaan pembuka dan penutup, tabel rekap responden, dan aturan skor SUS |

Kedua pedoman berbahasa Indonesia karena narasumbernya orang Indonesia. Nama, jabatan, rekaman, dan
jawaban mentah tidak disimpan di repositori publik ini.
