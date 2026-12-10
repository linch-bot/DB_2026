# Документація схеми бази даних (TechStore E-Commerce)

## Діаграма сутність-зв'язок (ERD)

```mermaid
erDiagram
    categories ||--o{ products : "has"
    suppliers ||--o{ products : "supplies"
    products ||--o{ product_tags : "tagged_with"
    products ||--o{ order_items : "included_in"
    products ||--o{ reviews : "receives"
    customers ||--o{ orders : "places"
    customers ||--o{ reviews : "writes"
    shipping_cities ||--o{ orders : "delivery_to"
    orders ||--o{ order_items : "contains"
    orders ||--o{ payments : "paid_by"

    categories {
        int category_id PK
        varchar name UK
        text description
    }
    suppliers {
        int supplier_id PK
        varchar name
        varchar phone
        varchar email UK
    }
    shipping_cities {
        int shipping_city_id PK
        varchar city_name UK
        numeric delivery_tariff
    }
    customers {
        int customer_id PK
        varchar full_name
        varchar email UK
        varchar phone
        varchar city
        timestamptz created_at
        timestamptz deleted_at
    }
    products {
        int product_id PK
        int category_id FK
        int supplier_id FK
        varchar sku UK
        varchar name
        numeric price
        int stock_quantity
        boolean is_available
        int version
        timestamptz created_at
        timestamptz deleted_at
    }
    product_tags {
        int product_id PK,FK
        varchar tag_name PK
    }
    orders {
        int order_id PK
        int customer_id FK
        int shipping_city_id FK
        varchar shipping_address
        varchar status
        numeric total_amount
        int version
        timestamptz order_date
        timestamptz updated_at
    }
    order_items {
        int order_id PK,FK
        int product_id PK,FK
        int quantity
        numeric unit_price
    }
    payments {
        int payment_id PK
        int order_id FK
        varchar payment_method
        numeric amount
        varchar payment_status
        timestamptz paid_at
    }
    reviews {
        int review_id PK
        int product_id FK
        int customer_id FK
        smallint rating
        text comment
        timestamptz created_at
    }
```

## Опис таблиць

### Таблиця: `categories`
Призначення: Зберігає довідник категорій товарів.

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `category_id` | SERIAL | PRIMARY KEY | Унікальний ідентифікатор категорії |
| `name` | VARCHAR(100) | NOT NULL, UNIQUE | Назва категорії |
| `description` | TEXT | NULL | Опис категорії |

Зв'язки: Один-до-багатьох із `products`.

### Таблиця: `suppliers`
Призначення: Зберігає дані постачальників (винесено з `products` для досягнення 3НФ).

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `supplier_id` | SERIAL | PRIMARY KEY | Ідентифікатор постачальника |
| `name` | VARCHAR(150) | NOT NULL | Назва компанії-постачальника |
| `phone` | VARCHAR(30) | NOT NULL | Контактний телефон |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Електронна пошта постачальника |

Зв'язки: Один-до-багатьох із `products`.

### Таблиця: `shipping_cities`
Призначення: Довідник міст доставки та фіксованих тарифів (винесено з `orders` для 3НФ).

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `shipping_city_id` | SERIAL | PRIMARY KEY | Ідентифікатор міста доставки |
| `city_name` | VARCHAR(100) | NOT NULL, UNIQUE | Назва міста |
| `delivery_tariff` | NUMERIC(10, 2) | NOT NULL, CHECK (>= 0) | Вартість доставки |

Зв'язки: Один-до-багатьох із `orders`.

### Таблиця: `customers`
Призначення: Облікові записи клієнтів із підтримкою м'якого видалення (soft delete).

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `customer_id` | SERIAL | PRIMARY KEY | Ідентифікатор клієнта |
| `full_name` | VARCHAR(150) | NOT NULL | Повне ім'я клієнта |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Email клієнта |
| `phone` | VARCHAR(30) | NULL | Телефон |
| `city` | VARCHAR(100) | NULL | Місто проживання |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Дата реєстрації |
| `deleted_at` | TIMESTAMPTZ | NULL | Мітка м'якого видалення |

Індекси: `idx_customers_email_active` на `email WHERE deleted_at IS NULL`.
Зв'язки: Один-до-багатьох із `orders` та `reviews`.

### Таблиця: `products`
Призначення: Каталог товарів магазину з контролем залишків, soft delete та версіюванням.

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `product_id` | SERIAL | PRIMARY KEY | Ідентифікатор товару |
| `category_id` | INTEGER | FK -> `categories` (RESTRICT) | Категорія товару |
| `supplier_id` | INTEGER | FK -> `suppliers` (RESTRICT) | Постачальник |
| `sku` | VARCHAR(50) | NOT NULL, UNIQUE | Артикул товару |
| `name` | VARCHAR(200) | NOT NULL | Назва товару |
| `price` | NUMERIC(10, 2) | NOT NULL, CHECK (> 0) | Поточна ціна |
| `stock_quantity` | INTEGER | NOT NULL, CHECK (>= 0) | Залишок на складі |
| `is_available` | BOOLEAN | NOT NULL, DEFAULT TRUE | Доступність до продажу |
| `version` | INTEGER | NOT NULL, CHECK (>= 1) | Версія для оптимістичного блокування |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Дата додавання |
| `deleted_at` | TIMESTAMPTZ | NULL | Мітка м'якого видалення |

Індекси: `idx_products_category_price` на `(category_id, price)`, `idx_products_active` на `(product_id) WHERE deleted_at IS NULL`.
Зв'язки: Багато-до-одного з `categories` та `suppliers`; один-до-багатьох із `product_tags`, `order_items`, `reviews`.

### Таблиця: `product_tags`
Призначення: Теги товарів (усунення багатозначного поля `tags` для 1НФ/3НФ).

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `product_id` | INTEGER | PK, FK -> `products` (CASCADE) | Ідентифікатор товару |
| `tag_name` | VARCHAR(50) | PK, NOT NULL | Назва тегу |

Зв'язки: Багато-до-одного з `products`.

### Таблиця: `orders`
Призначення: Замовлення клієнтів із життєвим циклом статусів та оптимістичним блокуванням.

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `order_id` | SERIAL | PRIMARY KEY | Ідентифікатор замовлення |
| `customer_id` | INTEGER | FK -> `customers` (RESTRICT) | Клієнт |
| `shipping_city_id` | INTEGER | FK -> `shipping_cities` (RESTRICT) | Місто доставки |
| `shipping_address` | VARCHAR(255) | NOT NULL | Адреса доставки |
| `status` | VARCHAR(20) | CHECK (`pending`, `paid`, `shipped`, `delivered`, `cancelled`) | Поточний статус |
| `total_amount` | NUMERIC(12, 2) | NOT NULL, CHECK (>= 0) | Загальна сума замовлення |
| `version` | INTEGER | NOT NULL, CHECK (>= 1) | Версія для оптимістичного блокування |
| `order_date` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Дата оформлення |
| `updated_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Час останнього оновлення |

Індекси: `idx_orders_customer_status` на `(customer_id, status)`, `idx_orders_order_date` на `(order_date)`.
Зв'язки: Один-до-багатьох із `order_items` (CASCADE) та `payments` (CASCADE).

### Таблиця: `order_items`
Призначення: Зв'язок багато-до-багатьох між замовленнями та товарами.

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `order_id` | INTEGER | PK, FK -> `orders` (CASCADE) | Замовлення |
| `product_id` | INTEGER | PK, FK -> `products` (RESTRICT) | Товар |
| `quantity` | INTEGER | NOT NULL, CHECK (> 0) | Кількість одиниць |
| `unit_price` | NUMERIC(10, 2) | NOT NULL, CHECK (> 0) | Історична ціна на момент покупки |

### Таблиця: `payments`
Призначення: Платіжні транзакції по замовленнях.

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `payment_id` | SERIAL | PRIMARY KEY | Ідентифікатор платежу |
| `order_id` | INTEGER | FK -> `orders` (CASCADE) | Пов'язане замовлення |
| `payment_method` | VARCHAR(30) | CHECK (`card`, `cash`, `bank_transfer`) | Метод оплати |
| `amount` | NUMERIC(12, 2) | NOT NULL, CHECK (> 0) | Сума оплати |
| `payment_status` | VARCHAR(20) | CHECK (`pending`, `completed`, `failed`, `refunded`) | Статус оплати |
| `paid_at` | TIMESTAMPTZ | NULL | Час фактичної оплати |

### Таблиця: `reviews`
Призначення: Відгуки клієнтів про товари (один відгук на товар від клієнта).

| Стовпець | Тип | Обмеження | Опис |
| :--- | :--- | :--- | :--- |
| `review_id` | SERIAL | PRIMARY KEY | Ідентифікатор відгуку |
| `product_id` | INTEGER | FK -> `products` (CASCADE) | Товар |
| `customer_id` | INTEGER | FK -> `customers` (CASCADE) | Автор відгуку |
| `rating` | SMALLINT | NOT NULL, CHECK (1..5) | Оцінка від 1 до 5 |
| `comment` | TEXT | NULL | Текст відгуку |
| `created_at` | TIMESTAMPTZ | NOT NULL, DEFAULT NOW() | Дата публікації |

Обмеження: `UNIQUE (product_id, customer_id)`.
Індекси: `idx_reviews_product_id` на `(product_id)`.

## Рішення щодо дизайну

- **Чому обрано таку структуру:** 10 таблиць природно моделюють повний цикл e-commerce — від каталогу та постачальників до оформлення замовлень, оплат, доставки та відгуків.
- **Досягнутий рівень нормалізації (3НФ):**
  - *1НФ:* багатозначний список тегів винесено в окрему таблицю `product_tags`.
  - *2НФ:* прибрано дублювання назв товарів із `order_items` (часткова залежність від складеного ключа).
  - *3НФ:* усунуто транзитивні залежності — реквізити постачальників винесено у `suppliers`, а тарифи доставки по містах у `shipping_cities`.
- **Зроблені компроміси:**
  - Поле `unit_price` у `order_items` свідомо фіксує ціну на момент покупки, щоб майбутні зміни ціни в `products` не спотворювали історичні фінансові звіти.
  - Поле `total_amount` у `orders` зберігається для швидкого відображення списків замовлень без постійної агрегації `order_items`.
  - Для товарів і клієнтів реалізовано `deleted_at` (soft delete), щоб не порушувати цілісність історичних замовлень та аналітики.
- **Стратегія індексування:**
  - Складені індекси `idx_products_category_price` та `idx_orders_customer_status` покривають найчастіші фільтри й сортування.
  - Часткові індекси (`WHERE deleted_at IS NULL`) зменшують розмір індексів і прискорюють пошук лише серед активних записів.
  - Індекс `idx_orders_order_date` оптимізує щомісячну аналітику (`DATE_TRUNC`).