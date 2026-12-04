from __future__ import annotations

from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


class AnalyticsRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_monthly_revenue_by_category(self, min_revenue: Decimal = Decimal("0")) -> list[dict]:
        """Аналітичний запит #1: Щомісячний дохід за категоріями."""
        sql = text("""
            SELECT
                c.name AS category_name,
                TO_CHAR(DATE_TRUNC('month', o.order_date), 'YYYY-MM') AS month,
                COUNT(DISTINCT o.order_id) AS order_count,
                SUM(oi.quantity) AS units_sold,
                SUM(oi.quantity * oi.unit_price) AS total_revenue
            FROM orders o
            JOIN order_items oi ON o.order_id = oi.order_id
            JOIN products p ON oi.product_id = p.product_id
            JOIN categories c ON p.category_id = c.category_id
            WHERE o.status IN ('paid', 'shipped', 'delivered')
            GROUP BY c.name, DATE_TRUNC('month', o.order_date)
            HAVING SUM(oi.quantity * oi.unit_price) >= :min_revenue
            ORDER BY month DESC, total_revenue DESC
        """)
        rows = self.session.execute(sql, {"min_revenue": min_revenue}).mappings().all()
        return [dict(row) for row in rows]

    def get_top_products_by_category(self, top_n: int = 3) -> list[dict]:
        """Аналітичний запит #2: Топ-N товарів за виручкою в кожній категорії."""
        sql = text("""
            WITH product_revenue AS (
                SELECT
                    c.category_id,
                    c.name AS category_name,
                    p.product_id,
                    p.name AS product_name,
                    SUM(oi.quantity) AS total_units,
                    SUM(oi.quantity * oi.unit_price) AS total_revenue
                FROM products p
                JOIN categories c ON p.category_id = c.category_id
                JOIN order_items oi ON p.product_id = oi.product_id
                JOIN orders o ON oi.order_id = o.order_id
                WHERE o.status IN ('paid', 'shipped', 'delivered')
                GROUP BY c.category_id, c.name, p.product_id, p.name
            ),
            ranked_products AS (
                SELECT
                    category_name,
                    product_id,
                    product_name,
                    total_units,
                    total_revenue,
                    ROW_NUMBER() OVER (
                        PARTITION BY category_id
                        ORDER BY total_revenue DESC, product_id ASC
                    ) AS rank_in_category,
                    ROUND(
                        total_revenue * 100.0 / SUM(total_revenue) OVER (PARTITION BY category_id),
                        2
                    ) AS category_share_pct
                FROM product_revenue
            )
            SELECT
                category_name,
                rank_in_category,
                product_id,
                product_name,
                total_units,
                total_revenue,
                category_share_pct
            FROM ranked_products
            WHERE rank_in_category <= :top_n
            ORDER BY category_name ASC, rank_in_category ASC
        """)
        rows = self.session.execute(sql, {"top_n": top_n}).mappings().all()
        return [dict(row) for row in rows]

    def get_customer_ltv_report(self, min_spent: Decimal = Decimal("0")) -> list[dict]:
        """Аналітичний запит #3: Життєва цінність клієнта (Customer LTV) та сегментація."""
        sql = text("""
            WITH customer_stats AS (
                SELECT
                    c.customer_id,
                    c.full_name,
                    c.email,
                    COUNT(DISTINCT o.order_id) AS order_count,
                    SUM(oi.quantity * oi.unit_price) AS total_spent,
                    ROUND(
                        SUM(oi.quantity * oi.unit_price) / COUNT(DISTINCT o.order_id),
                        2
                    ) AS avg_order_value,
                    MIN(o.order_date) AS first_order_at,
                    MAX(o.order_date) AS last_order_at
                FROM customers c
                JOIN orders o ON c.customer_id = o.customer_id
                JOIN order_items oi ON o.order_id = oi.order_id
                WHERE c.deleted_at IS NULL
                  AND o.status IN ('paid', 'shipped', 'delivered')
                GROUP BY c.customer_id, c.full_name, c.email
            )
            SELECT
                customer_id,
                full_name,
                email,
                order_count,
                total_spent,
                avg_order_value,
                EXTRACT(DAY FROM (last_order_at - first_order_at))::INTEGER AS customer_lifetime_days,
                CASE
                    WHEN total_spent >= 100000 OR order_count >= 3 THEN 'VIP'
                    WHEN total_spent >= 40000 OR order_count >= 2 THEN 'Regular'
                    ELSE 'Occasional'
                END AS customer_tier
            FROM customer_stats
            WHERE total_spent >= :min_spent
            ORDER BY total_spent DESC
        """)
        rows = self.session.execute(sql, {"min_spent": min_spent}).mappings().all()
        return [dict(row) for row in rows]