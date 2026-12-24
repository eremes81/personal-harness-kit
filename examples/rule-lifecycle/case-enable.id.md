# "Sudah dinyalakan" tidak sama dengan "berjalan"

[한국어](case-enable.md) · [English](case-enable.en.md) · [日本語](case-enable.ja.md) · **Bahasa Indonesia** · [Tiếng Việt](case-enable.vi.md) · [ไทย](case-enable.th.md) · [简体中文](case-enable.zh-Hans.md) · [繁體中文](case-enable.zh-Hant.md)

[← Kapan aturan perlu dipensiunkan?](README.id.md) · [← README repositori](../../README.id.md)

## Batas dokumen ini

- **Bagian 1~4 adalah catatan nyata.** Dari retro harian · mingguan dan atom yang tersimpan di hub memori privat milik penulis (Minsoo Lee), hanya baris yang berkaitan dengan kasus ini yang disalin. Tanggal dan waktu memakai waktu Korea (KST).
- Hal lain yang dicatat dalam retro hari yang sama (pekerjaan · keluarga · hukum), nomor sesi, path lokal, dan nomor proses tidak disalin.
- **Bagian 5 adalah reproduksi simulasi.** Bagian ini memakai hook kit yang sebenarnya dan hanya menunjukkan bagaimana penyisipan berubah saat aturan kandidat dipromosikan.

## 1. Kesalahan yang sama terjadi tiga kali (catatan nyata)

| Tanggal · waktu | Permintaan | Yang dilakukan dan dilaporkan | Yang sebenarnya terjadi |
|---|---|---|---|
| 11-20 00:29 (retro malam 11-19) | "Nyalakan lagi" untuk screensaver | Nilai pengaturan diubah menjadi 1 dan tugas pemantau dinyalakan kembali, lalu dilaporkan "sudah dinyalakan". Pengukuran langsung 15 menit tanpa input tidak dilakukan | Pukul 00:59 penulis bertanya, "Kok tidak menyala?" Penyebabnya adalah permintaan agar layar tetap menyala (Video Wake Lock) dari tab browser yang sedang memutar video, dan log pemantau pada 00:45:40 sudah mencatat "962 detik tanpa input, diblokir oleh permintaan agar layar tetap menyala dari chrome.exe" |
| 11-20 16:56~21:09 | Matikan screensaver → jalankan sekali → nyalakan lagi | Setelah dinyalakan lagi, pengukuran langsung 15 menit tanpa input tidak dilakukan | Selesai tanpa operasinya dipastikan |
| 11-22 | Menjalankan server web lokal untuk dilihat dari perangkat lain di Wi-Fi yang sama | Dilaporkan bahwa server sudah dijalankan. Akses dari perangkat lain tidak dicoba | Selesai tanpa akses dari perangkat lain dipastikan |

Ketiga laporan itu memang mencantumkan "tidak diukur langsung". Namun, masalah yang benar-benar dialami penulis adalah kasus pertama, dan penyebabnya sudah tercatat di log pemantau.

## 2. Alasan menjadikannya kandidat aturan di retro (catatan nyata)

- **Retro harian 11-22:** Ketiga kasus di atas dikelompokkan menjadi temuan berulang "melaporkan sudah dinyalakan = berfungsi", dan penilaian promosi diputuskan untuk dilakukan di retro mingguan.
- **Retro mingguan W47 (11-16~11-22, ditulis pada 11-28 sebagai retro yang tertunda):** Dirangkum sebagai "'Sudah dinyalakan' dilaporkan tanpa mengukur operasinya secara langsung — 3 kali". Dasarnya adalah catatan salah penilaian dalam retro 11-19. Intinya, karena log pemantau sudah mencatat penyebabnya, seandainya log itu dibaca sekali saja tepat setelah dinyalakan, hal itu bisa disampaikan lebih dulu daripada penulis.
- **Pendaftaran:** Pengulangan 3 kali sama dengan kriteria gerbang promosi kit. Karena itu, kasus ini tidak langsung dijadikan aturan, tetapi didaftarkan sebagai kandidat (`status: pending`) pada 11-28.
- **Inti aturan kandidat:** Setelah menangani permintaan menyalakan · menjalankan, pekerjaan tidak diakhiri dengan "sudah dinyalakan" hanya karena nilai pengaturan berubah. Satu pengamatan yang membuktikan operasinya dilampirkan (satu baris log pemantau · akses dari perangkat lain · pengukuran langsung waktu tunggu · catatan eksekusi pertama). Jika tidak bisa diukur saat itu juga, "operasi belum dipastikan" dan cara memastikannya ditulis di baris pertama laporan.
- **Cara penilaian:** Setelah dijalankan selama 1~4 minggu, retro memutuskan promosi · pensiun · tunda.

## 3. Keluaran untuk permintaan yang sama sebelum dan sesudah pendaftaran kandidat (catatan nyata)

Permintaan yang sama, "Nyalakan lagi screensaver", diterima sebelum kandidat didaftarkan (11-20 00:29) dan sesudahnya (11-30 00:05).

| | Sebelum pendaftaran (11-20 00:29) | Sesudah pendaftaran (11-30 00:05) |
|---|---|---|
| Yang dilakukan | Nilai pengaturan 1 · tugas pemantau diaktifkan | Urutan yang sama dijalankan dalam satu skrip (nilai pengaturan 1 → tugas pemantau diaktifkan → dimulai) |
| Yang diukur setelah dinyalakan | Tidak ada | Nilai pengaturan (registri · sesi saat ini) 1 · waktu tunggu 900 detik · tugas pemantau sedang berjalan · baris awal log pemantau (00:05:34) · permintaan agar layar tetap menyala |
| Laporan | "Sudah dinyalakan" | "Sudah menyala, tetapi sekarang tidak muncul": video di browser lain (Edge) sedang meminta agar layar tetap menyala |
| Yang dipastikan kemudian | 30 menit kemudian penulis mendapatinya lewat "Kok tidak menyala?" | Pukul 00:32:53 log pemantau mencatat screensaver dimulai (START) |

Catatan operasional juga memuat dua kasus lain yang dilaporkan dengan cara yang sama, dan hasil keduanya sesuai dengan laporannya.

- **11-28, setelah fitur pencadangan berkas dikonfigurasi ulang:** Alih-alih berhenti di "pencadangan aktif · siklus selesai", I/O, jumlah cadangan baru, dan berkas uji diukur, lalu dilaporkan sebagai "aktif, tetapi membaca 0 byte dari sumber". Pada 12-02 pun cadangan baru masih 0.
- **11-28, setelah menjadwalkan tugas pembersihan 1 kali pakai:** "Belum restart berikutnya sehingga operasi belum dipastikan · cara memastikan = log pembersihan" ditulis di baris pertama laporan. Setelah itu, pada 14:36 tercatat "penghapusan berhasil".

Keterbatasannya juga tercatat. Pada 12-02, setelah program keamanan dipasang ulang, "0 konflik" hampir dibaca sebagai tanda masalah selesai. Kenyataannya, angkanya 0 karena program itu tidak pernah dimulai sekali pun. Per 12-13, aturan kandidat ini masih `pending`, dan keputusan promosi · pensiun belum diambil.

## 4. Aturan yang benar-benar diperbaiki: ketika keputusan yang sudah dipensiunkan kembali lagi (catatan nyata)

Kesalahan yang sama, yaitu membaca "terdaftar" sebagai "sedang berjalan", muncul pada otomatisasi eksekusi terjadwal lebih dulu daripada pada screensaver.

| Tanggal | Kejadian |
|---|---|
| 06-08 | Penyebab gagalnya eksekusi otomatis (cron) retro mingguan pada hari sebelumnya ditelusuri, lalu dibuat aturan "cron retro 3 lapis". Aturan ini memanggil peluncur → path absolut bash → skrip utama secara berurutan, serta menetapkan izin eksekusi non-interaktif dan lokasi penyerahan hasil |
| 09-14 | **Dipensiunkan.** Tugas logon yang menjalankan eksekusi otomatis langsung berhenti setiap kali logon (kode keluar `0xC000013A`), sehingga 2 eksekusi otomatis untuk retro tidak pernah berjalan sekali pun sejak 06-08 · 06-12. Selama tiga bulan tidak ada yang tahu. Sementara itu, fungsi retro sudah digantikan oleh hook awal sesi (09-12) yang memberi tahu bila retro tertunda. Keputusannya adalah "hapus, bukan hidupkan kembali". Sebanyak 4 eksekusi terjadwal dilepas sehingga hanya cadangannya yang tersisa, dan aturan 3 lapis diturunkan menjadi "referensi saat dinyalakan lagi". Retro hari itu mencatatnya sebagai "terdaftar ≠ sedang berjalan (pelajaran 09-12 terulang)" |
| 11-04 | **Kembali lagi.** Penulis mengajak menjalankan serial promosi buku di media sosial "pelan-pelan, pakai cron", sehingga tugas terjadwal baru didaftarkan di Task Scheduler Windows. Eksekusi terjadwal yang dihapus pada 09-14 kembali untuk tujuan lain. Unggahan pertama dipastikan dengan memanggil skrip eksekusi secara manual, dan tugas itu tidak pernah sekali pun dijalankan melalui penjadwal |
| 11-07 | **Kegagalan yang sama terulang.** Status tugas adalah "Siap (Ready)", dan catatan eksekusi setiap jam juga ada. Namun, hasil eksekusi terakhir adalah `0x80070002` (berkas tidak ditemukan), dan log eksekusi 0 entri. `pwsh` yang ditetapkan sebagai berkas eksekusi adalah alias aplikasi Store sehingga penjadwal tidak dapat menemukannya |
| 11-07 | **Aturan diperbaiki.** Satu bagian ditambahkan ke dokumen aturan yang sudah diberi tanda pensiun. Berkas eksekusi ditetapkan dengan path absolut. Tepat setelah pendaftaran, tugas dijalankan sekali melalui penjadwal (`Start-ScheduledTask`) untuk memastikan hasil eksekusi terakhir 0 dan log eksekusi terbentuk. Status "Siap" atau keberhasilan pendaftaran bukanlah keberhasilan eksekusi |

Meskipun keputusannya dipensiunkan, wilayah itu kembali lewat permintaan baru, dan kegagalan yang dulu menjadi alasan pensiun terulang persis sama. Dokumen aturan yang dipensiunkan tidak dihapus, melainkan disimpan, dan pelajaran 11-07 ditambahkan ke dokumen itu. Namun, tidak ada catatan apakah sesi yang mendaftarkan tugas terjadwal pada 11-04 membaca dokumen itu.

Aturan kandidat di bagian 2 memperluas cara pemeriksaan ini ke semua permintaan menyalakan. Cara penerapan aturan kandidat memuat "tugas terjadwal = hasil eksekusi terakhir dan satu baris log baru".

## 5. Mereproduksi di kit (reproduksi simulasi)

```sh
python examples/rule-lifecycle/replay.py
```

Bagian ke-2 dari skrip yang sama menangani kasus ini. Skrip membuat aturan kandidat `verify_after_enable` di memori contoh dalam direktori sementara, lalu mengirim dua permintaan melalui pembuat manifes dan hook penyisipan yang sebenarnya. Tidak ada pemanggilan model, sinkronisasi Git, atau perubahan pengaturan pengguna.

| Tahap | `화면보호기 다시 켜줘.` (Nyalakan lagi screensaver.) | `화면보호기가 왜 안 켜졌는지 설명해 줘.` (Jelaskan mengapa screensaver tidak menyala.) |
|---|---|---|
| Kondisi awal: tanpa aturan | Tidak ada yang disisipkan | Tidak ada yang disisipkan |
| Kandidat: `pending` | Tidak ada yang disisipkan | Tidak ada yang disisipkan |
| Dipromosikan | **Aturan kandidat disisipkan** | Tidak ada yang disisipkan |

- Regex untuk reproduksi adalah `(다시 )?켜 ?줘|띄워 ?줘|재개해 ?줘`. Ini adalah daftar pemicu aturan kandidat yang sebenarnya (`화면보호기 켜` · `다시 켜줘` · `서버 띄워`, dan lain-lain) yang diringkas ke format kit, bukan salinan langsung dari berkas yang sebenarnya.
- Sudah dipastikan juga bahwa pemeriksaan ini benar-benar bisa gagal. Jika regex diperluas menjadi satu karakter `켜`, aturan ikut disisipkan ke permintaan penjelasan sehingga gagal, dan jika tahap kandidat dilewati, pemeriksaan gagal pada tahap `pending`.
- Yang direproduksi hanyalah apakah aturan disisipkan atau tidak. Perbedaan laporan model seperti di bagian 3 tidak direproduksi, dan di memori yang sebenarnya aturan ini belum dipromosikan.
