-- Пошук і сортування товарів за категорією та ціною
CREATE INDEX IF NOT EXISTS idx_products_category_price
    ON products (category_id, price);

-- Частковий індекс для швидкого відбору лише активних (не видалених) товарів
CREATE INDEX IF NOT EXISTS idx_products_active
    ON products (product_id)
    WHERE deleted_at IS NULL;

-- Фільтрація замовлень за клієнтом та статусом
CREATE INDEX IF NOT EXISTS idx_orders_customer_status
    ON orders (customer_id, status);

-- Прискорення щомісячних аналітичних звітів за датою замовлення
CREATE INDEX IF NOT EXISTS idx_orders_order_date
    ON orders (order_date);

-- Швидкий пошук активних клієнтів за email
CREATE INDEX IF NOT EXISTS idx_customers_email_active
    ON customers (email)
    WHERE deleted_at IS NULL;

-- Швидкий підрахунок відгуків по товару
CREATE INDEX IF NOT EXISTS idx_reviews_product_id
    ON reviews (product_id);