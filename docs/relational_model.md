# Relational Model

The PostgreSQL model is the starting point of the project and acts as the source of truth.

## Why It Is Relational

The data is stored in tables with clear primary keys and foreign keys:

- `products.seller_id` references `users.id`
- `products.category_id` references `categories.id`
- `orders.buyer_id` references `users.id`
- `order_items.order_id` references `orders.id`
- `order_items.product_id` references `products.id`
- `payments.order_id` references `orders.id`
- `reviews.user_id` and `reviews.product_id` connect users and products
- `follows` models a many-to-many user relationship
- `product_views` stores user-product events

## Why It Is Normalized

The schema avoids repeating the same information in multiple places:

- user information appears once in `users`
- category information appears once in `categories`
- order line items are stored separately in `order_items`
- payments are separated from orders

This reduces redundancy and keeps updates consistent.

## Advantage

PostgreSQL is a strong choice when:

- relationships must be enforced with foreign keys
- the data should remain consistent
- the schema is well structured and transactional

In this project, PostgreSQL is the clean baseline before data is remodeled for other database styles.
