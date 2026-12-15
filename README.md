# CashMind AI

Ứng dụng web tiếng Việt giúp một doanh nghiệp theo dõi công nợ, dự báo số dư cuối ngày và thử thay đổi ngày chi. Bản mẫu chạy trên máy cá nhân, không cần khóa API hay kết nối ngân hàng.

**Ví dụ dùng thử** · Công ty giả lập có 132 triệu đồng. Chi thêm 30 triệu ngày 20/12 hay 13/01 đều cho số dư cuối kỳ dự kiến khoảng 62,83 triệu đồng. Tỷ lệ kịch bản có ít nhất một ngày âm tiền lần lượt là **76,3%** và **6,1%**. Chênh lệch này xuất phát từ lịch thu và chi trong tháng. Xem [kết quả tái lập](docs/results.json).

## Chạy trên Windows

1. Cài Python 3.12 có Python Launcher. [Tải mã nguồn](https://github.com/Shiro-Oni-2265/Cash-Mind-AI/archive/refs/heads/main.zip) và giải nén.
2. Mở **run-windows.bat** trong thư mục dự án. Lần đầu cần Internet để cài thư viện.
3. Trình duyệt mở [CashMind AI](http://127.0.0.1:8000). Giữ cửa sổ lệnh khi sử dụng. Nhấn Ctrl+C để dừng.

## Chạy bằng Docker

```sh
docker compose up --build -d
```

Mở [http://127.0.0.1:8000](http://127.0.0.1:8000). Lệnh `docker compose down` dừng ứng dụng và giữ dữ liệu trong volume `ledger`.

## Chạy bằng Python trên macOS hoặc Linux

```sh
git clone https://github.com/Shiro-Oni-2265/Cash-Mind-AI.git
cd Cash-Mind-AI
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

## Demo trong ba phút

1. Màn hình đầu mở một sổ mẫu độc lập với 1.651 giao dịch giả lập, ngày chốt 15/12/2026. Chọn **30 ngày** và xem thời điểm số dư thấp nhất. Di chuột hoặc dùng phím mũi tên trên biểu đồ.
2. Mở **Mô phỏng**. Thử chi 30 triệu vào ngày thứ 5. Chọn ngày thay thế do hệ thống tính, rồi kéo thanh giảm tiền thu hoặc tăng số ngày trễ. Các thao tác này không ghi vào sổ.
3. Mở **Trợ lý AI** và hỏi “Nếu chi 50 triệu ngày mai thì sao?”. Trợ lý hiểu các mẫu câu có sẵn và gọi bộ tính dự báo tại máy. Không gửi dữ liệu tới mô hình ngôn ngữ bên ngoài.
4. Xem **Mô hình AI** để đối chiếu Random Forest với ba phương pháp khác. Chọn **Sổ giao dịch** để xác nhận đã thu một hóa đơn. Số dư và dự báo được tính lại.

## Dùng sổ riêng

Chọn **Dữ liệu mẫu → Tạo sổ riêng** để đăng ký. Chuyển tài khoản sẽ kết thúc sổ dùng thử. Mỗi tài khoản có một sổ riêng, chốt theo ngày hiện tại tại UTC+7. Số dư nhập lúc tạo sổ là số dư thực tế hiện có, đã bao gồm các khoản đã thanh toán.

- [Mẫu CSV](cashmind/web/mau.csv) dùng UTF-8, dấu phẩy và ngày YYYY-MM-DD. Điều chỉnh ngày cho phù hợp với sổ của bạn. Tối đa 1,5 MB mỗi lượt và 5.000 giao dịch mỗi sổ.
- Nhập CSV **nối thêm** lịch sử, giữ nguyên số dư hiện tại. Tránh nhập trùng. Nếu một dòng sai, toàn bộ lượt nhập bị hủy.
- Ghi nhận thực thu hoặc thực chi qua nút xác nhận sẽ cộng hoặc trừ vào số dư một lần. Xóa bản ghi chỉ xóa dữ liệu lịch sử. Dùng nút chỉnh số dư để đối chiếu khi cần.
- Dưới 40 khoản thu đã thanh toán, hệ thống dùng ngày đến hạn và quy tắc dự phòng. Sổ riêng không học từ dữ liệu của sổ mẫu.
- Dữ liệu được lưu trong `data/cashmind.sqlite3` hoặc đường dẫn `CASHMIND_DB`. Dừng ứng dụng trước khi sao lưu thư mục dữ liệu. Không đưa sổ thật hoặc thông tin đăng nhập lên GitHub.

## Kỹ thuật và kiểm chứng

| Hạng mục | Triển khai |
|---|---|
| Giao diện | HTML, CSS, JavaScript modules, biểu đồ SVG và biểu tượng Lucide kèm giấy phép |
| Dịch vụ | FastAPI, Pydantic, SQLite, phiên đăng nhập bằng cookie |
| Mô hình | Random Forest dự báo độ trễ, Isolation Forest phát hiện khoản thu bất thường |
| Kịch bản | 1.500 đường mô phỏng Monte Carlo, các kỳ 7, 30 và 90 ngày |
| Đánh giá | Kiểm thử theo thời gian, 12 kỳ kiểm tra tiền thu, bài kiểm thử API và trình duyệt |

```sh
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m cashmind.experiment
```

Chạy riêng bài kiểm tra giao diện với một máy chủ **dùng thử** đang chạy tại cổng 8000.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/browser.py
```

- [Kiến trúc, cơ sở dữ liệu và API](docs/architecture.md)
- [Báo cáo thực nghiệm](docs/report.md)
- [Kịch bản bảo vệ và câu hỏi phản biện](docs/defense.md)
- [Kiểm thử trên GitHub Actions](https://github.com/Shiro-Oni-2265/Cash-Mind-AI/actions)
- [Tài liệu API khi chạy ứng dụng](http://127.0.0.1:8000/docs)

## Phạm vi

Dành cho đồ án và trình diễn cục bộ. Bản hiện tại dự báo từ các khoản đã ghi sổ, chưa suy ra doanh số tương lai, nợ mất khả năng thu, biến động tỷ giá hay chi phí của việc trì hoãn đầu tư. Các con số chỉ minh họa bộ dữ liệu giả lập. Xem phần giới hạn trong báo cáo trước khi diễn giải. Chưa cấu hình dịch vụ công khai, gửi thư, thanh toán hay tích hợp hệ thống kế toán thật.
