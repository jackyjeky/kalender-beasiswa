# Kalender beasiswa

Kalender pendaftaran beasiswa untuk mahasiswa Teknik Informatika UB (semester 3), disaring berdasarkan yang benar-benar bisa ia daftar.

Satu file HTML, tanpa dependensi. Buka `index.html` di browser mana pun.

**Versi online:** https://jackyjeky.github.io/kalender-beasiswa/

## Cara membaca

Bagian **"Mulai dari sini"** mengurutkan program berdasarkan bisa-tidaknya didaftar sekarang:

1. Belum ada penghalang — bisa dikerjakan hari ini
2. Tertahan skor bahasa Inggris (IISMA)
3. Sudah dilewati / dicoret (UGRAD)

Di dalam satu tingkat, urutannya dari tenggat terdekat. Setiap kartu punya tautan resmi dan catatan tingkat usahanya.

## Pemantauan dua lapis

| Lapis | Jalan di | Kapan | Tugas |
|---|---|---|---|
| `watch.py` + GitHub Actions | server GitHub | Senin & Kamis 19.00 WIB | membaca 7 halaman resmi, 1 agregator, dan 4 pencarian berita; membuka issue kalau ada yang berubah |
| `PROTOCOL.md` + OpenCode | laptop | Senin 19.00 WIB | memverifikasi tanggal, menyaring kandidat baru, dan mengedit `index.html` |

Lapis pertama tetap berjalan walau laptop mati dan OpenCode tertutup. Hasilnya masuk ke tab **Issues** repo ini, yang otomatis memicu notifikasi email/aplikasi GitHub. Isinya penanda, bukan penilaian: "halaman ini berubah", "ada berita baru yang menyebut beasiswa". Tanggal resmi tetap hanya dimasukkan lewat lapis kedua.

Menjalankan manual:

```bash
python watch.py      # keluar 0 = tidak ada perubahan, 10 = ada perubahan (sudah menulis watch/laporan.md)
```

Simulasi jadwal tanpa menunggu: tab **Actions** → *Pantau beasiswa* → **Run workflow**.

## Catatan

- Tanggal yang bertanda "perkiraan" berarti panitia belum menerbitkan jadwal resmi; angkanya diambil dari siklus tahun sebelumnya.
- Data terakhir diperiksa 7 Desember 2026 dan perlu diperbarui tiap kali ada pengumuman baru.
- Snapshot (`watch/snapshot.json`) disimpan di repo supaya pemeriksaan berikutnya bisa membandingkan. Jangan dihapus — kalau hilang, satu putaran berikutnya hanya jadi baseline baru.
