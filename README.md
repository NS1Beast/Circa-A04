# Bài thực hành A04 — ORWA

Giải pháp cho 3 bài thực hành mã đề **A04 - ORWA**, tổ chức gọn theo từng module kèm bộ kiểm thử tự động `pytest` (**106/106 test pass**).

## Bắt đầu nhanh (Quick Start)

```powershell
# 1. Cài pytest (chỉ cần cho chạy test; 3 script trong src/ dùng thuần thư viện chuẩn Python 3.12+)
pip install pytest

# 2. Chạy Bài 1 (xuất clean.csv, excluded.csv, summary.json ở thư mục gốc)
python src/clean_orders.py

# 3. Chạy Bài 2 (v1) và Bài 3 (v2)
python src/v1.py data/sample_v1.json
python src/v2.py data/sample_v2.json

# 4. Chạy toàn bộ unit test
.\tests\run_tests.bat
```

---

## 1. Cấu trúc dự án

| Đường dẫn | Vai trò |
| :--- | :--- |
| `data/` | Dữ liệu gốc (`orders.csv`, `report.txt`, `sample_v1.json`, `sample_v2.json`) |
| `src/clean_orders.py` | **Bài 1:** Làm sạch đơn hàng, khử trùng lặp, quy đổi USD → VND, tổng hợp doanh thu |
| `src/v1.py` | **Bài 2:** Tính thanh toán phiên bản `v1` (file JSON hoặc `stdin` → `stdout`) |
| `src/v2.py` | **Bài 3:** Tính thanh toán phiên bản `v2` (thêm trường `eligible`) |
| `tests/` | Bộ unit test `pytest` cho cả 3 bài, regression test `v2` vs `v1` và script `run_tests.bat` |
| `clean.csv`, `excluded.csv`, `summary.json` | Kết quả đầu ra của Bài 1 tại thư mục gốc |

---

## 2. Hướng dẫn chạy chi tiết

### Bài 1 — Làm sạch dữ liệu
```bash
python src/clean_orders.py
```
Đọc `data/orders.csv` và ghi 3 file `clean.csv`, `excluded.csv`, `summary.json` ra thư mục gốc.

### Bài 2 (`v1`) & Bài 3 (`v2`) — Tính thanh toán
Cả hai script nhận mảng JSON từ **tham số file** hoặc **stdin** và trả về mảng JSON qua **stdout**:

| Cách chạy | Phiên bản `v1` | Phiên bản `v2` |
| :--- | :--- | :--- |
| Từ file JSON | `python src/v1.py data/sample_v1.json` | `python src/v2.py data/sample_v2.json` |
| Từ `stdin` (PowerShell) | `Get-Content data/sample_v1.json -Raw \| python src/v1.py` | `Get-Content data/sample_v2.json -Raw \| python src/v2.py` |
| Từ `stdin` (bash/zsh) | `python src/v1.py < data/sample_v1.json` | `python src/v2.py < data/sample_v2.json` |

### Kiểm thử tự động
```powershell
.\tests\run_tests.bat          # Chạy toàn bộ 106 test (hoặc python -m pytest -v)
.\tests\run_tests.bat -k v2    # Lọc chạy riêng test của v2
```

---

## 3. Bài 1: Kết quả, phân tích lỗi `report.txt` & đối chiếu

### 1. Số liệu sau làm sạch

| Chỉ số | Báo cáo nháp (`report.txt`) | Kết quả chuẩn (`summary.json`) |
| :--- | :---: | :---: |
| Số dòng dữ liệu xử lý | 50 dòng thô | **20** đơn hợp lệ / **30** dòng loại |
| Tổng doanh thu | 23,110,148 VND | **10,565,600 VND** |
| Khách hàng doanh thu cao nhất | Không nêu cụ thể | **C02** (`2,120,000 VND`) |

<details>
<summary><strong>Chi tiết doanh thu theo khách hàng & phân loại 30 dòng bị loại</strong></summary>

**Doanh thu theo khách hàng (`revenue_by_customer`):**

| Mã KH | Doanh thu (VND) | Ghi chú |
| :---: | :---: | :--- |
| `C02` | **2,120,000** | Cao nhất |
| `C01` | 2,000,000 | |
| `C07` | 1,985,600 | Gồm `O006` (`24 USD = 585,600 VND`) |
| `C03` | 1,930,000 | Gồm `O030` (`0 VND`, vẫn tính hợp lệ) |
| `C04` | 1,600,000 | |
| `C05` | 590,000 | |
| `C06` | 340,000 | |
| **Tổng** | **10,565,600** | Khớp 100% `summary.json` |

**Phân bố 30 dòng bị loại (`excluded.csv`):**

| Lý do (`reason`) | Số lượng | Ví dụ tiêu biểu |
| :--- | :---: | :--- |
| `STATUS` | 22 | `CANCELLED`, `REFUNDED`, `PENDING` |
| `DUPLICATE` | 5 | Dòng 14 (`O001`), 41 (`O006`), 42 (`O030`), 45 (`O012`), 49 (`O002`) |
| `MISSING_AMOUNT` | 1 | Dòng 43 (`O012` thiếu `amount`) |
| `NEGATIVE_AMOUNT` | 1 | Dòng 24 (`O018`, `amount = -100`) |
| `CURRENCY` | 1 | Dòng 34 (`O024`, `200 EUR` không hỗ trợ) |

</details>

### 2. Sai sót trong `report.txt`
Báo cáo nháp cộng trực tiếp toàn bộ cột `amount` ra `23,110,148 VND` và kết luận *"khách hàng doanh thu cao nhất là lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó"*. Có 5 lỗi chính:
1. **Tính cả đơn chưa hoàn thành (`STATUS`)**: cộng 22 đơn `CANCELLED`, `REFUNDED`, `PENDING`.
2. **Không khử trùng lặp (`DUPLICATE`)**: cộng đúp 5 dòng lặp `order_id`.
3. **Cộng trực tiếp khác tiền tệ (`CURRENCY`)**: cộng thô `24` (USD ở dòng 16 thay vì quy đổi `585,600 VND`) và `200` (EUR ở dòng 34 — tiền tệ không hỗ trợ).
4. **Không lọc giá trị lỗi (`MISSING_AMOUNT`, `NEGATIVE_AMOUNT`)**: cộng cả `-100` ở dòng 24 (`O018`) và bỏ qua kiểm tra dòng trống `O012`. *(Đuôi `148` của `23,110,148` chính là `24 + 24 + 200 - 100`)*.
5. **Suy luận kinh doanh sai**: đánh đồng doanh thu với lợi nhuận và dồn 100% ngân sách cho một khách hàng.

### 3. Có xác định được lợi nhuận & phân bổ ngân sách không?
- **Không thể xác định lợi nhuận** vì `orders.csv` chỉ có doanh thu gộp (`amount`), không có thông tin chi phí.
- **Không nên cấp toàn bộ ngân sách cho `C02`**: doanh thu top 4 (`C02`: 2.12M, `C01`: 2.00M, `C07`: 1.99M, `C03`: 1.93M) chênh lệch không lớn; dồn toàn bộ ngân sách vào 1 khách hàng vừa rủi ro tập trung vừa thiếu cơ sở hiệu quả.
- **Dữ liệu cần bổ sung**:
  - *Để tính lợi nhuận*: giá vốn (COGS), phí vận chuyển thực tế, chi phí khuyến mãi/voucher, phí thanh toán, chi phí hoàn/hủy, thuế.
  - *Để phân bổ ngân sách*: biên lợi nhuận theo đơn/SKU, tần suất mua, độ nhạy khuyến mãi (uplift), tỷ lệ giữ chân (retention), CLV/CAC và trần ngân sách theo phân khúc.

### 4. Cách đối chiếu kết quả Bài 1
- **Đếm dòng**: `20` dòng `clean.csv` + `30` dòng `excluded.csv` = `50` dòng dữ liệu gốc.
- **Khớp tổng tiền**: `sum(clean.csv.revenue_vnd)` = `sum(revenue_by_customer)` = `summary.json.revenue_vnd` = `10,565,600`.
- **Kiểm tra điểm biên**: `O030` (`0 VND`) được giữ; `O006` (`24 USD`) → `585,600 VND`; `O012` dòng 43 bị `MISSING_AMOUNT`, dòng 45 bị `DUPLICATE` đúng theo thứ tự ưu tiên (`DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY`).

---

## 4. Bài 2 & Bài 3: So sánh `v1` vs `v2` và kết quả thực tế

### Thay đổi từ `v1.py` sang `v2.py`

| Hạng mục | `src/v1.py` (Bài 2) | `src/v2.py` (Bài 3) |
| :--- | :--- | :--- |
| Trường đầu vào | `id`, `subtotal`, `shipping` | Thêm `eligible` (`0 <= eligible <= subtotal`) |
| Điều kiện giảm 12% (tối đa 85,000) | `subtotal > 480,000` | **`eligible > 480,000`** |
| Cơ sở tính 12% (làm tròn xuống) | `subtotal` | **`eligible`** |
| Điều kiện freeship (`>= 1,020,000`) | `subtotal` | `subtotal` *(giữ nguyên)* |
| Tổng thanh toán (`total`) | `subtotal - automatic_discount - voucher_discount + shipping` | Giữ nguyên theo `subtotal` đầy đủ |
| Tương thích ngược | — | Khi `eligible == subtotal`, kết quả giống hệt `v1` |

### Kết quả chạy thực tế với file mẫu

Cả `python src/v1.py data/sample_v1.json` và `python src/v2.py data/sample_v2.json` đều cho kết quả giống nhau (vì `sample_v2.json` có `eligible == subtotal` và đều dưới ngưỡng `480,000`):

```json
[
  { "id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000 },
  { "id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001 },
  { "id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 509999 }
]
```

---

## 5. Giả định, giới hạn & cách kiểm tra

### Giả định & giới hạn
- **Số học chính xác**: dùng chia nguyên `(x * 12) // 100` để làm tròn xuống, tránh sai số `float`.
- **Kiểm tra kiểu chặt chẽ**: từ chối `bool` (`True`/`False`), `float`, `str`, `null`, số âm hoặc `> 1,000,000,000`; từ chối `id` rỗng/không phải chuỗi; bỏ qua trường dư thừa; cô lập lỗi từng phần tử (`INVALID_INPUT`) không làm dừng cả mảng.
- **Định danh `id`**: giả định `id` đầu vào duy nhất theo mô tả đề bài (chương trình không chặn trùng `id` trong cùng mảng JSON).
- **Bài 1**: ưu tiên `DUPLICATE` áp dụng trên mọi `order_id` đã gặp ở dòng trước (kể cả khi dòng đầu đã bị loại); tỷ giá cố định `1 USD = 24,400 VND`; khách hàng có đơn hợp lệ `0 VND` vẫn xuất hiện trong `revenue_by_customer`.

### Kiểm thử đã thực hiện (`.\tests\run_tests.bat` / `python -m pytest -v`)
- `tests/test_clean_orders.py`: kiểm chứng dữ liệu thật `orders.csv`, thứ tự ưu tiên 5 lý do loại trừ, đơn `0 VND`, CSV rỗng có BOM.
- `tests/test_v1.py`: kiểm chứng CLI (file & `stdin`), các mốc biên (`480,000/480,001`, trần `85,000` tại `708,333/708,334`, freeship `1,019,999/1,020,000`, `1,000,000,000`), bỏ qua trường dư, cô lập lỗi.
- `tests/test_v2.py`: kiểm chứng logic `eligible`, kiểm tra freeship & `total` theo `subtotal`, validation `eligible`, và **regression test** đối chiếu `v2.solve(...) == v1.solve(...)` trên toàn bộ mốc biên khi `eligible == subtotal`.

### Ghi chú sử dụng AI
- AI hỗ trợ phân tích yêu cầu, chuẩn hóa mã nguồn theo cấu trúc thư mục, viết bộ test biên bằng `pytest` và đối chiếu chéo số liệu đầu ra.
- Toàn bộ logic nghiệp vụ, thứ tự ưu tiên xử lý lỗi và các trường hợp biên đều đã được tự rà soát lại và trực tiếp chạy kiểm chứng trước khi đóng gói nộp bài.
