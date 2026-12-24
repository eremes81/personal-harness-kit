# Khi nào nên cho một quy tắc nghỉ hưu?

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Bahasa Indonesia](README.id.md) · **Tiếng Việt** · [ไทย](README.th.md) · [简体中文](README.zh-Hans.md) · [繁體中文](README.zh-Hant.md)

[← README của kho](../../README.vi.md)

**Một trường hợp thực tế khác:** [“Đã bật” không có nghĩa là “đang chạy”](case-enable.vi.md): một lỗi lặp lại ba lần, lấy từ các buổi nhìn lại riêng tư · cùng một yêu cầu trước và sau khi có quy tắc ứng viên · một quyết định đã nghỉ hưu quay trở lại và quy tắc được sửa vì chuyện đó

## Hồ sơ đã công bố cho thấy gì, và phần chạy lại bổ sung gì

Trong mục 3.1.4 của cuốn [*AI Workflow for Game Designers*](https://github.com/eremes81/game-design-ai-practice-en) (tiếng Anh), Minsoo Lee và Jihee Jo mô tả một lần kiểm tra trường `effect_id` trong dữ liệu kỹ năng. Báo cáo đầu tiên, dựa trên dữ liệu đã xuất, đánh dấu một dòng kỹ năng bị động có `effect_id: 0` là cần xem lại. Người thiết kế giải thích rằng trong dự án này, 0 là giá trị hợp lệ mang nghĩa “không có hiệu ứng”. Khi có quy tắc đó và dùng cùng đầu vào, mục kiểm tra (C) về giá trị rỗng hoặc bằng 0 chuyển **từ một vi phạm được báo cáo thành không có vi phạm nào**. Đây là kết quả trước và sau đã công bố của một dòng dữ liệu. Nó không chứng minh rằng lỗi ở các mục kiểm tra khác hay trong công việc về sau đã giảm.

Bài thực hành dưới đây là **một phần chạy lại mới, được dựng riêng** từ hồ sơ đã công bố đó. Nó không sao chép dữ liệu công ty hay các buổi nhìn lại thật, và cũng không phải là ghi chép cho thấy những quy tắc bên dưới từng được nâng cấp hay cho nghỉ hưu trong thực tế.

## So sánh trước và sau bằng cùng hai yêu cầu

```sh
python examples/rule-lifecycle/replay.py
```

Chạy từ thư mục gốc của kho. Chỉ cần thư viện chuẩn của Python. Phần chạy lại dùng chính bộ tạo manifest và hook chèn thật trên một bộ nhớ giả lập trong thư mục tạm. Nó không gọi mô hình, không đồng bộ Git và không thay đổi cài đặt của người dùng.

| Giai đoạn | Yêu cầu kiểm tra dữ liệu xuất | Yêu cầu dịch bảng thuật ngữ |
|---|---|---|
| Mốc ban đầu: chưa có quy tắc | Không chèn gì | Không chèn gì |
| Ứng viên: `pending` | Không chèn gì | Không chèn gì |
| Đã nâng cấp: chỉ cần khớp chữ `effect_id` | Chèn quy tắc cũ | **Chèn quy tắc cũ một cách không cần thiết** |
| Sau khi nghỉ hưu: phải bắt đầu bằng `[EXPORT-QA]` và có `effect_id` trên cùng dòng | Chèn quy tắc thay thế | Không chèn gì |

**Vì sao cho nghỉ hưu?** Cùng một tên trường không có nghĩa hai yêu cầu là cùng một việc. Quy tắc cũ có ích khi kiểm tra dữ liệu, nhưng cũng chen chỉ dẫn kiểm tra vào việc dịch bảng thuật ngữ. Quy tắc thay thế chỉ áp dụng cho những yêu cầu được đánh dấu rõ là kiểm tra dữ liệu. Nó yêu cầu AI dựa vào bản xuất và schema hiện tại, đồng thời phân biệt `null` với số 0 có chủ ý. `[EXPORT-QA]` là dấu hiệu được ghi rõ trong ví dụ này, không có nghĩa là bộ kit tự động phân loại ý định.

**Cách cho nghỉ hưu:** Đưa quy tắc cũ ra khỏi bộ nhớ đang dùng, rồi giữ bản gốc và lý do nghỉ hưu ở nơi hook không đọc tới. Nếu `MEMORY.md` vẫn trỏ đến nó, hãy xóa mục đó khỏi chỉ mục đang dùng. Trước khi tạo lại manifest, `build_manifest.py --check` sẽ phát hiện chỗ không khớp. Sau khi tạo lại, hãy chạy cùng hai yêu cầu và kiểm tra rằng chỉ quy tắc thay thế xuất hiện, và chỉ ở đúng yêu cầu cần nó. Nếu quy tắc thay thế cũng sai, đừng quay lại ngay với quy tắc quá rộng. Hãy ghi đầu vào gây xung đột và kết quả mong đợi vào buổi nhìn lại, rồi đưa quy tắc thay thế trở về trạng thái ứng viên.

**Những gì đã được kiểm chứng:** Tám lượt kiểm tra việc chèn và việc phát hiện manifest đã cũ. Phần chạy lại xác nhận rằng việc chèn không cần thiết biến mất với những đầu vào này, chứ không cho biết mô hình tuân theo quy tắc thường xuyên đến đâu hay tỷ lệ lỗi thực tế giảm bao nhiêu. Để quyết định có dùng quy tắc hay không, hãy so sánh kết quả đầu ra trên cùng một dữ liệu.
