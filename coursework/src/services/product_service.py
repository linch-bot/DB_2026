from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from src.exceptions import NotFoundError, ValidationError
from src.models import Product
from src.repositories.product_repository import ProductRepository


class ProductService:
    def __init__(self, session: Session):
        self.session = session
        self.product_repo = ProductRepository(session)

    def get_active_product(self, product_id: int) -> Product:
        product = self.product_repo.get_active_by_id(product_id)
        if not product:
            raise NotFoundError(f"Активний товар з id={product_id} не знайдено.")
        return product

    def soft_delete_product(self, product_id: int) -> Product:
        """Сценарій 3a (Soft Delete): позначає товар видаленим, зберігаючи історію замовлень."""
        try:
            product = self.product_repo.get_active_by_id(product_id)
            if not product:
                raise NotFoundError(f"Активний товар з id={product_id} не знайдено.")
            self.product_repo.soft_delete(product)
            self.session.commit()
            return product
        except Exception:
            self.session.rollback()
            raise

    def search_products(
        self,
        category_id: int | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
        search_query: str | None = None,
        sort_by: str = "price",
        sort_dir: str = "asc",
        limit: int = 20,
        offset: int = 0,
    ) -> list[dict]:
        """Сценарій 4a (Простий SELECT): пошук товарів з фільтрацією, сортуванням і пагінацією."""
        if limit <= 0 or limit > 100:
            raise ValidationError("Параметр limit має бути в межах від 1 до 100.")
        if offset < 0:
            raise ValidationError("Параметр offset не може бути від'ємним.")
        if min_price is not None and max_price is not None and min_price > max_price:
            raise ValidationError("min_price не може бути більшим за max_price.")

        return self.product_repo.search_products(
            category_id=category_id,
            min_price=min_price,
            max_price=max_price,
            search_query=search_query,
            sort_by=sort_by,
            sort_dir=sort_dir,
            limit=limit,
            offset=offset,
        )