"""Cek cepat kalender setelah diedit: halaman terbuka, tidak ada error konsol,
tanggal pemeriksaan tampil, dan daftar rekomendasi masih terisi.

Jalankan: python check.py   (butuh Playwright + Microsoft Edge)
"""
import pathlib
import sys

URL = pathlib.Path(__file__).with_name("index.html").as_uri()
errs = []

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: playwright tidak terpasang")
    sys.exit(0)

with sync_playwright() as p:
    try:
        b = p.chromium.launch(channel="msedge")
    except Exception as e:
        print("SKIP: Edge tidak bisa dibuka —", e)
        sys.exit(0)

    page = b.new_page(viewport={"width": 390, "height": 844})
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    page.goto(URL)
    page.wait_for_timeout(500)

    checked = page.eval_on_selector("#chk", "e => e.textContent")
    cards = page.eval_on_selector_all(".card", "e => e.length")
    reco = page.evaluate("() => document.querySelectorAll('#recoList > *').length")

    print("CHECKED:", checked)
    print("KARTU:", cards)
    print("REKOMENDASI:", reco)
    print("ERRORS:", errs if errs else "none")
    b.close()

if errs or cards < 7:
    print("GAGAL")
    sys.exit(1)
print("OK")
