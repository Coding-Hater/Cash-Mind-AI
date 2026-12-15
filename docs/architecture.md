# Thiết kế hệ thống

## Mục tiêu và phạm vi

Một chủ doanh nghiệp có thể đối chiếu tiền hiện có, nhập hóa đơn, xem dự báo, thử quyết định và kiểm tra sai số. Đơn vị tiền là đồng Việt Nam nguyên. Mỗi hóa đơn gắn với đúng một khoản thanh toán toàn phần. Thời điểm chốt sổ là cuối ngày.

```mermaid
flowchart TD
  UI[Giao diện web] --> API[FastAPI]
  API --> Auth[Kiểm tra phiên]
  Auth --> DB[(SQLite)]
  DB --> Ledger[Sổ theo tài khoản]
  Ledger --> Model[Random Forest]
  Ledger --> Rare[Isolation Forest]
  Ledger --> Bills[Lịch chi]
  Model --> Sim[Mô phỏng dòng tiền]
  Bills --> Sim
  Sim --> Result[Dự báo và so sánh]
  Rare --> Result
  Result --> UI
```

## Cấu trúc lưu trữ

```mermaid
erDiagram
  ACCOUNTS ||--o{ SESSIONS : owns
  ACCOUNTS ||--o{ LEDGER : records
  ACCOUNTS {
    integer id PK
    text name
    text email UK
    text password
    integer balance
    integer demo
    integer revision
  }
  SESSIONS {
    text digest PK
    integer owner FK
    integer expires
  }
  LEDGER {
    integer id PK
    integer owner FK
    text kind
    text party
    text category
    integer amount
    text issued
    text due
    text paid
  }
```

| Trường CSV | Ý nghĩa | Kiểm tra |
|---|---|---|
| kind | Dòng tiền vào hoặc ra | in hoặc out |
| party | Tên đối tác hoặc nội dung | 1–90 ký tự |
| category | Danh mục | 1–90 ký tự |
| amount | Số tiền VND | Số nguyên dương tối đa 10¹² |
| issued | Ngày ghi nhận | Không sau ngày chốt |
| due | Hạn thanh toán | Từ ngày ghi nhận trở đi |
| paid | Ngày thanh toán thực tế | Để trống khi chưa trả, nếu có phải từ ngày ghi nhận đến ngày chốt |

Trong cơ sở dữ liệu, tài khoản mẫu không có email và mật khẩu. Cột password của tài khoản thường lưu salt và giá trị băm scrypt. Mã phiên ngẫu nhiên ở cookie HttpOnly và SameSite Strict. Chỉ bản băm mã phiên được lưu ở máy chủ. Phiên hết hạn sau bảy ngày. Dữ liệu mẫu hết phiên được dọn khi có đăng nhập mới.

## Giao diện dịch vụ

Tất cả yêu cầu ghi gửi JSON. Đọc `GET /api/state` để lấy `account.revision` và truyền số này vào tiêu đề `If-Match` khi ghi sổ. Mã 409 yêu cầu tải lại để tránh ghi đè thay đổi của phiên khác.

| Phương thức và đường dẫn | Tác dụng |
|---|---|
| POST /api/demo | Tạo sổ giả lập cách ly |
| POST /api/register | Tạo tài khoản theo name, email, password, balance |
| POST /api/login, /api/logout | Tạo hoặc kết thúc phiên |
| GET /api/state | Đọc thông tin sổ và danh sách giao dịch |
| PUT /api/balance | Đối chiếu số dư hiện tại |
| POST /api/ledger | Thêm khoản thu hoặc chi |
| POST /api/ledger/{id}/pay | Xác nhận thanh toán và cập nhật số dư trong cùng giao dịch SQLite |
| DELETE /api/ledger/{id} | Loại bản ghi mà không điều chỉnh tiền |
| POST /api/import, GET /api/export | Nhập tệp qua trường content, xuất sổ CSV |
| POST /api/forecast | Nhận kế hoạch gốc và kịch bản, các chuỗi số dư, thông tin mô hình |
| POST /api/ask | Hỏi đáp tiếng Việt bằng trường text và days |
| GET /health | Kiểm tra tiến trình đang phục vụ HTTP |

Ví dụ nội dung gửi tới `POST /api/forecast` khi đã đăng nhập

```json
{"days":30,"cost":30000000,"spend_day":5,"haircut":0,"shift":0}
```

`spend_day` đếm từ 1 là ngày kế tiếp. `haircut` là phần trăm giảm giá trị tất cả khoản thu còn mở. `shift` là số ngày dời lịch thu. Phản hồi `base` và `case` dùng cùng các lần rút mẫu. `case` rỗng khi không thay đổi giả định nào. `case.timing.rates` chứa tỷ lệ rủi ro cho từng ngày chi, bắt đầu từ ngày kế tiếp.

## Vận hành

- Mặc định chạy một tiến trình trên máy cá nhân. API và giao diện cùng nguồn. Dòng dữ liệu được giới hạn theo mã chủ sổ từ phiên đăng nhập. Khi thực thu, dữ liệu lịch sử thay đổi và mô hình mới được huấn luyện ở lần dự báo tiếp theo.
- Mô hình được lưu tạm trong bộ nhớ theo lịch sử và ngày chốt, tối đa tám bộ. Dừng ứng dụng để xóa bộ nhớ tạm. Cơ sở dữ liệu và CSV không được mã hóa ở cấp ứng dụng.
- Quy trình kiểm tra trên GitHub chạy unit test, dựng Docker, thử luồng trình duyệt bằng Chromium với dữ liệu mẫu. Không dùng khóa triển khai. Chạy ứng dụng cục bộ qua Docker Compose để lưu dữ liệu qua các lần khởi động.
- Trước khi mở cho người ngoài cần thiết kế lại phân quyền, xác minh email, giới hạn tốc độ dùng chung, theo dõi và phục hồi dữ liệu, cấu hình HTTPS, bật `CASHMIND_HTTPS=1` và đánh giá độc lập. Không dùng bản mẫu để lưu chứng từ nhạy cảm trên Internet.
