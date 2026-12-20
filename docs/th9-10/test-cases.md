# TH9–10 · Test Plan và Test Cases Banking

**Phạm vi:** thử trên Docker Compose cô lập với MySQL, Kafka và Mailpit cục bộ. Không dùng dữ liệu ngân hàng thật. Bám mục 8 của đề TH9–10 theo ma trận kế hoạch 30/11; đây không phải báo cáo PASS. Xem [kết quả và trạng thái](execution-report.md).

**Luồng chính:** Web → Gateway → Transfer → Account (tra cứu qua Eureka) → Kafka → Account (số dư), Transfer (trạng thái) và History (lịch sử). History gọi Account để xác định quyền đọc. Ghi riêng HTTP nhận lệnh và trạng thái cuối Saga.

**Fixture:** A và B là hai chủ tài khoản thử, C không sở hữu hai tài khoản; X không tồn tại. Cấp A 50.000.000₫, chụp số dư A/B, đếm giao dịch và bản ghi lịch sử, ghi Kafka end offset khi không có lưu lượng khác. Dùng project/volume riêng cho từng ca outage hoặc replay. Dùng token theo từng vai trò, không ghi token, OTP, mật khẩu hay URL chứa bí mật vào báo cáo. Lưu revision, phiên bản công cụ, run ID, giờ, lệnh, exit code và evidence theo từng lượt; phân biệt stub với Docker thật.

| ID | Loại / mục tiêu | Tiền điều kiện · thao tác · dữ liệu | Kỳ vọng / bằng chứng |
|---|---|---|---|
| BANK-01 | API, nghiệp vụ, tích hợp: chuyển tiền | A đăng nhập; gửi 1.000₫ đến B qua Gateway; poll status; đọc lịch sử A/B | Trả ID, cuối cùng SUCCESS; A −1.000, B +1.000, đúng một giao dịch; đối chiếu lịch sử theo cùng ID và lưu thời gian trả ID/hoàn tất |
| BANK-02 | API, nghiệp vụ, tích hợp: tra trạng thái | Dùng token A, gọi status với ID BANK-01 | 200; ID và trạng thái khớp Transfer DB |
| BANK-03 | API, nghiệp vụ, tích hợp: lịch sử hai bên | Token A đọc lịch sử A; token B đọc lịch sử B sau BANK-01 | Cả hai 200; mỗi bên thấy giao dịch đúng ID, đúng tài khoản và chiều giao dịch |
| BANK-04 | API, nghiệp vụ, negative: số tiền sai | Với A và B hợp lệ, gửi riêng 0 rồi số âm | 400; không thêm giao dịch, không phát event; A/B giữ nguyên |
| BANK-05 | API, nghiệp vụ, negative: tự chuyển | A gửi 1.000₫ đến A | 400; dữ liệu và event không đổi |
| BANK-06 | API, nghiệp vụ, tích hợp, negative: Account không tìm thấy | A gửi đến X; Account hoạt động bình thường | Transfer trả 404 theo lỗi nghiệp vụ của Provider; không ghi/phát event; giữ evidence HTTP, log và snapshot |
| BANK-07 | API, nghiệp vụ, tích hợp, negative: thiếu tiền | Gửi số tiền lớn hơn số dư A trực tiếp qua API; poll ID | Saga FAILED; A/B không đổi; kiểm tra trạng thái và bản ghi liên quan theo ID, không áp quy tắc “không có giao dịch mới” của lỗi preflight |
| BANK-08 | API, nghiệp vụ, tích hợp, negative: phân quyền | C đọc lịch sử của A; đối chiếu lượt đọc hợp lệ của A | C nhận 403 và không nhận dữ liệu; A nhận 200 |
| BANK-09 | API, nghiệp vụ, tích hợp: gửi lại | Hai fixture: gửi lại cùng một ý định khi đang xử lý và sau trạng thái cuối; tách trường hợp một ý định mới có cùng số tiền | Cùng một ý định chỉ đổi số dư một lần, tạo đúng một giao dịch; đếm ID, event và biến động số dư. Không đánh PASS nếu thiếu cách nhận diện ý định hoặc gửi lại tạo hai giao dịch |
| BANK-10 | API, tích hợp, failure: mất Account | Dừng cả hai Account trên stack riêng; đợi Transfer không còn Provider; gửi lệnh mới | 503 có giới hạn (mục tiêu lab ≤12s); SQL, số dư và Kafka end offset không đổi; lưu log và snapshot trong outage |
| BANK-11 | API, tích hợp, failure: Account chậm | Stub có delay vượt read timeout; gửi lệnh qua Transfer | 503 hữu hạn; số attempt khớp cấu hình; không save/publish; ghi rõ đây là stub |
| BANK-12 | API, nghiệp vụ, tích hợp, recovery: Account phục hồi | Sau BANK-10 bật lại Account, chờ health và discovery từ Transfer; gửi lệnh mới | SUCCESS; A/B đổi đúng số tiền; có lịch sử theo ID; ghi thời gian phục hồi |
| BANK-13 | API, tích hợp, failure: mất History | Fixture riêng có lịch sử mẫu; dừng History, đọc qua Gateway, gửi lệnh mới khi Account/Kafka còn hoạt động | History trả 503 hữu hạn; Transfer vẫn SUCCESS; A/B thay đổi đúng một lần; giữ log Gateway và đối chiếu mẫu cũ |
| BANK-14 | API, nghiệp vụ, tích hợp, recovery: History phục hồi | Bật lại History sau BANK-13, đọc lại lịch sử A/B | 200; dữ liệu cũ giữ nguyên; giao dịch khi History dừng xuất hiện đúng một lần theo ID |
| BANK-15 | Tích hợp: chính sách retry | Stub: 503 rồi 200, và 503 kéo dài; đo số lần gọi và độ trễ; kiểm tra code/config | Ở baseline không tự retry lệnh POST; kỳ vọng số attempt theo chính sách được giao. Nếu không retry GET, lần đầu 503 kết thúc với 503 và 200 chỉ ở request mới. Ghi lại quyết định và số đo |
| BANK-16 | Tích hợp: Correlation ID | Gửi UUID đã biết; thu response và log Transfer, Account trong cùng lượt; lặp lại trước/sau cải tiến | Response và log hai service có cùng ID; log không có thông tin xác thực. Chỉ PASS nếu có evidence xuyên service, không thay bằng một assertion đơn lẻ |

**Truy vết đề:** 7 kịch bản §8.2 lần lượt là BANK-01–03, 06, 10/13, 11, 09, 12/14 và 16. §8.1 yêu cầu tối thiểu 5 API, 5 nghiệp vụ, 5 tích hợp, 3 negative, 2 failure và 1 recovery. Chỉ tính ca có bằng chứng đúng lớp; BANK-10 và BANK-13 cần hai dependency thật dừng độc lập.

**Bộ nộp:** Test Case và Test Execution Report; Postman collection đã chạy; ma trận timeout/retry/fallback; Health/Actuator và phân tích log ≥2 lỗi; báo cáo failure/recovery có snapshot; một cải tiến có kết quả trước/sau. Bộ API cũ nằm ở [integration/postman](../../integration/postman/); không coi chạy bộ ấy là nghiệm thu TH9–10.

### Contract bổ sung cho BANK-09

API `POST /api/transfers` hỗ trợ header `Idempotency-Key` (UUID thường): giữ cùng key cho cùng ý định của cùng người gửi; cùng key/cùng payload trả ID cũ và không phát lại event; cùng key/khác payload trả 409. Ý định khác phải dùng key mới kể cả cùng người nhận và số tiền. Không tự gửi lại POST. Client cũ không gửi header chỉ dùng hành vi chống trùng tạm thời đã có và chưa được bảo đảm sau trạng thái cuối. Bộ Compose kiểm tra lần gọi lại ngay và lần gọi sau SUCCESS; suite stub giữ chính xác các trạng thái PROCESSING, SUCCESS và FAILED. Cải tiến này không thay thế outbox hoặc khả năng xử lý lỗi Kafka giữa DB và phát event.
