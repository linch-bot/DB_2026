from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.exceptions import (
    ConflictError,
    InsufficientStockError,
    InvalidStateError,
    NotFoundError,
    ValidationError,
)
from src.models import Order, OrderItem, Payment, Product
from src.services.order_service import OrderService


def test_create_order_success_and_stock_decrement(db_session, sample_data):
    svc = OrderService(db_session)
    p1, p2 = sample_data["p1"], sample_data["p2"]

    order = svc.create_order(
        customer_id=sample_data["customer1"].customer_id,
        shipping_city_id=sample_data["city"].shipping_city_id,
        shipping_address="вул. Городоцька, 10",
        items=[
            {"product_id": p1.product_id, "quantity": 1},
            {"product_id": p2.product_id, "quantity": 2},
        ],
        payment_method="card",
    )

    assert order.order_id is not None
    assert order.status == "pending"
    assert order.version == 1
    assert order.total_amount == Decimal("65000.00")
    assert len(order.items) == 2
    assert len(order.payments) == 1
    assert order.payments[0].payment_status == "pending"

    db_session.expire_all()
    updated_p1 = db_session.get(Product, p1.product_id)
    updated_p2 = db_session.get(Product, p2.product_id)
    assert updated_p1.stock_quantity == 4
    assert updated_p1.is_available is True
    assert updated_p2.stock_quantity == 0
    assert updated_p2.is_available is False


def test_create_order_insufficient_stock_triggers_rollback(db_session, sample_data):
    """Тест сценарію збою: перевіряю повний ROLLBACK без часткових змін."""
    svc = OrderService(db_session)
    p1, p2 = sample_data["p1"], sample_data["p2"]

    with pytest.raises(InsufficientStockError):
        svc.create_order(
            customer_id=sample_data["customer1"].customer_id,
            shipping_city_id=sample_data["city"].shipping_city_id,
            shipping_address="вул. Городоцька, 10",
            items=[
                {"product_id": p1.product_id, "quantity": 1},
                {"product_id": p2.product_id, "quantity": 99},  # на складі лише 2
            ],
        )

    assert db_session.scalar(select(func.count(Order.order_id))) == 0
    assert db_session.scalar(select(func.count(OrderItem.order_id))) == 0
    assert db_session.scalar(select(func.count(Payment.payment_id))) == 0
    assert db_session.get(Product, p1.product_id).stock_quantity == 5


def test_create_order_validation_and_missing_entities(db_session, sample_data):
    svc = OrderService(db_session)

    with pytest.raises(ValidationError):
        svc.create_order(1, 1, "", [{"product_id": 1, "quantity": 1}])

    with pytest.raises(ValidationError):
        svc.create_order(1, 1, "вул. Нова, 1", [{"product_id": 1, "quantity": 1}], payment_method="crypto")

    with pytest.raises(ValidationError):
        svc.create_order(
            1,
            1,
            "вул. Нова, 1",
            [{"product_id": 1, "quantity": 1}, {"product_id": 1, "quantity": 2}],
        )

    with pytest.raises(NotFoundError):
        svc.create_order(999, 1, "вул. Нова, 1", [{"product_id": 1, "quantity": 1}])


def test_update_order_status_paid_and_cancel_restores_stock(db_session, sample_data):
    svc = OrderService(db_session)
    p1 = sample_data["p1"]

    order = svc.create_order(
        customer_id=sample_data["customer1"].customer_id,
        shipping_city_id=sample_data["city"].shipping_city_id,
        shipping_address="вул. Свободи, 5",
        items=[{"product_id": p1.product_id, "quantity": 2}],
    )
    assert db_session.get(Product, p1.product_id).stock_quantity == 3

    paid_order = svc.update_order_status(order.order_id, "paid", expected_version=1)
    assert paid_order.status == "paid"
    assert paid_order.version == 2
    assert paid_order.payments[0].payment_status == "completed"
    assert paid_order.payments[0].paid_at is not None

    cancelled_order = svc.update_order_status(order.order_id, "cancelled", expected_version=2)
    assert cancelled_order.status == "cancelled"
    assert cancelled_order.version == 3
    assert cancelled_order.payments[0].payment_status == "refunded"
    assert db_session.get(Product, p1.product_id).stock_quantity == 5


def test_update_order_status_optimistic_locking_conflict(db_session, sample_data):
    """Симуляція race condition: передаю застарілу версію expected_version=1."""
    svc = OrderService(db_session)
    order = svc.create_order(
        customer_id=sample_data["customer1"].customer_id,
        shipping_city_id=sample_data["city"].shipping_city_id,
        shipping_address="вул. Свободи, 5",
        items=[{"product_id": sample_data["p1"].product_id, "quantity": 1}],
    )

    svc.update_order_status(order.order_id, "paid", expected_version=1)

    with pytest.raises(ConflictError):
        svc.update_order_status(order.order_id, "shipped", expected_version=1)


def test_update_order_status_invalid_transition_raises(db_session, sample_data):
    svc = OrderService(db_session)
    order = svc.create_order(
        customer_id=sample_data["customer1"].customer_id,
        shipping_city_id=sample_data["city"].shipping_city_id,
        shipping_address="вул. Свободи, 5",
        items=[{"product_id": sample_data["p1"].product_id, "quantity": 1}],
    )
    svc.update_order_status(order.order_id, "cancelled", expected_version=1)

    with pytest.raises(InvalidStateError):
        svc.update_order_status(order.order_id, "paid", expected_version=2)


def test_hard_delete_cancelled_order_cascades(db_session, sample_data):
    svc = OrderService(db_session)
    order = svc.create_order(
        customer_id=sample_data["customer1"].customer_id,
        shipping_city_id=sample_data["city"].shipping_city_id,
        shipping_address="вул. Свободи, 5",
        items=[{"product_id": sample_data["p1"].product_id, "quantity": 1}],
    )

    # Не можна фізично видаляти активне замовлення
    with pytest.raises(InvalidStateError):
        svc.hard_delete_cancelled_order(order.order_id)

    svc.update_order_status(order.order_id, "cancelled", expected_version=1)
    assert svc.hard_delete_cancelled_order(order.order_id) is True

    assert db_session.get(Order, order.order_id) is None
    assert db_session.scalar(select(func.count(OrderItem.order_id))) == 0
    assert db_session.scalar(select(func.count(Payment.payment_id))) == 0