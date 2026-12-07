"""Pengawas beasiswa — jalan di GitHub Actions, tanpa laptop dan tanpa OpenCode.

Tugasnya sempit dan sengaja bodoh: ambil halaman sumber dan hasil pencarian,
simpan sidik jarinya, lalu bandingkan dengan pemeriksaan sebelumnya. Kalau ada
tanggal baru, program baru, atau nama program baru di berita, keluar dengan
kode 10 supaya workflow membuka issue (yang memicu notifikasi).

Tidak menilai kelayakan dan tidak mengedit kalender. Itu tugas lapisan kedua
(PROTOCOL.md). Di sini yang dijaga cuma satu: jangan sampai ada perubahan yang
lewat tanpa jejak.

Penting: berita didedupe per NAMA PROGRAM, bukan per artikel. Sebelumnya enam
portal menulis "Beasiswa Garuda 2027 dibuka" akan jadi enam baris; sekarang
jadi satu, dan hanya sekali seumur repo.

Jalankan: python watch.py
"""

import hashlib
import html as htmlmod
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / "watch" / "snapshot.json"
REPORT = ROOT / "watch" / "laporan.md"

UA = ("Mozilla/5.0 (compatible; kalender-beasiswa-watch/2.0; "
      "+https://github.com/jackyjeky/kalender-beasiswa)")

MONTHS_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
             "Agustus", "September", "Oktober", "November", "Desember"]

# Pencarian berita: mesin "sisir web"-nya. RSS publik, tanpa API key.
NEWS_QUERIES = [
    ("news-buka", "beasiswa 2027 dibuka pendaftaran when:7d"),
    ("news-s1", "beasiswa S1 2027 pendaftaran mahasiswa when:7d"),
    ("news-sem3", "beasiswa semester 3 2027 dibuka when:7d"),
    ("news-bulan", None),  # otomatis: "pendaftaran beasiswa <bulan> <tahun> when:7d"
]

SOURCES = [
    # kind=page: satu halaman program; dibaca tanggal + sidik jari teksnya.
    {"id": "iisma", "kind": "page", "url": "https://iisma.kemdikbud.go.id", "label": "IISMA"},
    {"id": "astra", "kind": "page", "url": "https://career.astra.co.id", "label": "Astra1st"},
    {"id": "ub", "kind": "page", "url": "https://kemahasiswaan.ub.ac.id", "label": "Kemahasiswaan UB"},
    {"id": "kse", "kind": "page", "url": "https://kse.or.id/beasiswa/", "label": "KSE"},
    {"id": "genbi", "kind": "page", "url": "https://generasibaruindonesia.com/beasiswa", "label": "GenBI"},
    {"id": "djarum", "kind": "page", "url": "https://www.djarumbeasiswaplus.org", "label": "Djarum Beasiswa Plus"},
    {"id": "bu", "kind": "page", "url": "https://beasiswaunggulan.kemendikdasmen.go.id", "label": "Beasiswa Unggulan"},
    # kind=listing: satu halaman berisi banyak program.
    {"id": "codira", "kind": "listing", "url": "https://kampus.codira.id/beasiswa",
     "label": "Agregator Pameran Kampus"},
]

DATE_RE = re.compile(r"\b\d{1,2}\s*(?:%s)\s*20\d\d\b" % "|".join(MONTHS_ID), re.I)
ISO_RE = re.compile(r"\b20\d\d-\d\d-\d\d\b")

NEWS_OK = re.compile(r"beasiswa|scholarship", re.I)
NEWS_NO = re.compile(
    r"\bS2\b|\bS3\b|pascasarjana|postgraduate|\bSMA\b|\bSMK\b|sekolah menengah|"
    r"beasiswa guru|beasiswa dosen|20(1\d|2[0-5])\b", re.I)
NEWS_VERB = re.compile(
    r"dibuka|dibuka kembali|membuka|pendaftaran|daftar|seleksi|resmi|batch|gelombang", re.I)
FP_CAP = 3000

# Kata yang tidak pernah jadi nama program.
STOP = set("""
beasiswa scholarship pendaftaran pendaftar dibuka dibuka membuka buka resmi kembali
ini itu simak cara syarat ketentuan jadwal info informasi segera telah sudah akan
untuk bagi dari dan di ke pada yang adalah sebagai hingga sampai mulai tanggal
tahun gratis penuh kuliah program mahasiswa mahasiswi pelajar siswa sarjana
s1 s2 s3 d3 d4 kampus universitas beasiswanya tersebut berikut ini pula
hasil pengumuman cek wawancara tahap berikutnya lagi bisa sudah diumumkan
seleksi administrasi pengumuman lanjut lanjutan kuota pendaftarannya
""".split())
MONTH_SET = {m.lower() for m in MONTHS_ID}

KNOWN = [
    ("IISMA", ["iisma"]),
    ("Astra1st", ["astra1st", "astra 1st"]),
    ("KSE", ["kse", "karya salemba"]),
    ("GenBI", ["genbi", "generasi baru indonesia"]),
    ("Djarum", ["djarum"]),
    ("Beasiswa Unggulan", ["beasiswa unggulan", "unggulan kemdikbud"]),
    ("PPA UB", ["ppa ub", "prestasi akademik"]),
]


def fetch(url, tries=3):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    })
    last = None
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                charset = r.headers.get_content_charset() or "utf-8"
                return r.status, raw.decode(charset, "replace")
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 503) and attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise
    raise last


def visible_text(html):
    html = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.I)
    html = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.I)
    html = re.sub(r"<noscript[\s\S]*?</noscript>", " ", html, flags=re.I)
    html = re.sub(r"<!--[\s\S]*?-->", " ", html)
    text = htmlmod.unescape(re.sub(r"<[^>]+>", " ", html))
    return re.sub(r"\s+", " ", text).strip()


def dates_in(text):
    found = set(m.group(0).replace("\xa0", " ").strip() for m in DATE_RE.finditer(text))
    found |= set(ISO_RE.findall(text))
    return sorted(" ".join(x.split()) for x in found)


def listing_items(html):
    items = {}
    for m in re.finditer(
        r'href="https?://kampus\.codira\.id/(beasiswa-[a-z0-9-]+)"[^>]*>\s*<b>(.*?)</b>',
        html, re.I | re.S):
        slug, title = m.group(1), visible_text(m.group(2))
        if title:
            items[slug] = title
    return dict(sorted(items.items()))


def norm_title(title):
    t = re.sub(r"\s+[-–|]\s+[^-–|]{2,45}$", "", title)      # buang " - detikcom"
    t = re.sub(r"[^a-z0-9 ]+", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def fingerprint(title):
    """Nama program, diperkirakan dari kata di sekitar 'beasiswa'/'scholarship'."""
    words = norm_title(title).split()
    if not words:
        return None
    idx = None
    for i, w in enumerate(words):
        if w in ("beasiswa", "scholarship", "beasiswanya"):
            idx = i
            break

    def keep(seq):
        out = []
        for w in seq:
            if w in STOP or w in MONTH_SET or re.fullmatch(r"20\d\d|\d+", w):
                continue
            out.append(w)
        return out

    if idx is not None:
        after = keep(words[idx + 1: idx + 6])
        if after:
            return " ".join(after[:2])[:40]
        before = keep(list(reversed(words[max(0, idx - 4): idx])))
        if before:
            return " ".join(list(reversed(before))[:2])[:40]
    sig = keep(words)
    return " ".join(sig[:3])[:40] if sig else None


def news_candidates(xml):
    """fp -> (judul, tautan) untuk satu hasil pencarian."""
    found = {}
    for block in re.findall(r"<item[\s>][\s\S]*?</item>", xml, re.I):
        tm = re.search(r"<title>(?:<!\[CDATA\[)?([\s\S]*?)(?:\]\]>)?</title>", block, re.I)
        lm = re.search(r"<link>([\s\S]*?)</link>", block, re.I)
        if not tm:
            continue
        title = htmlmod.unescape(visible_text(tm.group(1))).strip()
        if not title or not NEWS_OK.search(title) or NEWS_NO.search(title):
            continue
        if not NEWS_VERB.search(title):
            continue
        fp = fingerprint(title)
        if not fp or len(fp) < 3:
            continue
        link = htmlmod.unescape((lm.group(1) if lm else "").strip())
        if fp not in found or len(title) > len(found[fp][0]):
            found[fp] = (title[:150], link[:400])
    return found


def news_sources():
    today = date.today()
    out = []
    for sid, q in NEWS_QUERIES:
        if q is None:
            q = f"pendaftaran beasiswa {MONTHS_ID[today.month - 1]} {today.year} when:7d"
        url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
               + "&hl=id&gl=ID&ceid=ID:id")
        out.append({"id": sid, "kind": "news", "url": url, "label": f"Berita: {q}"})
    return out


def fetch_via_reader(url):
    """Cadangan kalau server menolak bot: pembaca pihak ketiga yang merender halaman.

    Hanya untuk halaman publik. Kalau hasilnya masih halaman CAPTCHA, dianggap gagal.
    """
    status, body = fetch("https://r.jina.ai/" + url)
    if "Just a moment" in body[:400] or "CAPTCHA" in body[:400] or len(body) < 300:
        raise OSError("diblokir Cloudflare")
    return status, body


def read_source(src):
    try:
        status, body = fetch(src["url"])
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        if src["kind"] != "page":
            raise
        status, body = fetch_via_reader(src["url"])

    if src["kind"] == "news":
        found = news_candidates(body)
        return {"status": status, "fps": sorted(found), "found": found}

    rec = {"status": status}
    text = visible_text(body)
    rec["hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    rec["dates"] = dates_in(text)
    rec["chars"] = len(text)
    if src["kind"] == "listing":
        rec["items"] = listing_items(body)
    return rec


def load_snapshot():
    try:
        return json.loads(SNAP.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {"sources": {}}


def known_tag(title):
    low = title.lower()
    for name, keys in KNOWN:
        if any(k in low for k in keys):
            return name
    return None


def diff(src, old, new):
    label, url = src["label"], src["url"]
    events = []

    if new.get("error"):
        if old and not old.get("error"):
            events.append(("gagal", f"**{label}** tidak bisa dibaca: {new['error']} ({url})"))
        return events

    if old is None:
        n = len(new.get("fps", [])) if src["kind"] == "news" else new.get("chars")
        return [("baseline", f"**{label}** mulai dipantau ({n} satuan).")]

    if old.get("error"):
        return [("pulih", f"**{label}** bisa dibaca lagi setelah gagal. ({url})")]

    if src["kind"] == "news":
        seen = set(old.get("fps", []))
        for fp, (title, link) in new["found"].items():
            if fp in seen:
                continue
            tag = known_tag(title)
            mark = f"`{tag}` " if tag else ""
            events.append(("kandidat", f"{mark}**{fp}** — [{title}]({link})"))
        return events

    if src["kind"] == "listing":
        old_items, new_items = old.get("items", {}), new.get("items", {})
        for k, title in new_items.items():
            if k not in old_items:
                events.append(("baru", f"**{title}** — masuk daftar agregator. https://kampus.codira.id/{k}"))
        for k, title in old_items.items():
            if k not in new_items:
                events.append(("hilang", f"**{title}** — tidak ada lagi di daftar agregator."))

    added = [d for d in new.get("dates", []) if d not in old.get("dates", [])]
    removed = [d for d in old.get("dates", []) if d not in new.get("dates", [])]
    if added:
        events.append(("tanggal", f"**{label}** — tanggal baru: {', '.join(added)} ({url})"))
    if removed:
        events.append(("tanggal", f"**{label}** — tanggal hilang: {', '.join(removed)} ({url})"))

    if new.get("hash") != old.get("hash") and not added and not removed:
        events.append(("ubah", f"**{label}** — isi halaman berubah, tanggal tidak ({url})"))

    return events


def main():
    old = load_snapshot()
    old_sources = old.get("sources", {})
    sources = SOURCES + news_sources()

    new = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": {}}
    events = []

    for src in sources:
        try:
            rec = read_source(src)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as e:
            code = getattr(e, "code", None)
            rec = {"error": f"HTTP {code}" if code else type(e).__name__}

        prev = old_sources.get(src["id"])
        if src["kind"] == "news":
            if rec.get("error"):
                new["sources"][src["id"]] = rec
                events += diff(src, prev, rec)
                continue
            merged = list((prev or {}).get("fps", []))
            known = set(merged)
            fresh = {}
            for fp in rec["fps"]:
                if fp not in known:
                    merged.append(fp)
                    known.add(fp)
                    fresh[fp] = rec["found"][fp]
            new["sources"][src["id"]] = {"status": rec.get("status"), "fps": merged[-FP_CAP:]}
            events += diff(src, prev, {"status": rec.get("status"), "fps": rec["fps"], "found": fresh})
            continue

        new["sources"][src["id"]] = rec
        events += diff(src, prev, rec)

    SNAP.parent.mkdir(parents=True, exist_ok=True)
    SNAP.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")

    hard = [e for e in events if e[0] in ("baru", "hilang", "tanggal", "ubah", "pulih")]
    cand = [msg for k, msg in events if k == "kandidat"]
    fails = [msg for k, msg in events if k == "gagal"]
    dead = [s["label"] for s in sources
            if new["sources"].get(s["id"], {}).get("error")]

    labels = {"baru": "Program baru di agregator", "hilang": "Program hilang dari agregator",
              "tanggal": "Tanggal berubah", "ubah": "Halaman berubah (tanggal sama)",
              "pulih": "Sumber pulih", "gagal": "Sumber tidak terbaca (bukan berarti tutup)"}

    today = datetime.now()
    lines = [f"Pemeriksaan otomatis {today.day} {MONTHS_ID[today.month - 1]} {today.year}.", ""]

    if not hard and not cand:
        lines += ["Tidak ada perubahan dan tidak ada nama program baru di berita.", ""]
    for kind in ["baru", "hilang", "tanggal", "ubah", "pulih", "gagal"]:
        group = [msg for k, msg in events if k == kind]
        if group:
            lines += [f"## {labels[kind]}", ""] + [f"- {m}" for m in group] + [""]

    if cand:
        lines += ["## Nama program baru di berita", "",
                  "Belum diverifikasi, dan berita bukan sumber resmi. Buka dulu tautannya.", ""]
        lines += [f"- {m}" for m in cand[:25]] + [""]
        if len(cand) > 25:
            lines += [f"{len(cand) - 25} nama lain tidak ditampilkan.", ""]

    if dead:
        lines += [f"Tidak terbaca {len(set(dead))} dari {len(sources)} sumber: "
                  f"{', '.join(sorted(set(dead)))}. Biasanya diblokir bot; cek manual dari browser.", ""]

    if hard or cand:
        lines += ["Kalau ada yang cocok, perbarui `index.html` lalu push. Protokolnya di `PROTOCOL.md`.", ""]
    lines += ["Sumber: 7 halaman resmi, 1 agregator, 4 pencarian berita Google.",
              "Penanda, bukan penilaian."]
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print("diperiksa:", len(sources), "sumber")
    print("kejadian:", len(hard) + len(cand))
    for k, m in events:
        print(" -", k, "|", re.sub(r"\*\*|`", "", m)[:150])

    sys.exit(10 if (hard or cand) else 0)


if __name__ == "__main__":
    main()
