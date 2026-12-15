# Kịch bản bảo vệ CashMind AI

## Phần trình diễn khoảng 7 phút

| Thời gian | Thao tác | Điều cần giải thích |
|---|---|---|
| 0:00–0:45 | Mở Tổng quan ở sổ mẫu, chọn 30 ngày | Doanh nghiệp hiện có 132 triệu. Cuối kỳ dương có đảm bảo trả được mọi khoản trong kỳ không? |
| 0:45–1:30 | Chỉ vào ngày 25 và 28/12 | Lương và tiền hàng đến hạn trước khi thu được một số hóa đơn. Phân biệt lịch thu với ngày tiền về. |
| 1:30–2:30 | Mở Mô phỏng, chi 30 triệu ngày thứ 5 | Tỷ lệ kịch bản âm tăng từ 6,1% lên 76,3%. Số dư cuối kỳ dự kiến vẫn dương. |
| 2:30–3:20 | Thử ngày thay thế 13/01 | Số dư cuối kỳ không đổi so với phương án ngày thứ 5, rủi ro về 6,1%. Giả định chi phí trì hoãn bằng 0. |
| 3:20–4:10 | Hỏi “Có đủ tiền trả lương không?” | Câu trả lời tính theo số dư cuối ngày trả lương, khác với tỷ lệ thiếu tiền trong cả kỳ. |
| 4:10–5:00 | Xem Mô hình AI | Giải thích mốc 20/04/2026, ba đối chứng và 366 hóa đơn kiểm thử. |
| 5:00–6:00 | Mở báo cáo, phần kiểm tra tổng tiền thu | So sánh MAE ngày 30 theo 12 kỳ. Nêu kết quả và giới hạn trên dữ liệu giả lập. |
| 6:00–7:00 | Xác nhận đã thu một hóa đơn trong sổ mẫu | Số dư thực tăng, hóa đơn rời danh sách chờ thu. Mở lại dự báo để kiểm tra không đếm hai lần. |

Trước buổi demo, dùng **Dữ liệu mẫu → Khôi phục dữ liệu mẫu** nếu đã chỉnh sổ thử. Chỉ khôi phục khi muốn bỏ các thay đổi ở sổ mẫu. Kiểm tra kỳ 30 ngày, mức giảm tiền thu bằng 0 và độ trễ cộng thêm bằng 0.

## Câu hỏi phản biện

**Tại sao dùng Random Forest?** Mỗi cây cho phân phối các nhãn độ trễ. Tổng hợp phân phối cho phép tính xác suất trả trễ, lấy mẫu ngày nhận tiền và cập nhật theo điều kiện chưa trả. MAE gần bằng cây quyết định trên bộ mẫu, vì thế không nên diễn giải sự khác biệt nhỏ thành bằng chứng vượt trội.

**Ngăn rò rỉ dữ liệu như thế nào?** Không đưa ngày trả của chính hóa đơn vào đặc trưng. Chỉ lấy lịch sử đã thanh toán trước ngày phát hành khi huấn luyện. Với kiểm tra tiền thu, dựng lại sổ ở từng ngày chốt, che mọi ngày trả tương lai rồi mới huấn luyện.

**Số dư trung bình dương mà vẫn thiếu tiền được không?** Có. Xác suất thiếu tiền đếm các đường riêng lẻ bị âm ít nhất một lần. Đường trung bình có thể nằm trên 0 trong cả kỳ.

**Tại sao càng dời chi càng an toàn trong mô hình?** Vì mô hình giữ các khoản khác và giá trị đầu tư cố định. Dời ngày chi giữ tiền lâu hơn. Chưa mô hình hóa mất chiết khấu, lợi nhuận tăng thêm, phạt chậm trả hay thời hạn bắt buộc. Ngày gợi ý chỉ có ý nghĩa khi khoản chi có thể dời.

**Điều gì xảy ra khi doanh nghiệp mới chưa có dữ liệu?** Giao diện hiển thị cách tính theo hạn. Không chuyển mô hình từ sổ mẫu sang sổ người dùng. Chưa có cơ sở ước lượng xác suất thực tế cho doanh nghiệp mới.

**Trợ lý có phải LLM không?** Trợ lý nhận dạng một số mẫu câu tiếng Việt, gọi phép tính có sẵn và diễn đạt kết quả. Thành phần học máy nằm ở dự báo hóa đơn và phát hiện bất thường. Không sử dụng LLM trong phiên bản này.

**Cần gì để đánh giá với doanh nghiệp thật?** Sổ đã ẩn danh, quyền sử dụng rõ ràng, lịch thanh toán đầy đủ, nhận diện được khoản trả từng phần và một giai đoạn kiểm thử độc lập. So sánh thêm tỷ lệ báo động giả và thời gian cảnh báo sớm.

## Các tài liệu để đối chiếu

- [Báo cáo và công thức](report.md)
- [Kiến trúc hệ thống và sơ đồ dữ liệu](architecture.md)
- [Kết quả thực nghiệm theo từng kỳ](results.json)
