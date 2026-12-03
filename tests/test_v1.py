"""Bộ kiểm thử đơn vị cho Bài 2 (src/v1.py)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.v1 import MAX_AMOUNT, solve, solve_batch

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_V1 = ROOT_DIR / "data" / "sample_v1.json"


def test_sample_v1_cli_file_and_stdin() -> None:
    """Kiểm tra chạy v1.py qua cả tham số file và stdin với dữ liệu mẫu sample_v1.json."""
    expected = [
        {
            "id": "S1",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30000,
            "total": 30000,
        },
        {
            "id": "S2",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30000,
            "total": 30001,
        },
        {
            "id": "S3",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30000,
            "total": 509999,
        },
    ]

    res_file = subprocess.run(
        [sys.executable, "src/v1.py", str(SAMPLE_V1)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(res_file.stdout) == expected

    res_stdin = subprocess.run(
        [sys.executable, "src/v1.py"],
        cwd=ROOT_DIR,
        input=SAMPLE_V1.read_text(encoding="utf-8"),
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(res_stdin.stdout) == expected


@pytest.mark.parametrize(
    ("subtotal", "shipping", "expected_discount", "expected_shipping", "expected_total"),
    [
        # Giá trị biên nhỏ nhất
        (0, 0, 0, 0, 0),
        (0, 30_000, 0, 30_000, 30_000),
        # Mốc giảm giá: subtotal > 480,000
        (480_000, 30_000, 0, 30_000, 510_000),
        (480_001, 30_000, 57_600, 30_000, 452_401),  # floor(480001 * 0.12) = 57600
        (480_009, 30_000, 57_601, 30_000, 452_408),  # floor(480009 * 0.12) = 57601
        # Mốc trần giảm giá tối đa: 85,000
        (708_333, 25_000, 84_999, 25_000, 648_334),
        (708_334, 25_000, 85_000, 25_000, 648_334),
        (900_000, 25_000, 85_000, 25_000, 840_000),
        # Mốc miễn phí giao hàng: >= 1,020,000 (xét trên subtotal trước giảm)
        (1_019_999, 40_000, 85_000, 40_000, 974_999),
        (1_020_000, 40_000, 85_000, 0, 935_000),
        # Giá trị biên lớn nhất: 1,000,000,000
        (MAX_AMOUNT, MAX_AMOUNT, 85_000, 0, MAX_AMOUNT - 85_000),
    ],
)
def test_v1_calculation_boundaries(
    subtotal: int,
    shipping: int,
    expected_discount: int,
    expected_shipping: int,
    expected_total: int,
) -> None:
    """Kiểm tra công thức tính và các mốc biên của v1."""
    result = solve({"id": "B1", "subtotal": subtotal, "shipping": shipping})
    assert result == {
        "id": "B1",
        "automatic_discount": expected_discount,
        "voucher_discount": 0,
        "shipping": expected_shipping,
        "total": expected_total,
    }


def test_v1_ignores_extra_fields() -> None:
    """Các trường dữ liệu dư thừa ở đầu vào phải được bỏ qua không gây lỗi."""
    result = solve(
        {
            "id": "EXTRA1",
            "subtotal": 500_000,
            "shipping": 20_000,
            "voucher": "PROMO50",
            "notes": {"any": "thing"},
        }
    )
    assert result == {
        "id": "EXTRA1",
        "automatic_discount": 60_000,
        "voucher_discount": 0,
        "shipping": 20_000,
        "total": 460_000,
    }


@pytest.mark.parametrize(
    "bad_item",
    [
        {"id": "I1", "subtotal": True, "shipping": 0},
        {"id": "I2", "subtotal": False, "shipping": 0},
        {"id": "I3", "subtotal": 1000, "shipping": True},
        {"id": "I4", "subtotal": "500000", "shipping": 0},
        {"id": "I5", "subtotal": 500000, "shipping": "30000"},
        {"id": "I6", "subtotal": None, "shipping": 0},
        {"id": "I7", "subtotal": 500000, "shipping": None},
        {"id": "I8", "subtotal": 500000.0, "shipping": 0},
        {"id": "I9", "subtotal": 500000.5, "shipping": 0},
        {"id": "I10", "subtotal": 500000, "shipping": 30000.0},
        {"id": "I11", "subtotal": -1, "shipping": 0},
        {"id": "I12", "subtotal": 0, "shipping": -1},
        {"id": "I13", "subtotal": MAX_AMOUNT + 1, "shipping": 0},
        {"id": "I14", "subtotal": 0, "shipping": MAX_AMOUNT + 1},
        {"id": "I15", "shipping": 0},
        {"id": "I16", "subtotal": 0},
        {"id": "", "subtotal": 1000, "shipping": 0},
        {"id": "   ", "subtotal": 1000, "shipping": 0},
        {"id": 123, "subtotal": 1000, "shipping": 0},
        {"id": None, "subtotal": 1000, "shipping": 0},
        {"subtotal": 1000, "shipping": 0},
    ],
)
def test_v1_invalid_inputs(bad_item: dict) -> None:
    """Từ chối bool, chuỗi, null, số thập phân, số âm, quá giới hạn hoặc thiếu id bằng INVALID_INPUT."""
    result = solve(bad_item)
    assert result == {"id": bad_item.get("id"), "error": "INVALID_INPUT"}


def test_v1_batch_continues_after_invalid_item() -> None:
    """Một đơn sai trong mảng không làm dừng việc xử lý các đơn còn lại."""
    rows = [
        {"id": "A", "subtotal": 500_000, "shipping": 20_000},
        {"id": "BAD", "subtotal": "oops", "shipping": 20_000},
        "not-a-dict",
        {"id": "B", "subtotal": 1_020_000, "shipping": 35_000},
    ]
    assert solve_batch(rows) == [
        {
            "id": "A",
            "automatic_discount": 60_000,
            "voucher_discount": 0,
            "shipping": 20_000,
            "total": 460_000,
        },
        {"id": "BAD", "error": "INVALID_INPUT"},
        {"id": None, "error": "INVALID_INPUT"},
        {
            "id": "B",
            "automatic_discount": 85_000,
            "voucher_discount": 0,
            "shipping": 0,
            "total": 935_000,
        },
    ]
