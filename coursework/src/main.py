from decimal import Decimal

from src.database import SessionLocal
from src.services.analytics_service import AnalyticsService


def run_demo() -> None:
    with SessionLocal() as session:
        analytics = AnalyticsService(session)

        print("\n=== 1. Щомісячний дохід за категоріями (від 5000 грн) ===")
        for row in analytics.monthly_revenue_by_category(min_revenue=Decimal("5000")):
            print(
                f"{row['month']} | {row['category_name']:<12} | "
                f"замовлень: {row['order_count']} | шт: {row['units_sold']} | "
                f"дохід: {row['total_revenue']} грн"
            )

        print("\n=== 2. Топ-3 товари в кожній категорії ===")
        for row in analytics.top_products_by_category(top_n=3):
            print(
                f"[{row['category_name']}] #{row['rank_in_category']} "
                f"{row['product_name']} — {row['total_revenue']} грн "
                f"({row['category_share_pct']}% категорії)"
            )

        print("\n=== 3. Аналіз цінності клієнтів (LTV) ===")
        for row in analytics.customer_ltv_report():
            print(
                f"{row['full_name']:<18} | {row['customer_tier']:<10} | "
                f"замовлень: {row['order_count']} | витрачено: {row['total_spent']} грн | "
                f"сер. чек: {row['avg_order_value']} грн | днів: {row['customer_lifetime_days']}"
            )


if __name__ == "__main__":
    run_demo()