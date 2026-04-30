# Cassandra Model

The Cassandra model is not designed like the relational model. It is designed around queries.

## Query-Oriented Tables

This project creates one table for each required access pattern:

- `orders_by_user`
- `product_views_by_user`
- `reviews_by_product`
- `top_products_by_category`

## Why This Is Different

In Cassandra, denormalization is expected.

Instead of asking:

- what is the clean entity design?

we ask:

- what exact query do we want to run quickly?

That is why each table stores only the columns needed for one main query, even if the same data appears in multiple tables.

## Partition Keys and Clustering Columns

The schema uses:

- partition keys to decide where rows are stored
- clustering columns to control sorting inside a partition

Examples:

- `orders_by_user` groups orders by `user_id`
- `product_views_by_user` groups views by `user_id`
- `reviews_by_product` groups reviews by `product_id`
- `top_products_by_category` groups products by `category_id` and sorts by `views_count`

## Why Cassandra Fits Here

Cassandra is useful when:

- the application needs predictable reads at scale
- the same query patterns happen frequently
- denormalization is acceptable

In this project, Cassandra highlights how data modeling changes when query speed becomes the main priority.
