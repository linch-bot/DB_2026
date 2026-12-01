from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.exceptions import (
    ConflictError,
    InsufficientStockError,
    InvalidStateError,
    NotFoundError,
    ValidationError,
)
from src.models import Order, OrderItem, Payment
from src.repositories.order_repository import OrderRepository
from src.repositories.product_repository import ProductRepository

VALID_PAYMENT_METHODS = {"card", "cash", "bank_transfer"}

ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"paid", "cancelled"},
    "paid": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


def calculate_order_total(items: list[dict]) -> Decimal:
    """функція підрахунку суми замовлення (використовується також у модульних тестах)."""
    if not items:
        raise ValidationError("Замовлення повинно містити хоча б один товар.")
    total = Decimal("0.00")
    for item in items:
        price = Decimal(str(item["price"]))
        quantity = int(item["quantity"])
        if price <= 0 or quantity <= 0:
            raise ValidationError("Ціна та кількість товару повинні бути більшими за 0.")
        total += price * quantity
    return total.quantize(Decimal("0.01"))


class OrderService:
    def __init__(self, session: Session):
        self.session = session
        self.order_repo = OrderRepository(session)
        self.product_repo = ProductRepository(session)

    def create_order(
        self,
        customer_id: int,
        shipping_city_id: int,
        shipping_address: str,
        items: list[dict],
        payment_method: str = "card",
    ) -> Order:
        """
        Сценарій 1: Комплексне створення замовлення в одній транзакції.
        items: [{"product_id": 1, "quantity": 2}, ...]
        """
        if not shipping_address or not shipping_address.strip():
            raise ValidationError("Адреса доставки не може бути порожньою.")
        if payment_method not in VALID_PAYMENT_METHODS:
            raise ValidationError(f"Непідтримуваний метод оплати: {payment_method}")
        if not items:
            raise ValidationError("Список товарів не може бути порожнім.")

        seen_products: set[int] = set()
        for item in items:
            pid = item.get("product_id")
            qty = item.get("quantity", 0)
            if not pid or not isinstance(qty, int) or qty <= 0:
                raise ValidationError("Кожна позиція має містити коректний product_id та quantity > 0.")
            if pid in seen_products:
                raise ValidationError(f"Товар {pid} дублюється у замовленні.")
            seen_products.add(pid)

        try:
            customer = self.order_repo.get_active_customer(customer_id)
            if not customer:
                raise NotFoundError(f"Активного клієнта з id={customer_id} не знайдено.")

            city = self.order_repo.get_shipping_city(shipping_city_id)
            if not city:
                raise NotFoundError(f"Місто доставки з id={shipping_city_id} не знайдено.")

            # Сортую product_id перед блокуванням FOR UPDATE, щоб уникнути deadlock
            sorted_items = sorted(items, key=lambda x: x["product_id"])
            locked_products = []
            priced_items = []

            for item in sorted_items:
                product = self.product_repo.get_active_for_update(item["product_id"])
                if not product:
                    raise NotFoundError(f"Активний товар з id={item['product_id']} не знайдено.")
                if not product.is_available or product.stock_quantity < item["quantity"]:
                    raise InsufficientStockError(
                        f"Недостатньо товару '{product.name}' на складі "
                        f"(доступно: {product.stock_quantity}, потрібно: {item['quantity']})."
                    )
                locked_products.append((product, item["quantity"]))
                priced_items.append({"price": product.price, "quantity": item["quantity"]})

            total_amount = calculate_order_total(priced_items)

            order = Order(
                customer_id=customer_id,
                shipping_city_id=shipping_city_id,
                shipping_address=shipping_address.strip(),
                status="pending",
                total_amount=total_amount,
            )
            self.session.add(order)
            self.session.flush()  # Отримую order_id без завершення транзакції

            for product, qty in locked_products:
                self.session.add(
                    OrderItem(
                        order_id=order.order_id,
                        product_id=product.product_id,
                        quantity=qty,
                        unit_price=product.price,
                    )
                )
                product.stock_quantity -= qty
                if product.stock_quantity == 0:
                    product.is_available = False

            payment = Payment(
                order_id=order.order_id,
                payment_method=payment_method,
                amount=total_amount,
                payment_status="pending",
            )
            self.session.add(payment)
            self.session.commit()

            return self.order_repo.get_order_with_details(order.order_id)

        except IntegrityError as exc:
            self.session.rollback()
            raise ConflictError(f"Порушення обмежень цілісності БД: {exc.orig}") from exc
        except Exception:
            self.session.rollback()
            raise

    def update_order_status(
        self, order_id: int, new_status: str, expected_version: int
    ) -> Order:
        """
        Сценарій 2: Оновлення статусу замовлення з оптимістичним блокуванням,
        перевіркою допустимих переходів та синхронізацією складу й оплати.
        """
        try:
            order = self.order_repo.get_order_with_details(order_id)
            if not order:
                raise NotFoundError(f"Замовлення з id={order_id} не знайдено.")

            allowed = ALLOWED_STATUS_TRANSITIONS.get(order.status, set())
            if new_status not in allowed:
                raise InvalidStateError(
                    f"Неможливо змінити статус замовлення з '{order.status}' на '{new_status}'."
                )

            updated = self.order_repo.update_status_optimistic(
                order_id=order_id,
                new_status=new_status,
                expected_version=expected_version,
            )
            if not updated:
                raise ConflictError(
                    f"Конфлікт одночасного оновлення замовлення id={order_id} "
                    f"(очікувана версія {expected_version} застаріла)."
                )

            # Каскадні оновлення пов'язаних сутностей залежно від нового статусу
            if new_status == "paid":
                for payment in order.payments:
                    if payment.payment_status == "pending":
                        payment.payment_status = "completed"
                        payment.paid_at = datetime.now(timezone.utc)

            elif new_status == "cancelled":
                for item in order.items:
                    product = self.product_repo.get_active_for_update(item.product_id)
                    if product:
                        product.stock_quantity += item.quantity
                        product.is_available = True
                for payment in order.payments:
                    if payment.payment_status == "completed":
                        payment.payment_status = "refunded"
                    elif payment.payment_status == "pending":
                        payment.payment_status = "failed"

            self.session.commit()
            self.session.expire_all()
            return self.order_repo.get_order_with_details(order_id)

        except Exception:
            self.session.rollback()
            raise

    def hard_delete_cancelled_order(self, order_id: int) -> bool:
        """Сценарій 3b (Hard Delete): фізично видаляє лише скасоване замовлення (з CASCADE)."""
        try:
            order = self.order_repo.get_order_with_details(order_id)
            if not order:
                raise NotFoundError(f"Замовлення з id={order_id} не знайдено.")
            if order.status != "cancelled":
                raise InvalidStateError(
                    f"Жорстке видалення дозволене лише для скасованих замовлень (поточний статус: '{order.status}')."
                )
            deleted = self.order_repo.hard_delete_order(order_id)
            self.session.commit()
            return deleted
        except Exception:
            self.session.rollback()
            raise

    def list_orders(
        self,
        status: str | None = None,
        customer_id: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """Сценарій 4b (Простий SELECT): список замовлень із даними клієнта та пагінацією."""
        if limit <= 0 or limit > 100:
            raise ValidationError("Параметр limit має бути в межах від 1 до 100.")
        if offset < 0:
            raise ValidationError("Параметр offset не може бути від'ємним.")
        return self.order_repo.list_orders_with_customer(
            status=status,
            customer_id=customer_id,
            limit=limit,
            offset=offset,
        )