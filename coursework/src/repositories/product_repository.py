from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Product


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