# Protokol pemeriksaan beasiswa

Dokumen ini dijalankan otomatis tiap **Senin 19.00 WIB**. Tujuannya bukan menambah entri sebanyak mungkin, tapi memastikan tidak ada tenggat yang lewat tanpa kamu tahu.

## Aturan yang tidak boleh dilanggar

1. **Jangan mengarang tanggal.** Tanggal hanya boleh masuk kalau tertulis di sumber resmi penyelenggara atau pengumuman kampus.
2. **Berita bukan sumber.** Portal berita hanya petunjuk awal. Kalau tanggalnya cuma ada di berita, tandai `confidence: 'perlu-cek'` dan tulis di `note` bahwa sumbernya belum resmi.
3. **Jangan hapus entri.** Kalau sebuah program sudah tutup, ubah `note` dan `deadlineLabel`; jangan hapus barisnya.
4. **Jangan sentuh apa pun di luar `DATA` dan `CHECKED`.** Tata letak, CSS, dan teks halaman bukan urusan pemeriksaan mingguan.
5. **Filter tetap sama:** semester 3 Teknik Informatika UB, tanpa skema berbasis kebutuhan (SKTM/KIP), tanpa syarat kampanye media sosial. IISMA adalah target utama; UGRAD sudah dicoret dan tidak diperiksa lagi.
6. Kalau tidak ada perubahan nyata, **jangan ubah data** — cukup perbarui `CHECKED`.

## Berkas

- `index.html` — kalender (satu file, data di array `DATA`).
- `CHECKED` — satu baris di atas `DATA`, dipakai dua tempat di halaman. Format: `7 Desember 2026`.
- Repo: `jackyjeky/kalender-beasiswa`, branch `main`, GitHub Pages otomatis.
- Versi online: https://jackyjeky.github.io/kalender-beasiswa/

## Sumber yang diperiksa

| id | Program | Sumber utama |
|---|---|---|
| `iisma` | IISMA 2027 | https://iisma.kemdikbud.go.id |
| `astra` | Astra1st 2027 | https://career.astra.co.id |
| `ppa` | Beasiswa PPA UB | https://kemahasiswaan.ub.ac.id |
| `kse` | Beasiswa KSE 2027–2028 | https://kse.or.id/beasiswa/ dan https://beasiswa.or.id |
| `bi` | GenBI 2027 | https://generasibaruindonesia.com/beasiswa dan https://kemahasiswaan.ub.ac.id |
| `djarum` | Djarum Beasiswa Plus 2027/2028 | https://www.djarumbeasiswaplus.org |
| `bu` | Beasiswa Unggulan 2027 | https://beasiswaunggulan.kemendikdasmen.go.id |

Urutan kerja: buka semua sumber, bandingkan dengan `DATA`, baru edit.

## Cara memperbarui satu entri

Field yang dipakai:

- `deadline` — tanggal pasti `YYYY-MM-DD`, atau `null` kalau belum ada.
- `from` / `to` — jendela perkiraan (`YYYY-MM-DD`) kalau `deadline` masih `null`.
- `deadlineLabel` — teks yang dibaca manusia, mis. `30 Jan 2027` atau `Perkiraan Feb–Mar 2027`.
- `confidence` — `pasti` (tertulis di sumber resmi), `perlu-cek` (sumber belum resmi), `perkiraan` (dari siklus tahun lalu).
- `note` — satu sampai dua kalimat: apa yang berubah, atau apa yang harus dicek sendiri.
- `req` — daftar syarat; perbarui kalau syarat resmi berubah.
- `effort` — 1 (sedikit birokrasi) sampai 5 (banyak).

Setelah mengubah data:

1. Ganti `const CHECKED = '...'` dengan tanggal hari ini dalam bahasa Indonesia (`7 Desember 2026`).
2. Jalankan `python check.py` bila Playwright + Edge tersedia. Kalau tidak tersedia, lewati dan sebutkan di laporan.
3. `git add -A && git commit -m "mingguan: <ringkas>" && git push`.
4. Tunggu ±40 detik, lalu buka https://jackyjeky.github.io/kalender-beasiswa/ dan pastikan halaman tampil serta memuat tanggal `CHECKED` yang baru.
5. Kalau verifikasi gagal: `git revert --no-edit HEAD && git push`, lalu laporkan kegagalannya. Jangan biarkan versi online rusak.

## Format laporan

Maksimal 6 baris, tanpa basa-basi:

1. Status: `ada perubahan` atau `tidak ada perubahan`.
2. Perubahan, satu baris per program: `IISMA — dibuka 15 Jan–5 Mar 2027` atau `Astra1st — tanggal belum berubah`.
3. Tenggat terdekat yang bisa kamu daftar sekarang + sisa hari.
4. Yang masih `perlu-cek` dan di mana harus melihatnya.
5. Tautan kalender.

Kalau ada program baru yang benar-benar cocok, tambahkan entri baru dengan bentuk yang sama, lalu sebutkan di laporan.
