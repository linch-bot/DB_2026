# Документація складних аналітичних запитів

Усі аналітичні запити реалізовано у `src/repositories/analytics_repository.py` із використанням параметризованого SQL (`sqlalchemy.text`), що повністю виключає SQL-ін'єкції.

## Запит 1: Щомісячний дохід за категоріями

**Бізнес-питання:**
Як змінюється щомісячний дохід і кількість проданих одиниць у розрізі категорій товарів (серед категорій із виручкою не нижче заданого порогу)?

**SQL-запит:**
```sql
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
ORDER BY month DESC, total_revenue DESC;
```

**Пояснення:**
- Об'єднує 4 таблиці (`orders`, `order_items`, `products`, `categories`) через `INNER JOIN`.
- Враховує лише фактично оплачені/доставлені замовлення (`paid`, `shipped`, `delivered`).
- Групує дані за категорією та місяцем (`DATE_TRUNC('month', ...)`), відсікає малі обсяги через `HAVING`.
- Сортує хронологічно (від найновішого місяця) та за спаданням виручки.

**Приклад виводу (для `min_revenue = 5000`):**

| category_name | month | order_count | units_sold | total_revenue |
| :--- | :--- | :---: | :---: | :---: |
| Ноутбуки | 2026-11 | 1 | 1 | 56000.00 |
| Смартфони | 2026-11 | 1 | 1 | 32000.00 |
| Ноутбуки | 2026-10 | 1 | 1 | 39500.00 |
| Смартфони | 2026-10 | 1 | 1 | 34000.00 |
| Аудіо | 2026-10 | 1 | 1 | 14500.00 |
| Смартфони | 2026-09 | 1 | 1 | 52000.00 |
| Ноутбуки | 2026-09 | 1 | 1 | 48000.00 |
| Аудіо | 2026-09 | 1 | 1 | 10500.00 |

## Запит 2: Топ-N товарів за виручкою в кожній категорії

**Бізнес-питання:**
Які товари приносять найбільший дохід у межах кожної категорії та яку відсоткову частку виручки категорії формує кожен товар?

**SQL-запит:**
```sql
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
ORDER BY category_name ASC, rank_in_category ASC;
```

**Пояснення:**
- Перший CTE (`product_revenue`) агрегує продажі по кожному товару в межах оплачених замовлень.
- Другий CTE (`ranked_products`) застосовує дві віконні функції: `ROW_NUMBER() OVER (PARTITION BY category_id ...)` для ранжування всередині категорії та `SUM(total_revenue) OVER (PARTITION BY category_id)` для обчислення частки у відсотках.
- Зовнішній запит залишає лише перші `top_n` позицій кожної категорії.

**Приклад виводу (для `top_n = 3`):**

| category_name | rank_in_category | product_name | total_units | total_revenue | category_share_pct |
| :--- | :---: | :--- | :---: | :---: | :---: |
| Аксесуари | 1 | Logitech MX Master 3S | 2 | 8400.00 | 70.00 |
| Аксесуари | 2 | Anker USB-C 7-in-1 Hub | 2 | 3600.00 | 30.00 |
| Аудіо | 1 | Sony WH-1000XM5 | 1 | 14500.00 | 58.00 |
| Аудіо | 2 | Apple AirPods Pro 2 | 1 | 10500.00 | 42.00 |
| Ноутбуки | 1 | Lenovo ThinkPad X1 Carbon | 1 | 56000.00 | 39.02 |
| Ноутбуки | 2 | Apple MacBook Air 13 M3 | 1 | 48000.00 | 33.45 |
| Ноутбуки | 3 | ASUS Zenbook 14 OLED | 1 | 39500.00 | 27.53 |
| Смартфони | 1 | Apple iPhone 16 Pro 256GB | 1 | 52000.00 | 44.07 |
| Смартфони | 2 | Samsung Galaxy S24 | 1 | 34000.00 | 28.81 |
| Смартфони | 3 | Google Pixel 9 | 1 | 32000.00 | 27.12 |

## Запит 3: Аналіз життєвої цінності клієнта (Customer LTV)

**Бізнес-питання:**
Хто є нашими найціннішими клієнтами за сумою витрат, який у них середній чек, скільки днів вони активні з першого до останнього замовлення та до якого сегмента (`VIP`, `Regular`, `Occasional`) вони належать?

**SQL-запит:**
```sql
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
ORDER BY total_spent DESC;
```

**Пояснення:**
- CTE `customer_stats` об'єднує `customers`, `orders` та `order_items`, ігноруючи м'яко видалених клієнтів (`deleted_at IS NULL`).
- Розраховує кількість замовлень, загальну суму витрат, середній чек (`avg_order_value`), а також дати першого й останнього замовлень (`MIN`/`MAX`).
- Зовнішній запит обчислює тривалість активності в днях (`EXTRACT(DAY FROM ...)`) і присвоює сегмент лояльності через `CASE WHEN`.

**Приклад виводу:**

| full_name | order_count | total_spent | avg_order_value | customer_lifetime_days | customer_tier |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Олена Коваленко | 3 | 131500.00 | 43833.33 | 53 | VIP |
| Максим Шевченко | 1 | 62500.00 | 62500.00 | 0 | Regular |
| Андрій Мельник | 1 | 56000.00 | 56000.00 | 0 | Regular |
| Ірина Бондар | 1 | 48500.00 | 48500.00 | 0 | Regular |