# Uji

```bash
pip install -r requirements.txt
playwright install chromium     # atau pakai Edge: $env:PW_CHANNEL = "msedge"

python check.py           # cek cepat: halaman terbuka, kartu terisi, tanpa error
python tests/test_reco.py # uji blok "Mulai dari sini": urutan, coretan UGRAD, lebar 320px
```

`check.py` sengaja dibuat longgar — dipakai rutin setelah data diperbarui.
`tests/test_reco.py` lebih ketat: kalau urutan rekomendasi berubah sampai program yang sudah
dicoret naik ke atas, uji ini gagal.

Tangkapan layar masuk ke `tests/out/` dan tidak di-commit.
