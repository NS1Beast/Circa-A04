"""Bộ kiểm thử đơn vị cho Bài 3 (src/v2.py), bao gồm regression test đối chiếu với v1."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from src import v1, v2

ROOT_DIR = Path(__file__).resolve().parent.parent
SAMPLE_V2 = ROOT_DIR / "data" / "sample_v2.json"


def test_sample_v2_cli_file_and_stdin() -> None:
    """Kiểm tra chạy v2.py qua cả tham số file và stdin với dữ liệu mẫu sample_v2.json."""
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
        [sys.executable, "src/v2.py", str(SAMPLE_V2)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(res_file.stdout) == expected

    res_stdin = subprocess.run(
        [sys.executable, "src/v2.py"],
        cwd=ROOT_DIR,
        input=SAMPLE_V2.read_text(encoding="utf-8"),
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(res_stdin.stdout) == expected


@pytest.mark.parametrize(
    "subtotal",
    [
        0,
        1,
        479_999,
        480_000,
        480_001,
        480_009,
        500_000,
        708_333,
        708_334,
        900_000,
        1_019_999,
        1_020_000,
        1_020_001,
        v1.MAX_AMOUNT,
    ],
)
@pytest.mark.parametrize("shipping", [0, 30_000, v1.MAX_AMOUNT])
def test_regression_v2_matches_v1_when_eligible_equals_subtotal(
    subtotal: int, shipping: int
) -> None:
    """Regression test: khi eligible == subtotal, v2 phải trả về kết quả giống hệt v1."""
    v1_item = {"id": "REG", "subtotal": subtotal, "shipping": shipping}
    v2_item = {"id": "REG", "subtotal": subtotal, "shipping": shipping, "eligible": subtotal}
    assert v2.solve(v2_item) == v1.solve(v1_item)


@pytest.mark.parametrize(
    ("subtotal", "eligible", "shipping", "expected_discount", "expected_shipping", "expected_total"),
    [
        # subtotal > 480,000 nhưng eligible <= 480,000 -> không được giảm giá
        (600_000, 0, 25_000, 0, 25_000, 625_000),
        (600_000, 480_000, 25_000, 0, 25_000, 625_000),
        # eligible > 480,000 -> giảm 12% tính trên eligible (không tính trên subtotal)
        (1_000_000, 480_001, 30_000, 57_600, 30_000, 972_400),
        (1_000_000, 500_000, 30_000, 60_000, 30_000, 970_000),
        # Trần 85,000 áp dụng trên eligible
        (1_000_000, 708_333, 30_000, 84_999, 30_000, 945_001),
        (1_000_000, 708_334, 30_000, 85_000, 30_000, 945_000),
        # Miễn phí giao hàng vẫn xét trên subtotal đầy đủ (>= 1,020,000) kể cả khi eligible nhỏ hoặc bằng 0
        (1_020_000, 0, 35_000, 0, 0, 1_020_000),
        (1_020_000, 480_000, 35_000, 0, 0, 1_020_000),
        (1_020_000, 500_000, 35_000, 60_000, 0, 960_000),
        (1_500_000, 800_000, 40_000, 85_000, 0, 1_415_000),
    ],
)
def test_v2_eligible_rules(
    subtotal: int,
    eligible: int,
    shipping: int,
    expected_discount: int,
    expected_shipping: int,
    expected_total: int,
) -> None:
    """Kiểm tra quy tắc tính giảm giá theo eligible trong khi freeship và tổng vẫn theo subtotal."""
    result = v2.solve(
        {"id": "V2", "subtotal": subtotal, "shipping": shipping, "eligible": eligible}
    )
    assert result == {
        "id": "V2",
        "automatic_discount": expected_discount,
        "voucher_discount": 0,
        "shipping": expected_shipping,
        "total": expected_total,
    }


def test_v2_ignores_extra_fields() -> None:
    """Các trường dữ liệu dư thừa ở đầu vào phải được bỏ qua không gây lỗi."""
    result = v2.solve(
        {
            "id": "EX2",
            "subtotal": 1_020_000,
            "shipping": 30_000,
            "eligible": 500_000,
            "extra_field": 999,
        }
    )
    assert result == {
        "id": "EX2",
        "automatic_discount": 60_000,
        "voucher_discount": 0,
        "shipping": 0,
        "total": 960_000,
    }


@pytest.mark.parametrize(
    "bad_item",
    [
        {"id": "E1", "subtotal": 500_000, "shipping": 0},  # Thiếu trường eligible
        {"id": "E2", "subtotal": 500_000, "shipping": 0, "eligible": -1},
        {"id": "E3", "subtotal": 500_000, "shipping": 0, "eligible": 500_001},
        {"id": "E4", "subtotal": 0, "shipping": 0, "eligible": 1},
        {"id": "E5", "subtotal": 500_000, "shipping": 0, "eligible": True},
        {"id": "E6", "subtotal": 500_000, "shipping": 0, "eligible": False},
        {"id": "E7", "subtotal": 500_000, "shipping": 0, "eligible": 1000.0},
        {"id": "E8", "subtotal": 500_000, "shipping": 0, "eligible": "1000"},
        {"id": "E9", "subtotal": 500_000, "shipping": 0, "eligible": None},
        {"id": "E10", "subtotal": -1, "shipping": 0, "eligible": -1},
        {"id": "E11", "subtotal": v2.MAX_AMOUNT + 1, "shipping": 0, "eligible": 0},
        {"id": "", "subtotal": 500_000, "shipping": 0, "eligible": 0},
    ],
)
def test_v2_invalid_inputs(bad_item: dict) -> None:
    """Từ chối eligible thiếu, âm, > subtotal hoặc sai kiểu dữ liệu bằng INVALID_INPUT."""
    assert v2.solve(bad_item) == {"id": bad_item.get("id"), "error": "INVALID_INPUT"}


def test_v2_batch_mixed_valid_and_invalid() -> None:
    """Xử lý mảng hỗn hợp đơn hợp lệ và đơn sai, không làm dừng các phần tử khác."""
    rows = [
        {"id": "OK1", "subtotal": 1_020_000, "shipping": 30_000, "eligible": 500_000},
        {"id": "BAD1", "subtotal": 400_000, "shipping": 30_000, "eligible": 450_000},
        {"id": "OK2", "subtotal": 600_000, "shipping": 20_000, "eligible": 480_000},
    ]
    assert v2.solve_batch(rows) == [
        {
            "id": "OK1",
            "automatic_discount": 60_000,
            "voucher_discount": 0,
            "shipping": 0,
            "total": 960_000,
        },
        {"id": "BAD1", "error": "INVALID_INPUT"},
        {
            "id": "OK2",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 20_000,
            "total": 620_000,
        },
    ]
