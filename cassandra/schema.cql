CREATE KEYSPACE IF NOT EXISTS marketplace
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 1};

CREATE TABLE IF NOT EXISTS marketplace.orders_by_user (
    user_id INT,
    order_created_at TIMESTAMP,
    order_id INT,
    order_status TEXT,
    payment_status TEXT,
    total_amount DECIMAL,
    shipping_city TEXT,
    shipping_country TEXT,
    items_json TEXT,
    PRIMARY KEY ((user_id), order_created_at, order_id)
) WITH CLUSTERING ORDER BY (order_created_at DESC, order_id ASC);

CREATE TABLE IF NOT EXISTS marketplace.product_views_by_user (
    user_id INT,
    viewed_at TIMESTAMP,
    product_id INT,
    product_name TEXT,
    category_id INT,
    category_name TEXT,
    PRIMARY KEY ((user_id), viewed_at, product_id)
) WITH CLUSTERING ORDER BY (viewed_at DESC, product_id ASC);

CREATE TABLE IF NOT EXISTS marketplace.reviews_by_product (
    product_id INT,
    created_at TIMESTAMP,
    user_id INT,
    user_name TEXT,
    rating INT,
    comment TEXT,
    PRIMARY KEY ((product_id), created_at, user_id)
) WITH CLUSTERING ORDER BY (created_at DESC, user_id ASC);

CREATE TABLE IF NOT EXISTS marketplace.top_products_by_category (
    category_id INT,
    views_count INT,
    product_id INT,
    category_name TEXT,
    product_name TEXT,
    seller_id INT,
    price DECIMAL,
    PRIMARY KEY ((category_id), views_count, product_id)
) WITH CLUSTERING ORDER BY (views_count DESC, product_id ASC);
