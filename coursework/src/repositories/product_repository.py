from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import asc, desc, select
from sqlalchemy.orm import Session

from src.models import Category, Product


class ProductRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_active_by_id(self, product_id: int) -> Product | None:
        stmt = select(Product).where(
            Product.product_id == product_id,
            Product.deleted_at.is_(None),
        )
        return self.session.scalar(stmt)

    def get_active_for_update(self, product_id: int) -> Product | None:
        """Песимістичне блокування рядка товару (SELECT ... FOR UPDATE)."""
        stmt = (
            select(Product)
            .where(
                Product.product_id == product_id,
                Product.deleted_at.is_(None),
            )
            .with_for_update()
        )
        return self.session.scalar(stmt)

    def soft_delete(self, product: Product) -> Product:
        """М'яке видалення: позначаємо deleted_at і знімаємо з продажу."""
        product.deleted_at = datetime.now(timezone.utc)
        product.is_available = False
        return product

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
        """Простий SELECT #1: фільтрація, JOIN з categories, ILIKE-пошук, ORDER BY, LIMIT/OFFSET."""
        stmt = (
            select(
                Product.product_id,
                Product.sku,
                Product.name,
                Product.price,
                Product.stock_quantity,
                Product.is_available,
                Category.name.label("category_name"),
            )
            .join(Category, Product.category_id == Category.category_id)
            .where(Product.deleted_at.is_(None))
        )

        if category_id is not None:
            stmt = stmt.where(Product.category_id == category_id)
        if min_price is not None:
            stmt = stmt.where(Product.price >= min_price)
        if max_price is not None:
            stmt = stmt.where(Product.price <= max_price)
        if search_query and search_query.strip():
            stmt = stmt.where(Product.name.ilike(f"%{search_query.strip()}%"))

        sort_columns = {
            "price": Product.price,
            "name": Product.name,
            "created_at": Product.created_at,
        }
        col = sort_columns.get(sort_by, Product.price)
        order_fn = desc if sort_dir.lower() == "desc" else asc

        stmt = stmt.order_by(order_fn(col), asc(Product.product_id)).limit(limit).offset(offset)
        rows = self.session.execute(stmt).mappings().all()
        return [dict(row) for row in rows]