# “Đã bật” không có nghĩa là “đang chạy”

[한국어](case-enable.md) · [English](case-enable.en.md) · [日本語](case-enable.ja.md) · [Bahasa Indonesia](case-enable.id.md) · **Tiếng Việt** · [ไทย](case-enable.th.md) · [简体中文](case-enable.zh-Hans.md) · [繁體中文](case-enable.zh-Hant.md)

[← Khi nào nên cho một quy tắc nghỉ hưu?](README.vi.md) · [← README của kho](../../README.vi.md)

## Phạm vi của tài liệu này

- **Mục 1–4 là ghi chép thực tế.** Chỉ những dòng liên quan đến trường hợp này được lấy từ các buổi nhìn lại hằng ngày · hằng tuần và các atom lưu trong kho bộ nhớ riêng tư của tác giả (Minsoo Lee). Ngày giờ theo giờ Hàn Quốc (KST).
- Những chuyện khác được viết trong các buổi nhìn lại cùng ngày (công việc · gia đình · pháp lý), số phiên, đường dẫn trên máy và số tiến trình không được đưa vào đây.
- **Mục 5 là phần chạy lại được dựng riêng.** Dùng hook thật của bộ kit, nó chỉ cho thấy việc chèn thay đổi thế nào khi quy tắc ứng viên được nâng cấp.

## 1. Cùng một lỗi xuất hiện ba lần (ghi chép thực tế)

| Ngày · giờ | Yêu cầu | Đã làm gì và báo cáo gì | Thực tế xảy ra |
|---|---|---|---|
| 11-20 00:29 (buổi nhìn lại đêm 11-19) | “Bật lại” trình bảo vệ màn hình | Đổi giá trị cài đặt thành 1, bật lại tác vụ theo dõi, rồi báo cáo “đã bật”. Không đo thực tế 15 phút không có thao tác | Lúc 00:59 tác giả hỏi: “Nó không bật à?” Nguyên nhân là yêu cầu giữ màn hình sáng (Video Wake Lock) từ một thẻ trình duyệt đang phát video, và ngay từ 00:45:40 nhật ký theo dõi đã ghi “962 giây không có thao tác, bị chặn bởi yêu cầu giữ màn hình sáng của chrome.exe” |
| 11-20 16:56~21:09 | Tắt trình bảo vệ màn hình → chạy một lần → bật lại | Không đo thực tế 15 phút không có thao tác sau khi bật lại | Kết thúc mà chưa xác nhận nó hoạt động |
| 11-22 | Khởi động một máy chủ web cục bộ để xem từ thiết bị khác trong cùng mạng Wi-Fi | Báo cáo rằng máy chủ đã chạy. Không thử kết nối từ thiết bị khác | Kết thúc mà chưa xác nhận truy cập được từ thiết bị khác |

Cả ba báo cáo đều có ghi “chưa đo”. Nhưng lần tác giả thực sự gặp sự cố là lần đầu tiên, và nguyên nhân của nó đã được ghi sẵn trong nhật ký theo dõi.

## 2. Vì sao buổi nhìn lại đưa nó lên làm quy tắc ứng viên (ghi chép thực tế)

- **Buổi nhìn lại hằng ngày 11-22:** Gộp ba trường hợp trên thành một phát hiện lặp lại, “báo cáo ‘đã bật’ như thể ‘đang chạy’”, và để buổi nhìn lại hằng tuần quyết định việc nâng cấp.
- **Buổi nhìn lại hằng tuần W47 (11-16~11-22, viết bù ngày 11-28):** Tóm tắt là “báo cáo ‘đã bật’ mà không đo xem nó có hoạt động không — 3 lần”. Căn cứ là nhận định sai được ghi trong buổi nhìn lại 11-19. Điểm chính là nhật ký theo dõi đã ghi sẵn nguyên nhân, nên chỉ cần đọc nhật ký một lần ngay sau khi bật là có thể nói ra điều đó trước tác giả.
- **Đăng ký:** Lặp lại 3 lần bằng đúng ngưỡng của cửa nâng cấp trong bộ kit. Vì vậy, nó không trở thành quy tắc ngay mà được đăng ký làm ứng viên (`status: pending`) (11-28).
- **Nội dung chính của quy tắc ứng viên:** Sau khi xử lý một yêu cầu bật · khởi động, đừng kết thúc bằng “đã bật” chỉ vì một giá trị cài đặt đã thay đổi. Hãy kèm một quan sát chứng minh rằng nó hoạt động (một dòng nhật ký theo dõi · truy cập từ thiết bị khác · thời gian chờ đã đo · bản ghi lần chạy đầu tiên). Nếu không thể đo ngay tại chỗ, hãy viết “chưa xác nhận hoạt động” và cách xác nhận ở dòng đầu tiên của báo cáo.
- **Cách đánh giá:** Sau 1–4 tuần sử dụng, một buổi nhìn lại sẽ quyết định nâng cấp · bỏ · giữ lại.

## 3. Kết quả của cùng một yêu cầu trước và sau khi đăng ký ứng viên (ghi chép thực tế)

Cùng một yêu cầu, “Bật lại trình bảo vệ màn hình”, đã được nhận trước khi đăng ký ứng viên (11-20 00:29) và sau đó (11-30 00:05).

| | Trước khi đăng ký (11-20 00:29) | Sau khi đăng ký (11-30 00:05) |
|---|---|---|
| Đã làm gì | Giá trị cài đặt 1 · bật tác vụ theo dõi | Chạy cùng trình tự đó trong một script (giá trị cài đặt 1 → bật tác vụ theo dõi → khởi chạy) |
| Đã đo gì sau khi bật | Không đo gì | Giá trị cài đặt (registry · phiên hiện tại) 1 · thời gian chờ 900 giây · tác vụ theo dõi đang chạy · dòng khởi động trong nhật ký theo dõi (00:05:34) · các yêu cầu giữ màn hình sáng |
| Báo cáo | “Đã bật” | “Đã bật, nhưng lúc này nó sẽ chưa hiện ra”: một video trong trình duyệt khác (Edge) đang yêu cầu giữ màn hình sáng |
| Điều được xác nhận về sau | 30 phút sau, tác giả phát hiện ra và hỏi “Nó không bật à?” | Lúc 00:32:53 nhật ký theo dõi ghi rằng trình bảo vệ màn hình đã khởi động (START) |

Trong ghi chép vận hành còn có hai trường hợp khác được báo cáo theo cách này, và ở cả hai, kết quả đều khớp với báo cáo.

- **11-28, sau khi cấu hình lại tính năng sao lưu tệp:** Báo cáo không dừng ở “đã bật sao lưu · hoàn tất chu kỳ”; lượng đọc ghi, số bản sao lưu mới và một tệp thử đã được đo, và báo cáo viết “đã bật, nhưng đọc được 0 byte từ nguồn”. Đến 12-02 số bản sao lưu mới vẫn là 0.
- **11-28, sau khi hẹn lịch một tác vụ dọn dẹp chạy một lần:** Dòng đầu tiên của báo cáo viết “chưa xác nhận hoạt động vì chưa tới lần khởi động lại kế tiếp · cách xác nhận = nhật ký dọn dẹp”. Sau đó, lúc 14:36, nhật ký ghi “xóa thành công”.

Các giới hạn cũng được ghi lại. Ngày 12-02, sau khi cài lại một chương trình bảo mật, “0 xung đột” suýt bị hiểu là đã sửa xong. Thực ra con số là 0 vì chương trình đó chưa hề khởi động lần nào. Tính đến 12-13, quy tắc ứng viên này vẫn ở trạng thái `pending`, và chưa có quyết định nâng cấp · bỏ nào.

## 4. Một quy tắc đã thực sự được sửa: khi quyết định đã nghỉ hưu quay trở lại (ghi chép thực tế)

Cùng một lỗi, tức là hiểu “đã đăng ký” thành “đang chạy”, đã xuất hiện ở việc tự động chạy theo lịch trước cả trường hợp trình bảo vệ màn hình.

| Ngày | Chuyện gì đã xảy ra |
|---|---|
| 06-08 | Khi truy nguyên nhân lần chạy tự động buổi nhìn lại hằng tuần (cron) của ngày hôm trước thất bại, quy tắc “cron nhìn lại 3 lớp” được tạo ra. Quy tắc này gọi lần lượt trình khởi chạy → đường dẫn tuyệt đối của bash → script chính, và quy định quyền cho các lần chạy không có người cùng nơi gửi kết quả |
| 09-14 | **Cho nghỉ hưu.** Tác vụ lúc đăng nhập dùng để khởi chạy các lần chạy tự động đã thoát ngay ở mọi lần đăng nhập (mã thoát `0xC000013A`), nên 2 tác vụ nhìn lại tự động chưa chạy lần nào kể từ 06-08 · 06-12. Suốt ba tháng không ai nhận ra. Trong khi đó, hook đầu phiên (09-12), vốn nhắc các buổi nhìn lại bị trễ, đã đảm nhận phần việc này. Quyết định là “xóa, không khôi phục”. 4 lịch chạy bị hủy đăng ký, chỉ giữ một bản sao lưu, và quy tắc 3 lớp bị hạ xuống thành “để tham khảo khi bật lại”. Buổi nhìn lại hôm đó ghi: “đã đăng ký ≠ đang chạy (lặp lại bài học 09-12)” |
| 11-04 | **Quay trở lại.** Tác giả yêu cầu đăng loạt bài quảng bá sách trên mạng xã hội “từ từ, bằng cron”, nên một tác vụ theo lịch mới được đăng ký trong Windows Task Scheduler. Kiểu chạy theo lịch đã xóa ngày 09-14 quay lại với mục đích khác. Bài đăng đầu tiên được xác nhận bằng cách gọi script chạy bằng tay; nó chưa từng được chạy thử lần nào qua đường của trình lập lịch |
| 11-07 | **Tái diễn đúng lỗi cũ.** Trạng thái tác vụ là “Ready”, và cũng có bản ghi chạy mỗi giờ. Nhưng kết quả lần chạy cuối là `0x80070002` (không tìm thấy tệp), và số nhật ký chạy là 0. `pwsh`, được đặt làm tệp thực thi, là một bí danh của ứng dụng Store nên trình lập lịch không tìm thấy nó |
| 11-07 | **Sửa quy tắc.** Thêm một mục vào tài liệu quy tắc đã mang dấu nghỉ hưu. Chỉ định tệp thực thi bằng đường dẫn tuyệt đối. Ngay sau khi đăng ký, chạy một lần qua đường của trình lập lịch (`Start-ScheduledTask`) rồi xác nhận kết quả lần chạy cuối là 0 và có nhật ký chạy mới. Trạng thái “Ready” hay việc đăng ký thành công không phải là chạy thành công |

Dù quyết định đã nghỉ hưu, lĩnh vực đó vẫn quay lại cùng một yêu cầu mới, và chính lỗi từng là lý do nghỉ hưu đã tái diễn nguyên vẹn. Tài liệu của quy tắc đã nghỉ hưu được giữ lại chứ không xóa, và bài học 11-07 được viết thêm vào đó. Tuy nhiên, ghi chép không cho biết phiên đăng ký tác vụ theo lịch ngày 11-04 có đọc tài liệu đó hay không.

Quy tắc ứng viên ở mục 2 mở rộng cách kiểm tra này ra mọi yêu cầu bật. Cách áp dụng của quy tắc ứng viên có ghi “tác vụ theo lịch = kết quả lần chạy cuối và một dòng nhật ký mới”.

## 5. Chạy lại trong bộ kit (phần chạy lại được dựng riêng)

```sh
python examples/rule-lifecycle/replay.py
```

Phần 2 của cùng script này xử lý trường hợp trên. Nó tạo quy tắc ứng viên `verify_after_enable` trong bộ nhớ giả lập ở một thư mục tạm, rồi gửi hai yêu cầu qua bộ tạo manifest và hook chèn thật. Nó không gọi mô hình, không đồng bộ Git và không thay đổi cài đặt của người dùng.

| Giai đoạn | `화면보호기 다시 켜줘.` (“Bật lại trình bảo vệ màn hình.”) | `화면보호기가 왜 안 켜졌는지 설명해 줘.` (“Giải thích vì sao trình bảo vệ màn hình không bật.”) |
|---|---|---|
| Mốc ban đầu: chưa có quy tắc | Không chèn gì | Không chèn gì |
| Ứng viên: `pending` | Không chèn gì | Không chèn gì |
| Đã nâng cấp | **Chèn quy tắc ứng viên** | Không chèn gì |

- Regex dùng cho phần chạy lại là `(다시 )?켜 ?줘|띄워 ?줘|재개해 ?줘`. Nó rút gọn danh sách từ kích hoạt của quy tắc ứng viên thật (`화면보호기 켜` · `다시 켜줘` · `서버 띄워` và các từ khác) theo định dạng của bộ kit; đây không phải bản sao nguyên văn của tệp thật.
- Cũng đã xác nhận rằng các bước kiểm tra thực sự bắt được lỗi. Nếu mở rộng regex thành một chữ `켜`, quy tắc sẽ lọt cả vào yêu cầu giải thích và kiểm tra thất bại; nếu bỏ qua giai đoạn ứng viên, kiểm tra thất bại ở bước `pending`.
- Phần chạy lại chỉ tái hiện việc có chèn hay không. Khác biệt trong báo cáo của mô hình ở mục 3 không được tái hiện, và trong bộ nhớ thật, quy tắc này vẫn chưa được nâng cấp.
