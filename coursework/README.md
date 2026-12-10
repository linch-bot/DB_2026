# TechStore E-Commerce — Курсова робота з баз даних

Backend-додаток для інтернет-магазину електроніки **TechStore**, що демонструє проєктування реляційної БД у 3НФ, транзакційні операції з блокуванням, м'яке та жорстке видалення, прості й аналітичні SQL-запити, автоматичне тестування та контейнеризацію.

- **Предметна область:** Інтернет-магазин електроніки (каталог товарів, постачальники, клієнти, замовлення, оплати, доставка, відгуки).
- **Формат виконання:** Індивідуальний проєкт.

## Технологічний стек

- **Мова програмування:** Python 3.12
- **СУБД:** PostgreSQL 16
- **ORM / SQL Builder:** SQLAlchemy 2.0 + `psycopg2-binary`
- **Тестування:** Pytest 8.3 + `pytest-cov`
- **Контейнеризація:** Docker та Docker Compose

## Інструкції з налаштування

1. Клонуйте репозиторій і перейдіть у папку курсової:
   ```bash
   git clone [https://github.com/linch-bot/DB_2026.git](https://github.com/linch-bot/DB_2026.git)
   cd DB_2026/coursework
   ```
2. Створіть файл `.env` на основі шаблону:
   ```bash
   cp .env.example .env
   ```
   *(У Windows PowerShell: `Copy-Item .env.example .env`)*
3. Запустіть сервіси (PostgreSQL, тестову БД та контейнер додатку):
   ```bash
   docker compose up -d --build
   ```
   Під час першого запуску PostgreSQL автоматично виконає міграції з папки `migrations/` (`001_initial_schema.sql`, `002_add_indexes.sql`, `003_seed_data.sql`).

## Запуск додатку

Запуск демонстраційного CLI-скрипта з виводом аналітичних звітів:
```bash
docker compose exec app python -m src.main
```

## Запуск тестів

Тести виконуються на **окремій тестовій базі даних** (`test_db`) з автоматичним очищенням таблиць перед кожним тестом.

- **Запустити всі тести з підрахунком покриття:**
  ```bash
  docker compose exec app pytest -v --cov=src --cov-report=term-missing
  ```
- **Запустити конкретний тестовий файл:**
  ```bash
  docker compose exec app pytest -v tests/integration/test_orders_crud.py
  docker compose exec app pytest -v tests/unit/test_validators.py
  ```

## Огляд структури проєкту

```text
coursework/
├── docker-compose.yml        # Сервіси PostgreSQL (db, test_db) та додатку (app)
├── Dockerfile                # Образ Python 3.12 для додатку
├── requirements.txt          # Залежності Python
├── .env.example              # Шаблон змінних середовища
├── README.md                 # Основна документація
├── docs/
│   ├── schema.md             # ER-діаграма, опис таблиць, 3НФ та індекси
│   └── queries.md            # Документація складних аналітичних запитів
├── migrations/
│   ├── 001_initial_schema.sql # DDL-схема (10 таблиць у 3НФ, PK/FK/UNIQUE/CHECK)
│   ├── 002_add_indexes.sql    # 6 індексів для оптимізації запитів
│   └── 003_seed_data.sql      # Початкові тестові дані
├── src/
│   ├── database.py           # Підключення SQLAlchemy та фабрика сесій
│   ├── exceptions.py         # Доменні винятки (валідація, конфлікти, залишки)
│   ├── main.py               # Точка входу для демонстрації аналітики
│   ├── models/               # ORM-моделі таблиць
│   ├── repositories/         # Шар доступу до даних (CRUD + аналітичний SQL)
│   └── services/             # Бізнес-логіка, транзакції, блокування
└── tests/
    ├── conftest.py           # Фікстури тестової БД та TRUNCATE між тестами
    ├── unit/                 # Модульні тести бізнес-логіки без БД
    └── integration/          # Інтеграційні тести CRUD, ROLLBACK, блокувань та аналітики
```

## Приклади використання

```python
from decimal import Decimal
from src.database import SessionLocal
from src.services.order_service import OrderService
from src.services.product_service import ProductService
from src.services.analytics_service import AnalyticsService

with SessionLocal() as session:
    # 1. Пошук товарів із фільтрацією, сортуванням і пагінацією
    products = ProductService(session).search_products(
        search_query="Apple", sort_by="price", sort_dir="desc", limit=10, offset=0
    )

    # 2. Транзакційне створення замовлення + оптимістичне оновлення статусу
    order_svc = OrderService(session)
    order = order_svc.create_order(
        customer_id=1,
        shipping_city_id=1,
        shipping_address="вул. Городоцька, 15",
        items=[{"product_id": 10, "quantity": 1}],
        payment_method="card",
    )
    order = order_svc.update_order_status(order.order_id, "paid", expected_version=order.version)

    # 3. Аналітичний звіт LTV клієнтів
    ltv = AnalyticsService(session).customer_ltv_report(min_spent=Decimal("10000"))
```