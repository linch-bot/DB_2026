from decimal import Decimal

import pytest

from src.exceptions import NotFoundError, ValidationError
from src.models import Product
from src.services.analytics_service import AnalyticsService
from src.services.order_service import OrderService
from src.services.product_service import ProductService


def test_soft_delete_product_hides_from_regular_queries(db_session, sample_data):
    ps = ProductService(db_session)
    p3 = sample_data["p3"]

    deleted_product = ps.soft_delete_product(p3.product_id)
    assert deleted_product.deleted_at is not None
    assert deleted_product.is_available is False

    with pytest.raises(NotFoundError):
        ps.get_active_product(p3.product_id)

    results = ps.search_products()
    returned_ids = {row["product_id"] for row in results}
    assert p3.product_id not in returned_ids

    # Запис фізично залишився в БД для аналітики
    assert db_session.get(Product, p3.product_id) is not None


def test_search_products_filters_sort_and_pagination(db_session, sample_data):
    ps = ProductService(db_session)

    apple_products = ps.search_products(search_query="apple", sort_by="price", sort_dir="desc")
    assert len(apple_products) == 2
    assert apple_products[0]["name"] == "Apple MacBook Air"
    assert apple_products[1]["name"] == "Apple AirPods Pro"

    paged = ps.search_products(
        category_id=sample_data["cat_audio"].category_id,
        min_price=Decimal("5000"),
        max_price=Decimal("20000"),
        sort_by="price",
        sort_dir="asc",
        limit=1,
        offset=1,
    )
    assert len(paged) == 1
    assert paged[0]["name"] == "Sony WH-1000XM5"

    with pytest.raises(ValidationError):
        ps.search_products(min_price=Decimal("5000"), max_price=Decimal("1000"))


def test_list_orders_with_customer_join(db_session, sample_data):
    os_ = OrderService(db_session)
    o1 = os_.create_order(
        sample_data["customer1"].customer_id,
        sample_data["city"].shipping_city_id,
        "вул. 1",
        [{"product_id": sample_data["p1"].product_id, "quantity": 1}],
    )
    os_.update_order_status(o1.order_id, "paid", expected_version=1)

    os_.create_order(
        sample_data["customer2"].customer_id,
        sample_data["city"].shipping_city_id,
        "вул. 2",
        [{"product_id": sample_data["p2"].product_id, "quantity": 1}],
    )

    paid_orders = os_.list_orders(status="paid")
    assert len(paid_orders) == 1
    assert paid_orders[0]["customer_name"] == "Олена Коваленко"
    assert paid_orders[0]["shipping_city"] == "Львів"


def test_analytical_queries_accuracy(db_session, sample_data):
    os_ = OrderService(db_session)
    analytics = AnalyticsService(db_session)

    # 2 оплачені замовлення клієнта 1 (разом 115 000 -> VIP)
    o1 = os_.create_order(
        sample_data["customer1"].customer_id,
        sample_data["city"].shipping_city_id,
        "вул. 1",
        [
            {"product_id": sample_data["p1"].product_id, "quantity": 2},  # 90 000
            {"product_id": sample_data["p2"].product_id, "quantity": 1},  # 10 000
        ],
    )
    os_.update_order_status(o1.order_id, "paid", expected_version=1)

    o2 = os_.create_order(
        sample_data["customer1"].customer_id,
        sample_data["city"].shipping_city_id,
        "вул. 1",
        [{"product_id": sample_data["p3"].product_id, "quantity": 1}],  # 15 000
    )
    os_.update_order_status(o2.order_id, "paid", expected_version=1)

    # Скасоване замовлення клієнта 2 — не має потрапляти в аналітику
    o3 = os_.create_order(
        sample_data["customer2"].customer_id,
        sample_data["city"].shipping_city_id,
        "вул. 2",
        [{"product_id": sample_data["p3"].product_id, "quantity": 1}],
    )
    os_.update_order_status(o3.order_id, "cancelled", expected_version=1)

    # 1. Щомісячний дохід за категоріями
    monthly = analytics.monthly_revenue_by_category(min_revenue=Decimal("20000"))
    by_cat = {row["category_name"]: row["total_revenue"] for row in monthly}
    assert by_cat == {
        "Ноутбуки": Decimal("90000.00"),
        "Аудіо": Decimal("25000.00"),
    }

    # 2. Топ товарів у категорії 
    top_products = analytics.top_products_by_category(top_n=2)
    audio_top = [r for r in top_products if r["category_name"] == "Аудіо"]
    assert len(audio_top) == 2
    assert audio_top[0]["product_name"] == "Sony WH-1000XM5"
    assert audio_top[0]["rank_in_category"] == 1
    assert audio_top[0]["category_share_pct"] == Decimal("60.00")
    assert audio_top[1]["product_name"] == "Apple AirPods Pro"
    assert audio_top[1]["category_share_pct"] == Decimal("40.00")

    # 3. Customer LTV
    ltv = analytics.customer_ltv_report()
    assert len(ltv) == 1
    assert ltv[0]["full_name"] == "Олена Коваленко"
    assert ltv[0]["order_count"] == 2
    assert ltv[0]["total_spent"] == Decimal("115000.00")
    assert ltv[0]["avg_order_value"] == Decimal("57500.00")
    assert ltv[0]["customer_tier"] == "VIP"