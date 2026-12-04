from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from src.exceptions import ValidationError
from src.repositories.analytics_repository import AnalyticsRepository


class AnalyticsService:
    def __init__(self, session: Session):
        self.repo = AnalyticsRepository(session)

    def monthly_revenue_by_category(self, min_revenue: Decimal = Decimal("0")) -> list[dict]:
        if min_revenue < 0:
            raise ValidationError("min_revenue не може бути від'ємним.")
        return self.repo.get_monthly_revenue_by_category(min_revenue=min_revenue)

    def top_products_by_category(self, top_n: int = 3) -> list[dict]:
        if top_n <= 0 or top_n > 50:
            raise ValidationError("top_n має бути в межах від 1 до 50.")
        return self.repo.get_top_products_by_category(top_n=top_n)

    def customer_ltv_report(self, min_spent: Decimal = Decimal("0")) -> list[dict]:
        if min_spent < 0:
            raise ValidationError("min_spent не може бути від'ємним.")
        return self.repo.get_customer_ltv_report(min_spent=min_spent)