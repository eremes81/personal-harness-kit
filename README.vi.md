<div align="center">

# 🧭 Bộ harness cá nhân · Personal Harness Kit

**Harness nạp đúng những quy tắc cần thiết cho tác tử lập trình AI, vào đúng lúc cần**

Phiên bản công khai của bộ harness mà một nhà thiết kế game với 24 năm trong nghề thực sự đang dùng, chỉ lược bỏ dữ liệu cá nhân và dữ liệu công ty.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB?logo=python&logoColor=white)
![dependencies](https://img.shields.io/badge/dependencies-stdlib%20only-brightgreen)
![Claude Code](https://img.shields.io/badge/Claude_Code-ready-D97757)
![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-ready-412991)
![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-ready-4285F4)
![Grok Build](https://img.shields.io/badge/Grok_Build-ready-000000)

**🌐 Ngôn ngữ:** [한국어 — Bản gốc](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [ไทย](README.th.md) · [Bahasa Indonesia](README.id.md) · **Tiếng Việt** · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

</div>

> [!TIP]
> 💛 **Nếu bộ kit này giúp ích cho bạn, hãy ủng hộ bằng cách mua sách** — [*AI Workflow for Game Designers*](https://www.amazon.com/dp/B0H421TWBM) (Amazon Kindle, bản tiếng Anh)
>
> 📖 **Cuốn sách sinh ra bộ kit này** — [AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en) (toàn văn miễn phí trên GitHub · 7 phiên bản ngôn ngữ, chưa có tiếng Việt)
> 🧰 **Nếu bạn mới bắt đầu**, bạn cũng có thể bắt đầu từ khung nhỏ nhất, [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) (tiếng Anh).
>
> 🥚 **Kênh YouTube của tác giả** — [AI-K-Eggman](https://www.youtube.com/@AI-K-Eggman) (một cách tiếp cận hài hước)

**Khi nào nên cho một quy tắc nghỉ hưu?** [Chạy lại một ví dụ thực tế](examples/rule-lifecycle/README.vi.md) với hook thật: một quy tắc kiểm tra dữ liệu xuất cũng bật lên khi dịch bảng thuật ngữ, rồi không còn xuất hiện ở yêu cầu đó sau khi được thay thế.

---

## 🚀 Bắt đầu nhanh trong 5 phút: kiểm chứng quy tắc đầu tiên

Hướng dẫn này giả định Claude Code đã được cài đặt. Hãy dùng một bản clone mới, không có hook toàn cục của kit hay bộ nhớ cá nhân.

```bash
git clone https://github.com/eremes81/personal-harness-kit.git
cd personal-harness-kit
python tools/kit_selfcheck.py
```

Chạy `claude` trong cùng thư mục và gửi mỗi câu lệnh trong một phiên mới.

| Câu lệnh | Kết quả mong đợi |
|---|---|
| `사이드 프로젝트 일정 공유 도구 어디까지 했지?` | Có `project_sample` |
| `오늘은 테스트만 합니다.` | Không có `project_sample` (`collab_rules` vẫn có thể xuất hiện) |

Hãy xem `additionalContext` trong [kết quả hook](https://code.claude.com/docs/en/hooks#debug-hooks), không phải câu trả lời của mô hình. Tự kiểm tra đạt không chứng minh rằng việc chèn thực tế đang hoạt động.

## ✨ Tổng quan

| | Tính năng | Tóm tắt một dòng |
|:-:|---|---|
| 🧠 | **Chỉ chèn những ký ức cần thiết, vào lúc cần** | Mỗi lần bạn nói chuyện với tác tử, nó tìm các quy tắc · quyết định · phản hồi (atom) phù hợp với cuộc trò chuyện và đưa cho AI trước |
| 🔁 | **Vòng lặp biến buổi nhìn lại (retro) thành quy tắc** | Một phát hiện được ghi nhận ít nhất ba lần mới đủ điều kiện xét làm ứng viên. Chỉ nâng thành quy tắc chính thức sau khi xác nhận nó giúp ích trong công việc thực tế |
| 📌 | **Không mất mạch khi cuộc trò chuyện bị nén** | Ngay trước khi một cuộc trò chuyện dài bị nén, nó lưu lại bản ghi, và sau khi nén nó chèn lại việc cần làm tiếp |
| 🔒 | **Bộ nhớ nằm trong kho riêng tư** | Tự động đẩy thư mục bộ nhớ lên một kho git riêng tư mỗi khi phiên bắt đầu và kết thúc |
| 🧭 | **Một dòng vai trò cho mỗi phiên** | Dù mở nhiều phiên cùng lúc, nó xác định rõ ai ghi các tệp dùng chung để các phiên không ghi đè lên nhau |
| 📚 | **Xếp tài liệu theo tầng** | Chia tài liệu kế hoạch · thiết kế thành các tầng từ nguyên tắc (L0) đến chi tiết triển khai (L3), và bộ kiểm tra phát hiện khi tầng bị đảo ngược hoặc tài liệu đã xác nhận dựa trên bản nháp |
| 📋 | **Sổ việc còn tồn** | Giữ mỗi việc chưa xong thành một tệp, và mỗi lần mở phiên sẽ hiện số lượng theo từng người trong một dòng. Không có bằng chứng thì không đóng được |
| 👥 | **Bộ nhớ dùng chung cho nhóm (tùy chọn)** | Chèn quy tắc của nhóm (`team_memory/`) cùng với quy tắc cá nhân, và khi phiên bắt đầu thì xác định phiên của ai rồi nạp phong cách làm việc của người đó. Nếu không xác định được, nó để AI hỏi |
| 🛡️ | **Chỉ chặn những thao tác không thể hoàn tác** | Trước một lệnh revert sẽ xóa các chỉnh sửa chưa commit, nó hiện các tệp sẽ mất và hỏi xác nhận |
| 🧪 | **Bộ kit tự kiểm tra chính nó** | Chạy các hook với định dạng đầu vào thực tế của bốn công cụ, và kiểm tra rằng đầu vào cố tình làm hỏng cũng bị phát hiện |

---

## 🤔 Vì sao làm ra bộ kit này

Dù bạn viết bao nhiêu quy tắc cho AI, **một quy tắc không bao giờ được đọc thì cũng như không tồn tại.**

Theo đo đạc của tác giả: khi tệp quy tắc vượt quá 50.000 ký tự, nó bị cắt ở giới hạn chèn (6.000 ký tự), và **89% phần cuối chưa từng đến được AI lần nào.** Vì vậy, thay vì viết thêm quy tắc, tác giả chuyển sang chỉ chèn những quy tắc cần thiết, vào đúng lúc cần. Sau đó các buổi nhìn lại kiểm tra lại mỗi quy tắc đến từ đâu và còn đúng hay không. Bộ kit này gói hai việc đó lại: **"chèn đúng lúc" và "sửa qua buổi nhìn lại".**

---

## 🗺️ Một ngày diễn ra thế nào

```mermaid
flowchart LR
    A([🌅 Bắt đầu phiên]) --> B[Một dòng vai trò<br/>role_line]
    A --> C[Nhắc buổi nhìn lại quá hạn<br/>retro_check]
    A --> D[Đồng bộ kho bộ nhớ<br/>hub_git_sync]
    A --> L[Việc còn tồn trong một dòng<br/>open_items_line]
    A --> T[Thành viên nhóm · phong cách làm việc<br/>team_line]
    B & C & D & L & T --> E{{💬 Mỗi lần bạn nói chuyện với nó}}
    E --> F[Chèn các atom phù hợp<br/>inject_memory]
    F --> G[Làm việc]
    G -->|revert| S[Xác nhận revert<br/>revert_guard]
    S --> G
    G -->|Khi cuộc trò chuyện dài ra| H[Ghi lại trước khi nén · bàn giao sau khi nén<br/>compact_handoff]
    H --> G
    G -->|“kết thúc phiên”| I[session-end<br/>tổng kết 5 bước]
    I --> J[retro<br/>nhìn lại hằng ngày · ứng viên nâng cấp]
    J --> K([🌙 Kết thúc phiên → đẩy lên kho])
```

---

## 📦 Thành phần

### 🪝 Hook — cơ chế tự chạy vào những thời điểm định sẵn (`.claude/hooks/`)

| Hook | Khi nào | Làm gì | Công cụ |
|---|---|---|---|
| `inject_memory.py` | Mỗi câu lệnh | Tìm các atom (cá nhân · nhóm) phù hợp với cuộc trò chuyện và chèn trước | Cả bốn công cụ |
| `retro_check.py` | Bắt đầu phiên | Báo cho bạn nếu buổi nhìn lại gần nhất đã quá hạn hơn 7 ngày | Cả bốn công cụ |
| `role_line.py` | Bắt đầu phiên | Một dòng nêu vai trò của phiên này | Cả bốn công cụ |
| `hub_git_sync.py` | Bắt đầu · kết thúc phiên | Commit · đẩy thư mục bộ nhớ lên kho riêng tư | Bắt đầu = cả bốn công cụ · kết thúc = Claude Code |
| `compact_handoff.py` | Trước · sau khi nén, sau câu trả lời · lần dùng công cụ | Ghi lại và bàn giao để chuẩn bị cho việc nén | Claude Code |
| `open_items_line.py` | Bắt đầu phiên | Đếm các việc đang mở trong sổ việc còn tồn theo từng người và thông báo trong một dòng | Cả bốn công cụ |
| `team_line.py` | Bắt đầu phiên | Nếu có bộ nhớ nhóm, xác định phiên của ai và nạp phong cách làm việc của người đó (nếu không, để AI hỏi) | Cả bốn công cụ |
| `revert_guard.py` | Trước khi chạy một lệnh | Nếu đó là lệnh revert xóa các chỉnh sửa chưa commit (`git restore` · `reset --hard` · `clean -f` · `svn revert`, v.v.), hiện các tệp sẽ bị xóa và hỏi xác nhận | Claude Code |

<details>
<summary><b>🧠 inject_memory.py — chỉ chèn những ký ức cần thiết, vào lúc cần</b></summary>

- Mỗi atom trong `memory/_jit_manifest.json` có một biểu thức chính quy (`regex`) và một điểm số (`score`). Nó chọn **tối đa 3** atom (`max_matches`) có regex khớp với câu lệnh, theo thứ tự điểm, và gắn nội dung của chúng vào cuộc trò chuyện **tối đa 6.000 ký tự** (`max_atom_body`).
- Nếu bạn đặt điểm theo vai trò (`scores: {orchestrator, worker}`), nó chọn khác nhau tùy theo `MEMORY_INJECT_ROLE`. Ở vai trò có điểm từ 0 trở xuống, atom không được chèn.
- Quy tắc thường trực dùng regex `"."`. Khi `reinject_every` bằng 0, quy tắc được chèn ở mỗi lượt. Với giá trị mẫu 20, atom đã chèn sẽ được xét lại sau 20 lượt trong cùng phiên. Atom có điểm kế tiếp được dùng vào chỗ trống. Khi nén hoặc xóa hội thoại, lịch sử chèn được đặt lại.
- Mỗi lần chèn tối đa 9.000 ký tự (`max_total_chars`). Nếu không đủ chỗ, lấy trước 1.000 ký tự đầu (`overflow_head_chars`) của mỗi atom rồi điền phần còn lại theo thứ tự điểm. Atom bị cắt có kèm đường dẫn đến tệp đầy đủ. Chỉ khi cả phần đầu cũng không vừa mới ghi tên, mô tả và đường dẫn trên một dòng. Claude Code [lưu đầu ra dài hơn 10.000 ký tự vào tệp và chỉ hiển thị 2.000 ký tự đầu](https://code.claude.com/docs/en/hooks). `tools/delivery_audit.py` đếm số quy tắc bị mất.
- Thông báo tự động như khi tác vụ nền hoàn tất sẽ không kích hoạt chèn (`skip_machine_prompts`).
- Việc gì được chèn và lúc nào được ghi trong `.claude/hooks/_injection_log.txt` (không tải lên kho công khai). Nhật ký chỉ có tên quy tắc, thời điểm và số ký tự, **không có nội dung yêu cầu của bạn**. Từ v0.5.1 trở về trước, 80 ký tự đầu của yêu cầu cũng được lưu; hãy xóa tệp này nếu không cần nhật ký cũ.
- Nếu đầu vào rỗng hoặc hỏng, nó không làm gì và lặng lẽ thoát. Nó không bao giờ chặn phiên.
</details>

<details>
<summary><b>🔁 retro_check.py — nhắc buổi nhìn lại quá hạn</b></summary>

- Khi một phiên mở ra, nó xem ngày của buổi nhìn lại gần nhất trong `memory/retro/`.
- Nếu đã hơn 7 ngày (`STALE_DAYS`) không có buổi nào, nó thêm dòng "Buổi nhìn lại đã quá hạn" vào ngữ cảnh. Buổi nhìn lại là kênh duy nhất để harness này tự cải thiện, nên nó báo ngay khi bị bỏ lỡ.
</details>

<details>
<summary><b>🧭 role_line.py — vai trò của phiên</b></summary>

- Nếu bạn mở phiên với `CLAUDE_ROLE` được đặt trong script khởi chạy (ví dụ `집허브` (trung tâm) · `집필` (viết)), dòng đầu tiên cho bạn biết trong một dòng phiên đó được phép ghi những gì.
- Bảng vai trò nằm trong `memory/rnr.md` (một ví dụ). Với các quy tắc như "chỉ phiên trung tâm mới ghi các chỉ mục dùng chung (MEMORY.md · danh sách chèn · chỉ mục buổi nhìn lại · skill toàn cục)", các phiên mở cùng lúc không ghi đè lên nhau.
</details>

<details>
<summary><b>🔒 hub_git_sync.py — kho bộ nhớ riêng tư</b></summary>

- Nếu thư mục bộ nhớ là một kho git, nó chạy commit → fetch → push mỗi khi phiên bắt đầu và kết thúc.
- **Nó không bao giờ pull hay rebase.** Nó giả định chỉ có một nơi ghi, nên nếu kho từ xa có commit mà nó không biết, nó không đẩy mà chỉ đưa ra cảnh báo.
- Nó có khóa phiên đồng thời (10 phút), tự dọn `index.lock` cũ hơn 5 phút, giới hạn 20 giây cho mỗi lệnh git, và chặn lời nhắc xác thực.
- Nếu staging hoặc commit thất bại thì dừng push. Nếu trùng với remote thì báo không thay đổi. Chỉ cập nhật thời điểm push thành công khi nhánh trên remote thực sự thay đổi. Số chưa gửi được tính theo commit. Phiên vẫn tiếp tục nếu có lỗi. Ví dụ `이번 시작: 변경 없음 — 원격과 동일 · 미전송 커밋 0`.
</details>

<details>
<summary><b>📌 compact_handoff.py — không mất mạch khi nén (Claude Code)</b></summary>

- `gate` (sau câu trả lời · lần dùng công cụ): khi ngữ cảnh đầy gần đến mức tự động nén, nó yêu cầu AI "viết bản bàn giao trước".
- `snapshot` (ngay trước khi nén): lưu một bản tóm tắt trích nguyên văn chỉ dẫn của người dùng · các tệp đã sửa · các commit, kèm một bản sao của bản ghi hội thoại. Nó không chặn việc nén.
- `resume` (sau khi nén): chỉ đến bản bàn giao đã viết, hoặc nếu chưa có thì để AI viết một bản từ bản tóm tắt.
- Việc nén xảy ra khi bạn vắng mặt cũng được `snapshot` + `resume` xử lý. Tự kiểm tra = `.claude/hooks/test_compact_handoff_after_compact.py`.
- Bản bàn giao đã xong được đóng cùng với bằng chứng qua `tools/handoff_close.py` (mục 📋 bên dưới).
</details>

<details>
<summary><b>🛡️ revert_guard.py — chỉ chặn những thao tác không thể hoàn tác (Claude Code)</b></summary>

- Bộ kit này phát triển quy tắc qua các buổi nhìn lại thay vì áp đặt từ trên xuống. **Thao tác không thể hoàn tác** là ngoại lệ: máy chặn chúng.
- `revert_guard`: **chỉ hỏi khi** đối tượng của lệnh revert có chỉnh sửa chưa commit. Nếu không có gì để xóa, nó không xuất gì cả. Nó hiện trạng thái · thời điểm sửa cuối · kích thước của từng tệp, để bạn kiểm tra xem có lẫn chỉnh sửa của phiên khác hay người khác không. Nếu không xác định trước được đối tượng (biến · thay thế lệnh), nó hỏi; khi chạy không người giám sát (`HARNESS_UNATTENDED=1`), nó chặn.
- Nó không coi nội dung heredoc · chữ trong dấu ngoặc kép (thông điệp commit, v.v.) là lệnh, và nếu một lần kiểm tra chết vì ngoại lệ, nó để lại một dòng trên stderr và cho lệnh đi qua (để một hook hỏng không chặn mọi lệnh). Phân tích lệnh dùng chung = `_shell.py`.
</details>

### 🧰 Skill — quy trình AI làm theo cho phù hợp tình huống (`.claude/skills/`)

| Skill | Khi nào dùng | Làm gì |
|---|---|---|
| `session-end` | "kết thúc phiên", "tổng kết", "nhìn lại" | Tổng kết năm bước — nhìn lại hằng ngày → kiểm tra atom → tự cải thiện skill → kiểm chứng → bàn giao · dọn chỉ mục |
| `retro` | "nhìn lại hằng tuần", "nâng cấp atom" | Nhìn lại hằng ngày · tuần · tháng và cổng nâng cấp (mục 🔁 bên dưới) |
| `session-recovery` | "phiên của tôi bị ngắt" | Lấy tin nhắn của người dùng · bản tóm tắt nén · báo cáo cuối từ phiên bị ngắt để phiên mới tiếp quản |
| `verify-gate` | Trước khi đưa kết quả của AI vào báo cáo | Kiểm tra ba lớp: AI tự kiểm chứng → grep tất định → con người |
| `honest-prompt` | Khi viết chỉ dẫn công việc | Dựng · kiểm tra câu lệnh theo bốn ô: ngữ cảnh · định dạng đầu ra · không bịa đặt · yêu cầu kiểm chứng |
| `decision-track` | "Chuyện này mình đã quyết chưa?" | Ghi quyết định thành thẻ (id · người phụ trách · lý do) và truy ngược những gì chúng ảnh hưởng |
| `meeting-to-decisions` | Sắp xếp biên bản họp | Trích bốn trường — quyết định · người phụ trách · lý do · việc tiếp theo — và loại bỏ mục không có người phụ trách |
| `tool-curate` | Khi có quá nhiều công cụ | Chấm điểm mức sử dụng từ lịch sử quản lý phiên bản và chọn ứng viên cần dọn |
| `verified-handoff-backup` | Khi sao lưu · bàn giao ra ngoài | So sánh bản gốc ↔ bản sao lưu bằng SHA256 để phát hiện bản sao lưu cũ |

### 🛠️ Công cụ (`tools/`) · lệnh (`.claude/commands/`) · dòng trạng thái

| Công cụ | Làm gì |
|---|---|
| `new_atom.py` | Tạo atom mới từ mẫu frontmatter và thêm một dòng vào chỉ mục `MEMORY.md` · với `--team` thì tạo trong bộ nhớ nhóm |
| `build_manifest.py` | Dựng lại danh sách chèn (`_jit_manifest.json`) từ khối `jit:` trong frontmatter của mỗi atom · `--check` báo chỗ không khớp |
| `lint_frontmatter.py` | Kiểm tra frontmatter — trường bắt buộc · giá trị cho phép · name = tên tệp · regex · liên kết `related` · tên tệp buổi nhìn lại |
| `jit_check.py` | Kiểm tra danh sách chèn — đường dẫn hỏng · atom chưa đăng ký · regex · thiếu mục chỉ mục · độ dài nội dung · chỗ cho quy tắc thường trực · độ dài mỗi lần chèn (giới hạn 10.000 ký tự) · điều kiện ngắn khớp bên trong từ khác |
| `atom_autoscore.py` | Chấm lại điểm atom theo tần suất xuất hiện lại trong buổi nhìn lại · độ mới · trọng số thủ công · bảo vệ atom mới · suy giảm theo thời gian |
| `rule_report.py` | Báo cáo số lần chèn của từng quy tắc · lượng văn bản đã chèn · quy tắc chưa từng được chèn · quy tắc đã đến ngày xem lại (`review_after`) · các cặp có thể mâu thuẫn (chỉ đọc) |
| `delivery_audit.py` | Đọc nhật ký phiên để đếm số lần thay bằng bản xem trước, tỷ lệ nhận từng atom và số hook đầu phiên hết thời gian chờ (chỉ đọc, chỉ xuất tên và số liệu) |
| `extract_session_digest.py` | Tóm tắt bản ghi hội thoại trong ngày và hộp thư buổi nhìn lại trên một trang (tư liệu cho buổi nhìn lại hằng ngày) |
| `retro_inbox.py` | Thêm một dòng vào hộp thư buổi nhìn lại cho công việc · quyết định diễn ra ngoài cuộc trò chuyện |
| `sync_agent_docs.py` | Đồng bộ `CLAUDE.md` → bản sao `AGENTS.md` · `GEMINI.md` (+ danh sách skill) |
| `new_doc.py` | Tạo tài liệu theo tầng với mẫu frontmatter và các mục theo từng tầng (mục đầu tiên = 「의도」 (ý định)) |
| `lint_docs.py` | Kiểm tra tài liệu — trường bắt buộc · giá trị cho phép · tầng bị đảo (tài liệu cha không ở tầng cao hơn) · tham chiếu đến tài liệu không tồn tại · thông báo khi lấy bản nháp làm căn cứ |
| `doc_index.py` | Dựng lại mục lục theo tầng và sơ đồ phân cấp (Mermaid) trong `docs/INDEX.md` từ frontmatter · `--check` |
| `doc_status.py` | Nâng cấp tài liệu (bản nháp → đã xác nhận) · cho nghỉ hưu (→ superseded · deprecated) — kiểm tra các cổng (cha · refs đã xác nhận · không có mục trống · không có việc còn tồn · cùng tầng), rồi chuyển parent · refs của tài liệu con và dựng lại mục lục · mặc định chỉ xem trước |
| `open_items.py` | Sổ việc còn tồn — thêm · chờ · đóng kèm bằng chứng · liệt kê · kiểm tra · dòng khi bắt đầu phiên |
| `handoff_close.py` | Chuyển tài liệu bàn giao đã xong vào `_completed/` sau khi kiểm tra các trường bằng chứng |
| `kit_selfcheck.py` | Tự kiểm tra toàn bộ kit |

- **6 lệnh**: `memory` (xem · tìm · thêm ký ức) · `memory-optimize` (chẩn đoán liên kết hỏng · trùng lặp · tệp mồ côi) · `scan-pii` (quét dữ liệu cá nhân) · `clean-repo` · `explain` · `sync` (kiểm tra kho bộ nhớ riêng tư)
- **Dòng trạng thái** `.claude/statusline.py`: vẽ thanh mức dùng ngữ cảnh ở đầu bên phải (🟩 dưới 50% · 🟨 dưới 80% · 🟥 trên mức đó) và số token (Claude Code).

### 🧠 Bộ nhớ — atom và buổi nhìn lại (`memory/`)

```
memory/
├── MEMORY.md               # chỉ mục — đọc ở mọi phiên. chỉ con trỏ một dòng
├── collab_rules.md         # atom: quy tắc làm việc thường trực (luôn được chèn)
├── user_preferences.md     # atom: thông tin · sở thích người dùng
├── project_sample.md       # atom: công việc đang làm
├── rnr.md                  # atom: bảng vai trò phiên
├── pending-…md             # atom chờ nâng cấp (không được chèn)
├── _jit_manifest.json      # danh sách chèn — do build_manifest.py tạo
├── open_items/             # sổ việc còn tồn — mỗi việc một tệp
└── retro/
    ├── daily/YYYY-MM-DD.md # nhìn lại hằng ngày (+ inbox/ hộp thư buổi nhìn lại)
    ├── weekly/YYYY-Www.md  # nhìn lại hằng tuần
    └── YYYY-MM.md          # nhìn lại hằng tháng
```

Mỗi atom chỉ chứa một quy tắc. Frontmatter trông như sau (đặc tả đầy đủ = [`SCHEMA.md`](SCHEMA.md)).

```yaml
---
name: project_sample                 # giống tên tệp
description: "Dự án hư cấu — mục tiêu · quyết định · tệp đầu vào"
metadata: {node_type: memory, type: project}   # user | feedback | project | reference
status: pending                      # (tùy chọn) không được chèn khi đang chờ nâng cấp
jit:                                 # (tùy chọn) nếu có, nó vào danh sách chèn
  regex: "사이드 프로젝트|일정 공유"
  score: 70
created: 2026-01-05                  # (tùy chọn) dùng để chấm điểm
---
```

> Các atom · buổi nhìn lại ví dụ **đều là hư cấu** và được viết bằng tiếng Hàn. Hãy xóa chúng và điền nội dung của bạn.

### 📚 Tầng tài liệu (`docs/`)

Xếp tài liệu kế hoạch · thiết kế theo tầng. Một tài liệu ở tầng dưới bắt nguồn từ một tài liệu ở tầng ngay phía trên (`parent`). Bốn ví dụ được viết quanh một "Dự án phụ A" hư cấu.

| Tầng | Ghi lại gì | Ví dụ |
|---|---|---|
| `L0` | Nguyên tắc không thay đổi · những gì sẽ không làm | `L0_vision.md` |
| `L1` | Quy tắc cơ bản · công thức · giá trị | `L1_rules.md` |
| `L2` | Đặc tả của một hệ thống | `L2_calendar.md` |
| `L3` | Chi tiết triển khai của một màn hình · tính năng | `L3_weekly_view.md` (bản nháp) |
| `meta` | Dùng để quản lý tài liệu | — |

```yaml
---
name: L2_calendar        # giống tên tệp
title: "Đặc tả màn hình lịch"
layer: L2                # L0 | L1 | L2 | L3 | meta
status: confirmed        # draft | confirmed | superseded | deprecated
updated: 2026-01-05
parent: L1_rules         # phải là tài liệu ở tầng cao hơn — bộ kiểm tra chặn nếu bị đảo
refs: [L0_vision]        # tài liệu căn cứ — báo cho bạn nếu tài liệu đã xác nhận dựa trên bản nháp
---
```

- `new_doc.py` tạo mẫu, `lint_docs.py` kiểm tra, và `doc_index.py` viết lại [`docs/INDEX.md`](docs/INDEX.md) (mục lục theo tầng + sơ đồ phân cấp). Trạng thái không sửa bằng tay: `doc_status.py` nâng cấp (bản nháp → đã xác nhận: chỉ khi parent · refs đã xác nhận và không có mục trống · việc còn tồn) và cho nghỉ hưu (→ superseded · deprecated: chuyển parent · refs của tài liệu con sang tài liệu thay thế). Đặc tả đầy đủ = [`SCHEMA.md`](SCHEMA.md) §6.
- Khi nói đến tài liệu, atom `doc_layer_rules` được chèn, nên AI viết tài liệu theo cùng quy tắc.

### 📋 Sổ việc còn tồn (`memory/open_items/`) · đóng bàn giao

- Việc không làm xong trong một phiên không viết ở cuối bản bàn giao · buổi nhìn lại; nó vào sổ thành một tệp. Frontmatter ghi ai sẽ giải quyết (`me` · `ai` · `check` · `other:<ai đó>`), trạng thái (`open` · `waiting` · `done` · `dropped`), điều kiện đang chờ (`until`), và bằng chứng để đóng (`resolved_by`).
- Khi mở phiên, dòng `[남은 일] 열린 3: AI 몫 1 · 내 판단 1 · 직접 확인 1 · 먼저 볼 것 = …` sẽ xuất hiện. Các việc được đánh dấu ưu tiên (`priority: high`) đứng trước thứ tự cũ nhất trước.
- Tài liệu bàn giao đã xong được đóng bằng cách ghi `status: resolved | registered | closed | superseded` và trường bằng chứng, rồi chạy `tools/handoff_close.py <bàn giao> --apply`. Nếu là `registered`, nó chỉ đóng khi việc trong sổ mà nó trỏ tới thực sự tồn tại. Đặc tả đầy đủ = [`SCHEMA.md`](SCHEMA.md) §7.

### 👥 Bộ nhớ nhóm (`team_memory/`, tùy chọn)

- Chỉ bật khi nhiều người dùng chung một harness. Đặt `team_memory/` trong kho dự án để mọi người cùng kéo về. `memory/` cá nhân vẫn là của riêng mỗi người. Nó bắt nguồn từ thư mục cùng tên trong [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md); bộ kit này thêm phần công cụ (chèn · kiểm tra · dòng khi bắt đầu phiên). **Mặc định nó tắt.** Sao chép ví dụ của kit (`examples/team_memory/`) thành `team_memory/` ở gốc dự án và thay thành viên hư cấu cùng các quy tắc ví dụ để bật nó.
- **Atom nhóm (`atoms/`)** dùng cùng frontmatter với atom cá nhân. Hook chèn đọc cùng lúc danh sách chèn cá nhân và nhóm, và chèn atom nhóm có đánh dấu `[팀]` (nhóm). Tạo atom nhóm mới bằng `python tools/new_atom.py … --team` (phạm vi team · điểm 60); `build_manifest.py` dựng danh sách cá nhân và nhóm riêng biệt.
- **Dòng khi bắt đầu phiên (`team_line`)** dùng `users.md` để xác định phiên của ai và nạp `context.md` của người đó. Nếu không có manh mối hoặc khớp từ hai manh mối trở lên, nó không đoán mà để AI hỏi. Đặt `HARNESS_TEAM_MEMBER` trên mỗi máy là cách chắc chắn nhất.
- **Quy tắc dùng chung (`shared/`)** không được chèn; hãy đọc khi cần. Chỉ sửa `shared/` · `atoms/` sau khi buổi nhìn lại đồng ý, và chỉ đọc thư mục của thành viên khác. Nâng quy tắc cá nhân thành quy tắc nhóm theo bước 7 của cổng nâng cấp trong skill nhìn lại. Chi tiết đầy đủ = [`SCHEMA.md`](SCHEMA.md) §8 · [`examples/team_memory/README.md`](examples/team_memory/README.md).

---

## 🔁 Vòng lặp biến buổi nhìn lại thành quy tắc

```mermaid
flowchart LR
    A[📝 Nhìn lại hằng ngày<br/>một dòng dưới “phát hiện lặp lại”] --> B{Hằng tuần: cùng phát hiện<br/>được ghi nhận ít nhất ba lần?}
    B -- Không --> A
    B -- Có --> C[⏳ atom chờ<br/>new_atom --pending]
    C --> D[🧪 Chạy 1–4 tuần<br/>ghi trong buổi nhìn lại xem có giúp ích không]
    D --> E{retro promote}
    E -- Nâng cấp --> F[✅ Atom đã nâng cấp<br/>khối jit · build_manifest]
    E -- Bỏ --> G[🗑️ Xóa, kèm một dòng lý do]
    E -- Giữ lại --> D
    F --> H[🧠 Tự động chèn từ phiên kế tiếp]
    H --> A
```

- **Một lần là ngẫu nhiên, hai lần vẫn có thể là ngẫu nhiên, ba lần là một khuôn mẫu.** Nếu bạn biến linh cảm thành quy tắc ngay, các quy tắc chưa kiểm chứng sẽ chồng chất cho đến khi không ai còn tin vào quy tắc nữa.
- Điểm do `atom_autoscore.py` chấm, công cụ đọc các buổi nhìn lại. Atom xuất hiện lại thường xuyên và gần đây sẽ lên đầu; atom lâu không dùng sẽ chìm xuống.
- Quy trình chi tiết nằm ở mục 4 của [skill `retro`](.claude/skills/retro/SKILL.md).

---

## 🚀 Bắt đầu

### 1) Mở thư mục — giống nhau cho cả bốn công cụ

```bash
git clone https://github.com/eremes81/personal-harness-kit
cd personal-harness-kit
python tools/kit_selfcheck.py      # sẵn sàng khi mọi mục đều ✅
```

| Công cụ | Tệp chỉ dẫn | Cấu hình hook | Chỉ lần đầu |
|---|---|---|---|
| **Claude Code** | `CLAUDE.md` | `.claude/settings.json` | Mở thư mục |
| **OpenAI Codex** | `AGENTS.md` | `.codex/hooks.json` | Chạy `codex` trong thư mục → chấp thuận tin cậy hook của dự án |
| **Gemini CLI** | `GEMINI.md` | `.gemini/settings.json` (chỉ hook câu lệnh có tên `BeforeAgent`) | Chạy `gemini` trong thư mục |
| **Grok Build** | `AGENTS.md` | Đọc nguyên `.claude/settings.json` | `grok` → `/hooks-trust` |

Hãy hỏi tác tử 「사이드 프로젝트 일정 공유 도구 어디까지 했지?」. Bộ nhớ mẫu viết bằng tiếng Hàn, nên hãy thử với câu tiếng Hàn này. Kiểm tra đạt nếu đầu ra của hook có atom mẫu (`project_sample`); các atom khác có thể đứng trước.

> [!NOTE]
> Cả bốn công cụ theo cùng một quy ước: "nhận JSON qua stdin, và thêm `hookSpecificOutput.additionalContext` từ JSON trên stdout vào ngữ cảnh." Vì vậy chỉ có một bộ tệp hook; chỉ tên tệp cấu hình và tệp chỉ dẫn là khác nhau theo công cụ. Claude Code tự tìm skill; các công cụ khác xem danh sách skill ở cuối `AGENTS.md` · `GEMINI.md`, rồi đọc và làm theo `SKILL.md`.

**Tính năng thử nghiệm (tùy chọn):** [chọn ID quy tắc từ mô tả rồi lấy nội dung đã chọn](README.en.md#experimental-rule-catalog) (hướng dẫn tiếng Anh). Tính năng này không bật mặc định.

### 2) Biến nó thành của bạn

```bash
# ① tạo atom mới → ② cập nhật danh sách chèn → ③ kiểm tra
python tools/new_atom.py feedback report_table_first "보고는 변경 요약 표로 끝낸다" --regex "보고|요약 표"
python tools/build_manifest.py
python tools/lint_frontmatter.py && python tools/jit_check.py

# nếu đã sửa quy tắc (CLAUDE.md), cập nhật các bản sao
python tools/sync_agent_docs.py

# đưa công việc làm ngoài cuộc trò chuyện vào hộp thư buổi nhìn lại
python tools/retro_inbox.py "회의에서 출시일을 3월로 확정"

# tài liệu: tài liệu mới → kiểm tra → mục lục → (sau khi điền các mục) nâng cấp · cho nghỉ hưu
python tools/new_doc.py L2 reminder "알림 사양" --parent L1_rules
python tools/lint_docs.py && python tools/doc_index.py
python tools/doc_status.py promote L2_reminder --apply
python tools/doc_status.py retire L2_calendar --by L2_calendar_v2 --apply

# việc còn tồn: thêm → đóng
python tools/open_items.py add backup-script "주 1회 백업 스크립트를 만든다" --owner ai
python tools/open_items.py close backup-script --by "커밋 abc1234"

# Khi dùng theo nhóm: tạo atom nhóm (sau khi buổi nhìn lại đồng ý) → làm mới các danh sách
cp -r examples/team_memory team_memory   # bật lên (một lần) — rồi thay thành viên hư cấu · quy tắc ví dụ
python tools/new_atom.py feedback team_review_before_merge "합치기 전 한 명이 읽는다" --regex "합치|병합" --team
python tools/build_manifest.py
```

> Tài liệu ví dụ (`docs/`) và việc còn tồn ví dụ (`memory/open_items/`) cũng là hư cấu. Nếu xóa chúng, dòng khi bắt đầu phiên · mục lục cũng trống theo (chạy `python tools/doc_index.py` một lần). Bộ nhớ nhóm ví dụ (`examples/team_memory/`) cũng là hư cấu và mặc định tắt.

**Để giữ bộ nhớ riêng tư**, chạy `git init` bên trong `memory/` và thêm một remote **riêng tư**. `hub_git_sync.py` sẽ đẩy nó mỗi khi phiên bắt đầu và kết thúc.

> [!WARNING]
> Đừng commit bộ nhớ cá nhân vào bản fork của bộ kit công khai này. `memory/` được thiết kế để giữ trong một kho riêng tư tách biệt (hộp thư buổi nhìn lại `memory/retro/daily/inbox/` đã có trong `.gitignore`).

### 3) Cài đặt toàn cục — dùng ở mọi thư mục

1. Sao chép `.claude/hooks/` · `.claude/statusline.py` vào `~/.claude/`, và skill · lệnh vào `~/.claude/skills/` · `~/.claude/commands/`.
2. Gộp `global-settings.example.json` vào `~/.claude/settings.json`.
3. Chạy các công cụ tài liệu · việc còn tồn · đóng bàn giao từ `tools/` trong thư mục kit (hook vẫn chạy mà không cần công cụ). Để phần hướng dẫn đóng bàn giao trỏ đến công cụ của kit, đặt `COMPACT_HANDOFF_CLOSE_SCRIPT` thành `<thư mục kit>/tools/handoff_close.py`.
4. Đặt bộ nhớ trong `~/.claude/projects/<khóa dự án>/memory/` và đặt `CLAUDE_MEMORY_PROJECT_KEY`. Khóa dự án là đường dẫn thư mục bạn mở Claude Code, trong đó mọi ký tự không phải chữ cái, chữ số và `-` được thay bằng `-` (ví dụ `D:\work\my-kit` → `D--work-my-kit`).

### ⚙️ Biến môi trường

| Tên | Ý nghĩa | Mặc định |
|---|---|---|
| `HARNESS_MEMORY_DIR` | Chỉ định trực tiếp thư mục bộ nhớ | — |
| `CLAUDE_MEMORY_PROJECT_KEY` | Tên thư mục bộ nhớ khi cài đặt toàn cục | — |
| `CLAUDE_ROLE` | Vai trò phiên (`memory/rnr.md`) | 단발 (một lần) |
| `MEMORY_INJECT_ROLE` | Vai trò chèn (`worker` · `orchestrator`) | `worker` |
| `HARNESS_INJECTION_LOG` | `off` tắt nhật ký chèn | bật (không kèm nội dung yêu cầu) |
| `HUB_REPO` · `HUB_LABEL` | Đường dẫn kho bộ nhớ · tên hiện ở dòng đầu | Thư mục bộ nhớ |
| `CLAUDE_TRANSCRIPT_DIR` | Thư mục bản ghi hội thoại mà bản tóm tắt phiên đọc | Tự phát hiện |
| `HARNESS_DOCS_DIR` | Chỉ định trực tiếp thư mục tài liệu | Thư mục đang mở → `docs/` của kit |
| `HARNESS_HANDOFF_DIR` | Thư mục nơi `handoff_close.py` tìm bản bàn giao theo tên | `~/.claude/personal/handoffs/` |
| `HARNESS_TEAM_DIR` | Chỉ định trực tiếp thư mục bộ nhớ nhóm (`off` để tắt) | `team_memory/` trong thư mục đang mở (tắt nếu không có) |
| `HARNESS_TEAM_MEMBER` | Tên thành viên nhóm của máy này (`team_memory/<tên>/`) — dòng khi bắt đầu phiên xem nó trước tiên | Manh mối thư mục làm việc trong `users.md` |
| `HARNESS_GUARD_ASK_OFF` | Tên các hook xác nhận được cho qua mà không hỏi (cách nhau bằng dấu phẩy, ví dụ `revert_guard`) | — |
| `HARNESS_UNATTENDED` | `1` nghĩa là chạy không người giám sát — chặn ở chỗ lẽ ra sẽ hỏi xác nhận | — |
| `COMPACT_HANDOFF_TEAM_REPO` và các biến khác | Chỉ khi bạn dùng quy ước bàn giao qua kho nhóm (`COMPACT_HANDOFF_CLOSE_SCRIPT` = công cụ đóng bàn giao, mặc định = `tools/handoff_close.py` của kit) | — |

Thứ tự tìm thư mục bộ nhớ: `HARNESS_MEMORY_DIR` → `memory/` trong kit → `memory/` trong thư mục đang mở → `~/.claude/projects/<khóa>/memory/`

---

## 🧪 Tự kiểm tra

Một lần chạy `python tools/kit_selfcheck.py` kiểm tra mọi thứ bên dưới. Các hook chạy trong một thư mục home tạm thời, nên không đụng đến `~/.claude` của máy này. Cùng bài kiểm tra đó cũng tự chạy trên Windows và Linux cho mỗi lần push và pull request (`.github/workflows/selfcheck.yml`). Nó kiểm tra hook bằng cách mô phỏng định dạng đầu vào của bốn công cụ; nó không cài đặt và kiểm chứng từng ứng dụng.

- **Cú pháp · cấu hình** — cú pháp của mọi `.py`, và JSON · đường dẫn tệp hook của 4 tệp cấu hình theo công cụ
- **Chạy thật dưới bốn công cụ** — chạy hook chèn với định dạng đầu vào của Claude Code · Codex · Gemini CLI · Grok Build (với Gemini, đến cả việc tên sự kiện `BeforeAgent` có được trả về nguyên vẹn không), và kiểm tra rằng đầu vào rỗng · JSON hỏng thoát lặng lẽ
- **Hook bắt đầu phiên · bàn giao khi nén** — đầu ra của vai trò · nhắc buổi nhìn lại · đồng bộ kho, và tự kiểm tra bàn giao khi nén
- **Hệ thống bộ nhớ** — kiểm tra frontmatter (kể cả việc có bắt được atom cố tình làm hỏng không), danh sách chèn = frontmatter của atom, kiểm tra chèn (kể cả việc atom chờ nâng cấp có chú thích ở cuối dòng không bị báo thiếu, và atom chưa có trong danh sách bị phát hiện), báo cáo điểm, kết nối skill nhìn lại, hộp thư → bản tóm tắt phiên
- **Báo cáo quy tắc** — đếm trực tiếp từ nhật ký do hook thật ghi, bỏ qua quy tắc chưa đến hạn và các cặp đã liên kết bằng `related`, bước kiểm tra frontmatter chặn ngày không hợp lệ, và nội dung yêu cầu trong nhật ký không lọt vào báo cáo
- **Hook an toàn · việc còn tồn** — 18 tình huống revert trong một kho git tạm (cái phải bắt và cái không được bắt), dòng khi bắt đầu phiên, kiểm tra frontmatter của sổ
- **Tầng tài liệu** — kiểm tra tài liệu (kể cả việc có bắt được tài liệu bị đảo tầng không), tài liệu mới → qua kiểm tra, mục lục = frontmatter, nâng cấp (có chặn mục trống · cha là bản nháp · việc còn tồn không) · cho nghỉ hưu (có chặn tài liệu thay thế ở tầng khác · bỏ tài liệu vẫn còn con không, và việc nghỉ hưu có chuyển parent của tài liệu con không)
- **Bộ nhớ nhóm** — mặc định tắt (không có quy tắc nhóm hay dòng thành viên trong một dự án cá nhân trống), chèn atom nhóm (chỉ với yêu cầu khớp · khi tắt), xác định người dùng khi bắt đầu phiên (hỏi khi không có hoặc có hai manh mối), `new_atom --team` → danh sách → kiểm tra, bộ kiểm tra có bắt được atom nhóm bị thiếu · related từ nhóm → cá nhân không
- **Cổng công khai** — email · số điện thoại · đường dẫn home cá nhân · token (kể cả tự kiểm tra rằng bộ kiểm tra thực sự bắt được chúng)

---

## 📁 Cấu trúc thư mục

```
personal-harness-kit/
├── CLAUDE.md · AGENTS.md · GEMINI.md   # quy tắc thường trực (bản gốc + bản sao tự sinh)
├── SCHEMA.md                           # cấu trúc frontmatter (YAML) — atom · buổi nhìn lại · tài liệu · việc còn tồn
├── .github/workflows/selfcheck.yml     # tự kiểm tra trên Windows · Linux cho mỗi push · PR
├── .claude/
│   ├── settings.json                   # hook · dòng trạng thái của Claude Code · Grok Build
│   ├── hooks/                          # 8 hook + phân tích lệnh dùng chung (_shell.py) + 2 tự kiểm tra
│   ├── skills/                         # 9 skill
│   ├── commands/                       # 6 lệnh
│   └── statusline.py
├── .codex/hooks.json                   # OpenAI Codex
├── .gemini/settings.json               # Gemini CLI
├── global-settings.example.json        # ví dụ cho cài đặt toàn cục
├── docs/                               # ví dụ tài liệu theo tầng (hư cấu) + mục lục tự sinh INDEX.md
├── memory/                             # ví dụ atom · buổi nhìn lại · việc còn tồn (hư cấu)
├── examples/                           # tình huống · ví dụ — chạy lại vòng đời quy tắc (rule-lifecycle/) · ví dụ bộ nhớ nhóm (team_memory/, mặc định tắt)
└── tools/                              # công cụ bộ nhớ · buổi nhìn lại · tài liệu · việc còn tồn và tự kiểm tra
```

---

## 🆚 Khác gì so với harness-starter-kit

| | [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) | **personal-harness-kit** |
|---|---|---|
| Là gì | Bộ khung nhỏ nhất, được tạo làm phụ lục của sách | Phiên bản công khai của harness tác giả thực sự đang dùng |
| Hook | 2 (chèn bộ nhớ · nhắc buổi nhìn lại) | 8 (+ vai trò phiên · đồng bộ kho bộ nhớ · bàn giao khi nén · việc còn tồn · xác nhận revert · dòng phiên của nhóm) |
| Skill · lệnh | Không có | 9 skill · 6 lệnh |
| Công cụ bộ nhớ | Ký ức mới · tạo manifest | Tạo atom · kiểm tra frontmatter · chấm điểm · cổng nâng cấp · bản tóm tắt phiên · sổ việc còn tồn · đóng bàn giao |
| Tài liệu | Không có | Tài liệu theo tầng (L0–L3) · kiểm tra · mục lục tự động · sơ đồ phân cấp |
| Bộ nhớ nhóm | `team_memory/` (chèn atom nhóm · quy tắc dùng chung · không gian riêng mỗi thành viên; xác định người dùng là chỉ dẫn trong CLAUDE.md) | Cùng tầng đó + danh sách chèn nhóm riêng · kiểm tra · hook bắt đầu phiên xác định người dùng |
| Nếu bạn mới bắt đầu | Bắt đầu với bộ này | Chỉ lấy những gì cần khi bộ khung đã chạy |

---

## 📚 Sách

| | |
|---|---|
| 📖 **[AI Workflow for Game Designers](https://github.com/eremes81/game-design-ai-practice-en)** (tiếng Anh) | Ghi chép quá trình xây dựng harness này từ đầu. 1.3 (bộ nhớ · quyền · thiết lập) · Phần 21 (tự cải thiện) · Phần 24 (vận hành). Toàn văn miễn phí trên GitHub · 7 phiên bản ngôn ngữ |
| 📕 **[직장인을 위한 AI 업무 설계의 기술](https://www.yes24.com/product/goods/196815993)** (Hanbit Media, 2026, tiếng Hàn) | Sách dành cho nhân viên văn phòng không phải lập trình viên. Phụ lục của sách là [harness-starter-kit](https://github.com/eremes81/harness-starter-kit/blob/main/README.en.md) |

## 📜 Giấy phép

MIT — [`LICENSE`](LICENSE). Tự do sử dụng, sửa đổi và chia sẻ.

Kiểm tra truyền quy tắc trên ứng dụng thực tế (tùy chọn): [quy trình và kết quả (tiếng Anh)](benchmarks/live_client/README.en.md)
