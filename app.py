import re
from collections import defaultdict
from datetime import datetime, timedelta

import altair as alt
import pandas as pd
import streamlit as st

import model
import scraper

other_app = "Aplikasi lain (isi application ID)"
colors = {"Negatif": "#c0392b", "Netral": "#8a8f98", "Positif": "#2e8b57"}
app_id_re = re.compile(r"^[A-Za-z][\w]*(\.[\w]+)+$")
label_id = {"negative": "Negatif", "neutral": "Netral", "positive": "Positif"}
generic_words = {"tidak", "aplikasi", "aplikasinya", "sangat", "yang", "dan", "ini", "itu", "saya", "nya", "aja", "juga", "untuk", "dengan", "sudah", "lagi", "jadi", "kok", "sih"}

apps = {
    "Mobile JKN (BPJS Kesehatan)": "app.bpjs.mobile",
    "JMO (BPJS Ketenagakerjaan)": "com.bpjstku",
    "SATUSEHAT Mobile (Kemenkes)": "com.telkom.tracencare",
    "MyPertamina (Pertamina)": "com.dafturn.mypertamina",
    "Access by KAI (KAI)": "com.kai.kaiticketing",
    "Info BMKG (BMKG)": "com.Info_BMKG",
}


def parse_app_id(raw):
    found = re.search(r"[?&]id=([\w.]+)", raw)
    return (found.group(1) if found else raw).strip()


def format_number(value):
    return f"{value:,}".replace(",", ".")


def format_percent(value):
    return f"{value * 100:.1f}%".replace(".", ",")


def prepare_reviews(reviews, preds):
    frame = reviews.copy()
    frame["label"] = [p["label"] for p in preds]
    frame["confidence"] = [p["confidence"] for p in preds]
    frame["content"] = frame["content"].map(model.mask_personal)
    return frame


def readable(frame):
    return frame[frame["label"].notna()]


def label_counts(frame):
    counts = readable(frame)["label"].value_counts()
    return {label: int(counts.get(label, 0)) for label in model.labels}


def unreadable_count(frame):
    return int(frame["label"].isna().sum())


def star_label(score):
    return "negative" if score <= 2 else "neutral" if score == 3 else "positive"


def star_agreement(frame):
    rows = readable(frame)
    if rows.empty:
        return None
    return float((rows["score"].map(star_label) == rows["label"]).mean())


def is_weekly(frame):
    rows = readable(frame)
    return not rows.empty and (rows["at"].max() - rows["at"].min()).days > 62


def trend_table(frame):
    rows = readable(frame)
    if rows.empty:
        return pd.DataFrame(columns=["periode", "nada", "jumlah"])
    freq = "W-SUN" if is_weekly(frame) else "D"
    periode = rows["at"].dt.tz_localize(None).dt.to_period(freq).dt.start_time
    grouped = rows.assign(periode=periode).groupby(["periode", "label"]).size().rename("jumlah").reset_index()
    grouped["nada"] = grouped["label"].map(label_id)
    return grouped[["periode", "nada", "jumlah"]]


def top_words(preds, label, n=10):
    score = defaultdict(float)
    docs = defaultdict(int)
    n_label = 0
    for p in preds:
        if p["label"] != label:
            continue
        n_label += 1
        seen = set()
        for tok, weight in p["tokens"]:
            if weight <= 0 or len(tok) < 3 or tok.isdigit() or tok in generic_words:
                continue
            score[tok] += weight
            if tok not in seen:
                docs[tok] += 1
                seen.add(tok)
    rows = [(tok, value, docs[tok]) for tok, value in score.items() if docs[tok] >= 2 or n_label < 20]
    rows.sort(key=lambda item: -item[1])
    return pd.DataFrame(rows[:n], columns=["kata", "skor", "ulasan"])


def review_table(frame, label=None):
    rows = frame if label is None else frame[frame["label"] == label]
    return pd.DataFrame(
        {
            "tanggal": rows["at"].dt.strftime("%Y-%m-%d %H:%M"),
            "bintang": rows["score"],
            "nada": rows["label"].map(label_id).fillna("Tidak terbaca"),
            "keyakinan": rows["confidence"].round(3),
            "disukai": rows["thumbs_up"],
            "dibalas": rows["replied"].map({True: "sudah", False: "belum"}),
            "ulasan": rows["content"],
        }
    )


def reviews_csv(frame):
    return review_table(frame).to_csv(index=False).encode("utf-8-sig")


def run_search(app_id, start, end):
    try:
        info = scraper.app_info(app_id)
    except Exception:
        st.error("Google Play tidak bisa dihubungi saat ini. Coba lagi beberapa menit lagi.")
        return
    if info is None:
        st.error(f"Application ID `{app_id}` tidak ditemukan di Google Play Indonesia. Cek lagi ejaannya.")
        return
    with st.status("Mengambil ulasan dari Google Play...", expanded=True) as status:
        st.write(f"**{info['title']}** oleh {info['developer']}")

        start_dt = datetime.combine(start, datetime.min.time(), scraper.wib)
        end_dt = datetime.combine(end + timedelta(days=1), datetime.min.time(), scraper.wib)
        bar = st.progress(0.0, text="Mengambil halaman pertama...")

        def on_progress(fetched, oldest):
            covered = (end_dt - oldest) / (end_dt - start_dt) if oldest else 0.0
            frac = min(1.0, max(0.0, covered, fetched / scraper.max_fetch))
            tanggal = oldest.strftime("%d/%m/%Y") if oldest else "-"
            bar.progress(frac, text=f"{format_number(fetched)} ulasan diambil, sudah sampai tanggal {tanggal}")

        result = scraper.fetch_reviews(app_id, start, end, on_progress)
        st.write(f"Membaca nada {format_number(len(result['reviews']))} ulasan...")
        model.load_model()
        preds = model.predict_reviews(result["reviews"]["content"].tolist())
        status.update(label="Selesai", state="complete", expanded=False)

    st.session_state["hasil"] = {
        "info": info,
        "app_id": app_id,
        "start": start,
        "end": end,
        "res": result,
        "frame": prepare_reviews(result["reviews"], preds),
        "preds": preds,
        "taken_at": datetime.now(scraper.wib),
    }


def show_dashboard(hasil):
    frame = hasil["frame"]
    result = hasil["res"]
    st.subheader(hasil["info"]["title"])
    st.caption(
        f"{hasil['info']['developer']} · `{hasil['app_id']}` · ulasan {hasil['start']:%d/%m/%Y} sampai {hasil['end']:%d/%m/%Y} · "
        f"diambil {hasil['taken_at']:%d/%m/%Y %H:%M} WIB"
    )
    if result["hit_limit"]:
        st.warning(
            f"Pencarian dibatasi {format_number(result['fetched'])} ulasan terbaru. Ulasan tertua yang terambil bertanggal "
            f"{result['oldest_seen']:%d/%m/%Y}, jadi ulasan sebelum tanggal itu belum terbaca. Persempit rentang tanggal "
            "supaya semua ulasan masuk."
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
    if unreadable_count(frame):
        cols[0].caption(f"{unreadable_count(frame)} ulasan tidak terbaca (tanpa kata yang dikenali)")
    for col, label in zip(cols[1:], model.labels):
        col.metric(label_id[label], format_percent(counts[label] / total) if total else "0%")
        col.caption(f"{format_number(counts[label])} ulasan")
    agree = star_agreement(frame)
    if agree is not None:
        st.caption(
            f"Nada hasil model sama dengan nada dari bintang pada {format_percent(agree)} ulasan. "
            "Bintang hanya pembanding, karena isi tulisan tidak selalu sejalan dengan bintangnya."
        )

    trend = trend_table(frame)
    weekly = is_weekly(frame)
    trend["label"] = trend["periode"].dt.strftime("%d/%m/%y" if weekly else "%d/%m")
    order = trend.sort_values("periode")["label"].unique().tolist()
    scale = alt.Scale(domain=list(colors), range=list(colors.values()))
    chart = (
        alt.Chart(trend)
        .mark_bar()
        .encode(
            x=alt.X("label:O", sort=order, title="Minggu mulai tanggal" if weekly else "Tanggal", axis=alt.Axis(labelAngle=-45 if len(order) > 14 else 0)),
            y=alt.Y("jumlah:Q", title="Jumlah ulasan"),
            color=alt.Color("nada:N", scale=scale, legend=alt.Legend(title=None, orient="top")),
            order=alt.Order("nada:N", sort="ascending"),
            tooltip=[alt.Tooltip("label:O", title="Periode"), "nada:N", "jumlah:Q"],
        )
        .properties(height=280)
    )
    st.markdown("#### Tren nada ulasan")
    st.altair_chart(chart, width="stretch")

    st.markdown("#### Kata yang paling menentukan")
    c1, c2 = st.columns(2)
    for col, label in ((c1, "negative"), (c2, "positive")):
        words = top_words(hasil["preds"], label)
        col.markdown(f"**Mendorong ke {label_id[label].lower()}**")
        if words.empty:
            col.caption("Belum ada ulasan dengan nada ini.")
            continue
        bars = (
            alt.Chart(words)
            .mark_bar(color=colors[label_id[label]])
            .encode(
                x=alt.X("skor:Q", title="Seberapa kuat mendorong", axis=alt.Axis(labels=False)),
                y=alt.Y("kata:N", sort="-x", title=None),
                tooltip=["kata:N", alt.Tooltip("ulasan:Q", title="Muncul di ulasan")],
            )
            .properties(height=28 * len(words))
        )
        col.altair_chart(bars, width="stretch")

    st.markdown("#### Daftar ulasan")
    f1, f2 = st.columns([3, 2])
    choice = f1.radio("Nada", ["Negatif", "Netral", "Positif", "Semua"], horizontal=True)
    order_by = f2.selectbox("Urutkan", ["Terbaru", "Paling banyak disukai", "Keyakinan tertinggi"])
    label = None if choice == "Semua" else {value: key for key, value in label_id.items()}[choice]
    table = review_table(frame, label)
    if order_by == "Paling banyak disukai":
        table = table.sort_values("disukai", ascending=False)
    elif order_by == "Keyakinan tertinggi":
        table = table.sort_values("keyakinan", ascending=False)
    table = table.assign(keyakinan=(table["keyakinan"] * 100).round().astype("Int64"))
    st.caption(f"{format_number(len(table))} ulasan")
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        height=420,
        column_config={
            "tanggal": st.column_config.TextColumn("Tanggal", width="small"),
            "bintang": st.column_config.NumberColumn("Bintang", format="%d ⭐", width="small"),
            "nada": st.column_config.TextColumn("Nada", width="small"),
            "keyakinan": st.column_config.NumberColumn("Keyakinan", format="%d%%", width="small"),
            "disukai": st.column_config.NumberColumn("Disukai", help="Jumlah pengguna yang menandai ulasan ini membantu", width="small"),
            "dibalas": st.column_config.TextColumn("Dibalas", help="Sudah dibalas pengembang aplikasi atau belum", width="small"),
            "ulasan": st.column_config.TextColumn("Ulasan", width="large"),
        },
    )
    st.download_button(
        "Unduh semua hasil (CSV)",
        reviews_csv(frame),
        file_name=f"suara-rakyat_{hasil['app_id']}_{hasil['start']:%Y%m%d}-{hasil['end']:%Y%m%d}.csv",
        mime="text/csv",
    )


def main():
    st.set_page_config(page_title="Suara Rakyat: Pantau Ulasan", page_icon="📣", layout="wide")
    st.title("📣 Suara Rakyat")
    st.markdown(
        "Dashboard pemantauan ulasan aplikasi layanan publik. Pilih aplikasi dan rentang tanggal, "
        "sistem mengambil ulasannya dari Google Play lalu membaca nadanya: **negatif**, **netral**, atau **positif**."
    )

    today = datetime.now(scraper.wib).date()
    c1, c2, c3 = st.columns([2, 1, 1])
    choice = c1.selectbox("Aplikasi", [*apps, other_app])
    start = c2.date_input("Start date", value=today - timedelta(days=6), max_value=today, format="DD/MM/YYYY")
    end = c3.date_input("End date", value=today, max_value=today, format="DD/MM/YYYY")
    raw_id = ""
    if choice == other_app:
        raw_id = st.text_input(
            "Application ID",
            placeholder="contoh: com.bpjstku",
            help="Bagian setelah id= di alamat Google Play aplikasinya. Boleh juga tempel alamat lengkapnya.",
        )

    if st.button("Ambil dan baca ulasan", type="primary"):
        app_id = apps.get(choice) or parse_app_id(raw_id)
        if start > end:
            st.error("Start date harus sama dengan atau sebelum end date.")
        elif not app_id_re.match(app_id):
            st.error("Isi application ID yang valid, misalnya `com.bpjstku`.")
        else:
            run_search(app_id, start, end)

    if "hasil" in st.session_state:
        show_dashboard(st.session_state["hasil"])

    with st.expander("Cara kerja dan batasan"):
        st.markdown(
            f"""
- Ulasan diambil dari Google Play Indonesia lewat library `google-play-scraper`, paling banyak {format_number(scraper.max_fetch)} ulasan terbaru per pencarian.
- Nada dibaca oleh model **Linear SVM** yang dilatih dari 617.722 ulasan dataset IGAR (2012 sampai 2023). Di data uji, macro-F1 0,668 dan akurasi 82,7%.
- Model membaca pola kata, bukan maksud. Sarkasme dan kalimat yang mencampur pujian dan keluhan bisa terbaca salah. Kelas netral paling sulit dibaca.
- Model dilatih dari ulasan sampai 2023, jadi istilah atau fitur aplikasi yang baru muncul sesudahnya bisa belum dikenali.
- Nama dan foto pengulas tidak diambil. Deret angka panjang (misalnya NIK atau nomor HP) dan email disamarkan. Hasil tidak disimpan di server dan hilang saat halaman ditutup.
"""
        )


if __name__ == "__main__":
    main()
