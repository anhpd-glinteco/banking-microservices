# Banking Microservices

Banking Microservices là dự án thực hành của Nhóm 14, mô phỏng các nghiệp vụ ngân hàng trên kiến trúc microservices. Người dùng thao tác qua giao diện web. Các dịch vụ xử lý yêu cầu đồng bộ qua REST và trao đổi sự kiện giao dịch qua Kafka.

## Chức năng chính

- **Người dùng và tài khoản** — đăng ký bằng OTP, đăng nhập bằng JWT và xem thông tin tài khoản.
- **Chuyển tiền** — tra cứu người nhận, gửi lệnh chuyển tiền và theo dõi trạng thái xử lý.
- **Lịch sử giao dịch** — tra cứu giao dịch theo tài khoản và quyền truy cập của người dùng.
- **Khoản vay** — gửi yêu cầu vay, theo dõi khoản vay và xử lý phê duyệt hoặc trả nợ theo vai trò.

## Tổng quan hệ thống

Giao diện web gửi yêu cầu qua API Gateway. Gateway tìm dịch vụ đã đăng ký trong Eureka. Khi người dùng chuyển tiền, Transfer hỏi Account để kiểm tra thông tin tài khoản rồi gửi sự kiện qua Kafka. Account xử lý số dư, Transfer cập nhật trạng thái và History ghi lại kết quả để tra cứu. Giao diện hỏi lại trạng thái trong lúc giao dịch được xử lý.

### Kiến trúc và công nghệ

| Thành phần | Vai trò |
| --- | --- |
| Frontend | React/Vite chạy sau Nginx, gọi API cùng origin qua Gateway |
| API Gateway và Eureka | Định tuyến API và khám phá các instance dịch vụ |
| Account | Quản lý người dùng, tài khoản, khoản vay và OTP |
| Transfer và Transaction History | Xử lý chuyển tiền và tra cứu lịch sử theo quyền truy cập |
| Notification | Tiêu thụ sự kiện Kafka và gửi thư thử nghiệm đến Mailpit |

Transfer và History tìm Account qua Eureka và Spring Cloud LoadBalancer. Hai instance Account dùng chung schema sở hữu bởi Account. Transfer và History có schema riêng. MySQL, Kafka và Redis sử dụng named volume theo từng lượt triển khai. [Sơ đồ và thiết kế triển khai](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/docs/th8/deployment-design.md)

### Cấu trúc mã nguồn

| Thư mục hoặc tệp | Nội dung |
| --- | --- |
| `frontend/` | Giao diện React/Vite và cấu hình Nginx |
| `api-gateway/`, `discovery-service/` | Điểm vào API và máy chủ Eureka |
| `account-service/`, `transfer-service/`, `transaction-history-service/`, `notification-service/` | Các dịch vụ nghiệp vụ Spring Boot trên Java 17 |
| `bank-common/` | Kiểu dữ liệu và cấu hình dùng chung |
| `compose.th8.yml`, `database/th8/`, `scripts/th8.sh` | Đóng gói, tạo schema và vận hành môi trường demo |
| `docs/`, `integration/` | Thiết kế, runbook và tài liệu kiểm thử |

## Chạy demo trên Windows

1. Bật **Docker Desktop**, dùng một distro WSL 2 đã bật WSL Integration, có Python 3 và OpenSSL (ví dụ Ubuntu). Giải nén toàn bộ ZIP và mở [hướng dẫn một trang](BAT-DAU.html).
2. Mở `START-DEMO.cmd` ngay trong thư mục giải nén. Lần đầu cần Internet để tải image và build.
3. Launcher tự dựng hệ thống, chuẩn bị hai tài khoản mẫu và số dư, xác minh đăng nhập rồi mở web. Đăng nhập bằng Alice theo thông tin hiện trong cửa sổ Start; nhập số tài khoản Bob để thử chuyển 100.000 ₫. Không cần tự đăng ký hoặc nhập OTP.
4. Dùng `STOP-DEMO.cmd` để dừng, giữ dữ liệu. Chạy lại Start không cấp vốn lần hai, tài khoản và số dư đang có được giữ nguyên. Demo dùng project Compose `bank-th8-defense` và chỉ mở cổng localhost. Không dùng cho dữ liệu thật.

Nếu Docker đã chạy mà script vẫn báo chưa sẵn sàng, kiểm tra distro mặc định bằng `wsl -l -v`, rồi xem Docker Desktop → Resources → WSL Integration. Dừng các stack dùng trùng cổng hoặc chạy thủ công với bộ cổng riêng theo hướng dẫn dưới đây.

TH9–10: [Test Cases](docs/th9-10/test-cases.md) · [Test Execution Report](docs/th9-10/execution-report.md). Trạng thái kiểm thử được ghi theo revision, không tính lại kết quả TH8 thành kết quả TH9–10.

## Cài đặt và chạy trên máy

| Cách chạy | Dùng khi |
| --- | --- |
| Docker Compose qua script | Chạy toàn bộ hệ thống để dùng thử hoặc trình bày |
| Docker Compose trực tiếp | Điều khiển stack bằng lệnh Docker và xem log từng dịch vụ |
| Vite chạy trên máy, backend trong Docker | Sửa giao diện và xem thay đổi ngay |

### 1. Chuẩn bị môi trường

- **Windows** — dùng WSL 2 và chạy các lệnh bên dưới trong terminal Linux. Nếu dùng Docker Desktop, bật tích hợp cho distro WSL đang sử dụng. [Hướng dẫn Docker Desktop và WSL 2](https://docs.docker.com/desktop/features/wsl/)
- **Linux** — cài Docker Engine và Docker Compose plugin theo bản phân phối. [Hướng dẫn cài Docker Engine](https://docs.docker.com/engine/install/)

Terminal cần có Git, Bash và OpenSSL. Kiểm tra Docker có thể kết nối đến Engine trước khi chạy.

```bash
git --version
openssl version
docker info
docker compose version
```

### 2. Vào đúng thư mục mã nguồn TH8

**Nếu tải từ GitHub**, clone repository và kiểm tra thư mục chứa `compose.th8.yml`. Chỉ dùng revision có đủ tệp TH8.

```bash
git clone https://github.com/anhpd-glinteco/banking-microservices.git
cd banking-microservices
```

**Nếu dùng bản ZIP**, giải nén rồi tìm thư mục chứa đồng thời `compose.th8.yml` và `scripts/th8.sh`. Thư mục đó là nơi chạy lệnh. Có thể cần mở thêm một thư mục con sau khi giải nén.

Trên Windows, giả sử thư mục chứa hai tệp trên là `D:\Projects\bank-th8`. Mở PowerShell và xem tên distro WSL bằng `wsl -l -v`. Nếu distro đã cấu hình Docker là Ubuntu, vào thẳng thư mục dự án như sau:

```powershell
wsl -d Ubuntu --cd /mnt/d/Projects/bank-th8
```

Thay `Ubuntu` bằng tên distro đang dùng và thay đường dẫn ví dụ bằng thư mục đã giải nén. Nếu đã ở trong WSL, dùng `cd /mnt/d/Projects/bank-th8`. Ổ `D:` được truy cập qua `/mnt/d` trong WSL. Nếu đường dẫn có dấu cách, đặt đường dẫn trong dấu ngoặc kép.

### 3. Khởi động hệ thống

Chạy các lệnh sau **trong WSL hoặc Linux**. Nếu `ls` báo thiếu tệp, kiểm tra lại thư mục hiện tại trước khi chạy tiếp.

```bash
pwd
ls compose.th8.yml scripts/th8.sh
docker info
bash scripts/th8.sh init demo01
bash scripts/th8.sh up demo01
bash scripts/th8.sh status demo01
```

`init` tạo cấu hình, mật khẩu và khóa JWT ở ngoài repo. Lần đầu cần Internet để tải image và dependencies. Docker build backend bằng Java 17 và build frontend trong image. `up` khởi tạo database trên volume mới và đợi healthcheck.

### 4. Mở ứng dụng

| Địa chỉ | Công dụng |
| --- | --- |
| [Frontend](http://127.0.0.1:25173) | Đăng ký, đăng nhập và thao tác trên giao diện |
| [Gateway health](http://127.0.0.1:28080/actuator/health) | Kiểm tra sức khỏe Gateway |
| [Eureka](http://127.0.0.1:28761) | Xem trạng thái đăng ký, gồm hai instance Account |
| [Mailpit](http://127.0.0.1:28025) | Đọc OTP gửi đến địa chỉ thử nghiệm |

Mở frontend, chọn đăng ký và dùng email thử nghiệm như `demo@example.invalid`. Lấy OTP từ Mailpit, hoàn tất đăng ký rồi đăng nhập. Để kiểm thử chuyển tiền với số dư mẫu, chạy bộ kiểm thử bên dưới. Bộ kiểm thử tự tạo dữ liệu giả cho lượt chạy.

### Mở lại một lượt demo đã có

Khởi động Docker Engine, vào thư mục repo rồi chạy `bash scripts/th8.sh up demo01`. Dùng lại cùng distro, Docker Engine và ID đã tạo để giữ dữ liệu và cấu hình. Stack chỉ xuất hiện trong Docker Desktop → Containers khi distro đang dùng Engine của Docker Desktop. Nếu Docker chạy riêng trong WSL, xem stack bằng lệnh `status` trong distro đó. Sau khi stack healthy, mở lại [frontend](http://127.0.0.1:25173).

### Dùng lệnh Docker Compose trực tiếp

Chạy `bash scripts/th8.sh init demo01` một lần. Thay đường dẫn tệp cấu hình trong ví dụ bằng đường dẫn `init` in ra rồi chạy từ thư mục gốc repo.

```bash
ENV_FILE="$HOME/.local/state/bank-th8/demo01/.env"
docker compose -p bank-th8-demo01 --env-file "$ENV_FILE" -f compose.th8.yml up -d --build --wait --wait-timeout 300
docker compose -p bank-th8-demo01 --env-file "$ENV_FILE" -f compose.th8.yml ps
docker compose -p bank-th8-demo01 --env-file "$ENV_FILE" -f compose.th8.yml logs --tail 50 transfer-service
```

### Phát triển giao diện với backend Docker

Khởi động stack theo cách trên. Cài Node.js 22.12 trở lên trong nhánh 22.x, rồi chạy Vite từ thư mục `frontend/`. Gateway trên cổng 28080 chuyển tiếp các API tài khoản, khoản vay, chuyển tiền và lịch sử.

```bash
cd frontend
npm ci
VITE_API_URL=http://127.0.0.1:28080 VITE_LOAN_API_URL=http://127.0.0.1:28080 \
  npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Mở [Vite](http://127.0.0.1:5173) và dùng Mailpit trên cổng 28025 để lấy OTP. Nếu cổng 5173 đang bận, có thể đổi lệnh sang 5174. Cả hai cổng đã được cấu hình cho các lần gọi từ trình duyệt.

## Cấu hình, xác thực và thử API

**Cấu hình môi trường.** Lần chạy đầu, `init` in ra đường dẫn tệp `.env`. Tệp này và hai khóa JWT nằm ngoài repo. Dùng lại cùng ID ở những lần sau. Nếu trùng cổng, sửa bốn biến `FRONTEND_HOST_PORT`, `GATEWAY_HOST_PORT`, `EUREKA_HOST_PORT` và `MAILPIT_HOST_PORT` trong tệp của lượt chạy.

**Xác thực.** Docker tự tạo khóa khi khởi tạo. Người dùng đăng ký trên frontend, lấy OTP ở Mailpit rồi đăng nhập bằng tên đăng nhập và mật khẩu đã đặt. Gateway health có thể kiểm tra ngay. API đọc tài khoản yêu cầu JWT và quyền truy cập vào tài khoản đó.

**Thử nhanh bằng Postman.** Tạo biến `baseUrl` là `http://127.0.0.1:28080` nếu giữ cổng mặc định.

| Bước | Request | Kết quả mong đợi |
| --- | --- | --- |
| 1 | `GET {{baseUrl}}/actuator/health` | HTTP 200, `{"status":"UP"}` |
| 2 | `POST {{baseUrl}}/api/accounts/login` với body JSON bên dưới | HTTP 200, có `accessToken` và thông tin tài khoản |
| 3 | `GET {{baseUrl}}/api/accounts/number/{{accountNumber}}` với Authorization loại **Bearer Token** | HTTP 200 khi token thuộc chủ tài khoản |
| 4 | Gửi lại request ở bước 3 với Authorization loại **No Auth** | HTTP 401 |

```json
{
  "username": "<tên đăng nhập bạn đã đăng ký>",
  "password": "<mật khẩu bạn đã đặt>"
}
```

Lấy `accessToken` và `account.accountNumber` từ phản hồi đăng nhập. Chỉ dùng dữ liệu thử và giữ token trong phiên Postman của bạn.

## Kiểm thử và vận hành

```bash
# Chạy ca triển khai, failover và phục hồi trên môi trường thử riêng. Cần Python 3.
bash scripts/th8.sh test demo01

# Chạy kiểm tra Maven. Cần Java 17 và Maven.
bash scripts/th8.sh verify demo01

# Dừng stack và giữ volume. Dùng lại cùng ID để đọc dữ liệu sau khi dựng lại.
bash scripts/th8.sh down demo01
```

Lệnh `test` chủ động dừng và khởi động lại dịch vụ trong project đã chọn. Xem [hướng dẫn vận hành](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/docs/th8/operation-guide.md), [ca nghiệm thu](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/docs/th8/deployment-test-cases.md) và [phân tích sự cố](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/docs/th8/failure-analysis.md).

## Tài liệu các tuần trước

| Tuần | Tài liệu |
| --- | --- |
| TH4 | [Thiết kế dữ liệu và dịch vụ](docs/data-and-service-design.md) · [Hướng dẫn dữ liệu](docs/database-migration.md) · [Bằng chứng](evidence/README.md) |
| TH6 | [Thiết kế tích hợp REST](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/integration/integration-design.md) · [Kết quả kiểm thử](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/integration/test-results.md) |
| TH7 | [Service Discovery và kết quả kiểm thử](https://github.com/anhpd-glinteco/banking-microservices/blob/feat/bank-service-discovery/docs/th7-service-discovery.md) |
