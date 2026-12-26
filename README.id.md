<div align="center">

# 🧭 Kit Harness Pribadi · Personal Harness Kit

**Harness yang memuat aturan yang relevan untuk agen AI coding saat dibutuhkan**

Ini edisi publik dari harness yang benar-benar dipakai seorang game designer berpengalaman 24 tahun; hanya data pribadi dan data perusahaannya yang dihapus.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 Bahasa:** [한국어 — Asli](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · **Bahasa Indonesia** · [Tiếng Việt](README.vi.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **Jika kit ini membantu, dukung dengan membeli bukunya** — [*AI Workflow for Game Designers*](https://www.amazon.com/dp/B0H421TWBM) (Amazon Kindle, edisi bahasa Inggris)
>
> 📖 **Buku asal kit ini** — [AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id) (teks lengkap gratis di GitHub · 7 edisi bahasa)
> 🧰 **Jika baru mulai**, Anda juga boleh memulai dari kerangka terkecil, [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md).
>
> 🥚 **Kanal YouTube penulis** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman) (sebuah cara untuk melakukan pendekatan secara jenaka)

**Kapan aturan perlu dipensiunkan?** [Coba contoh dengan hook yang sebenarnya](examples/rule-lifecycle/README.id.md): aturan pemeriksaan data ekspor ikut muncul saat menerjemahkan glosarium, lalu tidak lagi muncul pada permintaan itu setelah diganti.

---

## 🚀 Mulai dalam 5 menit: periksa aturan pertama

Panduan ini mengasumsikan Claude Code sudah terpasang. Gunakan klon baru tanpa hook global kit atau memori pribadi.

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

Jalankan `claude` di folder yang sama dan kirim setiap prompt dalam sesi baru yang terpisah.

| Prompt | Hasil yang diharapkan |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | Memuat `project_sample` |
| `오늘은 테스트만 합니다.` | Tidak ada `project_sample` (`collab_rules` masih boleh muncul) |

Periksa `additionalContext` pada [hasil hook](https://code.claude.com/docs/en/hooks#debug-hooks), bukan jawaban model. Lulus pemeriksaan mandiri tidak membuktikan injeksi di klien.

## ✨ Sekilas

| | Fitur | Penjelasan singkat |
|:-:|---|---|
| 🧠 | **Hanya memori yang perlu, tepat saat dibutuhkan** | Setiap kali Anda berbicara, harness mencari aturan · keputusan · umpan balik (atom) yang cocok dengan percakapan lalu memberikannya lebih dulu ke AI |
| 🔁 | **Siklus retro menjadi aturan** | Jika temuan yang sama muncul setidaknya tiga kali, pertimbangkan sebagai kandidat. Jadikan aturan resmi hanya setelah terbukti berguna dalam pekerjaan nyata |
| 📌 | **Tidak terputus meski percakapan dipadatkan** | Menyimpan catatan tepat sebelum percakapan panjang dipadatkan, lalu memasukkan kembali hal yang perlu dilanjutkan sesudahnya |
| 🔒 | **Memori disimpan di repositori privat** | Mendorong folder memori ke repositori git privat secara otomatis di setiap awal · akhir sesi |
| 🧭 | **Satu baris peran per sesi** | Meski beberapa sesi dibuka bersamaan, ditentukan siapa yang menulis berkas bersama agar tidak saling menimpa |
| 📚 | **Menyusun dokumen secara hierarkis** | Membagi dokumen perencanaan · desain ke dalam layer, dari prinsip (L0) sampai detail implementasi (L3), dan pemeriksa menangkapnya bila hierarkinya terbalik atau dokumen final memakai draf sebagai dasar |
| 📋 | **Daftar pekerjaan tersisa** | Pekerjaan yang belum selesai disimpan satu berkas per item, dan setiap kali sesi dibuka jumlahnya per orang ditampilkan dalam satu baris. Item tidak bisa ditutup tanpa dasar |
| 👥 | **Memori yang dipakai bersama tim (opsional)** | Menyisipkan aturan tim (`team_memory/`) bersama aturan pribadi, dan saat sesi dibuka mengenali sesi milik siapa lalu memasukkan gaya kerja orang itu. Jika tidak bisa dikenali, AI diminta bertanya |
| 🛡️ | **Hanya memblokir tindakan yang tidak bisa dibatalkan** | Revert yang menghapus perubahan yang belum di-commit menampilkan berkas yang akan hilang dan harus dikonfirmasi dulu |
| 🧪 | **Kit yang memeriksa dirinya sendiri** | Menjalankan hook dengan format input asli keempat alat, dan memastikan input yang sengaja dirusak juga tertangkap |

---

## 🤔 Mengapa dibuat

Sebanyak apa pun aturan yang Anda tulis untuk AI, **aturan yang tidak terbaca sama saja dengan tidak ada**.

Hasil pengukuran penulis: begitu berkas aturan melewati 50.000 karakter, berkas itu terpotong oleh batas injeksi (6.000 karakter), sehingga **89% bagian belakangnya tidak pernah sekali pun sampai ke AI.** Karena itu, alih-alih menulis lebih banyak aturan, penulis beralih ke cara memasukkan hanya aturan yang perlu pada saat dibutuhkan. Lalu lewat retro, penulis memeriksa lagi dari mana aturan itu berasal dan apakah masih benar. Kit ini menggabungkan dua hal tersebut: **「memasukkan tepat waktu」 dan 「memperbaiki lewat retro」**.

---

## 🗺️ Alur satu hari

```mermaid
flowchart LR
    A([🌅 Awal sesi]) --> B[Satu baris peran<br/>role_line]
    A --> C[Pengingat retro tertunda<br/>retro_check]
    A --> D[Sinkron repo memori<br/>hub_git_sync]
    A --> L[Satu baris pekerjaan tersisa<br/>open_items_line]
    A --> T[Kenali anggota tim · gaya kerja<br/>team_line]
    B & C & D & L & T --> E{{💬 Setiap kali Anda berbicara}}
    E --> F[Masukkan atom terkait<br/>inject_memory]
    F --> G[Bekerja]
    G -->|revert| S[Konfirmasi revert<br/>revert_guard]
    S --> G
    G -->|bila percakapan memanjang| H[Catatan sebelum pemadatan · serah-terima sesudahnya<br/>compact_handoff]
    H --> G
    G -->|「akhiri sesi」| I[session-end<br/>penutupan 5 langkah]
    I --> J[retro<br/>retro harian · kandidat promosi]
    J --> K([🌙 Akhir sesi → push ke repo])
```

---

## 📦 Komponen

### 🪝 Hook — perangkat yang berjalan otomatis pada saat tertentu (`.claude/hooks/`)

| Hook | Kapan | Fungsi | Alat |
|---|---|---|---|
| `inject_memory.py` | Setiap kali Anda berbicara | Mencari atom (pribadi · tim) yang cocok dengan percakapan lalu memasukkannya lebih dulu | Keempat alat |
| `retro_check.py` | Awal sesi | Mengingatkan bila retro terakhir sudah tertunda lebih dari 7 hari | Keempat alat |
| `role_line.py` | Awal sesi | Satu baris peran sesi ini | Keempat alat |
| `hub_git_sync.py` | Awal · akhir sesi | Commit · push folder memori ke repositori privat | Awal = keempat alat · akhir = Claude Code |
| `compact_handoff.py` | Sebelum · sesudah pemadatan, setelah respons · pemakaian alat | Catatan · serah-terima untuk menghadapi pemadatan | Claude Code |
| `open_items_line.py` | Awal sesi | Menghitung item terbuka di daftar pekerjaan tersisa per orang lalu memberitahukannya dalam satu baris | Keempat alat |
| `team_line.py` | Awal sesi | Jika ada memori tim, mengenali sesi milik siapa lalu memasukkan gaya kerja orang itu (jika tidak tahu, AI diminta bertanya) | Keempat alat |
| `revert_guard.py` | Sebelum perintah dijalankan | Bila revert menghapus perubahan yang belum di-commit (`git restore` · `reset --hard` · `clean -f` · `svn revert` dll.), menampilkan berkas yang akan terhapus dan meminta konfirmasi | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — Hanya memori yang perlu, tepat saat dibutuhkan</b></summary>

- Setiap atom di `memory/_jit_manifest.json` memiliki regex (`regex`) dan skor (`score`). Atom yang regex-nya cocok dengan prompt dipilih menurut urutan skor, **paling banyak 3** (`max_matches`), lalu isinya ditempelkan ke percakapan **hingga 6.000 karakter** (`max_atom_body`).
- Jika Anda memberi skor per peran (`scores: {orchestrator, worker}`), pilihannya berbeda sesuai `MEMORY_INJECT_ROLE`. Pada peran dengan skor 0 atau kurang, atom tidak dimasukkan.
- Aturan tetap memakai regex `"."`. Jika `reinject_every` bernilai 0, aturan disisipkan setiap kali. Pada contoh bernilai 20, atom yang sudah disisipkan baru dipertimbangkan lagi setelah 20 masukan dalam sesi yang sama. Slot kosong diisi atom dengan skor berikutnya. Riwayat direset saat percakapan dipadatkan atau dibersihkan.
- Batas tiap injeksi adalah 9.000 karakter (`max_total_chars`). Jika tidak cukup, ambil 1.000 karakter awal (`overflow_head_chars`) tiap atom, lalu isi ruang tersisa menurut skor. Atom yang terpotong menyertakan path berkas lengkap. Hanya jika bagian awal pun tidak muat, nama, deskripsi, dan path ditampilkan dalam satu baris. Claude Code [menyimpan keluaran di atas 10.000 karakter ke berkas dan hanya menampilkan 2.000 karakter pertama](https://code.claude.com/docs/en/hooks). `tools/delivery_audit.py` menghitung aturan yang hilang.
- Masukan otomatis seperti notifikasi selesainya tugas latar belakang tidak memicu injeksi (`skip_machine_prompts`).
- Apa yang dimasukkan dan kapan tercatat di `.claude/hooks/_injection_log.txt` (tidak diunggah ke repositori publik). Isinya hanya nama aturan, waktu, dan jumlah karakter, **bukan teks permintaan Anda**. v0.5.1 ke bawah juga menyimpan 80 karakter pertama permintaan; hapus berkas itu bila log lama tidak diperlukan.
- Jika input kosong atau rusak, hook berhenti diam-diam tanpa melakukan apa pun. Sesi tidak diblokir.
</details>

<details>
<summary><b>🔁 retro_check.py — Pengingat retro tertunda</b></summary>

- Saat sesi dibuka, hook melihat tanggal retro terbaru di `memory/retro/`.
- Jika kosong lebih dari 7 hari (`STALE_DAYS`), satu baris 「Retro tertunda」 dimasukkan ke konteks. Retro adalah satu-satunya jalur bagi harness ini untuk memperbaiki dirinya, jadi begitu terputus, hal itu langsung diberitahukan.
</details>

<details>
<summary><b>🧭 role_line.py — Peran sesi</b></summary>

- Jika Anda membuka sesi dengan mengisi `CLAUDE_ROLE` di skrip peluncur, misalnya `집허브` (hub) · `집필` (menulis), baris pertama memberi tahu dalam satu baris apa saja yang boleh ditulis oleh sesi itu.
- Tabel peran ada di `memory/rnr.md` (contoh). Caranya, misalnya, indeks bersama (MEMORY.md · daftar injeksi · indeks retro · skill global) hanya ditulis oleh sesi hub, sehingga sesi yang dibuka bersamaan tidak saling menimpa.
</details>

<details>
<summary><b>🔒 hub_git_sync.py — Repositori memori privat</b></summary>

- Jika folder memori adalah repositori git, hook menjalankan commit → fetch → push di setiap awal · akhir sesi.
- **Tidak melakukan pull · rebase.** Karena asumsinya hanya ada satu tempat yang menulis, bila remote berisi commit yang tidak dikenal, hook tidak push dan hanya memberi peringatan.
- Sudah termasuk kunci sesi bersamaan (10 menit), pembersihan otomatis `index.lock` yang berumur lebih dari 5 menit, batas 20 detik per pemanggilan git, dan pemblokiran jendela autentikasi.
- Jika staging atau commit gagal, push dibatalkan. Jika sama dengan remote, hasilnya tanpa perubahan. Waktu push terakhir yang berhasil hanya diperbarui saat cabang remote berubah. Jumlah yang belum terkirim dihitung dalam commit. Sesi tetap berjalan jika terjadi kegagalan. Contoh keluaran `이번 시작: 변경 없음 — 원격과 동일 · 미전송 커밋 0`.
</details>

<details>
<summary><b>📌 compact_handoff.py — Tidak terputus meski dipadatkan (Claude Code)</b></summary>

- `gate` (setelah respons · pemakaian alat): bila konteks sudah hampir penuh sampai batas pemadatan otomatis, hook meminta AI 「tulis serah-terima lebih dulu」.
- `snapshot` (tepat sebelum pemadatan): menyimpan ringkasan berisi teks asli instruksi pengguna · berkas yang diubah · commit, beserta salinan transkrip percakapan. Pemadatan tidak diblokir.
- `resume` (sesudah pemadatan): menunjuk serah-terima yang sudah ditulis, atau bila belum ada, meminta AI menulisnya dari ringkasan.
- Pemadatan yang terjadi saat Anda sedang tidak di tempat juga ditutup oleh `snapshot` + `resume`. Uji mandiri = `.claude/hooks/test_compact_handoff_after_compact.py`.
- Serah-terima yang sudah selesai ditutup beserta dasarnya dengan `tools/handoff_close.py` (bagian 📋 di bawah).
</details>

<details>
<summary><b>🛡️ revert_guard.py — Hanya memblokir tindakan yang tidak bisa dibatalkan (Claude Code)</b></summary>

- Kit ini menumbuhkan aturan lewat retro, bukan menambahkannya dari atas. Namun **tindakan yang tidak bisa dibatalkan** menjadi pengecualian dan diblokir oleh mesin.
- `revert_guard`: hanya bertanya **bila memang ada** perubahan yang belum di-commit pada target perintah revert. Bila tidak ada yang akan terhapus, hook tidak mengeluarkan apa pun. Hook menampilkan status · waktu ubah terakhir · ukuran untuk setiap berkas, sehingga Anda dapat memeriksa apakah perubahan dari sesi atau orang lain ikut tercampur. Bila target tidak bisa diurai lebih dulu (variabel · substitusi perintah), hook bertanya; pada eksekusi tanpa pengawasan (`HARNESS_UNATTENDED=1`), hook memblokir.
- Hook ini tidak menganggap isi heredoc · teks di dalam tanda kutip (pesan commit dll.) sebagai perintah, dan bila penilaian mati karena exception, hook meninggalkan satu baris di stderr lalu meloloskannya (agar hook yang rusak tidak memblokir semua perintah). Penguraian perintah bersama = `_shell.py`.
</details>

### 🧰 Skill — prosedur yang diikuti AI sesuai situasi (`.claude/skills/`)

| Skill | Saat | Fungsi |
|---|---|---|
| `session-end` | 「akhiri sesi」 「tutup」 「retro」 | Penutupan 5 langkah — retro harian → cek atom → perbaikan skill otomatis → verifikasi → serah-terima · merapikan indeks |
| `retro` | 「retro mingguan」 「promosi atom」 | Retro harian · mingguan · bulanan dan gerbang promosi (bagian 🔁 di bawah) |
| `session-recovery` | 「sesinya terputus」 | Mengambil ucapan pengguna · ringkasan pemadatan · laporan terakhir dari sesi yang terputus agar sesi baru dapat melanjutkannya |
| `verify-gate` | Sebelum hasil AI masuk ke laporan | Verifikasi tiga lapis: verifikasi diri → grep deterministik → manusia |
| `honest-prompt` | Saat menulis instruksi kerja | Merakit · memeriksa prompt dengan 4 kolom: konteks · format output · pencegahan mengarang · permintaan verifikasi |
| `decision-track` | 「Apakah ini sudah pernah diputuskan?」 | Mencatat keputusan sebagai kartu (id · penanggung jawab · alasan) dan melacak balik bagian yang terdampak |
| `meeting-to-decisions` | Merapikan notulen rapat | Mengambil empat kolom: keputusan · penanggung jawab · alasan · tindak lanjut; ditolak bila penanggung jawab kosong |
| `tool-curate` | Saat alat sudah terlalu banyak | Memberi skor tingkat pemakaian dari riwayat version control untuk memilih kandidat yang dirapikan |
| `verified-handoff-backup` | Saat mencadangkan · menyerahkan ke luar | Mencocokkan asli ↔ cadangan dengan SHA256 untuk menemukan cadangan yang usang |

### 🛠️ Alat (`tools/`) · Perintah (`.claude/commands/`) · Baris status

| Alat | Fungsi |
|---|---|
| `new_atom.py` | Membuat atom baru sesuai templat frontmatter dan menambahkan satu baris ke indeks `MEMORY.md` · dengan `--team`, di memori tim |
| `build_manifest.py` | Membangun ulang daftar injeksi (`_jit_manifest.json`) dari blok `jit:` di frontmatter atom · cek ketidaksesuaian dengan `--check` |
| `lint_frontmatter.py` | Pemeriksaan frontmatter — kolom wajib · nilai yang diizinkan · nama = nama berkas · regex · tautan `related` · nama berkas retro |
| `jit_check.py` | Pemeriksaan daftar injeksi — path rusak · atom tak terdaftar · regex · indeks yang terlewat · panjang isi · posisi aturan tetap · ukuran injeksi (batas 10.000 karakter) · kondisi pendek yang cocok di dalam kata lain |
| `atom_autoscore.py` | Memberi skor ulang atom berdasarkan jumlah kemunculan ulang di retro · kebaruan · bobot manual · perlindungan atom baru · peluruhan karena usang |
| `rule_report.py` | Melaporkan berapa kali tiap aturan dimasukkan · banyaknya teks yang ditambahkan · aturan yang belum pernah dimasukkan · aturan yang sudah tiba tanggal tinjauannya (`review_after`) · kandidat konflik (hanya baca) |
| `delivery_audit.py` | Menghitung penggantian dengan pratinjau, tingkat penerimaan per atom, dan hook awal sesi yang melewati batas waktu dari catatan sesi (hanya baca, hanya nama dan jumlah) |
| `extract_session_digest.py` | Merangkum transkrip hari itu dan kotak masuk retro menjadi satu halaman (bahan retro harian) |
| `retro_inbox.py` | Menambahkan satu baris pekerjaan · keputusan di luar percakapan ke kotak masuk retro |
| `sync_agent_docs.py` | Menyinkronkan salinan `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` (+ daftar skill) |
| `new_doc.py` | Membuat dokumen layer dengan templat frontmatter dan bagian per layer (bagian pertama = 「의도」 (maksud)) |
| `lint_docs.py` | Pemeriksaan dokumen — kolom wajib · nilai yang diizinkan · hierarki terbalik (parent bukan layer yang lebih atas) · rujukan ke dokumen yang tidak ada · pemberitahuan dasar berupa draf |
| `doc_index.py` | Membangun ulang daftar isi per layer dan diagram hierarki (Mermaid) di `docs/INDEX.md` dari frontmatter · `--check` |
| `doc_status.py` | Menaikkan dokumen (draf → final) · menurunkannya (→ digantikan · usang) — memeriksa gerbang (parent · refs sudah final · tidak ada bagian kosong · tidak ada pekerjaan tersisa yang terbuka · layer sama), lalu memindahkan parent · refs dokumen di bawahnya dan membangun ulang daftar isi · bawaan = pratinjau |
| `open_items.py` | Daftar pekerjaan tersisa — tambah · menunggu · tutup dengan dasar · daftar · periksa · satu baris awal sesi |
| `handoff_close.py` | Memindahkan dokumen serah-terima yang sudah selesai ke `_completed/` setelah memeriksa kolom dasar |
| `kit_selfcheck.py` | Pemeriksaan mandiri seluruh kit |

- **6 perintah**: `memory` (melihat · mencari · menambah memori) · `memory-optimize` (diagnosis tautan rusak · duplikat · berkas yatim) · `scan-pii` (pemindaian data pribadi) · `clean-repo` · `explain` · `sync` (cek repo memori privat)
- **Baris status** `.claude/statusline.py`: menggambar bar pemakaian konteks (🟩 di bawah 50% · 🟨 di bawah 80% · 🟥 di atasnya) dan jumlah token di ujung kanan (Claude Code).

### 🧠 Memori — atom dan retro (`memory/`)

```
memory/
├── MEMORY.md               # indeks — dibaca setiap sesi. Hanya pointer satu baris
├── collab_rules.md         # atom: aturan kerja tetap (selalu dimasukkan)
├── user_preferences.md     # atom: info · preferensi pengguna
├── project_sample.md       # atom: pekerjaan yang sedang berjalan
├── rnr.md                  # atom: tabel peran sesi
├── pending-…md             # atom menunggu promosi (tidak dimasukkan)
├── _jit_manifest.json      # daftar injeksi — dibuat oleh build_manifest.py
├── open_items/             # daftar pekerjaan tersisa — satu berkas per item
└── retro/
    ├── daily/YYYY-MM-DD.md # retro harian (+ kotak masuk inbox/)
    ├── weekly/YYYY-Www.md  # retro mingguan
    └── YYYY-MM.md          # retro bulanan
```

Satu atom hanya berisi satu aturan. Bentuk frontmatter-nya seperti ini (lengkapnya = [`SCHEMA.md`](SCHEMA.md)).

```yaml
---
name: project_sample                 # sama dengan nama berkas
description: "Proyek fiktif — tujuan · keputusan · berkas titik masuk"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # (opsional) bila menunggu promosi, tidak dimasukkan
jit:                                 # (opsional) bila ada, masuk ke daftar injeksi
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # (opsional) dipakai untuk menghitung skor
---
```

> Contoh atom · retro **semuanya fiktif** dan ditulis dalam bahasa Korea. Hapus lalu isi dengan milik Anda sendiri.

### 📚 Layer dokumen (`docs/`)

Dokumen perencanaan · desain disusun secara hierarkis. Dokumen layer bawah diturunkan dari dokumen layer tepat di atasnya (`parent`). Keempat contoh ditulis mengikuti 「Proyek Sampingan A」 yang fiktif.

| Layer | Isi yang ditulis | Contoh |
|---|---|---|
| `L0` | Prinsip yang tidak berubah · hal yang tidak akan dilakukan | `L0_vision.md` |
| `L1` | Aturan dasar · rumus · nilai | `L1_rules.md` |
| `L2` | Spesifikasi satu sistem | `L2_calendar.md` |
| `L3` | Detail implementasi satu layar · fitur | `L3_weekly_view.md` (draf) |
| `meta` | Untuk pengelolaan dokumen | — |

```yaml
---
name: L2_calendar        # sama dengan nama berkas
title: "Spesifikasi layar kalender"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # harus dokumen layer yang lebih atas — bila terbalik, pemeriksa memblokirnya
refs: [L0_vision]        # dokumen dasar — memberi tahu bila dokumen final memakai draf sebagai dasar
---
```

- `new_doc.py` membuat templat, `lint_docs.py` memeriksa, dan `doc_index.py` menulis ulang [`docs/INDEX.md`](docs/INDEX.md) (daftar isi per layer + diagram hierarki). Status tidak diubah dengan tangan: `doc_status.py` menaikkan (draf → final: hanya bila parent · refs sudah final dan tidak ada bagian kosong · pekerjaan tersisa yang terbuka) dan menurunkan (→ digantikan · usang: memindahkan parent · refs dokumen di bawahnya ke dokumen pengganti). Lengkapnya = [`SCHEMA.md`](SCHEMA.md) §6.
- Saat pembicaraan menyentuh dokumen, atom `doc_layer_rules` dimasukkan sehingga AI juga menulis dokumen dengan aturan yang sama.

### 📋 Daftar pekerjaan tersisa (`memory/open_items/`) · menutup serah-terima

- Pekerjaan yang tidak selesai dalam sesi tidak ditulis di akhir serah-terima · retro, melainkan dimasukkan ke daftar sebagai satu berkas. Orang yang akan menyelesaikannya (`me` · `ai` · `check` · `other:<siapa>`), status (`open` · `waiting` · `done` · `dropped`), syarat yang ditunggu (`until`), dan dasar penutupan (`resolved_by`) diletakkan di frontmatter.
- Saat sesi dibuka, satu baris `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …` dimuat. Item bertanda prioritas (`priority: high`) ditempatkan di depan urutan dari yang terlama.
- Dokumen serah-terima yang sudah selesai ditutup dengan menulis `status: resolved | registered | closed | superseded` beserta kolom dasarnya, lalu menjalankan `tools/handoff_close.py <serah-terima> --apply`. Bila `registered`, item daftar yang ditunjuk harus benar-benar ada agar bisa ditutup. Lengkapnya = [`SCHEMA.md`](SCHEMA.md) §7.

### 👥 Memori tim (`team_memory/`, opsional)

- Aktifkan hanya bila beberapa orang memakai harness yang sama. Taruh `team_memory/` di repositori proyek agar semua orang menariknya. `memory/` pribadi tetap milik masing-masing. Asalnya adalah folder bernama sama di [harness-starter-kit](https://github.com/eremes81/harness-starter-kit); kit ini menambahkan sisi alatnya (injeksi · pemeriksaan · baris awal sesi). **Secara bawaan nonaktif.** Salin contoh dari kit (`examples/team_memory/`) ke akar proyek sebagai `team_memory/`, lalu ganti anggota fiktif dan aturan contohnya agar aktif.
- **Atom tim (`atoms/`)** memakai frontmatter yang sama dengan atom pribadi. Hook injeksi membaca daftar injeksi pribadi dan tim bersama-sama, lalu menyisipkan atom tim dengan tanda `[팀]` (tim). Buat atom tim baru dengan `python tools/new_atom.py … --team` (cakupan tim · skor 60); `build_manifest.py` membuat daftar pribadi dan tim secara terpisah.
- **Baris awal sesi (`team_line`)** memakai `users.md` untuk mengenali sesi milik siapa lalu memasukkan `context.md` orang itu. Jika tidak ada petunjuk atau ada dua atau lebih yang cocok, ia tidak menebak dan meminta AI bertanya. Mengatur `HARNESS_TEAM_MEMBER` di setiap PC adalah cara paling pasti.
- **Aturan bersama (`shared/`)** tidak disisipkan; baca saat perlu. Ubah `shared/` · `atoms/` hanya setelah disepakati di retro, dan folder anggota lain hanya dibaca. Jalur menaikkan aturan pribadi menjadi aturan tim adalah langkah 7 gerbang promosi di skill retro. Selengkapnya = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md).

---

## 🔁 Siklus retro menjadi aturan

```mermaid
flowchart LR
    A[📝 Retro harian<br/>satu baris 「temuan berulang」] --> B{Mingguan: temuan yang sama<br/>muncul setidaknya tiga kali?}
    B -- tidak --> A
    B -- ya --> C[⏳ atom pending<br/>new_atom --pending]
    C --> D[🧪 Dijalankan 1–4 minggu<br/>catat di retro apakah berguna]
    D --> E{retro promote}
    E -- promosi --> F[✅ atom resmi<br/>blok jit · build_manifest]
    E -- buang --> G[🗑️ hapus, tulis alasan satu baris]
    E -- tunda --> D
    F --> H[🧠 dimasukkan otomatis mulai sesi berikutnya]
    H --> A
```

- **Sekali itu kebetulan, dua kali mungkin masih kebetulan, tiga kali itu pola.** Jika firasat langsung dijadikan aturan, aturan yang belum diverifikasi akan menumpuk dan akhirnya tidak ada yang memercayai aturan.
- Skor diberikan oleh `atom_autoscore.py` dengan membaca retro. Atom yang sering dan baru-baru ini muncul lagi naik ke atas, sedangkan atom yang lama tidak dipakai turun.
- Prosedur lengkapnya ada di bagian 4 [skill `retro`](.claude/skills/retro/SKILL.md).

---

## 🚀 Memulai

### 1) Buka foldernya — sama untuk keempat alat

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # jika semua item ✅, siap dipakai
```

| Alat | Berkas instruksi | Konfigurasi hook | Sekali di awal |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | Buka folder |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | Jalankan `codex` di folder → setujui mempercayai hook proyek |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (hanya hook prompt yang bernama `BeforeAgent`) | Jalankan `gemini` di folder |
| **Grok Build** | `AGENTS.md` | Membaca `.claude/settings.json` apa adanya | `grok` → `/hooks-trust` |

Tanyakan ke agen 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」. Contoh memorinya berbahasa Korea, jadi coba dengan kalimat Korea ini. Uji berhasil jika keluaran hook memuat atom contoh (`project_sample`), meski atom lain muncul lebih dulu.

> [!NOTE]
> Keempat alat memakai kontrak yang sama: 「menerima JSON lewat stdin, lalu menempelkan `hookSpecificOutput.additionalContext` dari JSON stdout ke konteks」. Karena itu berkas hook hanya satu set; yang berbeda per alat hanya nama berkas konfigurasi dan berkas instruksi. Claude Code menemukan skill sendiri, sedangkan alat lain melihat daftar skill di akhir `AGENTS.md` · `GEMINI.md` lalu membaca dan mengikuti `SKILL.md`.

**Eksperimental (opsional):** [pilih ID aturan berdasarkan deskripsi, lalu ambil isi aturan secara eksplisit](README.en.md#experimental-rule-catalog) (panduan dalam bahasa Inggris). Fitur ini tidak aktif secara bawaan.

### 2) Jadikan milik Anda

```bash
# ① buat atom baru → ② perbarui daftar injeksi → ③ periksa
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# jika aturan (CLAUDE.md) diubah, perbarui salinannya
python tools/sync_agent_docs.py

# pekerjaan di luar percakapan → kotak masuk retro
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"

# dokumen: dokumen baru → periksa → daftar isi → (setelah bagian diisi) naikkan · turunkan
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# pekerjaan tersisa: tambah → tutup
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# Saat dipakai tim: buat atom tim (setelah disepakati di retro) → perbarui daftar
cp -r examples/team_memory team_memory   # aktifkan (sekali) — lalu ganti anggota fiktif · aturan contoh
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> Contoh dokumen (`docs/`) dan contoh pekerjaan tersisa (`memory/open_items/`) juga fiktif. Jika dihapus, baris awal sesi · daftar isi ikut kosong (jalankan `python tools/doc_index.py` sekali). Contoh memori tim (`examples/team_memory/`) juga fiktif dan nonaktif secara bawaan.

**Untuk menyimpan memori secara privat**, jalankan `git init` di dalam `memory/` dan tambahkan remote **privat**. `hub_git_sync.py` akan push di setiap awal · akhir sesi.

> [!WARNING]
> Jangan commit memori pribadi ke fork kit publik ini. `memory/` diasumsikan disimpan sebagai repositori privat tersendiri (kotak masuk retro `memory/retro/daily/inbox/` sudah tercantum di `.gitignore`).

### 3) Instalasi global — dipakai dari folder mana pun

1. Salin `.claude/hooks/` · `.claude/statusline.py` ke `~/.claude/`, serta skill · perintah ke `~/.claude/skills/` · `~/.claude/commands/`.
2. Gabungkan `global-settings.example.json` ke `~/.claude/settings.json`.
3. Alat dokumen · pekerjaan tersisa · penutupan serah-terima dijalankan dari `tools/` di folder kit (hook tetap berjalan tanpa alat ini). Agar petunjuk penutupan serah-terima menunjuk ke alat kit, isi `COMPACT_HANDOFF_CLOSE_SCRIPT` dengan `<folder kit>/tools/handoff_close.py`.
4. Simpan memori di `~/.claude/projects/<kunci proyek>/memory/` lalu isi `CLAUDE_MEMORY_PROJECT_KEY`. Kunci proyek adalah nama yang didapat dari path folder tempat Claude Code dibuka, dengan semua karakter selain alfanumerik · `-` diganti menjadi `-` (mis. `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ Variabel lingkungan

| Nama | Arti | Bawaan |
|---|---|---|
| `HARNESS_MEMORY_DIR` | Menentukan folder memori secara langsung | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | Nama folder memori saat instalasi global | — |
| `CLAUDE_ROLE` | Peran sesi (`memory/rnr.md`) | 단발 (sekali jalan) |
| `MEMORY_INJECT_ROLE` | Peran injeksi (`worker` · `orchestrator`) | `worker` |
| `HARNESS_INJECTION_LOG` | `off` mematikan log injeksi | aktif (tanpa teks permintaan) |
| `HUB_REPO` · `HUB_LABEL` | Path repo memori · nama tampilan di baris pertama | Folder memori |
| `CLAUDE_TRANSCRIPT_DIR` | Folder transkrip yang dibaca oleh ringkasan sesi | Dicari otomatis |
| `HARNESS_DOCS_DIR` | Menentukan folder dokumen secara langsung | Folder yang dibuka → `docs/` di kit |
| `HARNESS_HANDOFF_DIR` | Folder tempat `handoff_close.py` mencari serah-terima berdasarkan nama | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | Menentukan folder memori tim secara langsung (`off` mematikannya) | `team_memory/` di folder yang dibuka (tidak ada = nonaktif) |
| `HARNESS_TEAM_MEMBER` | Nama anggota tim di PC ini (`team_memory/<nama>/`) — baris awal sesi memeriksanya lebih dulu | Petunjuk folder kerja di `users.md` |
| `HARNESS_GUARD_ASK_OFF` | Nama hook konfirmasi yang diloloskan tanpa bertanya (dipisah koma, mis. `revert_guard`) | — |
| `HARNESS_UNATTENDED` | Bila `1`, eksekusi tanpa pengawasan — memblokir di titik konfirmasi | — |
| `COMPACT_HANDOFF_TEAM_REPO` dll. | Hanya bila memakai aturan serah-terima repo tim (`COMPACT_HANDOFF_CLOSE_SCRIPT` = alat penutup serah-terima, bawaan = `tools/handoff_close.py` di kit) | — |

Urutan pencarian folder memori: `HARNESS_MEMORY_DIR` → `memory/` di dalam kit → `memory/` di folder yang dibuka → `~/.claude/projects/<kunci>/memory/`

---

## 🧪 Pemeriksaan mandiri

Sekali menjalankan `python tools/kit_selfcheck.py` sudah memeriksa semua hal di bawah. Hook dijalankan di folder home sementara sehingga tidak menyentuh `~/.claude` di PC ini. Setiap push · PR ke GitHub, pemeriksaan yang sama berjalan otomatis di Windows · Linux (`.github/workflows/selfcheck.yml`). Ini memeriksa hook dengan meniru format input keempat alat, bukan memasang dan memverifikasi langsung di setiap aplikasi.

- **Sintaks · konfigurasi** — sintaks semua `.py`, JSON dan path berkas hook di 4 berkas konfigurasi per alat
- **Perilaku nyata di empat alat** — menjalankan hook injeksi dengan format input Claude Code · Codex · Gemini CLI · Grok Build (untuk Gemini, sampai memastikan nama event `BeforeAgent` dikembalikan apa adanya), serta memastikan input kosong · JSON rusak berhenti diam-diam
- **Hook awal sesi · serah-terima pemadatan** — output peran · pengingat retro · sinkron repo, uji mandiri serah-terima pemadatan
- **Sistem memori** — pemeriksaan frontmatter (sampai memastikan atom yang sengaja dirusak tertangkap), daftar injeksi = frontmatter atom, pemeriksaan injeksi (sampai memastikan atom menunggu promosi yang diberi komentar di ujung baris tidak dianggap hilang, dan atom yang tidak terdaftar tertangkap), laporan skor, keterhubungan skill retro, kotak masuk → ringkasan sesi
- **Laporan aturan** — menghitung langsung dari catatan yang ditulis hook asli, mengecualikan aturan yang belum jatuh tempo dan pasangan yang ditautkan lewat `related`, pemeriksaan frontmatter menolak tanggal yang salah, dan teks permintaan dalam catatan tidak bocor ke laporan
- **Hook keamanan · pekerjaan tersisa** — 18 skenario revert di repositori git sementara (yang harus tertangkap dan yang tidak boleh tertangkap), satu baris awal sesi, pemeriksaan frontmatter daftar
- **Layer dokumen** — pemeriksaan dokumen (sampai memastikan dokumen yang hierarkinya terbalik tertangkap), dokumen baru → lolos pemeriksaan, daftar isi = frontmatter, menaikkan (apakah bagian kosong · parent draf · pekerjaan tersisa yang terbuka diblokir) · menurunkan (apakah pengganti dari layer lain · usang padahal masih ada dokumen di bawahnya diblokir, dan apakah parent dokumen di bawahnya dipindahkan)
- **Memori tim** — nonaktif bawaan (tidak ada aturan tim · baris anggota di proyek pribadi kosong), injeksi atom tim (hanya untuk permintaan yang cocok · mematikannya), mengenali orang saat sesi dimulai (bertanya bila tidak ada petunjuk atau ada dua), `new_atom --team` → daftar → pemeriksaan, apakah pemeriksa menangkap atom tim yang hilang · related dari tim ke pribadi
- **Gerbang publikasi** — email · nomor telepon · path home pribadi · token (termasuk uji mandiri bahwa pemeriksa benar-benar menangkapnya)

---

## 📁 Struktur folder

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # aturan tetap (asli + salinan otomatis)
├── SCHEMA.md                           # struktur frontmatter (YAML) — atom · retro · dokumen · pekerjaan tersisa
├── .github/workflows/selfcheck.yml     # pemeriksaan mandiri di Windows · Linux setiap push · PR
├── .claude/
│   ├── settings.json                   # hook Claude Code · Grok Build · baris status
│   ├── hooks/                          # 8 hook + penguraian perintah bersama (_shell.py) + 2 uji mandiri
│   ├── skills/                         # 9 skill
│   ├── commands/                       # 6 perintah
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # contoh untuk instalasi global
├── docs/                               # contoh dokumen layer (fiktif) + daftar isi otomatis INDEX.md
├── memory/                             # contoh atom · retro · pekerjaan tersisa (fiktif)
├── examples/                           # studi kasus · contoh — replay siklus hidup aturan (rule-lifecycle/) · contoh memori tim (team_memory/, nonaktif bawaan)
└── tools/                              # alat memori · retro · dokumen · pekerjaan tersisa dan pemeriksaan mandiri
```

---

## 🆚 Apa bedanya dengan harness-starter-kit

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md) | **personal-harness-kit** |
|---|---|---|
| Sifat | Kerangka terkecil, dibuat sebagai lampiran buku | Edisi publik dari harness yang benar-benar dipakai penulis |
| Hook | 2 (injeksi memori · pengingat retro) | 8 (+ peran sesi · sinkron repo memori · serah-terima pemadatan · pekerjaan tersisa · konfirmasi revert · baris sesi tim) |
| Skill · perintah | tidak ada | 9 skill · 6 perintah |
| Alat memori | memori baru · pembuatan manifest | pembuatan atom · pemeriksaan frontmatter · skor · gerbang promosi · ringkasan sesi · daftar pekerjaan tersisa · penutupan serah-terima |
| Dokumen | tidak ada | dokumen layer (L0 ~ L3) · pemeriksaan · daftar isi otomatis · diagram hierarki |
| Memori tim | `team_memory/` (injeksi atom tim · aturan bersama · ruang per anggota; pengenalan orang lewat instruksi CLAUDE.md) | Lapisan yang sama + daftar injeksi tim terpisah · pemeriksaan · hook awal sesi mengenali orangnya |
| Jika baru mulai | Mulai di sini | Ambil yang perlu setelah kerangkanya berjalan |

---

## 📚 Buku

| | |
|---|---|
| 📖 **[AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id)** | Catatan membangun harness ini dari awal. 1.3 (memori · izin · pengaturan) · Bagian 21 (perbaikan diri) · Bagian 24 (operasional). Teks lengkap gratis di GitHub · 7 edisi bahasa |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, bahasa Korea) | Buku untuk pekerja kantor non-developer. Lampirannya adalah [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md) |

## 📜 Lisensi

MIT — [`LICENSE`](LICENSE). Bebas dipakai, diubah, dan dibagikan.

Uji pengiriman aturan pada klien nyata (opsional): [prosedur dan hasil (Inggris)](benchmarks/live_client/README.en.md)
