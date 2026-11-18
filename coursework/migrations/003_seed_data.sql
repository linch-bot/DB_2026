INSERT INTO categories (name, description) VALUES
    ('Ноутбуки', 'Ультрабуки та робочі ноутбуки'),
    ('Смартфони', 'Сучасні флагманські смартфони'),
    ('Аудіо', 'Бездротові навушники та гарнітури'),
    ('Аксесуари', 'Миші, хаби та периферія');

INSERT INTO suppliers (name, phone, email) VALUES
    ('TechDistro UA', '+380671112233', 'sales@techdistro.ua'),
    ('EuroGadgets', '+380502223344', 'orders@eurogadgets.eu'),
    ('SmartSupply', '+380933334455', 'b2b@smartsupply.ua');

INSERT INTO shipping_cities (city_name, delivery_tariff) VALUES
    ('Львів', 80.00),
    ('Київ', 90.00),
    ('Одеса', 100.00),
    ('Харків', 110.00);

INSERT INTO customers (full_name, email, phone, city) VALUES
    ('Олена Коваленко', 'olena@example.com', '+380671000001', 'Львів'),
    ('Максим Шевченко', 'maksym@example.com', '+380671000002', 'Київ'),
    ('Ірина Бондар', 'iryna@example.com', '+380671000003', 'Одеса'),
    ('Андрій Мельник', 'andrii@example.com', '+380671000004', 'Львів'),
    ('Софія Ткаченко', 'sofiia@example.com', '+380671000005', 'Харків');

INSERT INTO products (category_id, supplier_id, sku, name, price, stock_quantity) VALUES
    (1, 1, 'LAP-MBA-M3', 'Apple MacBook Air 13 M3', 48000.00, 12),
    (1, 2, 'LAP-ZEN-14', 'ASUS Zenbook 14 OLED', 39500.00, 8),
    (1, 1, 'LAP-TP-X1', 'Lenovo ThinkPad X1 Carbon', 56000.00, 5),
    (2, 2, 'PHN-IP16P', 'Apple iPhone 16 Pro 256GB', 52000.00, 15),
    (2, 1, 'PHN-S24', 'Samsung Galaxy S24', 34000.00, 20),
    (2, 3, 'PHN-PIX9', 'Google Pixel 9', 32000.00, 10),
    (3, 2, 'AUD-APP2', 'Apple AirPods Pro 2', 10500.00, 25),
    (3, 3, 'AUD-XM5', 'Sony WH-1000XM5', 14500.00, 14),
    (4, 3, 'ACC-MX3S', 'Logitech MX Master 3S', 4200.00, 30),
    (4, 3, 'ACC-HUB-C', 'Anker USB-C 7-in-1 Hub', 1800.00, 40);

INSERT INTO product_tags (product_id, tag_name) VALUES
    (1, 'apple'), (1, 'ultrabook'),
    (2, 'oled'), (2, 'ultrabook'),
    (3, 'business'), (3, 'thinkpad'),
    (4, 'apple'), (4, '5g'),
    (5, 'android'), (5, '5g'),
    (6, 'android'), (6, 'camera'),
    (7, 'anc'), (7, 'wireless'),
    (8, 'anc'), (8, 'over-ear'),
    (9, 'ergonomic'), (9, 'wireless'),
    (10, 'usb-c'), (10, 'travel');

INSERT INTO orders (customer_id, shipping_city_id, shipping_address, status, total_amount, order_date) VALUES
    (1, 1, 'вул. Городоцька, 15', 'delivered', 52200.00, '2026-09-10 11:30:00+03'),
    (2, 2, 'вул. Хрещатик, 22', 'delivered', 62500.00, '2026-09-18 15:00:00+03'),
    (1, 1, 'вул. Городоцька, 15', 'delivered', 43100.00, '2026-10-05 10:15:00+03'),
    (3, 3, 'вул. Дерибасівська, 8', 'delivered', 48500.00, '2026-10-14 14:20:00+03'),
    (1, 1, 'вул. Городоцька, 15', 'paid', 36200.00, '2026-11-02 12:45:00+02'),
    (4, 1, 'пр. Свободи, 30', 'delivered', 56000.00, '2026-11-10 17:10:00+02'),
    (2, 2, 'вул. Хрещатик, 22', 'pending', 12300.00, '2026-11-15 09:00:00+02'),
    (5, 4, 'вул. Сумська, 44', 'cancelled', 14500.00, '2026-11-18 18:30:00+02');

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 1, 48000.00), (1, 9, 1, 4200.00),
    (2, 4, 1, 52000.00), (2, 7, 1, 10500.00),
    (3, 2, 1, 39500.00), (3, 10, 2, 1800.00),
    (4, 5, 1, 34000.00), (4, 8, 1, 14500.00),
    (5, 6, 1, 32000.00), (5, 9, 1, 4200.00),
    (6, 3, 1, 56000.00),
    (7, 7, 1, 10500.00), (7, 10, 1, 1800.00),
    (8, 8, 1, 14500.00);

INSERT INTO payments (order_id, payment_method, amount, payment_status, paid_at) VALUES
    (1, 'card', 52200.00, 'completed', '2026-09-10 11:32:00+03'),
    (2, 'card', 62500.00, 'completed', '2026-09-18 15:05:00+03'),
    (3, 'bank_transfer', 43100.00, 'completed', '2026-10-05 10:30:00+03'),
    (4, 'card', 48500.00, 'completed', '2026-10-14 14:25:00+03'),
    (5, 'card', 36200.00, 'completed', '2026-11-02 12:47:00+02'),
    (6, 'bank_transfer', 56000.00, 'completed', '2026-11-10 17:20:00+02'),
    (7, 'cash', 12300.00, 'pending', NULL),
    (8, 'card', 14500.00, 'refunded', '2026-11-18 18:35:00+02');

INSERT INTO reviews (product_id, customer_id, rating, comment) VALUES
    (1, 1, 5, 'Дуже тихий і швидкий ноутбук, батарея тримає весь день.'),
    (4, 2, 5, 'Чудова камера та екран.'),
    (8, 3, 4, 'Шумозаглушення топове, але трохи гріють вуха влітку.'),
    (9, 1, 5, 'Найзручніша миша для роботи.');