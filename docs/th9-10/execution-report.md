# TH9–10 · Test Execution Report

## Trạng thái bàn giao

Tài liệu này phân biệt **kết quả lịch sử** và **lượt nghiệm thu revision bàn giao**. Hiện chưa có một lượt TH9–10 hoàn chỉnh trên revision bàn giao. Không dùng CI xanh hoặc kết quả TH8 để đánh PASS ca TH9–10.

| ID | Expected | Actual trên revision bàn giao | Status | Evidence hoặc bước còn thiếu |
|---|---|---|---|---|
| BANK-01–08 | Theo [Test Cases](test-cases.md) | Chưa chạy đối chiếu đủ từng ca | NOT_RUN | HTTP, SQL/Kafka và history theo từng ID |
| BANK-09 | Một ý định chỉ thực hiện một lần | Chưa chạy hai thời điểm | NOT_RUN | Hai fixture, lượt đang xử lý và lượt đã terminal |
| BANK-10, 12 | Account outage và phục hồi | Chưa chạy lại trên revision này | NOT_RUN | 503 + snapshot, recovery qua Transfer và History |
| BANK-11, 15 | Timeout và số lần gọi đúng chính sách | Chưa chạy trên revision này | NOT_RUN | Báo cáo stub, latency, số attempt, no-save/no-publish |
| BANK-13, 14 | History outage và phục hồi độc lập | Chưa có bằng chứng đủ | NOT_RUN | Outage thật, SUCCESS qua Transfer, catch-up đúng một lần |
| BANK-16 | Cùng ID trong response, Transfer, Account | Chưa có bằng chứng xuyên service sau cải tiến | NOT_RUN | Hai log cùng ID và đối chiếu trước/sau |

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
