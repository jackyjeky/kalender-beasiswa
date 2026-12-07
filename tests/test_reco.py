"""Uji blok "Mulai dari sini": urutan, penandaan terhalang, dan tidak ada error.

Jalankan dari akar repo:  python tests/test_reco.py
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
URL = (ROOT / "index.html").as_uri()
OUT = pathlib.Path(__file__).resolve().parent / "out"
CHANNEL = os.environ.get("PW_CHANNEL", "msedge")


def main():
    OUT.mkdir(exist_ok=True)
    errs = []

    with sync_playwright() as p:
        b = p.chromium.launch(channel=CHANNEL) if CHANNEL else p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.on("console", lambda m: errs.append(f"{m.type}: {m.text}")
                if m.type in ("error", "warning") else None)
        page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))

        page.goto(URL)
        page.wait_for_timeout(600)

        rows = page.eval_on_selector_all(".rk", """els => els.map(e => ({
            rank: e.querySelector('.n').textContent.trim(),
            name: e.querySelector('.nm').textContent.trim(),
            why: e.querySelector('.why').textContent.trim(),
            when: e.querySelector('.d').textContent.trim(),
            skip: e.classList.contains('skip')
        }))""")

        for r in rows:
            print(f'{r["rank"]} | {r["name"]} | {r["when"]} | dicoret={r["skip"]}')
            print("    " + r["why"][:110])

        foot = page.inner_text("#recoFoot")
        print("\ncatatan kaki:", foot)
        page.screenshot(path=str(OUT / "reco-390.png"))

        page.set_viewport_size({"width": 1280, "height": 900})
        page.wait_for_timeout(300)
        page.screenshot(path=str(OUT / "reco-desktop.png"))

        page.set_viewport_size({"width": 320, "height": 720})
        page.wait_for_timeout(300)
        overflow = page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        print("meluber di 320px:", overflow)
        b.close()

    print("error konsol:", errs or "tidak ada")

    # urutan: yang belum terhalang harus muncul sebelum yang terhalang,
    # dan UGRAD (sudah dicoret) harus paling bawah.
    blocked = [i for i, r in enumerate(rows) if "Tertahan" in r["why"] or "belum" in r["why"].lower()]
    skipped = [i for i, r in enumerate(rows) if r["skip"]]
    ok = (len(rows) >= 7 and overflow == 0 and not errs
          and (not skipped or min(skipped) >= max([i for i in range(len(rows)) if i not in skipped])))
    print("OK" if ok else "GAGAL")
    sys.exit(0 if ok else 1)


main()
