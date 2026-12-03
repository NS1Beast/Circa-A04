"""Làm sạch dữ liệu đơn hàng và tổng hợp doanh thu từ orders.csv (Bài 1 - A04)."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_CSV = BASE_DIR / "data" / "orders.csv"
DEFAULT_CLEAN_CSV = BASE_DIR / "clean.csv"
DEFAULT_EXCLUDED_CSV = BASE_DIR / "excluded.csv"
DEFAULT_SUMMARY_JSON = BASE_DIR / "summary.json"

USD_TO_VND_RATE = 24_400
SUPPORTED_CURRENCIES = {"VND", "USD"}


def _parse_int(value: str) -> int | None:
    """Chuyển chuỗi sang số nguyên; trả về None nếu không hợp lệ."""
    try:
        return int(value)
    except ValueError:
        return None


def process_orders(
    input_csv: Path = DEFAULT_INPUT_CSV,
    clean_csv: Path = DEFAULT_CLEAN_CSV,
    excluded_csv: Path = DEFAULT_EXCLUDED_CSV,
    summary_json: Path = DEFAULT_SUMMARY_JSON,
) -> dict[str, Any]:
    """Đọc CSV đơn hàng thô, lọc/khử trùng theo thứ tự ưu tiên và xuất 3 file kết quả."""
    seen_order_ids: set[str] = set()
    clean_rows: list[dict[str, Any]] = []
    excluded_rows: list[dict[str, Any]] = []
    total_revenue_vnd = 0
    revenue_by_customer: dict[str, int] = {}

    with input_csv.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        # Header là dòng 1 nên dòng dữ liệu đầu tiên bắt đầu từ dòng 2
        for row_num, row in enumerate(reader, start=2):
            order_id = (row.get("order_id") or "").strip()
            customer_id = (row.get("customer_id") or "").strip()
            status = (row.get("status") or "").strip()
            amount_raw = (row.get("amount") or "").strip()
            currency = (row.get("currency") or "").strip()

            # Ưu tiên 1: TRÙNG MÃ ĐƠN (luôn ghi nhận order_id ngay ở lần gặp đầu tiên,
            # kể cả khi dòng đầu đó bị loại, để bản sao phía sau vẫn tính là DUPLICATE)
            if order_id in seen_order_ids:
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "DUPLICATE"}
                )
                continue
            seen_order_ids.add(order_id)

            # Ưu tiên 2: TRẠNG THÁI (chỉ giữ đơn COMPLETED)
            if status != "COMPLETED":
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "STATUS"}
                )
                continue

            # Ưu tiên 3: THIẾU SỐ TIỀN (không tự điền dữ liệu thiếu)
            if amount_raw == "":
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "MISSING_AMOUNT"}
                )
                continue

            parsed_amount = _parse_int(amount_raw)
            if parsed_amount is None:
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "MISSING_AMOUNT"}
                )
                continue

            # Ưu tiên 4: SỐ ÂM (giá trị 0 vẫn hợp lệ, chỉ loại khi < 0)
            if parsed_amount < 0:
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "NEGATIVE_AMOUNT"}
                )
                continue

            # Ưu tiên 5: TIỀN TỆ KHÔNG HỖ TRỢ (chỉ hỗ trợ VND và USD)
            if currency not in SUPPORTED_CURRENCIES:
                excluded_rows.append(
                    {"row": row_num, "order_id": order_id, "reason": "CURRENCY"}
                )
                continue

            # Quy đổi USD sang VND theo tỷ giá 1 USD = 24,400 VND
            revenue_vnd = (
                parsed_amount * USD_TO_VND_RATE
                if currency == "USD"
                else parsed_amount
            )

            clean_rows.append(
                {
                    "order_id": order_id,
                    "customer_id": customer_id,
                    "revenue_vnd": revenue_vnd,
                }
            )
            total_revenue_vnd += revenue_vnd
            # Chỉ cộng dồn khách hàng có ít nhất một đơn hợp lệ
            revenue_by_customer[customer_id] = (
                revenue_by_customer.get(customer_id, 0) + revenue_vnd
            )

    clean_csv.parent.mkdir(parents=True, exist_ok=True)
    with clean_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "customer_id", "revenue_vnd"])
        writer.writeheader()
        writer.writerows(clean_rows)

    excluded_csv.parent.mkdir(parents=True, exist_ok=True)
    with excluded_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["row", "order_id", "reason"])
        writer.writeheader()
        writer.writerows(excluded_rows)

    summary = {
        "valid_orders": len(clean_rows),
        "revenue_vnd": total_revenue_vnd,
        "revenue_by_customer": dict(sorted(revenue_by_customer.items())),
    }
    summary_json.parent.mkdir(parents=True, exist_ok=True)
    with summary_json.open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")

    return summary


if __name__ == "__main__":
    result = process_orders()
    print(json.dumps(result, ensure_ascii=False, indent=2))
