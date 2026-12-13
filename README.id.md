<div align="center">

# 🧭 Kit Harness Pribadi · Personal Harness Kit

**Lingkungan kerja tempat agen AI coding 「mengingat aturan Anda dan terus memperbaiki diri」**

Ini edisi publik dari harness yang benar-benar dipakai seorang game designer berpengalaman 24 tahun; hanya data pribadi dan data perusahaannya yang dihapus.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 Bahasa:** [한국어 — Asli](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · **Bahasa Indonesia** · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 📖 **Buku asal kit ini** — [AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id) (teks lengkap gratis di GitHub · 7 edisi bahasa)
> 🧰 **Jika baru mulai**, Anda juga boleh memulai dari kerangka terkecil, [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md).

**Kapan aturan perlu dipensiunkan?** [Coba contoh dengan hook yang sebenarnya](examples/rule-lifecycle/README.id.md): aturan pemeriksaan data ekspor ikut muncul saat menerjemahkan glosarium, lalu tidak lagi muncul pada permintaan itu setelah diganti.

---

## ✨ Sekilas

| | Fitur | Penjelasan singkat |
|:-:|---|---|
| 🧠 | **Hanya memori yang perlu, tepat saat dibutuhkan** | Setiap kali Anda berbicara, harness mencari aturan · keputusan · umpan balik (atom) yang cocok dengan percakapan lalu memberikannya lebih dulu ke AI |
| 🔁 | **Siklus retro menjadi aturan** | Jika temuan yang sama muncul setidaknya tiga kali, pertimbangkan sebagai kandidat. Jadikan aturan resmi hanya setelah terbukti berguna dalam pekerjaan nyata |
| 📌 | **Tidak terputus meski percakapan dipadatkan** | Menyimpan catatan tepat sebelum percakapan panjang dipadatkan, lalu memasukkan kembali hal yang perlu dilanjutkan sesudahnya |
| 🔒 | **Memori disimpan di repositori privat** | Mendorong folder memori ke repositori git privat secara otomatis di setiap awal · akhir sesi |
| 🧭 | **Satu baris peran per sesi** | Meski beberapa sesi dibuka bersamaan, ditentukan siapa yang menulis berkas bersama agar tidak saling menimpa |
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
    B & C & D --> E{{💬 Setiap kali Anda berbicara}}
    E --> F[Masukkan atom terkait<br/>inject_memory]
    F --> G[Bekerja]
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
| `inject_memory.py` | Setiap kali Anda berbicara | Mencari atom yang cocok dengan percakapan lalu memasukkannya lebih dulu | Keempat alat |
| `retro_check.py` | Awal sesi | Mengingatkan bila retro terakhir sudah tertunda lebih dari 7 hari | Keempat alat |
| `role_line.py` | Awal sesi | Satu baris peran sesi ini | Keempat alat |
| `hub_git_sync.py` | Awal · akhir sesi | Commit · push folder memori ke repositori privat | Awal = keempat alat · akhir = Claude Code |
| `compact_handoff.py` | Sebelum · sesudah pemadatan, setelah respons · pemakaian alat | Catatan · serah-terima untuk menghadapi pemadatan | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — Hanya memori yang perlu, tepat saat dibutuhkan</b></summary>

- Setiap atom di `memory/_jit_manifest.json` memiliki regex (`regex`) dan skor (`score`). Atom yang regex-nya cocok dengan prompt dipilih menurut urutan skor, **paling banyak 3** (`max_matches`), lalu isinya ditempelkan ke percakapan **hingga 6.000 karakter** (`max_atom_body`).
- Jika Anda memberi skor per peran (`scores: {orchestrator, worker}`), pilihannya berbeda sesuai `MEMORY_INJECT_ROLE`. Pada peran dengan skor 0 atau kurang, atom tidak dimasukkan.
- Aturan tetap selalu dimasukkan dengan regex `"."`.
- Apa yang dimasukkan dan kapan tercatat di `.claude/hooks/_injection_log.txt` (tidak diunggah ke repositori publik).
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
- Hasilnya terlihat di baris pertama sesi sebagai `[허브 …] 이번 시작: push 성공 · 미전송 0`. Meski gagal, sesi tidak diblokir.
</details>

<details>
<summary><b>📌 compact_handoff.py — Tidak terputus meski dipadatkan (Claude Code)</b></summary>

- `gate` (setelah respons · pemakaian alat): bila konteks sudah hampir penuh sampai batas pemadatan otomatis, hook meminta AI 「tulis serah-terima lebih dulu」.
- `snapshot` (tepat sebelum pemadatan): menyimpan ringkasan berisi teks asli instruksi pengguna · berkas yang diubah · commit, beserta salinan transkrip percakapan. Pemadatan tidak diblokir.
- `resume` (sesudah pemadatan): menunjuk serah-terima yang sudah ditulis, atau bila belum ada, meminta AI menulisnya dari ringkasan.
- Pemadatan yang terjadi saat Anda sedang tidak di tempat juga ditutup oleh `snapshot` + `resume`. Uji mandiri = `.claude/hooks/test_compact_handoff_after_compact.py`.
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
| `new_atom.py` | Membuat atom baru sesuai templat frontmatter dan menambahkan satu baris ke indeks `MEMORY.md` |
| `build_manifest.py` | Membangun ulang daftar injeksi (`_jit_manifest.json`) dari blok `jit:` di frontmatter atom · cek ketidaksesuaian dengan `--check` |
| `lint_frontmatter.py` | Pemeriksaan frontmatter — kolom wajib · nilai yang diizinkan · nama = nama berkas · regex · tautan `related` · nama berkas retro |
| `jit_check.py` | Pemeriksaan daftar injeksi — path rusak · atom tak terdaftar · regex · indeks yang terlewat · panjang isi · posisi aturan tetap |
| `atom_autoscore.py` | Memberi skor ulang atom berdasarkan jumlah kemunculan ulang di retro · kebaruan · bobot manual · perlindungan atom baru · peluruhan karena usang |
| `extract_session_digest.py` | Merangkum transkrip hari itu dan kotak masuk retro menjadi satu halaman (bahan retro harian) |
| `retro_inbox.py` | Menambahkan satu baris pekerjaan · keputusan di luar percakapan ke kotak masuk retro |
| `sync_agent_docs.py` | Menyinkronkan salinan `CLAUDE.md` → `AGENTS.md` · `GEMINI.md` (+ daftar skill) |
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
```

**Untuk menyimpan memori secara privat**, jalankan `git init` di dalam `memory/` dan tambahkan remote **privat**. `hub_git_sync.py` akan push di setiap awal · akhir sesi.

> [!WARNING]
> Jangan commit memori pribadi ke fork kit publik ini. `memory/` diasumsikan disimpan sebagai repositori privat tersendiri (kotak masuk retro `memory/retro/daily/inbox/` sudah tercantum di `.gitignore`).

### 3) Instalasi global — dipakai dari folder mana pun

1. Salin `.claude/hooks/` · `.claude/statusline.py` ke `~/.claude/`, serta skill · perintah ke `~/.claude/skills/` · `~/.claude/commands/`.
2. Gabungkan `global-settings.example.json` ke `~/.claude/settings.json`.
3. Simpan memori di `~/.claude/projects/<kunci proyek>/memory/` lalu isi `CLAUDE_MEMORY_PROJECT_KEY`. Kunci proyek adalah nama yang didapat dari path folder tempat Claude Code dibuka, dengan semua karakter selain alfanumerik · `-` diganti menjadi `-` (mis. `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ Variabel lingkungan

| Nama | Arti | Bawaan |
|---|---|---|
| `HARNESS_MEMORY_DIR` | Menentukan folder memori secara langsung | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | Nama folder memori saat instalasi global | — |
| `CLAUDE_ROLE` | Peran sesi (`memory/rnr.md`) | 단발 (sekali jalan) |
| `MEMORY_INJECT_ROLE` | Peran injeksi (`worker` · `orchestrator`) | `worker` |
| `HUB_REPO` · `HUB_LABEL` | Path repo memori · nama tampilan di baris pertama | Folder memori |
| `CLAUDE_TRANSCRIPT_DIR` | Folder transkrip yang dibaca oleh ringkasan sesi | Dicari otomatis |
| `COMPACT_HANDOFF_TEAM_REPO` dll. | Hanya bila memakai aturan serah-terima repo tim | — |

Urutan pencarian folder memori: `HARNESS_MEMORY_DIR` → `memory/` di dalam kit → `memory/` di folder yang dibuka → `~/.claude/projects/<kunci>/memory/`

---

## 🧪 Pemeriksaan mandiri

Sekali menjalankan `python tools/kit_selfcheck.py` sudah memeriksa semua hal di bawah. Hook dijalankan di folder home sementara sehingga tidak menyentuh `~/.claude` di PC ini.

- **Sintaks · konfigurasi** — sintaks semua `.py`, JSON dan path berkas hook di 4 berkas konfigurasi per alat
- **Perilaku nyata di empat alat** — menjalankan hook injeksi dengan format input Claude Code · Codex · Gemini CLI · Grok Build (untuk Gemini, sampai memastikan nama event `BeforeAgent` dikembalikan apa adanya), serta memastikan input kosong · JSON rusak berhenti diam-diam
- **Hook awal sesi · serah-terima pemadatan** — output peran · pengingat retro · sinkron repo, uji mandiri serah-terima pemadatan
- **Sistem memori** — pemeriksaan frontmatter (sampai memastikan atom yang sengaja dirusak tertangkap), daftar injeksi = frontmatter atom, pemeriksaan injeksi, laporan skor, keterhubungan skill retro, kotak masuk → ringkasan sesi
- **Gerbang publikasi** — email · nomor telepon · path home pribadi · token (termasuk uji mandiri bahwa pemeriksa benar-benar menangkapnya)

---

## 📁 Struktur folder

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # aturan tetap (asli + salinan otomatis)
├── SCHEMA.md                           # struktur frontmatter (YAML)
├── .claude/
│   ├── settings.json                   # hook Claude Code · Grok Build · baris status
│   ├── hooks/                          # 5 hook + uji mandiri serah-terima pemadatan
│   ├── skills/                         # 9 skill
│   ├── commands/                       # 6 perintah
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # contoh untuk instalasi global
├── memory/                             # contoh atom · retro (fiktif)
└── tools/                              # alat memori · retro dan pemeriksaan mandiri
```

---

## 🆚 Apa bedanya dengan harness-starter-kit

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md) | **personal-harness-kit** |
|---|---|---|
| Sifat | Kerangka terkecil, dibuat sebagai lampiran buku | Edisi publik dari harness yang benar-benar dipakai penulis |
| Hook | 2 (injeksi memori · pengingat retro) | 5 (+ peran sesi · sinkron repo memori · serah-terima pemadatan) |
| Skill · perintah | tidak ada | 9 skill · 6 perintah |
| Alat memori | memori baru · pembuatan manifest | pembuatan atom · pemeriksaan frontmatter · skor · gerbang promosi · ringkasan sesi |
| Jika baru mulai | Mulai di sini | Ambil yang perlu setelah kerangkanya berjalan |

---

## 📚 Buku

| | |
|---|---|
| 📖 **[AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id)** | Catatan membangun harness ini dari awal. 1.3 (memori · izin · pengaturan) · Bagian 21 (perbaikan diri) · Bagian 24 (operasional). Teks lengkap gratis di GitHub · 7 edisi bahasa |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, bahasa Korea) | Buku untuk pekerja kantor non-developer. Lampirannya adalah [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md) |

## 📜 Lisensi

MIT — [`LICENSE`](LICENSE). Bebas dipakai, diubah, dan dibagikan.
