# Dự báo dòng tiền và cảnh báo rủi ro thanh khoản từ hành vi thanh toán hóa đơn

**Báo cáo thực nghiệm của CashMind AI · Bản thử nghiệm trên dữ liệu giả lập**

## 1. Câu hỏi nghiên cứu

Với các hóa đơn đã phát hành và chưa được thanh toán, sử dụng lịch sử trả tiền của khách hàng có cải thiện dự báo số tiền thực thu trong 7 và 30 ngày tiếp theo so với việc giả định khách hàng trả đúng hạn không?

Đơn vị phân tích thứ nhất là hóa đơn, với biến mục tiêu là số ngày từ hạn thanh toán tới lúc thực trả. Đơn vị thứ hai là tổng tiền thu lũy kế từ danh mục hóa đơn đang mở tại một mốc chốt sổ. Hai đơn vị này cho phép phân biệt sai số về thời điểm với sai số tài chính.

## 2. Dữ liệu

Hàm `sample()` trong [domain.py](../cashmind/domain.py) sinh lại sổ tại ngày 15/12/2026 với hạt giống 337. Tổng cộng có 1.609 khoản thu và 42 khoản chi. Trong 1.600 hóa đơn đầu, kỳ hạn lấy từ 7, 14, 30 và 45 ngày. Độ trễ phụ thuộc thói quen của 24 khách hàng giả lập, trị giá hóa đơn, kỳ hạn và nhiễu ngẫu nhiên. Chín hợp đồng bổ sung đại diện đơn hàng đã ký có hạn xa. Mô hình không nhận trực tiếp các tham số ẩn của bộ sinh dữ liệu.

Tại ngày chốt, 1.538 hóa đơn thu đã thanh toán. Những ngày thanh toán sau mốc này không xuất hiện trong dữ liệu. Lịch chi gồm lương, nhập hàng, vận chuyển, mặt bằng và vận hành. Số dư đã đối chiếu là 132 triệu đồng.

**Giới hạn quan trọng** · Bộ sinh đã cài quan hệ giữa số tiền, lịch sử và độ trễ. Kết quả tốt trên bộ này chỉ cho thấy mô hình có thể học quy luật mô phỏng. Chưa có dữ liệu doanh nghiệp thực, chưa kiểm chứng tính đại diện của các quy luật đó.

## 3. Phương pháp

### Dự báo từng hóa đơn

Đặc trưng gồm logarit của một cộng giá trị hóa đơn, số ngày kỳ hạn, thứ đến hạn, số hóa đơn trước đây đã trả, độ trễ trung bình và tỷ lệ trả trễ của cùng đối tác. Với mỗi mẫu huấn luyện, thống kê chỉ gồm giao dịch đã trả **trước** ngày lập mẫu. Dữ liệu đặc trưng của tập kiểm thử dùng lịch sử đóng băng tại mốc chia.

Random Forest gồm 80 cây, tối đa 12 tầng và tối thiểu 6 mẫu ở lá. Nhãn là số ngày trễ nguyên, giới hạn trong khoảng từ −90 đến 90. Hệ thống lấy trung bình có trọng số của phân phối dự đoán để tính ngày trả kỳ vọng, và cộng xác suất của các nhãn dương để ước lượng trả trễ. Ngưỡng phân loại là 0,5.

Khi lập kế hoạch ở cuối ngày, hệ thống loại xác suất của các ngày đã qua và chuẩn hóa phần còn lại. Nếu không còn hỗ trợ cho ngày tương lai, hệ thống dùng ngày muộn hơn giữa hạn trả và ngày chốt cộng 7, đồng thời gắn nhãn giả định. Khoản chi quá hạn được đưa vào ngày kế tiếp. Sổ có dưới 40 hóa đơn đã thu sử dụng lịch hợp đồng cùng quy tắc dự phòng.

### Đánh giá theo thời gian

Chọn mốc chia tại phân vị thực nghiệm 75% theo ngày lập của hóa đơn đã thu và có hạn trước ngày chốt ít nhất 45 ngày. Tập huấn luyện gồm hóa đơn đã thanh toán trước 20/04/2026. Tập kiểm thử gồm các hóa đơn lập từ ngày đó và đã đủ điều kiện về thời gian. Cách chọn này tránh dùng nhãn tương lai làm đặc trưng nhưng vẫn có thể bỏ sót nợ tồn đọng dài hạn.

| Phương pháp | MAE ngày ↓ | RMSE ngày ↓ | F1 trễ hạn ↑ | Brier ↓ |
|---|---:|---:|---:|---:|
| Trả đúng hạn | 5,70 | 7,39 | 0,000 | 0,795 |
| Trung bình lịch sử | 3,02 | 3,75 | 0,886 | 0,127 |
| Cây quyết định | 1,99 | 2,76 | 0,954 | 0,059 |
| Random Forest | 1,98 | 2,73 | 0,958 | 0,053 |

Tập huấn luyện có 1.022 hóa đơn, tập kiểm thử có 366. MAE đo sai số tuyệt đối trung bình. RMSE tăng trọng số của sai số lớn. F1 là trung bình điều hòa của precision và recall cho lớp trả trễ. Brier là trung bình bình phương chênh lệch giữa xác suất trả trễ và nhãn nhị phân. Chênh lệch MAE giữa hai mô hình cây chỉ là 0,01 ngày sau làm tròn. Phép thử này chưa đủ để khẳng định sự vượt trội có ý nghĩa thống kê.

### Kiểm tra tổng tiền thu

[experiment.py](../cashmind/experiment.py) dựng lại 12 kỳ 30 ngày không chồng lấn. Tại mỗi mốc, loại hóa đơn chưa lập, che ngày thực thu trong tương lai, huấn luyện lại và chỉ đánh giá dòng tiền từ hóa đơn đang mở. Ngày trả theo hai phương pháp đối chứng được chặn sớm nhất tại ngày mai. Dự báo học máy dùng tổng giá trị từng hóa đơn nhân xác suất đã trả tới ngày tương ứng.

| Phương pháp | MAE lũy kế ngày 7 | MAE lũy kế ngày 30 | MAE trên 360 mốc ngày |
|---|---:|---:|---:|
| Theo hạn | 111.125.000 ₫ | 58.325.000 ₫ | 85.981.389 ₫ |
| Độ trễ trung bình theo khách | 14.858.333 ₫ | 17.550.000 ₫ | 18.424.722 ₫ |
| Phân phối Random Forest | 11.962.673 ₫ | 10.857.700 ₫ | 10.376.747 ₫ |

Trong 12 kỳ giả lập, sai số tuyệt đối trung bình của tổng tiền thu ngày 30 giảm khoảng 38,1% so với mức trễ trung bình theo khách. Các mốc trong cùng kỳ có phụ thuộc. Phép thử này không đo sai số của doanh thu từ đơn chưa lập hoặc hiệu quả cảnh báo mất thanh khoản ngoài thực tế.

## 4. Từ dự báo đến mô phỏng

Với đường mô phỏng thứ j, số dư cuối ngày t được tính bằng số dư chốt cộng tiền đã nhận lũy kế, trừ các khoản phải chi lũy kế và khoản đầu tư nếu đã đến ngày chi.

$$
B_{j,t}=B_0+\sum_i A_i\,\mathbf{1}(T_{i,j}\le t)-\sum_{s=1}^{t}C_s-K\,\mathbf{1}(d\le t)
$$

Trong đó, A là số tiền thu sau điều chỉnh, T là ngày nhận đã lấy mẫu và cộng độ dịch lịch, C là khoản chi định trước, K là khoản đầu tư và d là ngày thực hiện. Rủi ro là tỷ lệ trong 1.500 đường có ít nhất một số dư cuối ngày dưới 0. P10 và P90 được tính riêng từng ngày. Điểm thấp nhất của đường trung bình khác với trung bình các điểm thấp nhất của từng đường.

Mô hình dùng cùng các lần rút mẫu khi so sánh ngày chi. Để xét mọi ngày trong kỳ, thuật toán kiểm tra đáy trước ngày chi và đáy từ ngày chi đến hết kỳ sau khi trừ khoản đầu tư. Hai dãy cực tiểu tích lũy cho phép đánh giá mọi ngày trong một lượt xuôi và một lượt ngược qua từng đường. Màn hình đưa ra ngày sớm nhất trong nhóm có tỷ lệ thiếu tiền thấp nhất.

| Kịch bản 30 ngày | Số dư cuối kỳ trung bình | Rủi ro trong kỳ |
|---|---:|---:|
| Kế hoạch hiện tại | 92.826.933 ₫ | 6,1% |
| Chi 30 triệu ngày 20/12/2026 | 62.826.933 ₫ | 76,3% |
| Chi 30 triệu ngày 13/01/2027 | 62.826.933 ₫ | 6,1% |

Mô phỏng chỉ xét việc có đủ tiền. Với một khoản chi thuần túy, dời chi muộn hơn không thể làm giảm số dư tại bất cứ ngày nào trong kỳ. Do đó đây là bài toán tìm ngày sớm nhất đạt mức rủi ro thấp nhất, chưa phải bài toán tối ưu lợi ích đầu tư.

## 5. Hạn chế và bước kiểm chứng tiếp theo

- Các lần trả tiền của từng hóa đơn được lấy mẫu độc lập. Một khách hàng có thể thanh toán nhiều hóa đơn cùng lúc, gây phụ thuộc chưa được mô hình hóa.
- Phân phối từ Random Forest chưa hiệu chỉnh trên dữ liệu thật. Khoản chậm quá lâu, mất khả năng thu nợ và thanh toán một phần cần được nghiên cứu riêng.
- Cờ bất thường của Isolation Forest chỉ dựa trên giá trị và kỳ hạn. Chưa có nhãn để tính độ chính xác phát hiện sai phạm.
- Với dữ liệu đã được phép sử dụng và ẩn danh, cần đánh giá theo từng doanh nghiệp, kiểm tra độ bao phủ P10–P90, độ hiệu chỉnh xác suất thiếu tiền, số ngày cảnh báo trước và tỷ lệ báo động giả.
- Trợ lý dùng bộ nhận dạng mẫu câu, nên những câu ngoài phạm vi có thể không được hiểu đúng. Mọi kết quả cần đối chiếu với sổ.

## 6. Tái lập

Cài theo [README](../README.md) và chạy `python -m cashmind.experiment`. So sánh đầu ra với [results.json](results.json), gồm sai số, từng kỳ và tỷ lệ rủi ro theo ngày chi. Hạt giống mô hình và mô phỏng là 286. Kiểm tra các bất biến tài chính bằng `python -m unittest discover -s tests -v`.
