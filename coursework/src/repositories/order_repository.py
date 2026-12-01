from __future__ import annotations

from sqlalchemy import delete, desc, func, select, update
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

    def hard_delete_order(self, order_id: int) -> bool:
        """Жорстке видалення замовлення (order_items та payments видаляються каскадно в БД)."""
        stmt = delete(Order).where(Order.order_id == order_id)
        result = self.session.execute(stmt)
        return result.rowcount == 1

    def list_orders_with_customer(
        self,
        status: str | None = None,
        customer_id: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """Простий SELECT #2: JOIN orders + customers + shipping_cities, фільтри, сортування, пагінація."""
        stmt = (
            select(
                Order.order_id,
                Order.status,
                Order.total_amount,
                Order.order_date,
                Customer.full_name.label("customer_name"),
                Customer.email.label("customer_email"),
                ShippingCity.city_name.label("shipping_city"),
            )
            .join(Customer, Order.customer_id == Customer.customer_id)
            .join(ShippingCity, Order.shipping_city_id == ShippingCity.shipping_city_id)
        )

        if status is not None:
            stmt = stmt.where(Order.status == status)
        if customer_id is not None:
            stmt = stmt.where(Order.customer_id == customer_id)

        stmt = stmt.order_by(desc(Order.order_date), desc(Order.order_id)).limit(limit).offset(offset)
        rows = self.session.execute(stmt).mappings().all()
        return [dict(row) for row in rows]