
import csv
import io
import json
import platform
import re
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from playwright.sync_api import sync_playwright

TEST_DIR = Path(__file__).resolve().parent
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8531"
RUN_NAME = sys.argv[2] if len(sys.argv) > 2 else "local"
RUN_LABEL = {"local": "lokal", "live": "live"}.get(RUN_NAME, RUN_NAME)
DESKTOP = {"width": 1366, "height": 900}
TIMEOUT_MS = 180_000
TODAY = datetime.now(timezone(timedelta(hours=7))).date()

SKENARIO = [
    dict(id="SV-01", fitur="Input", kebutuhan="FR5-01, FR5-02", skenario="Membuka halaman", langkah="Buka app", data="-", harapan="Judul tampil, pilihan berisi 6 aplikasi dan Aplikasi lain, rentang bawaan 7 hari sampai hari ini"),
    dict(id="SV-02", fitur="Input", kebutuhan="FR5-02", skenario="Start date setelah end date", langkah="Isi start date hari ini dan end date 3 hari lalu, tekan Ambil", data="start hari ini, end 3 hari lalu", harapan="Pesan galat tentang start date muncul dan tidak ada ulasan yang diambil"),
    dict(id="SV-03", fitur="Input", kebutuhan="FR5-01", skenario="Application ID tidak valid", langkah="Pilih Aplikasi lain, isi teks bebas, tekan Ambil", data="bukan id", harapan="Pesan galat meminta application ID yang valid"),
    dict(id="SV-04", fitur="Input", kebutuhan="FR5-01, NFR5-06", skenario="Application ID yang tidak ada di Google Play", langkah="Pilih Aplikasi lain, isi com.suararakyat.tidakada, tekan Ambil", data="com.suararakyat.tidakada", harapan="Pesan aplikasi tidak ditemukan"),
    dict(id="SV-05", fitur="Input", kebutuhan="FR5-01", skenario="Menempel link Google Play utuh", langkah="Pilih Aplikasi lain, tempel link Access by KAI, tekan Ambil", data="https://play.google.com/store/apps/details?id=com.kai.kaiticketing&hl=id", harapan="Dashboard Access by KAI tampil"),
    dict(id="SV-06", fitur="Dashboard", kebutuhan="FR5-03, FR5-04, FR5-05", skenario="Pantau Mobile JKN 7 hari terakhir", langkah="Pilih Mobile JKN, rentang bawaan, tekan Ambil", data="app.bpjs.mobile, 7 hari", harapan="Empat angka tampil, persen tiga nada berjumlah sekitar 100%, kecocokan dengan bintang ditampilkan"),
    dict(id="SV-07", fitur="Dashboard", kebutuhan="FR5-06, FR5-07", skenario="Grafik tren dan kata penentu", langkah="Setelah SV-06, lihat bagian tren dan kata penentu", data="hasil SV-06", harapan="Satu grafik tren dan dua grafik kata penentu tampil"),
    dict(id="SV-08", fitur="Daftar ulasan", kebutuhan="FR5-08", skenario="Saring daftar per nada", langkah="Setelah SV-06, pilih Negatif lalu Positif", data="hasil SV-06", harapan="Jumlah baris daftar sama dengan jumlah ulasan nada itu di ringkasan"),
    dict(id="SV-09", fitur="Daftar ulasan", kebutuhan="FR5-08", skenario="Urutkan daftar", langkah="Setelah SV-06, ganti urutan ke Paling banyak disukai", data="hasil SV-06", harapan="Daftar tetap tampil tanpa galat dan jumlah baris tidak berubah"),
    dict(id="SV-10", fitur="Unduh", kebutuhan="FR5-09, NFR5-04", skenario="Unduh hasil CSV", langkah="Setelah SV-06, tekan Unduh semua hasil (CSV)", data="hasil SV-06", harapan="CSV terunduh, kolomnya tanggal, bintang, nada, keyakinan, disukai, dibalas, ulasan, tanpa nama pengulas, jumlah baris sama dengan ulasan yang diambil"),
    dict(id="SV-11", fitur="Dashboard", kebutuhan="FR5-06", skenario="Rentang panjang memakai tren mingguan", langkah="Pilih Info BMKG, start date 1 Januari 2026, tekan Ambil", data="com.Info_BMKG, 1 Jan 2026 sampai hari ini", harapan="Dashboard tampil dengan grafik tren (per minggu karena rentang lebih dari 62 hari)"),
    dict(id="SV-12", fitur="Pengambilan", kebutuhan="FR5-03", skenario="Aplikasi ramai melewati batas 10.000 ulasan", langkah="Pilih JMO, rentang 90 hari, tekan Ambil", data="com.bpjstku, 90 hari", harapan="Peringatan batas 10.000 ulasan muncul dan dashboard tetap tampil"),
    dict(id="SV-13", fitur="Tampilan", kebutuhan="NFR5-01", skenario="Dibuka di layar HP", langkah="Buka app di lebar 390 px", data="-", harapan="Tidak ada bagian yang perlu digeser ke samping"),
    dict(id="SV-14", fitur="Kecepatan", kebutuhan="NFR5-02", skenario="Waktu tunggu pantau 7 hari", langkah="Ukur waktu dari tekan Ambil sampai angka ringkasan tampil di SV-06", data="app.bpjs.mobile, 7 hari", harapan="Di bawah 30 detik"),
]


def open_page(page):
    page.goto(URL, wait_until="domcontentloaded")
    page.get_by_role("button", name="Ambil dan baca ulasan").wait_for(timeout=TIMEOUT_MS)


def select_app(page, name):
    page.locator('[data-testid="stSelectbox"]').first.click()
    page.get_by_role("option", name=name).click()
    page.wait_for_timeout(1500)


def fill_date(page, index, value):
    text = value.strftime("%d/%m/%Y")
    field = page.locator('[data-testid="stDateInputField"]').nth(index)
    for _ in range(3):
        page.wait_for_timeout(800)
        field.click()
        page.keyboard.press("End")
        for _ in range(12):
            page.keyboard.press("Backspace")
        page.keyboard.type(text, delay=60)
        page.keyboard.press("Enter")
        page.keyboard.press("Escape")
        page.wait_for_timeout(1200)
        if field.input_value() == text:
            return
    raise AssertionError(f"tanggal {text} gagal diisi, kolom berisi {field.input_value()}")


def submit_search(page):
    started = time.perf_counter()
    page.get_by_role("button", name="Ambil dan baca ulasan").click()
    page.locator('[data-testid="stMetric"]:visible, [data-testid="stAlertContentError"]:visible, [data-testid="stAlertContentInfo"]:visible').first.wait_for(timeout=TIMEOUT_MS)
    page.wait_for_timeout(1500)
    return time.perf_counter() - started


def read_errors(page):
    return " | ".join(page.locator('[data-testid="stAlertContentError"]').all_inner_texts())


def read_metrics(page):
    out = {}
    for text in page.locator('[data-testid="stMetric"]').all_inner_texts():
        parts = [p for p in text.split("\n") if p.strip()]
        out[parts[0]] = parts[-1]
    return out


def parse_number(text):
    return float(text.replace(".", "").replace(",", ".").replace("%", ""))


def review_list_count(page):
    texts = [t for t in page.locator('[data-testid="stCaptionContainer"]').all_inner_texts() if re.fullmatch(r"[\d.]+ ulasan", t.strip())]
    return int(texts[-1].split()[0].replace(".", ""))


def set_tone(page, label):
    page.locator('[data-testid="stRadio"] label', has_text=label).click()
    page.wait_for_timeout(1500)


def run_scenarios():
    results = {s["id"]: dict(s, hasil="", status="") for s in SKENARIO}

    def record(code, passed: bool, text):
        results[code].update(status="LULUS" if passed else "GAGAL", hasil=text)
        print(f"{code} {'LULUS' if passed else 'GAGAL'}: {text}")

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport=DESKTOP, accept_downloads=True)
        page = ctx.new_page()

        open_page(page)
        page.locator('[data-testid="stSelectbox"]').first.click()
        options = page.get_by_role("option").all_inner_texts()
        page.keyboard.press("Escape")
        dates = [page.locator('[data-testid="stDateInputField"]').nth(i).input_value() for i in range(2)]
        has_title = page.get_by_role("heading", name="Suara Rakyat").count() > 0
        expected_dates = [(TODAY - timedelta(days=6)).strftime("%d/%m/%Y"), TODAY.strftime("%d/%m/%Y")]
        record("SV-01", has_title and len(options) == 7 and dates == expected_dates, f"judul tampil: {has_title}, {len(options)} pilihan, rentang {dates[0]} sampai {dates[1]}")

        open_page(page)
        fill_date(page, 0, TODAY)
        fill_date(page, 1, TODAY - timedelta(days=3))
        page.get_by_role("button", name="Ambil dan baca ulasan").click()
        try:
            page.locator('[data-testid="stAlertContentError"]').first.wait_for(timeout=15000)
        except Exception:
            pass
        errors = read_errors(page)
        record("SV-02", "Start date" in errors and page.locator('[data-testid="stMetric"]').count() == 0, f"pesan: {errors or '(tidak ada)'}")

        for code, value, key in (("SV-03", "bukan id", "application ID yang valid"), ("SV-04", "com.suararakyat.tidakada", "tidak ditemukan")):
            open_page(page)
            select_app(page, "Aplikasi lain (isi application ID)")
            page.get_by_role("textbox", name="Application ID").fill(value)
            page.get_by_role("textbox", name="Application ID").press("Enter")
            page.wait_for_timeout(800)
            submit_search(page)
            errors = read_errors(page)
            record(code, key in errors, f"pesan: {errors or '(tidak ada)'}")

        open_page(page)
        select_app(page, "Aplikasi lain (isi application ID)")
        link = "https://play.google.com/store/apps/details?id=com.kai.kaiticketing&hl=id"
        page.get_by_role("textbox", name="Application ID").fill(link)
        page.get_by_role("textbox", name="Application ID").press("Enter")
        page.wait_for_timeout(800)
        submit_search(page)
        headings = page.locator('[data-testid="stHeading"]').all_inner_texts()
        record("SV-05", any("Access by KAI" in s for s in headings) and not read_errors(page), f"judul dashboard: {[s for s in headings if 'KAI' in s] or headings[-1:]}")

        open_page(page)
        select_app(page, "Mobile JKN (BPJS Kesehatan)")
        elapsed = submit_search(page)
        metrics = read_metrics(page)
        percent_total = sum(parse_number(metrics.get(k, "0")) for k in ("Negatif", "Netral", "Positif"))
        matched = [t for t in page.locator('[data-testid="stCaptionContainer"]').all_inner_texts() if "sama dengan nada dari bintang" in t]
        record("SV-06", len(metrics) == 4 and abs(percent_total - 100) < 0.5 and bool(matched), f"{metrics}, jumlah persen {percent_total:.1f}, {matched[0][:70] if matched else 'kecocokan tidak tampil'}")
        record("SV-14", elapsed < 30, f"{elapsed:.1f} detik untuk {metrics.get('Ulasan dibaca', '?')} ulasan")

        chart_count = page.locator('[data-testid="stVegaLiteChart"]').count()
        record("SV-07", chart_count == 3, f"{chart_count} grafik tampil (1 tren + 2 kata penentu)")

        captions = [t for t in page.locator('[data-testid="stCaptionContainer"]').all_inner_texts() if re.fullmatch(r"[\d.]+ ulasan", t.strip())]
        tone_totals = dict(zip(["Negatif", "Netral", "Positif"], [int(c.split()[0].replace(".", "")) for c in captions[:3]]))
        checked = []
        for label in ("Positif", "Negatif"):
            set_tone(page, label)
            checked.append((label, review_list_count(page), tone_totals[label]))
        record("SV-08", all(a == b for _, a, b in checked), ", ".join(f"{label}: daftar {a}, ringkasan {b}" for label, a, b in checked))

        before = review_list_count(page)
        page.locator('[data-testid="stSelectbox"]').nth(1).click()
        page.get_by_role("option", name="Paling banyak disukai").click()
        page.wait_for_timeout(1500)
        record("SV-09", review_list_count(page) == before and page.locator('[data-testid="stException"]').count() == 0, f"baris sebelum {before}, sesudah {review_list_count(page)}")

        with page.expect_download() as download:
            page.get_by_role("button", name="Unduh semua hasil (CSV)").click()
        content = Path(download.value.path()).read_text(encoding="utf-8-sig")
        rows = list(csv.reader(io.StringIO(content)))
        header = rows[0]
        read_total = int(metrics["Ulasan dibaca"].replace(".", ""))
        unreadable = sum(1 for r in rows[1:] if r[2] == "Tidak terbaca")
        csv_ok = header == ["tanggal", "bintang", "nada", "keyakinan", "disukai", "dibalas", "ulasan"] and len(rows) - 1 == read_total + unreadable
        record("SV-10", csv_ok, f"{download.value.suggested_filename}, kolom {header}, {len(rows) - 1} baris data")

        open_page(page)
        select_app(page, "Info BMKG (BMKG)")
        fill_date(page, 0, date(2026, 1, 1))
        submit_search(page)
        metrics = read_metrics(page)
        chart_count = page.locator('[data-testid="stVegaLiteChart"]').count()
        record("SV-11", "Ulasan dibaca" in metrics and chart_count >= 1, f"{metrics.get('Ulasan dibaca', '?')} ulasan dibaca, {chart_count} grafik")

        open_page(page)
        select_app(page, "JMO (BPJS Ketenagakerjaan)")
        fill_date(page, 0, TODAY - timedelta(days=89))
        submit_search(page)
        warning = " | ".join(page.locator('[data-testid="stAlertContentWarning"]').all_inner_texts())
        metrics = read_metrics(page)
        record("SV-12", "dibatasi" in warning and "Ulasan dibaca" in metrics, f"peringatan: {warning[:110] or '(tidak ada)'}, {metrics.get('Ulasan dibaca', '?')} ulasan dibaca")

        mobile_ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        mobile_page = mobile_ctx.new_page()
        open_page(mobile_page)
        widths = mobile_page.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        record("SV-13", widths[0] <= widths[1], f"lebar isi {widths[0]} px, lebar layar {widths[1]} px")
        browser.close()
    return list(results.values())


def save_results(results):
    passed = sum(r["status"] == "LULUS" for r in results)
    meta = {"url": URL, "waktu": datetime.now(timezone.utc).isoformat(timespec="seconds"), "python": platform.python_version(), "lulus": passed, "total": len(results)}
    (TEST_DIR / f"results_{RUN_NAME}.json").write_text(json.dumps({"meta": meta, "skenario": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Hasil pengujian skenario v5 ({RUN_LABEL})", "", f"URL: {URL}. Waktu: {meta['waktu']} UTC. Lulus {passed} dari {len(results)}.", "",
          "| Kode | Kebutuhan | Skenario | Data uji | Hasil yang diharapkan | Hasil sebenarnya | Status |", "|---|---|---|---|---|---|---|"]
    for r in results:
        cells = [r["id"], r["kebutuhan"], r["skenario"], r["data"], r["harapan"], r["hasil"], r["status"]]
        md.append("| " + " | ".join(str(x).replace("|", "/").replace("\n", " ") for x in cells) + " |")
    (TEST_DIR / f"results_{RUN_NAME}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{passed} dari {len(results)} lulus, disimpan ke {TEST_DIR}")


if __name__ == "__main__":
    save_results(run_scenarios())
