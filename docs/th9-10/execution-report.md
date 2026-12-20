# TH9–10 · Test Execution Report

## Kết quả nghiệm thu trên GitHub Actions

Revision kiểm thử `f1a01960`, ngày 20/12/2026. [Compose: 14 ca trên stack thật](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50649180350) · [CI: 8/8 job, gồm suite Transfer](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50649180353) · [ZIP: Chromium và khởi động lại](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50649180367).

| ID | Môi trường | Kết quả quan sát | Trạng thái |
|---|---|---|---|
| BANK-01 | Compose | Chuyển 1.000 ₫ qua web proxy, giao dịch SUCCESS, số dư hai bên thay đổi đúng | PASS |
| BANK-02 | Compose | HTTP 200; ID và trạng thái SUCCESS khớp bản ghi Transfer DB | PASS |
| BANK-03 | Compose | Cả hai chủ tài khoản nhận HTTP 200, thấy TRANSFER_COMPLETED theo cùng ID | PASS |
| BANK-04 | Compose | Số tiền 0 và âm bị từ chối 400; snapshot dữ liệu/Kafka không đổi | PASS |
| BANK-05 | Compose | Tự chuyển bị từ chối 400; snapshot không đổi | PASS |
| BANK-06 | Compose | Tài khoản nhận không tồn tại: Account và Transfer trả 404; snapshot không đổi | PASS |
| BANK-07 | Compose | Thiếu tiền: Saga FAILED, có TRANSFER_FAILED trong lịch sử, số dư không đổi | PASS |
| BANK-08 | Compose | Chủ tài khoản nhận 200; người không liên quan nhận 403, không có danh sách lịch sử | PASS |
| BANK-09 | Compose + stub trạng thái | Gửi lặp ngay và sau SUCCESS trả cùng ID; payload khác cùng key trả 409; chỉ thêm 1 giao dịch, số dư đổi đúng một lần. Stub bao phủ riêng PROCESSING/SUCCESS/FAILED | PASS |
| BANK-10 | Compose | Dừng hai Account; Transfer trả 503 trong ngưỡng 12 giây; snapshot số dư/DB/Kafka không đổi | PASS |
| BANK-11 | HTTP stub | Quá read timeout trả 503, không lưu giao dịch hay phát sự kiện | PASS (stub) |
| BANK-12 | Compose | Có lại hai instance Account; chuyển mới SUCCESS, số dư và lịch sử đúng theo ID | PASS |
| BANK-13 | Compose | History dừng và trả 503; Transfer vẫn SUCCESS và cập nhật số dư đúng một lần | PASS |
| BANK-14 | Compose | History trả 200 sau phục hồi, giữ dòng cũ; có đúng một sự kiện kết thúc cho giao dịch trong lúc dừng | PASS |
| BANK-15 | HTTP stub | Không tự thử lại trong cùng yêu cầu; các lượt 503 không ghi/phát; yêu cầu mới hoạt động khi stub trả 200 | PASS (stub) |
| BANK-16 | Compose | Cùng UUID xuất hiện ở response, log Transfer và log Account | PASS |

Bảng trên phản ánh phạm vi các assertion tự động. Các số đo có thể thay đổi theo máy; không công bố log thô, thông tin xác thực hay dữ liệu thật. Bộ Postman TH6 được giữ để tham khảo, không tính nó là kết quả chạy Postman TH9–10. Bằng chứng HTTP TH9–10 đến từ runner Python và test Maven.

**Bản demo:** CI đã giải nén ZIP vào thư mục mới, dựng Docker, đăng nhập và chuyển 100.000 ₫ bằng Chromium, kiểm tra History, rồi dừng/mở lại và xác nhận số dư được giữ. CI này chạy trên Ubuntu. Trên laptop nghiệm thu, WSL mặc định trỏ đến ổ ảo đã mất, nên chưa chạy được luồng nghiệp vụ từ nút Windows. Đã gọi file CMD trên Windows và xác nhận nút dừng ở lỗi WSL, không báo khởi động thành công. Cần Docker Desktop chạy, một distro WSL 2 hoạt động đã bật Docker Integration, Python 3 và OpenSSL.

### Ma trận timeout, retry và phục hồi

| Tình huống | Xử lý | Bằng chứng |
|---|---|---|
| Account không còn instance hoặc chậm | Transfer trả 503; không cho qua preflight, không thêm giao dịch hay phát sự kiện | BANK-10 (Compose), BANK-11 (stub) |
| Account báo 404 | Transfer giữ 404 nghiệp vụ; client cần nhập lại tài khoản nhận | BANK-06 |
| Lỗi tạm thời hoặc kéo dài | Không tự gửi lại POST hay tự retry tra Account trong cùng yêu cầu; thử một yêu cầu mới sau khi Account phục hồi | BANK-12, BANK-15 |
| History dừng | Đọc lịch sử trả 503 nhưng Saga vẫn xử lý; History theo kịp sau khi khởi động lại | BANK-13, BANK-14 |
| Người dùng gửi lại cùng ý định | Giữ cùng Idempotency-Key, trả bản ghi cũ; payload khác trả 409 | BANK-09 |


### Bằng chứng lịch sử (không tính vào bảng trên)

- Nhánh TH8 tại `bc4ff90`: [CI 8/8 job xanh](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/45102773637). Biên bản cục bộ 23/11 ghi ca dựng từ ZIP và chuyển tiền trên UI đã PASS ở revision đó.
- TH9–10, lượt baseline cục bộ: stub timeout và stub trả 503 có kết quả exit 0; ca chuyển cùng request ID sang hai thao tác Account exit 1. Đây là bằng chứng stub, không chứng minh hai service thật đã liên kết log.
- Các lần dựng Compose baseline TH9–10 có lượt `up` hoặc `init` exit 1. Chưa có kết quả khép kín để kết luận outage/recovery trên hai Provider.

### Khi chạy lại

Ghi từng case ở một dòng riêng: ID, expected, actual, HTTP status (nếu có), trạng thái, evidence, nguyên nhân nếu fail, và lần chạy lại. Ghi SHA, môi trường, project, thời gian, lệnh và exit code. Loại thông tin xác thực và dữ liệu cá nhân khỏi bằng chứng trước khi chia sẻ. Dùng `BLOCKED` khi thiếu điều kiện, `NOT_RUN` khi chưa chạy; không gộp hai loại hoặc biến thành PASS. Không tự retry thao tác chuyển tiền.

### BANK-16 · Kết quả trước/sau ở lớp HTTP stub

- Baseline: chạy đúng test `AccountPreflightTest#forwardsTheSameRequestIdToBothAccountOperations` trên mã Transfer cũ, 1 ca fail vì response thiếu `X-Request-Id`.
- Thay đổi: Transfer nhận UUID hợp lệ hoặc tự tạo ID, trả ID trong response và truyền cùng ID sang hai lượt tra Account. Trong cấu hình demo, dùng cả tên header cũ để Account tiếp tục ghi log qua bộ trace sẵn có. Không đổi chính sách retry hay quyền truy cập.
- Sau sửa: chạy `mvn -f transfer-service/pom.xml test` trên Java 17 (môi trường thử nạp Byte Buddy bằng `-javaagent`), 39/39 test, 0 lỗi/skip. Test kiểm tra cả response và hai request đi đến HTTP stub.
- Mức Compose thật: workflow **TH9-10 Compose outage checks** chạy thêm BANK-16, chỉ xác nhận đạt khi quan sát cùng UUID ở response và log của cả Transfer lẫn Account.

### Lượt Compose đầu tiên trên GitHub Actions

- [Run 50646587688, revision `b0f3375`](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50646587688): Compose dựng thành công; BANK-10, BANK-12, BANK-13 **PASS**; BANK-14 **FAIL** tại assertion đếm mọi event theo transaction ID. BANK-16 chưa có trong revision này.
- History ghi nhiều event của cùng Saga. Đã sửa oracle BANK-14: chỉ đếm một event kết thúc `TRANSFER_COMPLETED`, không lặp event ID, vẫn giữ từng dòng lịch sử cũ. Chờ chạy lại; không đổi PASS cho kết quả cũ.

### BANK-09 · Trước/sau ở lớp HTTP stub

Bốn test baseline fail: lặp cùng key ở trạng thái PROCESSING/SUCCESS/FAILED không trả bản ghi cũ, khác payload không trả 409. Sau khi bổ sung key theo tài khoản gửi, kiểm tra xung đột và ràng buộc unique, suite Transfer trên Java 17 pass 45/45. Có ca mô phỏng tranh chấp unique và xác nhận bên thua không phát event lần hai. Đây là bằng chứng stub; ca Compose cần đối chiếu lại số dư, row, offset và HTTP sau khi giao dịch hoàn tất.

- [Run 50647468314, revision `97422bd`](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50647468314): BANK-10/12/13/14/16 đều PASS trên Compose thật. Đây là bản trước khi thêm ca gửi lặp và mở rộng luồng API; cần CI lại theo SHA bàn giao.
- Lượt Transfer mới nhất tại chỗ với Java 17: **46/46**, không skip. Stub bao phủ BANK-11 (timeout → 503, không ghi/phát) và BANK-15 (hai lượt thất bại tách biệt không tự retry, lượt mới phục hồi sau khi Provider trả 200).

- [Demo ZIP run 50647468410, revision `97422bd`](https://github.com/anhpd-glinteco/banking-microservices/actions/runs/50647468410): lượt chạy lại dựng từ ZIP sạch trên Linux, tạo hai tài khoản, chuyển tiền qua frontend proxy và chạy lại Start/Stop giữ số dư; GitHub đã tạo artifact. Lượt đầu gặp HTTP 429 ở Maven, không phải lỗi nghiệp vụ. Luồng Chromium có kiểm tra thao tác UI được bổ sung cho lượt kế tiếp. Không phải test bấm file CMD trên Windows.
