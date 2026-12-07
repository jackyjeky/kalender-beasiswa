# Protokol pemeriksaan beasiswa

Dijalankan otomatis tiap **Senin 19.00 WIB**. Dua pekerjaan: **memverifikasi** yang sudah ada, dan **mencari program baru** yang belum masuk daftar.

Lapis pertama berjalan tanpa laptop: `.github/workflows/watch.yml` + `watch.py` memeriksa sumber tiap **Senin & Kamis 19.00 WIB** dan membuka issue kalau ada halaman berubah atau nama program baru di berita. Sebelum mulai, baca issue terbaru — daftar berita di sana sudah tersaring kasar dan bisa menghemat beberapa pencarian.

Yang perlu diketahui tentang lapis pertama:

- Berita didedupe **per nama program**, bukan per artikel, dan disimpan permanen di `watch/snapshot.json`. Artinya satu program hanya muncul sekali seumur repo. Kalau program yang sama terbit di enam portal, issue tetap satu baris.
- Kegagalan membaca halaman **tidak** memicu notifikasi (server GitHub sering diblokir Cloudflare). Yang memicu justru kebalikannya: sumber yang tadinya gagal lalu pulih.
- Sumber yang biasanya buta dari server GitHub: Astra1st, Agregator Pameran Kampus, IISMA, Kemahasiswaan UB. Untuk keempatnya, pemeriksaan dari browser (lapis kedua) tetap wajib.


## Aturan yang tidak boleh dilanggar

1. **Jangan mengarang tanggal.** Tanggal hanya masuk kalau tertulis di sumber resmi penyelenggara atau pengumuman kampus.
2. **Berita bukan sumber.** Portal berita hanya petunjuk. Kalau tanggal cuma ada di berita, tandai `confidence: 'perlu-cek'` dan sebutkan di `note`.
3. **Jangan hapus entri.** Program yang sudah tutup: ubah `note` dan `deadlineLabel`, jangan hapus barisnya.
4. **Jangan sentuh apa pun di luar `DATA` dan `CHECKED`.** Tata letak, CSS, dan teks halaman bukan urusan rutinitas ini.
5. **Filter tetap sama:** semester 3 Teknik Informatika UB, IPK 3,93, tanpa skema berbasis kebutuhan (SKTM/KIP), tanpa syarat kampanye media sosial. IISMA target utama; UGRAD sudah dicoret, jangan diperiksa.

## Berkas

- `index.html` — kalender, data di array `DATA` (urutan array tidak penting; tampilan diurutkan sendiri).
- `CHECKED` — satu baris di atas `DATA`, format `7 Desember 2026`.
- Repo `jackyjeky/kalender-beasiswa`, branch `main`, GitHub Pages otomatis.

Jangan commit `watch/snapshot.json` dari laptop — berkas itu milik workflow dan akan ditulis ulang tiap pemeriksaan. Kalau `watch.py` dijalankan lokal untuk menguji, jalankan `git checkout -- watch/snapshot.json` sebelum commit.

## Fase 1 — verifikasi 7 program yang sudah ada

| id | Program | Sumber utama |
|---|---|---|
| `iisma` | IISMA 2027 | https://iisma.kemdikbud.go.id |
| `astra` | Astra1st 2027 | https://career.astra.co.id |
| `ppa` | Beasiswa PPA UB | https://kemahasiswaan.ub.ac.id |
| `kse` | Beasiswa KSE 2027–2028 | https://kse.or.id/beasiswa/ dan https://beasiswa.or.id |
| `bi` | GenBI 2027 | https://generasibaruindonesia.com/beasiswa dan https://kemahasiswaan.ub.ac.id |
| `djarum` | Djarum Beasiswa Plus 2027/2028 | https://www.djarumbeasiswaplus.org |
| `bu` | Beasiswa Unggulan 2027 | https://beasiswaunggulan.kemendikdasmen.go.id |

Bandingkan dengan `DATA`, perbarui field yang berubah.

Kalau sebuah sumber tidak bisa dibuka, jangan hapus entrinya — tulis keadaannya di `note` dan cari sumber pengganti (halaman international office kampus, pengumuman resmi lain). Contoh yang sedang terjadi: domain `iisma.kemdikbud.go.id` tidak menjawab sejak 7 Desember 2026.

## Fase 2 — cari program baru

Tujuannya menemukan beasiswa yang belum ada di daftar, bukan menambah daftar panjang. Lakukan minimal 5 pencarian web tiap minggu, variasikan:

- `beasiswa 2027 dibuka pendaftaran mahasiswa semester 3`
- `beasiswa 2027 untuk mahasiswa teknik informatika`
- `beasiswa S1 2027 tanpa syarat IELTS`
- `pendaftaran beasiswa <bulan berjalan> 2026`
- `beasiswa fully funded S1 Indonesia 2027`
- `pengumuman beasiswa kemahasiswaan UB <bulan berjalan>`
- situs agregator: `kampus.codira.id/beasiswa`, `scholarsofficial.com`

Saring dengan pertanyaan ini. Semua harus "ya" kecuali nomor 4:

1. Untuk mahasiswa aktif S1, semester 2–6 (atau tanpa batas semester)?
2. Bukan berbasis kebutuhan ekonomi (SKTM/KIP)?
3. Tidak menuntut follow, komentar, tag teman, atau sebar poster?
4. Kalau butuh skor bahasa Inggris: boleh, tapi isi `english` dengan `itp`/`ibt`/`det` — jangan dibuang.
5. Tenggatnya belum lewat dan pendaftarannya daring?
6. Ada tautan resmi penyelenggara atau pengumuman kampus?

Kalau sudah ada program dengan nama/penyelenggara yang sama, **perbarui entri lama**, jangan bikin duplikat.

Batas: **maksimal 2 entri baru per minggu.** Kandidat lain cukup disebut di laporan, tanpa diubah.

### Bentuk entri baru

Tambahkan di akhir array `DATA`, tiru bentuk entri lain:

```js
  {
    id: 'slug-pendek',
    name: 'Nama Program 2027',
    org: 'Penyelenggara · kanal',
    cat: 'nasional',            // 'nasional' | 'kampus' | 'exchange'
    deadline: '2027-03-14',     // atau null
    from: null, to: null,       // dipakai kalau deadline null
    deadlineLabel: '14 Mar 2027',
    confidence: 'pasti',        // 'pasti' | 'perlu-cek' | 'perkiraan'
    benefit: 'Apa yang didapat, singkat',
    effort: 2,                  // 1 ringan – 5 berat
    english: 'none',            // 'none' | 'itp' | 'ibt' | 'det'
    fit: 'Kenapa ini cocok untuk Dzaky, satu kalimat.',
    req: ['Syarat 1', 'Syarat 2'],
    note: 'Apa yang perlu dicek sendiri.',
    link: 'https://halaman-pendaftaran',
    info: 'https://halaman-resmi',
    added: '2026-12-08'         // tanggal ditemukan, memunculkan label "baru" 14 hari
  },
```

## Fase 3 — tanggal dan rilis

1. Ganti `const CHECKED = '...'` dengan tanggal hari ini dalam bahasa Indonesia (`8 Desember 2026`).
2. `python check.py` (kalau Playwright + Edge ada). Kalau tidak, lewati dan sebutkan.
3. `git add -A && git commit -m "mingguan: <ringkas>" && git push`.
4. Tunggu ±40 detik, buka https://jackyjeky.github.io/kalender-beasiswa/ dan pastikan halaman tampil serta memuat tanggal `CHECKED` baru.
5. Gagal verifikasi: `git revert --no-edit HEAD && git push`, lalu laporkan.

## Format laporan

Maksimal 8 baris:

1. Status: `ada perubahan` / `tidak ada perubahan`.
2. **Baru:** program yang ditambahkan + tenggatnya. Kalau tidak ada, tulis `tidak ada`.
3. Perubahan pada program lama, satu baris per program.
4. Tenggat terdekat yang bisa didaftar sekarang + sisa hari.
5. Kandidat yang tidak dimasukkan (kalau ada) + alasannya dalam 5 kata.
6. Tautan kalender.
