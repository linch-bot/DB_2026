from decimal import Decimal

import pytest

from src.exceptions import ValidationError
from src.services.order_service import ALLOWED_STATUS_TRANSITIONS, calculate_order_total


def test_calculate_order_total_valid():
    items = [
        {"price": Decimal("100.50"), "quantity": 2},
        {"price": Decimal("49.00"), "quantity": 1},
    ]
    assert calculate_order_total(items) == Decimal("250.00")


def test_calculate_order_total_empty_raises():
    with pytest.raises(ValidationError):
        calculate_order_total([])


@pytest.mark.parametrize(
    "bad_items",
    [
        [{"price": Decimal("0"), "quantity": 1}],
        [{"price": Decimal("-10.00"), "quantity": 1}],
        [{"price": Decimal("100.00"), "quantity": 0}],
        [{"price": Decimal("100.00"), "quantity": -2}],
    ],
)
def test_calculate_order_total_invalid_values_raise(bad_items):
    with pytest.raises(ValidationError):
        calculate_order_total(bad_items)


def test_allowed_status_transitions_terminal_states():
    assert ALLOWED_STATUS_TRANSITIONS["delivered"] == set()
    assert ALLOWED_STATUS_TRANSITIONS["cancelled"] == set()
    assert "paid" in ALLOWED_STATUS_TRANSITIONS["pending"]