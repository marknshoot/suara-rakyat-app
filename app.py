from datetime import datetime, timedelta

import streamlit as st

import scraper


def format_number(value):
    return f"{value:,}".replace(",", ".")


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
    st.session_state["hasil"] = {
        "info": info,
        "app_id": app_id,
        "start": start,
        "end": end,
        "reviews": reviews,
        "taken_at": datetime.now(scraper.wib),
    }


def show_dashboard(hasil):
    st.subheader(hasil["info"]["title"])
    st.caption(
        f"{hasil['info']['developer']} · `{hasil['app_id']}` · ulasan {hasil['start']:%d/%m/%Y} sampai {hasil['end']:%d/%m/%Y} · "
        f"diambil {hasil['taken_at']:%d/%m/%Y %H:%M} WIB"
    )
    if hasil["reviews"].empty:
        st.info(
            "Tidak ada ulasan di rentang tanggal ini. Kalau rentangnya baru saja dan aplikasinya ramai, "
            "bisa jadi Google Play sedang menolak permintaan. Coba lagi beberapa menit lagi."
        )
        return
    st.write(f"{format_number(len(hasil['reviews']))} ulasan")


def main():
    st.set_page_config(page_title="Suara Rakyat: Pantau Ulasan", page_icon="📣", layout="wide")
    st.title("📣 Suara Rakyat")
    st.markdown(
        "Dashboard pemantauan ulasan aplikasi layanan publik. Tentukan aplikasi dan rentang tanggal, "
        "sistem mengambil ulasannya dari Google Play."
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

    if st.button("Ambil ulasan", type="primary"):
        if start > end:
            st.error("Start date harus sama dengan atau sebelum end date.")
        else:
            run_search(raw_id, start, end)

    if "hasil" in st.session_state:
        show_dashboard(st.session_state["hasil"])


if __name__ == "__main__":
    main()
