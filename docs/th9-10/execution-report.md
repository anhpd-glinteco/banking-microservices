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
