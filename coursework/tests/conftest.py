import os
from decimal import Decimal
from pathlib import Path

import pytest
from dotenv import load_dotenv
from sqlalchemy import text

from src.database import create_session_factory
from src.models import Category, Customer, Product, ShippingCity, Supplier

load_dotenv()

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://techstore_user:techstore_pass@test_db:5432/techstore_test",
)

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


@pytest.fixture(scope="session")
def test_db_factory():
    engine, session_factory = create_session_factory(TEST_DATABASE_URL)

    raw_conn = engine.raw_connection()
    try:
        with raw_conn.cursor() as cur:
            cur.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
            for filename in ("001_initial_schema.sql", "002_add_indexes.sql"):
                sql = (MIGRATIONS_DIR / filename).read_text(encoding="utf-8")
                cur.execute(sql)
        raw_conn.commit()
    finally:
        raw_conn.close()

    yield session_factory
    engine.dispose()


@pytest.fixture()
def db_session(test_db_factory):
    session = test_db_factory()
    session.execute(
        text(
            "TRUNCATE TABLE reviews, payments, order_items, orders, product_tags, "
            "products, customers, shipping_cities, suppliers, categories "
            "RESTART IDENTITY CASCADE"
        )
    )
    session.commit()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def sample_data(db_session):
    """Базовий набір сутностей для інтеграційних тестів."""
    cat_laptops = Category(name="Ноутбуки", description="Робочі ноутбуки")
    cat_audio = Category(name="Аудіо", description="Навушники")
    supplier = Supplier(name="TechDistro", phone="+380671112233", email="test@techdistro.ua")
    city = ShippingCity(city_name="Львів", delivery_tariff=Decimal("80.00"))
    customer1 = Customer(full_name="Олена Коваленко", email="olena@test.ua", city="Львів")
    customer2 = Customer(full_name="Максим Шевченко", email="maksym@test.ua", city="Київ")

    db_session.add_all([cat_laptops, cat_audio, supplier, city, customer1, customer2])
    db_session.flush()

    p1 = Product(
        category_id=cat_laptops.category_id,
        supplier_id=supplier.supplier_id,
        sku="SKU-LAP-1",
        name="Apple MacBook Air",
        price=Decimal("45000.00"),
        stock_quantity=5,
    )
    p2 = Product(
        category_id=cat_audio.category_id,
        supplier_id=supplier.supplier_id,
        sku="SKU-AUD-1",
        name="Apple AirPods Pro",
        price=Decimal("10000.00"),
        stock_quantity=2,
    )
    p3 = Product(
        category_id=cat_audio.category_id,
        supplier_id=supplier.supplier_id,
        sku="SKU-AUD-2",
        name="Sony WH-1000XM5",
        price=Decimal("15000.00"),
        stock_quantity=4,
    )
    db_session.add_all([p1, p2, p3])
    db_session.commit()

    return {
        "cat_laptops": cat_laptops,
        "cat_audio": cat_audio,
        "city": city,
        "customer1": customer1,
        "customer2": customer2,
        "p1": p1,
        "p2": p2,
        "p3": p3,
    }