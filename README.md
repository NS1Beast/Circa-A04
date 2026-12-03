# Bài test mã đề A04

Giải pháp cho 3 bài thực hành (A04), được tổ chức theo cấu trúc thư mục gọn gàng kèm bộ kiểm thử tự động bằng `pytest`.

## 1. Cấu trúc thư mục

```text
.
├── data/
│   ├── orders.csv          # Dữ liệu đơn hàng thô (50 dòng dữ liệu + 1 header)
│   ├── report.txt          # Báo cáo nháp ban đầu cần kiểm tra & sửa lỗi
│   ├── sample_v1.json      # Dữ liệu mẫu đầu vào cho Bài 2 (v1)
│   └── sample_v2.json      # Dữ liệu mẫu đầu vào cho Bài 3 (v2)
├── src/
│   ├── clean_orders.py     # Bài 1: làm sạch & tổng hợp doanh thu đơn hàng
│   ├── v1.py               # Bài 2: tính thanh toán phiên bản v1
│   └── v2.py               # Bài 3: tính thanh toán phiên bản v2 (thêm eligible)
├── tests/
│   ├── test_clean_orders.py
│   ├── test_v1.py
│   └── test_v2.py
├── clean.csv               # Kết quả Bài 1: 20 đơn hàng hợp lệ
├── excluded.csv            # Kết quả Bài 1: 30 dòng bị loại và lý do
├── summary.json            # Kết quả Bài 1: tổng hợp số đơn và doanh thu
└── README.md
```

---

## 2. Hướng dẫn cài đặt và chạy lệnh

### Yêu cầu môi trường
- Python `3.12+` (không cần thư viện ngoài cho 3 script chính trong `src/`).
- `pytest` để chạy bộ unit test:

```bash
pip install pytest
```

### Chạy Bài 1 (`clean_orders.py`)

Đọc `data/orders.csv` và xuất `clean.csv`, `excluded.csv`, `summary.json` tại thư mục project:

```bash
python src/clean_orders.py
```

### Chạy Bài 2 (`v1.py`) và Bài 3 (`v2.py`)

Cả 2 phiên bản đều hỗ trợ đọc mảng JSON từ **tham số file** hoặc **stdin** và xuất mảng JSON ra **stdout**:

**Phiên bản v1:**
```bash
# Đọc từ file
python src/v1.py data/sample_v1.json

# Hoặc đọc từ stdin (PowerShell)
Get-Content data/sample_v1.json -Raw | python src/v1.py

# Hoặc đọc từ stdin (bash/zsh)
python src/v1.py < data/sample_v1.json
```

**Phiên bản v2:**
```bash
# Đọc từ file
python src/v2.py data/sample_v2.json

# Hoặc đọc từ stdin (PowerShell)
Get-Content data/sample_v2.json -Raw | python src/v2.py

# Hoặc đọc từ stdin (bash/zsh)
python src/v2.py < data/sample_v2.json
```

### Chạy kiểm thử tự động (`pytest`)

```bash
python -m pytest -v
```

---

## 3. Bài 1 — Phân tích lỗi `report.txt`, kết quả & đối chiếu

### Kết quả thực tế sau làm sạch (`summary.json`)
- **Số đơn hợp lệ (`valid_orders`)**: `20`
- **Số dòng bị loại (`excluded.csv`)**: `30` (22 `STATUS`, 5 `DUPLICATE`, 1 `MISSING_AMOUNT`, 1 `NEGATIVE_AMOUNT`, 1 `CURRENCY`)
- **Tổng doanh thu (`revenue_vnd`)**: `10,565,600 VND`
- **Doanh thu theo khách hàng (`revenue_by_customer`)**:
  - `C01`: `2,000,000 VND`
  - `C02`: `2,120,000 VND` *(cao nhất)*
  - `C03`: `1,930,000 VND`
  - `C04`: `1,600,000 VND`
  - `C05`: `590,000 VND`
  - `C06`: `340,000 VND`
  - `C07`: `1,985,600 VND`

### Giải thích các sai sót trong `report.txt`
Báo cáo nháp viết: *"số dòng = 50; doanh thu = 23,110,148 VND (cộng trực tiếp cột amount). Kết luận: khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó."*

Báo cáo này mắc cả **sai sót về xử lý dữ liệu** lẫn **sai lầm về suy luận kinh doanh**:
1. **Không loại bỏ đơn chưa hoàn thành (`STATUS`)**: Cộng gộp cả `CANCELLED`, `REFUNDED`, `PENDING` (22 dòng), làm thổi phồng doanh thu.
2. **Không khử trùng lặp (`DUPLICATE`)**: Tính đúp 5 dòng lặp lại (`O001` dòng 14, `O006` dòng 41, `O030` dòng 42, `O012` dòng 45, `O002` dòng 49).
3. **Cộng trực tiếp khác đơn vị tiền tệ (`CURRENCY`)**:
   - Cộng trực tiếp `24` (USD ở dòng 16 `O006`, thực tế phải quy đổi `24 * 24,400 = 585,600 VND`).
   - Cộng cả `200` (EUR ở dòng 34 `O024` — loại tiền tệ không được hỗ trợ).
4. **Không kiểm tra giá trị bất thường (`NEGATIVE_AMOUNT`, `MISSING_AMOUNT`)**: Cộng cả số âm `-100` ở dòng 24 (`O018`) và bỏ qua kiểm tra dòng thiếu số tiền (`O012` ở dòng 43, 45). Lưu ý con số `23,110,148` có đuôi `148` chính là do cộng thô `24 + 24 + 200 - 100 = 148`.
5. **Đánh đồng doanh thu với lợi nhuận & phân bổ ngân sách cực đoan**: Kết luận *"khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó"* là thiếu căn cứ.

### Có thể xác định lợi nhuận và phân bổ ngân sách hay không? Cần dữ liệu gì thêm?
- **Không thể xác định lợi nhuận** từ dữ liệu hiện tại vì `orders.csv` chỉ có doanh thu gộp (`amount`), hoàn toàn thiếu dữ liệu chi phí.
- **Không nên cấp toàn bộ ngân sách ưu đãi cho một khách hàng (`C02`)** vì:
  - Doanh thu cao không đồng nghĩa lợi nhuận cao (có thể mua hàng biên lợi nhuận thấp hoặc được trợ giá/freeship nhiều).
  - Khoảng cách doanh thu giữa nhóm đầu (`C02`: 2.12M, `C01`: 2.00M, `C07`: 1.99M, `C03`: 1.93M) rất sát nhau; dồn 100% ngân sách cho 1 khách hàng gây rủi ro tập trung và bỏ lỡ cơ hội tăng trưởng ở các khách hàng tiềm năng khác.
- **Dữ liệu cần bổ sung**:
  - **Để tính lợi nhuận**: giá vốn hàng bán (COGS), chi phí vận chuyển thực tế công ty chịu, chi phí khuyến mãi/voucher đã cấp, phí cổng thanh toán, chi phí xử lý hoàn/hủy (`REFUNDED`/`CANCELLED`), thuế.
  - **Để phân bổ ngân sách ưu đãi**: biên lợi nhuận theo khách hàng/đơn hàng, tần suất mua và độ co giãn theo khuyến mãi (uplift), tỷ lệ giữ chân (retention), giá trị vòng đời khách hàng (CLV), chi phí thu hút (CAC), và mục tiêu/ràng buộc chiến dịch (trần ngân sách mỗi khách hàng).

### Cách đối chiếu kết quả Bài 1
1. **Bảo toàn số dòng**: `valid_orders (20) + số dòng excluded.csv (30) = 50` (khớp 50 dòng dữ liệu trong `data/orders.csv`, header là dòng 1).
2. **Nhất quán tổng doanh thu**: Tổng cột `revenue_vnd` trong `clean.csv` = tổng các giá trị trong `summary.json["revenue_by_customer"]` = `summary.json["revenue_vnd"]` = `10,565,600 VND`.
3. **Kiểm tra các trường hợp biên**:
   - Dòng 29 (`O030`, `amount=0`) có mặt trong `clean.csv` với `revenue_vnd=0`; dòng 42 (`O030` lặp lại) bị loại với lý do `DUPLICATE`.
   - Dòng 16 (`O006`, `24 USD`) được quy đổi thành `585,600 VND`; dòng 41 bị loại `DUPLICATE`.
   - Dòng 43 (`O012`, thiếu `amount`) bị loại `MISSING_AMOUNT`; dòng 45 (`O012` lặp lại) bị loại `DUPLICATE` đúng theo thứ tự ưu tiên (`trùng > trạng thái > thiếu số tiền > số âm > tiền tệ`).
   - Dòng 24 (`O018`, `-100`) bị loại `NEGATIVE_AMOUNT`; dòng 34 (`O024`, `EUR`) bị loại `CURRENCY`.

---

## 4. Bài 2 & Bài 3 — Thay đổi từ v1 sang v2 và kết quả chạy thực tế

### Thay đổi từ `src/v1.py` sang `src/v2.py`
1. **Đầu vào**: Bổ sung trường `eligible` bắt buộc là số nguyên trong đoạn `[0, subtotal]` (từ chối `bool`, `float`, `str`, `null`, giá trị âm hoặc `> subtotal` bằng `error: "INVALID_INPUT"`).
2. **Tính giảm giá tự động**: Chuyển cả điều kiện ngưỡng (`> 480,000`) và cơ sở tính mức giảm (`12%`, làm tròn xuống, tối đa `85,000 VND`) từ `subtotal` sang `eligible`.
3. **Giữ nguyên các quy tắc theo `subtotal`**: Điều kiện miễn phí giao hàng (`subtotal >= 1,020,000`) và công thức tổng thanh toán (`subtotal - automatic_discount - voucher_discount + shipping`) vẫn dùng `subtotal` đầy đủ.
4. **Tương thích ngược**: Khi `eligible == subtotal`, `v2.py` cho kết quả giống hệt `v1.py` (đã được kiểm chứng bằng regression test trên toàn bộ các mốc biên).

### Kết quả chạy thực tế với `data/sample_v1.json`

Lệnh: `python src/v1.py data/sample_v1.json`

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 509999
  }
]
```

### Kết quả chạy thực tế với `data/sample_v2.json`

Lệnh: `python src/v2.py data/sample_v2.json`

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 509999
  }
]
```

## 5. Giả định, giới hạn và cách kiểm tra kết quả

### Giả định & giới hạn
- **Bài 1 (`clean_orders.py`)**:
  - Thứ tự ưu tiên lý do loại trừ (`DUPLICATE > STATUS > MISSING_AMOUNT > NEGATIVE_AMOUNT > CURRENCY`) được kiểm tra theo thứ tự dòng đọc từ trên xuống; mọi `order_id` đã gặp ở dòng trước (dù dòng đầu hợp lệ hay bị loại) đều khiến các dòng trùng phía sau bị gắn `DUPLICATE` (khớp trường hợp `O012` ở dòng 43 và 45).
  - Chỉ hỗ trợ 2 loại tiền tệ `VND` và `USD` với tỷ giá cố định `1 USD = 24,400 VND`; không tự suy đoán hay điền dữ liệu thiếu.
  - Khách hàng có đơn hợp lệ bằng `0 VND` vẫn được ghi nhận vào `revenue_by_customer`; khách hàng không có bất kỳ đơn hợp lệ nào bị loại khỏi `revenue_by_customer`.
- **Bài 2 & 3 (`v1.py`, `v2.py`)**:
  - Sử dụng số học nguyên `(x * 12) // 100` để làm tròn xuống chính xác tuyệt đối, tránh sai số dấu phẩy động của `float` (ví dụ `480001 * 0.12`).
  - `id` bắt buộc là chuỗi khác rỗng (sau `strip()`); trong phạm vi đầu vào hợp lệ, giả định `id` đã là duy nhất theo mô tả đề bài (chương trình không tự gắn lỗi trùng `id` trong một batch).
  - Các trường dữ liệu dư thừa trên object đầu vào được bỏ qua; phần tử lỗi trả về `{"id": ..., "error": "INVALID_INPUT"}` và không làm gián đoạn các phần tử khác trong mảng.
  - `voucher_discount` luôn bằng `0` theo quy tắc hiện hành.

### Cách kiểm tra kết quả (Verification)
- Chạy `python src/clean_orders.py` để tái tạo `clean.csv`, `excluded.csv`, `summary.json` từ `data/orders.csv`.
- Chạy `python src/v1.py data/sample_v1.json` và `python src/v2.py data/sample_v2.json` (cả chế độ file argument và `stdin`).
- Chạy `python -m pytest -v` (106 test cases pass):
  - `tests/test_clean_orders.py`: kiểm chứng dữ liệu thực tế `orders.csv`, thứ tự ưu tiên 5 lý do loại trừ, khách hàng có đơn 0 VND, CSV rỗng có BOM (Byte Order Mark).
  - `tests/test_v1.py`: kiểm chứng CLI file/stdin, các mốc biên `480,000 / 480,001`, trần `85,000` (`708,333 / 708,334`), mốc freeship `1,019,999 / 1,020,000`, biên tối đa `1,000,000,000`, bỏ qua trường dư, kiểm tra dữ liệu sai (`bool`, `float`, `str`, `null`, âm, quá giới hạn, thiếu trường), và cô lập lỗi trong mảng.
  - `tests/test_v2.py`: kiểm chứng quy tắc `eligible`, kiểm chứng freeship & tổng tiền vẫn dựa trên `subtotal`, kiểm tra dữ liệu sai cho `eligible`, và **regression test** đối chiếu `v2.solve(...) == v1.solve(...)` trên toàn bộ các mốc biên khi `eligible == subtotal`.

### Ghi chú sử dụng AI
- Sử dụng AI hỗ trợ phân tích đề bài, viết mã nguồn chuẩn hóa theo cấu trúc dự án, thiết kế bộ kiểm thử biên bằng `pytest`, và đối chiếu chéo toàn bộ số liệu kết xuất trước khi hoàn thiện.
