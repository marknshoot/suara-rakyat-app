from datetime import datetime, timedelta

import streamlit as st

import model
import scraper

label_id = {"negative": "Negatif", "neutral": "Netral", "positive": "Positif"}


def format_number(value):
    return f"{value:,}".replace(",", ".")


def format_percent(value):
    return f"{value * 100:.1f}%".replace(".", ",")


def prepare_reviews(reviews, preds):
    frame = reviews.copy()
    frame["label"] = [p["label"] for p in preds]
    frame["confidence"] = [p["confidence"] for p in preds]
    return frame


def label_counts(frame):
    counts = frame["label"].value_counts()
    return {label: int(counts.get(label, 0)) for label in model.labels}


def star_label(score):
    return "negative" if score <= 2 else "neutral" if score == 3 else "positive"


def star_agreement(frame):
    if frame.empty:
        return None
    return float((frame["score"].map(star_label) == frame["label"]).mean())


def run_search(app_id, start, end):
    try:
        info = scraper.app_info(app_id)
    except Exception:
        st.error("Google Play tidak bisa dihubungi saat ini. Coba lagi beberapa menit lagi.")
        return
    if info is None:
        st.error(f"Application ID `{app_id}` tidak ditemukan di Google Play Indonesia. Cek lagi ejaannya.")
        return
    reviews = scraper.fetch_reviews(app_id, start, end)
    st.write(f"Membaca nada {format_number(len(reviews))} ulasan...")
    model.load_model()
    preds = model.predict_reviews(reviews["content"].tolist())
    st.session_state["hasil"] = {
        "info": info,
        "app_id": app_id,
        "start": start,
        "end": end,
        "frame": prepare_reviews(reviews, preds),
        "preds": preds,
        "taken_at": datetime.now(scraper.wib),
    }


def show_dashboard(hasil):
    frame = hasil["frame"]
    st.subheader(hasil["info"]["title"])
    st.caption(
        f"{hasil['info']['developer']} · `{hasil['app_id']}` · ulasan {hasil['start']:%d/%m/%Y} sampai {hasil['end']:%d/%m/%Y} · "
        f"diambil {hasil['taken_at']:%d/%m/%Y %H:%M} WIB"
    )
    if frame.empty:
        st.info(
            "Tidak ada ulasan di rentang tanggal ini. Kalau rentangnya baru saja dan aplikasinya ramai, "
            "bisa jadi Google Play sedang menolak permintaan. Coba lagi beberapa menit lagi."
        )
        return

    counts = label_counts(frame)
    total = sum(counts.values())
    cols = st.columns(4)
    cols[0].metric("Ulasan dibaca", format_number(total))
    for col, label in zip(cols[1:], model.labels):
        col.metric(label_id[label], format_percent(counts[label] / total) if total else "0%")
        col.caption(f"{format_number(counts[label])} ulasan")
    agree = star_agreement(frame)
    if agree is not None:
        st.caption(
            f"Nada hasil model sama dengan nada dari bintang pada {format_percent(agree)} ulasan. "
            "Bintang hanya pembanding, karena isi tulisan tidak selalu sejalan dengan bintangnya."
        )


def main():
    st.set_page_config(page_title="Suara Rakyat: Pantau Ulasan", page_icon="📣", layout="wide")
    st.title("📣 Suara Rakyat")
    st.markdown(
        "Dashboard pemantauan ulasan aplikasi layanan publik. Tentukan aplikasi dan rentang tanggal, "
        "sistem mengambil ulasannya dari Google Play lalu membaca nadanya: **negatif**, **netral**, atau **positif**."
    )

    today = datetime.now(scraper.wib).date()
    c1, c2, c3 = st.columns([2, 1, 1])
    raw_id = c1.text_input(
        "Application ID",
        placeholder="contoh: com.bpjstku",
        help="Bagian setelah id= di alamat Google Play aplikasinya.",
    )
    start = c2.date_input("Start date", value=today - timedelta(days=6), max_value=today, format="DD/MM/YYYY")
    end = c3.date_input("End date", value=today, max_value=today, format="DD/MM/YYYY")

    if st.button("Ambil dan baca ulasan", type="primary"):
        if start > end:
            st.error("Start date harus sama dengan atau sebelum end date.")
        else:
            run_search(raw_id, start, end)

    if "hasil" in st.session_state:
        show_dashboard(st.session_state["hasil"])

    with st.expander("Cara kerja dan batasan"):
        st.markdown(
            f"""
- Ulasan diambil dari Google Play Indonesia lewat library `google-play-scraper`.
- Nada dibaca oleh model **Linear SVM** yang dilatih dari 617.722 ulasan dataset IGAR (2012 sampai 2023). Di data uji, macro-F1 0,668 dan akurasi 82,7%.
- Model membaca pola kata, bukan maksud. Sarkasme dan kalimat yang mencampur pujian dan keluhan bisa terbaca salah. Kelas netral paling sulit dibaca.
- Model dilatih dari ulasan sampai 2023, jadi istilah atau fitur aplikasi yang baru muncul sesudahnya bisa belum dikenali.
- Nama dan foto pengulas tidak diambil. Hasil tidak disimpan di server dan hilang saat halaman ditutup.
"""
        )


if __name__ == "__main__":
    main()
