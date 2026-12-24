# Kapan aturan perlu dipensiunkan?

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · **Bahasa Indonesia** · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

[← README repositori](../../README.id.md)

**Kasus nyata lain:** ["Sudah dinyalakan" tidak sama dengan "berjalan"](case-enable.id.md): kesalahan yang terulang tiga kali dari retro pribadi · permintaan yang sama sebelum dan sesudah aturan kandidat · keputusan yang sudah dipensiunkan kembali lagi dan aturan yang diperbaiki

## Catatan yang dipublikasikan dan batas contoh ini

Bagian §3.1.4 dari [AI dan Claude Code untuk Praktik Game Design edisi bahasa Indonesia](https://github.com/eremes81/game-design-ai-practice-id), karya Minsoo Lee dan Jihee Jo, mencatat pemeriksaan kolom `effect_id` pada data skill. Laporan pertama memakai data hasil ekspor dan menandai satu baris skill pasif dengan `effect_id: 0` untuk ditinjau. Perancang menjelaskan bahwa di proyek ini `0` adalah nilai sah yang berarti “tanpa efek”. Setelah aturan itu diberikan, dengan masukan yang sama, hasil pemeriksaan (C) untuk nilai kosong atau nol berubah **dari satu pelanggaran yang dilaporkan menjadi tidak ada**. Ini hasil sebelum dan sesudah untuk satu baris yang dipublikasikan dalam buku, bukan bukti penurunan kesalahan pada pemeriksaan lain atau pekerjaan berikutnya.

Latihan di bawah ini adalah **contoh simulasi baru** yang dibuat berdasarkan catatan tersebut. Contoh ini tidak menyalin data perusahaan atau retrospektif yang sebenarnya, dan bukan riwayat bahwa aturan dengan nama di bawah ini benar-benar dipromosikan atau dipensiunkan.

## Bandingkan hasil sebelum dan sesudah dengan dua permintaan yang sama

```sh
python examples/rule-lifecycle/replay.py
```

Jalankan dari direktori utama repositori. Hanya pustaka standar Python yang diperlukan. Contoh ini menjalankan pembuat manifes dan hook penyisipan yang sebenarnya dengan memori contoh di direktori sementara. Tidak ada pemanggilan model, sinkronisasi Git, atau perubahan pengaturan pengguna.

| Tahap | Permintaan pemeriksaan data ekspor | Permintaan terjemahan glosarium |
|---|---|---|
| Kondisi awal: tanpa aturan | Tidak ada yang disisipkan | Tidak ada yang disisipkan |
| Kandidat: `pending` | Tidak ada yang disisipkan | Tidak ada yang disisipkan |
| Aktif: setiap kemunculan `effect_id` cocok | Aturan lama disisipkan | **Aturan lama disisipkan padahal tidak perlu** |
| Setelah aturan lama dipensiunkan: dimulai dengan `[EXPORT-QA]` dan memuat `effect_id` pada baris yang sama | Aturan pengganti disisipkan | Tidak ada yang disisipkan |

**Mengapa dipensiunkan?** Nama kolom yang sama tidak berarti tugasnya sama. Aturan lama berguna untuk memeriksa konsistensi data, tetapi juga menyisipkan petunjuk pemeriksaan ke dalam permintaan terjemahan glosarium. Aturan pengganti hanya berlaku untuk permintaan QA yang ditandai secara eksplisit. Aturan itu mengarahkan agen untuk memakai hasil ekspor terbaru dan skema sebagai acuan, serta membedakan `null` dari `0` yang disengaja. `[EXPORT-QA]` adalah penanda dalam contoh ini, bukan fitur kit untuk mengklasifikasikan maksud secara otomatis.

**Cara memensiunkan aturan:** Keluarkan aturan lama dari memori aktif. Simpan naskah aslinya dan alasan penghentiannya di tempat yang tidak dibaca hook. Jika `MEMORY.md` masih merujuk kepadanya, hapus entri itu dari indeks aktif. Sebelum manifes dibuat ulang, `build_manifest.py --check` mendeteksi ketidaksesuaian. Setelah dibuat ulang, jalankan kedua permintaan tadi dan pastikan aturan pengganti hanya muncul pada permintaan yang tepat. Jika aturan pengganti juga keliru, jangan langsung kembali ke aturan lama yang terlalu luas. Catat masukan yang menimbulkan konflik dan hasil yang diharapkan dalam retrospektif, lalu kembalikan aturan pengganti ke status kandidat.

**Cakupan verifikasi:** Delapan pemeriksaan penyisipan serta deteksi manifes yang kedaluwarsa. Yang diverifikasi adalah hilangnya penyisipan yang tidak perlu pada dua masukan ini, bukan tingkat kepatuhan model terhadap aturan atau penurunan kesalahan di pekerjaan nyata. Untuk memutuskan apakah aturan layak dipakai, bandingkan juga keluaran yang dibuat dari data yang sama.
