"""Bộ kiểm thử đơn vị cho Bài 1 (src/clean_orders.py)."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.clean_orders import BASE_DIR, process_orders


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_real_orders_dataset(tmp_path: Path) -> None:
    """Kiểm chứng kết quả làm sạch trên file dữ liệu thật data/orders.csv."""
    clean_csv = tmp_path / "clean.csv"
    excluded_csv = tmp_path / "excluded.csv"
    summary_json = tmp_path / "summary.json"

    summary = process_orders(
        input_csv=BASE_DIR / "data" / "orders.csv",
        clean_csv=clean_csv,
        excluded_csv=excluded_csv,
        summary_json=summary_json,
    )

    clean_rows = _read_csv(clean_csv)
    excluded_rows = _read_csv(excluded_csv)
    loaded_summary = json.loads(summary_json.read_text(encoding="utf-8"))

    assert summary == loaded_summary
    assert summary["valid_orders"] == 20
    assert len(clean_rows) == 20
    assert len(excluded_rows) == 30
    assert summary["revenue_vnd"] == 10_565_600
    assert summary["revenue_by_customer"] == {
        "C01": 2_000_000,
        "C02": 2_120_000,
        "C03": 1_930_000,
        "C04": 1_600_000,
        "C05": 590_000,
        "C06": 340_000,
        "C07": 1_985_600,
    }
    assert sum(summary["revenue_by_customer"].values()) == summary["revenue_vnd"]

    clean_by_id = {row["order_id"]: row for row in clean_rows}
    # Đơn có số tiền bằng 0 vẫn được giữ lại
    assert clean_by_id["O030"] == {"order_id": "O030", "customer_id": "C03", "revenue_vnd": "0"}
    # Đơn USD được quy đổi theo tỷ giá 1 USD = 24,400 VND
    assert clean_by_id["O006"] == {"order_id": "O006", "customer_id": "C07", "revenue_vnd": "585600"}

    # Kiểm tra các dòng bị loại tiêu biểu và thứ tự ưu tiên (O012 dòng 43 thiếu tiền, dòng 45 tính là trùng)
    excluded_by_row = {int(row["row"]): row for row in excluded_rows}
    assert excluded_by_row[14] == {"row": "14", "order_id": "O001", "reason": "DUPLICATE"}
    assert excluded_by_row[24] == {"row": "24", "order_id": "O018", "reason": "NEGATIVE_AMOUNT"}
    assert excluded_by_row[34] == {"row": "34", "order_id": "O024", "reason": "CURRENCY"}
    assert excluded_by_row[41] == {"row": "41", "order_id": "O006", "reason": "DUPLICATE"}
    assert excluded_by_row[42] == {"row": "42", "order_id": "O030", "reason": "DUPLICATE"}
    assert excluded_by_row[43] == {"row": "43", "order_id": "O012", "reason": "MISSING_AMOUNT"}
    assert excluded_by_row[45] == {"row": "45", "order_id": "O012", "reason": "DUPLICATE"}
    assert excluded_by_row[49] == {"row": "49", "order_id": "O002", "reason": "DUPLICATE"}


def test_exclusion_reason_priority_order(tmp_path: Path) -> None:
    """Kiểm tra đúng thứ tự ưu tiên lý do loại: trùng > trạng thái > thiếu tiền > số âm > tiền tệ."""
    input_csv = tmp_path / "orders.csv"
    input_csv.write_text(
        "\n".join(
            [
                "order_id,customer_id,status,amount,currency",
                # Dòng 2: lần xuất hiện đầu tiên hợp lệ của O1
                "O1,C1,COMPLETED,100,USD",
                # Dòng 3: trùng O1 đồng thời sai trạng thái, thiếu tiền, sai tiền tệ -> ưu tiên DUPLICATE
                "O1,C1,CANCELLED,,EUR",
                # Dòng 4: không trùng nhưng sai trạng thái + thiếu tiền + sai tiền tệ -> ưu tiên STATUS
                "O2,C1,PENDING,,EUR",
                # Dòng 5: COMPLETED + thiếu tiền + sai tiền tệ -> ưu tiên MISSING_AMOUNT
                "O3,C1,COMPLETED,,EUR",
                # Dòng 6: COMPLETED + số âm + sai tiền tệ -> ưu tiên NEGATIVE_AMOUNT
                "O4,C1,COMPLETED,-5,EUR",
                # Dòng 7: COMPLETED + số tiền >= 0 + sai tiền tệ -> ưu tiên CURRENCY
                "O5,C1,COMPLETED,500,JPY",
                # Dòng 8: lặp lại mã O2 (dù dòng 4 của O2 đã bị loại) -> ưu tiên DUPLICATE thay vì STATUS
                "O2,C1,PENDING,,EUR",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    clean_csv = tmp_path / "clean.csv"
    excluded_csv = tmp_path / "excluded.csv"
    summary_json = tmp_path / "summary.json"

    summary = process_orders(input_csv, clean_csv, excluded_csv, summary_json)
    excluded_rows = _read_csv(excluded_csv)

    assert summary["valid_orders"] == 1
    assert summary["revenue_vnd"] == 2_440_000
    assert excluded_rows == [
        {"row": "3", "order_id": "O1", "reason": "DUPLICATE"},
        {"row": "4", "order_id": "O2", "reason": "STATUS"},
        {"row": "5", "order_id": "O3", "reason": "MISSING_AMOUNT"},
        {"row": "6", "order_id": "O4", "reason": "NEGATIVE_AMOUNT"},
        {"row": "7", "order_id": "O5", "reason": "CURRENCY"},
        {"row": "8", "order_id": "O2", "reason": "DUPLICATE"},
    ]


def test_zero_amount_customer_included_and_excluded_customer_omitted(tmp_path: Path) -> None:
    """Khách có đơn hợp lệ 0 VND vẫn có mặt trong summary; khách chỉ có đơn loại bị bỏ qua."""
    input_csv = tmp_path / "orders.csv"
    input_csv.write_text(
        "\n".join(
            [
                "order_id,customer_id,status,amount,currency",
                "O1,C_ZERO,COMPLETED,0,VND",
                "O2,C_ONLY_BAD,CANCELLED,500000,VND",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    summary = process_orders(
        input_csv,
        tmp_path / "clean.csv",
        tmp_path / "excluded.csv",
        tmp_path / "summary.json",
    )
    assert summary == {
        "valid_orders": 1,
        "revenue_vnd": 0,
        "revenue_by_customer": {"C_ZERO": 0},
    }


def test_empty_orders_csv_with_bom(tmp_path: Path) -> None:
    """Kiểm tra file CSV chỉ có header và có ký tự BOM (UTF-8-SIG) ở đầu file."""
    input_csv = tmp_path / "orders.csv"
    input_csv.write_text("order_id,customer_id,status,amount,currency\n", encoding="utf-8-sig")

    summary = process_orders(
        input_csv,
        tmp_path / "clean.csv",
        tmp_path / "excluded.csv",
        tmp_path / "summary.json",
    )
    assert summary == {
        "valid_orders": 0,
        "revenue_vnd": 0,
        "revenue_by_customer": {},
    }
    assert _read_csv(tmp_path / "clean.csv") == []
    assert _read_csv(tmp_path / "excluded.csv") == []
