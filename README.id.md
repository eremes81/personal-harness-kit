# Personal Harness Kit

**🌐 Bahasa:** [한국어 — Asli](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · **Bahasa Indonesia** · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

📖 Buku asal kit ini → **[AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id)** (teks lengkap gratis di GitHub)

> Harness pribadi untuk agen AI coding yang benar-benar dipakai seorang game designer berpengalaman 24 tahun, dengan data pribadi dan data perusahaan sudah dihapus.
> Setiap kali Anda berbicara dengan agen, harness ini memasukkan aturan yang relevan lebih dulu, mengingatkan bila retrospektif tertunda, meninggalkan catatan serah-terima saat percakapan dipadatkan, dan mendorong memori ke repositori privat secara otomatis.
> Folder yang sama langsung berjalan di **Claude Code · OpenAI Codex · Gemini CLI · Grok Build**.

---

## 0. Kit apa ini?

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md) | **personal-harness-kit** (repo ini) |
|---|---|---|
| Sifat | Kerangka terkecil, dibuat sebagai lampiran buku | Edisi publik dari harness yang benar-benar dipakai penulis |
| Hook | 2 (injeksi memori · pengingat retro) | 5 (+ peran sesi · sinkron repo memori · serah-terima saat pemadatan) |
| Skill | tidak ada | 9 (termasuk retro · promosi atom) |
| Jika baru mulai | Mulai dari sana | Ambil yang perlu setelah kerangkanya berjalan |

## 1. Isi

**Hook** (`.claude/hooks/`)

| Berkas | Kapan | Fungsi |
|---|---|---|
| `inject_memory.py` | Setiap prompt | Mencari memori (atom) yang cocok dengan percakapan lewat regex di `memory/_jit_manifest.json` lalu memasukkannya lebih dulu |
| `retro_check.py` | Awal sesi | Mengingatkan bila retrospektif terakhir sudah tertunda |
| `role_line.py` | Awal sesi | Menambahkan satu baris peran sesi ini (hub · menulis · sekali jalan) → `memory/rnr.md` |
| `hub_git_sync.py` | Awal · akhir sesi | Commit · push folder memori ke repo git **privat**. Bila remote lebih maju, tidak push dan memberi peringatan |
| `compact_handoff.py` | Sebelum · sesudah pemadatan, setelah memakai alat | Menyimpan catatan sebelum pemadatan dan memasukkan kembali hal yang perlu dilanjutkan sesudahnya (khusus Claude Code) |

**Skill** (`.claude/skills/`)

| Skill | Fungsi |
|---|---|
| `session-end` | Penutupan sesi 5 langkah — retro · cek memori · perbaikan skill · verifikasi · serah-terima |
| `retro` | Retrospektif harian · mingguan · bulanan; temuan berulang → atom pending → diukur → atom resmi |
| `session-recovery` | Sesi baru mengambil alih sesi yang terputus |
| `verify-gate` | Verifikasi tiga lapis sebelum output AI masuk ke keputusan, data, atau laporan |
| `honest-prompt` | Memeriksa prompt instruksi kerja |
| `decision-track` | Mencatat keputusan sebagai kartu (id · penanggung jawab · alasan) |
| `meeting-to-decisions` | Mengambil keputusan dari notulen rapat |
| `tool-curate` | Audit alat dan skrip yang tidak terpakai |
| `verified-handoff-backup` | Cadangan dan serah-terima yang terverifikasi |

**Aturan · templat memori · alat**

- `CLAUDE.md` — aturan kerja tetap. Ini aturan yang benar-benar dipakai penulis, hanya rincian kejadiannya yang dihapus. `AGENTS.md` · `GEMINI.md` adalah salinan otomatis.
- `memory/` — indeks (`MEMORY.md`), 3 contoh atom, 1 contoh atom pending (menunggu promosi), tabel peran sesi (`rnr.md`), daftar injeksi (`_jit_manifest.json`), templat retro. **Semuanya contoh fiktif (bahasa Korea).**
- `tools/kit_selfcheck.py` — pemeriksaan mandiri yang benar-benar menjalankan hook dengan kontrak keempat alat.
- `tools/jit_check.py` — memeriksa daftar injeksi.
- `tools/sync_agent_docs.py` — menyinkronkan salinan berkas instruksi.
- `SCHEMA.md` — struktur frontmatter (YAML) dan nilai yang diizinkan untuk atom, retro, dan daftar injeksi.
- `tools/new_atom.py` — membuat atom baru (termasuk frontmatter dan satu baris indeks).
- `tools/build_manifest.py` — membangun ulang daftar injeksi dari blok `jit:` di frontmatter atom.
- `tools/lint_frontmatter.py` — memeriksa frontmatter (kolom wajib · nilai yang diizinkan · nama · regex · tautan · nama berkas retro).
- `tools/atom_autoscore.py` — memberi skor ulang atom berdasarkan seberapa sering dan seberapa baru ia muncul lagi di retro.
- `tools/extract_session_digest.py` · `tools/retro_inbox.py` — merangkum transkrip hari itu dan kotak masuk retro menjadi satu halaman · menambah satu baris ke kotak masuk (bahan retro).
- `.claude/commands/` — 6 perintah: `memory` · `memory-optimize` · `scan-pii` · `clean-repo` · `explain` · `sync` (cek repo memori privat).
- `.claude/statusline.py` — baris status (bar pemakaian konteks, Claude Code).

## 2. Cara pakai (buka foldernya)

1. Python 3.8+ dan git.
2. Clone repo ini lalu jalankan agen di folder tersebut.

| Alat | Berkas instruksi | Konfigurasi hook | Sekali di awal |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | Buka folder |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | Jalankan `codex` di folder → setujui mempercayai hook proyek |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (hook prompt bernama `BeforeAgent`) | Jalankan `gemini` di folder |
| **Grok Build** | `AGENTS.md` | Membaca `.claude/settings.json` apa adanya | `grok` → `/hooks-trust` |

3. Cek:
   - Jalankan `python tools/kit_selfcheck.py` dan pastikan semua item ✅.
   - Tanyakan ke agen 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」. Contoh memorinya berbahasa Korea, jadi coba dengan kalimat Korea ini. Jika contoh memori muncul lebih dulu, berarti berhasil.

- Keempat alat memakai kontrak hook yang sama: JSON masuk lewat stdin, lalu `hookSpecificOutput.additionalContext` di JSON stdout ditambahkan ke konteks. Karena itu berkas hook hanya satu set; yang berbeda per alat hanya nama berkas konfigurasi dan berkas instruksi.
- Claude Code menemukan skill sendiri. Alat lain membaca daftar skill di akhir `AGENTS.md` · `GEMINI.md` lalu mengikuti `SKILL.md`.
- `compact_handoff.py` memakai event pemadatan dan format transkrip Claude Code, jadi hanya didaftarkan untuk Claude Code. Di alat lain ia berhenti tanpa melakukan apa pun.

## 3. Jadikan milik Anda

1. Hapus contoh di `memory/` dan tulis aturan, keputusan, dan umpan balik Anda sendiri, satu per atom. Buat atom baru dengan `python tools/new_atom.py <type> <name> "<satu baris>" --regex "<kondisi>"`, lalu perbarui dan periksa dengan `python tools/build_manifest.py` → `python tools/lint_frontmatter.py` → `python tools/jit_check.py`. Struktur frontmatter ada di `SCHEMA.md`; langkah retro dan promosi ada di skill `retro`.
2. Ubah `CLAUDE.md` menjadi aturan Anda, lalu jalankan `python tools/sync_agent_docs.py`.
3. Untuk menyimpan memori secara privat, jalankan `git init` di dalam `memory/` dan tambahkan remote **privat**. `hub_git_sync.py` akan push di setiap awal dan akhir sesi. ⚠ Jangan commit memori pribadi ke fork kit publik ini.
4. Untuk memakai peran sesi, isi `CLAUDE_ROLE` di skrip peluncur (mis. `집허브` = hub). Tabel peran ada di `memory/rnr.md`.

**Instalasi global** (dipakai dari folder mana pun)

- Salin hook ke `~/.claude/hooks/` dan gabungkan `global-settings.example.json` ke `~/.claude/settings.json`.
- Simpan memori di `~/.claude/projects/<kunci proyek>/memory/` dan isi `CLAUDE_MEMORY_PROJECT_KEY` dengan nama folder itu. Untuk lokasi lain pakai `HARNESS_MEMORY_DIR`.
- Urutan pencarian memori: `HARNESS_MEMORY_DIR` → `memory/` di dalam kit → `memory/` di folder yang dibuka → `~/.claude/projects/<kunci>/memory/`

## 4. Buku

- 📖 **[AI dan Claude Code untuk Praktik Game Design](https://github.com/eremes81/game-design-ai-practice-id)** — catatan membangun harness ini dari awal (1.3 memori · izin · pengaturan, Bagian 21 perbaikan diri, Bagian 24 operasional). Teks lengkap gratis di GitHub · 7 edisi bahasa.
- 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, bahasa Korea) — buku untuk pekerja kantor non-developer. Lampirannya adalah [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.id.md).

## 5. Lisensi

MIT — lihat `LICENSE`. Bebas dipakai, diubah, dan dibagikan.
