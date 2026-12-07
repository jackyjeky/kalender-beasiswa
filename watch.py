"""Pengawas beasiswa — jalan di GitHub Actions, tanpa laptop dan tanpa OpenCode.

Tugasnya sempit dan sengaja bodoh: ambil halaman sumber dan hasil pencarian,
simpan sidik jarinya, lalu bandingkan dengan pemeriksaan sebelumnya. Kalau ada
tanggal baru, program baru, atau artikel berita baru, keluar dengan kode 10
supaya workflow membuka issue (yang memicu notifikasi).

Tidak menilai kelayakan dan tidak mengedit kalender. Itu tugas lapisan kedua
(pemeriksaan manual/model). Di sini yang dijaga cuma satu: jangan sampai ada
perubahan yang lewat tanpa jejak.

Jalankan: python watch.py
"""

import hashlib
import html as htmlmod
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SNAP = ROOT / "watch" / "snapshot.json"
REPORT = ROOT / "watch" / "laporan.md"

UA = ("Mozilla/5.0 (compatible; kalender-beasiswa-watch/1.2; "
      "+https://github.com/jackyjeky/kalender-beasiswa)")

MONTHS_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
             "Agustus", "September", "Oktober", "November", "Desember"]

# Pencarian berita. Ini mesin "sisir web"-nya: tiap query jadi RSS, tanpa API key.
NEWS_QUERIES = [
    ("news-buka", "beasiswa 2027 dibuka pendaftaran"),
    ("news-s1", "beasiswa S1 2027 pendaftaran mahasiswa"),
    ("news-sem3", "beasiswa mahasiswa semester 3 2027"),
    ("news-bulan", None),  # diisi otomatis: "pendaftaran beasiswa <bulan> <tahun>"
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

# Saringan berita: harus soal beasiswa, bukan S2/S3/guru/sekolah, bukan siklus lama.
NEWS_OK = re.compile(r"beasiswa|scholarship", re.I)
NEWS_NO = re.compile(
    r"\bS2\b|\bS3\b|pascasarjana|postgraduate|\bSMA\b|\bSMK\b|sekolah menengah|"
    r"beasiswa guru|beasiswa dosen|mahasiswa baru|maba\b|"
    r"20(1\d|2[0-5])\b", re.I)
NEWS_CAP = 400  # jumlah maksimum item yang disimpan per query

# Nama program yang sudah ada di kalender, untuk menandai berita lama vs baru.
KNOWN = [
    ("IISMA", ["iisma"]),
    ("Astra1st", ["astra1st", "astra 1st"]),
    ("KSE", ["kse", "karya salemba"]),
    ("GenBI", ["genbi", "generasi baru indonesia", "bank indonesia"]),
    ("Djarum", ["djarum"]),
    ("Beasiswa Unggulan", ["beasiswa unggulan", "unggulan kemdikbud"]),
    ("PPA UB", ["ppa", "peningkatan prestasi akademik"]),
]


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "id-ID,id;q=0.9,en;q=0.8",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
        charset = r.headers.get_content_charset() or "utf-8"
        return r.status, raw.decode(charset, "replace")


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


def news_key(title):
    """Kunci dedupe: judul tanpa nama penerbit dan tanda baca."""
    t = re.sub(r"\s+-\s+[^-]{2,40}$", "", title)          # buang " - detikcom"
    t = re.sub(r"[^a-z0-9 ]+", " ", t.lower())
    return re.sub(r"\s+", " ", t).strip()[:120]


def news_items(xml):
    items = {}
    for block in re.findall(r"<item[\s>][\s\S]*?</item>", xml, re.I):
        tm = re.search(r"<title>(?:<!\[CDATA\[)?([\s\S]*?)(?:\]\]>)?</title>", block, re.I)
        lm = re.search(r"<link>([\s\S]*?)</link>", block, re.I)
        if not tm:
            continue
        title = htmlmod.unescape(visible_text(tm.group(1))).strip()
        if not title or not NEWS_OK.search(title) or NEWS_NO.search(title):
            continue
        link = htmlmod.unescape((lm.group(1) if lm else "").strip())
        items[news_key(title)] = {"t": title[:160], "u": link[:300]}
    return dict(list(sorted(items.items()))[:NEWS_CAP])


def news_sources():
    today = date.today()
    out = []
    for sid, q in NEWS_QUERIES:
        if q is None:
            q = f"pendaftaran beasiswa {MONTHS_ID[today.month - 1]} {today.year}"
        url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
               + "&hl=id&gl=ID&ceid=ID:id")
        out.append({"id": sid, "kind": "news", "url": url, "query": q, "label": f'Berita: "{q}"'})
    return out


def read_source(src):
    status, body = fetch(src["url"])
    rec = {"status": status}
    if src["kind"] == "news":
        rec["items"] = news_items(body)
        rec["count"] = len(rec["items"])
        rec["hash"] = hashlib.sha256(
            json.dumps(rec["items"], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
        return rec

    text = visible_text(body)
    rec["hash"] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    rec["dates"] = dates_in(text)
    rec["chars"] = len(text)
    if src["kind"] == "listing":
        rec["items"] = listing_items(body)
        rec["count"] = len(rec["items"])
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
    """Kembalikan daftar (jenis, pesan) untuk satu sumber."""
    label, url = src["label"], src["url"]
    events = []

    if new.get("error"):
        if old and not old.get("error"):
            events.append(("gagal", f"**{label}** tidak bisa dibaca lagi: {new['error']} ({url})"))
        return events

    if old is None:
        unit = new.get("count", new.get("chars"))
        return [("baseline", f"**{label}** mulai dipantau ({unit} satuan).")]

    if old.get("error"):
        return [("pulih", f"**{label}** bisa dibaca lagi setelah gagal. ({url})")]

    if src["kind"] == "news":
        for k, item in new.get("items", {}).items():
            if k not in old.get("items", {}):
                tag = known_tag(item["t"])
                mark = f"`{tag}` " if tag else ""
                events.append(("kandidat", f"{mark}[{item['t']}]({item['u']})"))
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
    sources = SOURCES + news_sources()
    new = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sources": {}}
    events = []

    for src in sources:
        try:
            rec = read_source(src)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as e:
            code = getattr(e, "code", None)
            rec = {"error": f"HTTP {code}" if code else type(e).__name__}
        new["sources"][src["id"]] = rec
        events += diff(src, old["sources"].get(src["id"]), rec)

    SNAP.parent.mkdir(parents=True, exist_ok=True)
    SNAP.write_text(json.dumps(new, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")

    real = [e for e in events if e[0] != "baseline"]
    dead = [s["label"] for s in sources if new["sources"].get(s["id"], {}).get("error")]

    # Kandidat berita bisa puluhan; buang yang judulnya dobel, batasi 25 teratas.
    cand, seen = [], set()
    for k, msg in events:
        if k != "kandidat":
            continue
        norm = news_key(re.sub(r"\*\*|`|\[|\]\([^)]*\)", "", msg).split("](")[0])
        if norm in seen:
            continue
        seen.add(norm)
        cand.append(msg)
    cand_extra = max(0, len(cand) - 25)
    cand = cand[:25]

    labels = {"baru": "Program baru di agregator", "hilang": "Program hilang dari agregator",
              "tanggal": "Tanggal berubah", "ubah": "Halaman berubah (tanggal sama)",
              "gagal": "Sumber tidak terbaca", "pulih": "Sumber pulih", "kandidat": None}

    today = datetime.now()
    bulan = MONTHS_ID[today.month - 1]
    lines = [f"Pemeriksaan otomatis {today.day} {bulan} {today.year}.", ""]

    hard = [e for e in real if e[0] in ("baru", "hilang", "tanggal", "ubah", "gagal", "pulih")]
    if not hard and not cand:
        lines += ["Tidak ada perubahan pada sumber yang terbaca, dan tidak ada berita baru.", ""]
    for kind in ["baru", "hilang", "tanggal", "ubah", "gagal", "pulih"]:
        group = [msg for k, msg in hard if k == kind]
        if group:
            lines += [f"## {labels[kind]}", ""] + [f"- {m}" for m in group] + [""]

    if cand:
        lines += ["## Berita baru yang mungkin beasiswa", "",
                  "Belum diverifikasi. Buka tautannya dulu; berita bukan sumber resmi.", ""]
        lines += [f"- {m}" for m in cand] + [""]
        if cand_extra:
            lines += [f"{cand_extra} berita lain tidak ditampilkan.", ""]

    if dead:
        lines += [f"Tidak terbaca: {', '.join(dead)}. Biasanya diblokir bot, bukan berarti programnya tutup.", ""]

    if any(k == "kandidat" for k, _ in real) or hard:
        lines += ["Kalau ada yang cocok, perbarui `index.html` lalu push. "
                  "Protokolnya di `PROTOCOL.md`.", ""]
    lines += ["Sumber: 7 halaman resmi, 1 agregator, 4 pencarian berita.",
              "Ini penanda, bukan penilaian."]
    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print("diperiksa:", len(sources), "sumber")
    print("kejadian:", len(real))
    for k, m in events:
        print(" -", k, "|", re.sub(r"\*\*", "", m)[:150])

    sys.exit(10 if real else 0)


if __name__ == "__main__":
    main()
