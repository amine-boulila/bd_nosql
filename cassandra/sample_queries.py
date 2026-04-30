from __future__ import annotations

import os

from cassandra.cluster import Cluster
from dotenv import load_dotenv


def print_rows(title, rows):
    print(title)
    for row in rows:
        print(dict(row._asdict()))
    print()


def main():
    load_dotenv()
    cluster = Cluster(
        [os.getenv("CASSANDRA_HOST", "localhost")],
        port=int(os.getenv("CASSANDRA_PORT", "9042")),
    )
    session = cluster.connect(os.getenv("CASSANDRA_KEYSPACE", "marketplace"))

    try:
        first_order = session.execute("SELECT user_id FROM orders_by_user LIMIT 1").one()
        if first_order:
            print_rows(
                f"1. Orders by user {first_order.user_id}",
                session.execute("SELECT * FROM orders_by_user WHERE user_id = %s LIMIT 5", (first_order.user_id,)),
            )

        first_view = session.execute("SELECT user_id FROM product_views_by_user LIMIT 1").one()
        if first_view:
            print_rows(
                f"2. Product views by user {first_view.user_id}",
                session.execute("SELECT * FROM product_views_by_user WHERE user_id = %s LIMIT 5", (first_view.user_id,)),
            )

        first_review = session.execute("SELECT product_id FROM reviews_by_product LIMIT 1").one()
        if first_review:
            print_rows(
                f"3. Reviews for product {first_review.product_id}",
                session.execute("SELECT * FROM reviews_by_product WHERE product_id = %s LIMIT 5", (first_review.product_id,)),
            )

        first_top = session.execute("SELECT category_id FROM top_products_by_category LIMIT 1").one()
        if first_top:
            print_rows(
                f"4. Top viewed products in category {first_top.category_id}",
                session.execute("SELECT * FROM top_products_by_category WHERE category_id = %s LIMIT 5", (first_top.category_id,)),
            )
    finally:
        cluster.shutdown()


if __name__ == "__main__":
    main()
