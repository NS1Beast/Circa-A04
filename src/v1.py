"""Chương trình tính thanh toán phiên bản v1 (Bài 2 - A04)."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

MAX_AMOUNT = 1_000_000_000
DISCOUNT_THRESHOLD = 480_000
DISCOUNT_PERCENT = 12
MAX_AUTOMATIC_DISCOUNT = 85_000
FREESHIP_THRESHOLD = 1_020_000
DEFAULT_SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_v1.json"


def is_valid_id(value: Any) -> bool:
    """Kiểm tra id là chuỗi khác rỗng."""
    return isinstance(value, str) and value.strip() != ""


def is_valid_int(value: Any, min_val: int = 0, max_val: int = MAX_AMOUNT) -> bool:
    """Kiểm tra value là số nguyên đúng nghĩa (loại trừ bool) và nằm trong [min_val, max_val]."""
    # Lưu ý: trong Python, bool kế thừa từ int nên cần loại trừ isinstance(value, bool)
    return isinstance(value, int) and not isinstance(value, bool) and min_val <= value <= max_val


def solve(item: Any) -> dict[str, Any]:
    """Tính chi tiết thanh toán cho một đơn hàng theo quy tắc v1."""
    if not isinstance(item, dict):
        return {"id": None, "error": "INVALID_INPUT"}

    order_id = item.get("id")
    subtotal = item.get("subtotal")
    shipping = item.get("shipping")

    # Kiểm tra đầu vào hợp lệ; giữ nguyên id khi trả về lỗi và bỏ qua các trường dư thừa
    if not (
        is_valid_id(order_id)
        and is_valid_int(subtotal)
        and is_valid_int(shipping)
    ):
        return {"id": order_id, "error": "INVALID_INPUT"}

    # Giảm 12% trên subtotal nếu > 480,000, làm tròn xuống bằng chia nguyên, tối đa 85,000 VND
    if subtotal > DISCOUNT_THRESHOLD:
        automatic_discount = min((subtotal * DISCOUNT_PERCENT) // 100, MAX_AUTOMATIC_DISCOUNT)
    else:
        automatic_discount = 0

    # Không áp dụng voucher trong phiên bản này
    voucher_discount = 0

    # Miễn phí giao hàng nếu subtotal trước giảm >= 1,020,000
    final_shipping = 0 if subtotal >= FREESHIP_THRESHOLD else shipping
    total = subtotal - automatic_discount - voucher_discount + final_shipping

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": final_shipping,
        "total": total,
    }


def solve_batch(rows: Any) -> list[dict[str, Any]]:
    """Xử lý độc lập từng phần tử trong mảng JSON (một đơn lỗi không làm dừng cả mảng)."""
    if not isinstance(rows, list):
        raise ValueError("Dữ liệu JSON đầu vào phải là một mảng (array).")
    return [solve(item) for item in rows]


def main(argv: list[str] | None = None) -> int:
    """Điểm chạy CLI: đọc mảng JSON từ file truyền vào hoặc stdin, xuất JSON ra stdout."""
    args = sys.argv[1:] if argv is None else argv
    if args:
        raw_text = Path(args[0]).read_text(encoding="utf-8-sig")
        rows = json.loads(raw_text)
    elif sys.stdin is not None and sys.stdin.isatty():
        # Khi bấm Run trực tiếp trong IDE (không truyền file và không pipe stdin),
        # tự động chạy file mẫu để không bị treo chờ nhập tay từ bàn phím.
        if DEFAULT_SAMPLE.exists():
            print(
                f"[v1] Không có tham số file/stdin, đang chạy thử với {DEFAULT_SAMPLE.name}...",
                file=sys.stderr,
            )
            rows = json.loads(DEFAULT_SAMPLE.read_text(encoding="utf-8-sig"))
        else:
            print(
                "Cách dùng: python src/v1.py <duong_dan_file.json>  (hoặc pipe JSON qua stdin)",
                file=sys.stderr,
            )
            return 1
    else:
        rows = json.loads(sys.stdin.read().lstrip("\ufeff"))

    results = solve_batch(rows)
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
