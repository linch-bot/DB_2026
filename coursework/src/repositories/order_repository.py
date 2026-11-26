from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, selectinload

from src.models import Customer, Order, ShippingCity


class OrderRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_active_customer(self, customer_id: int) -> Customer | None:
        stmt = select(Customer).where(
            Customer.customer_id == customer_id,
            Customer.deleted_at.is_(None),
        )
        return self.session.scalar(stmt)

    def get_shipping_city(self, shipping_city_id: int) -> ShippingCity | None:
        return self.session.get(ShippingCity, shipping_city_id)

    def get_order_with_details(self, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .options(
                selectinload(Order.items),
                selectinload(Order.payments),
                selectinload(Order.customer),
            )
            .where(Order.order_id == order_id)
        )
        return self.session.scalar(stmt)

    def update_status_optimistic(
        self, order_id: int, new_status: str, expected_version: int
    ) -> bool:
        """Оптимістичне блокування: оновлює рядок лише якщо version збігається."""
        stmt = (
            update(Order)
            .where(
                Order.order_id == order_id,
                Order.version == expected_version,
            )
            .values(
                status=new_status,
                version=Order.version + 1,
                updated_at=func.now(),
            )
        )
        result = self.session.execute(stmt)
        return result.rowcount == 1