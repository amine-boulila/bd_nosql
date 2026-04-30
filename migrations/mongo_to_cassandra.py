from __future__ import annotations

import json
import os
import time
from decimal import Decimal
from pathlib import Path

from cassandra.cluster import Cluster
from dotenv import load_dotenv
from pymongo import MongoClient


TABLE_NAMES = (
    "orders_by_user",
    "product_views_by_user",
    "reviews_by_product",
    "top_products_by_category",
)


def get_mongo_database():
    load_dotenv()
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    database_name = os.getenv("MONGO_DB", "marketplace")

    for attempt in range(1, 21):
        try:
            client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
            client.admin.command("ping")
            return client, client[database_name]
        except Exception as exc:
            if attempt == 20:
                raise
            print(f"MongoDB not ready yet ({exc}). Retrying in 3 seconds...")
            time.sleep(3)


def get_cassandra_session():
    load_dotenv()
    host = os.getenv("CASSANDRA_HOST", "localhost")
    port = int(os.getenv("CASSANDRA_PORT", "9042"))

    for attempt in range(1, 31):
        try:
            cluster = Cluster([host], port=port)
            session = cluster.connect()
            return cluster, session
        except Exception as exc:
            if attempt == 30:
                raise
            print(f"Cassandra not ready yet ({exc}). Retrying in 5 seconds...")
            time.sleep(5)


def apply_schema(session):
    schema_path = Path(__file__).resolve().parents[1] / "cassandra" / "schema.cql"
    script = schema_path.read_text(encoding="utf-8-sig")

    for statement in script.split(";"):
        cleaned = statement.strip()
        if cleaned:
            session.execute(cleaned)


def truncate_tables(session):
    for table_name in TABLE_NAMES:
        session.execute(f"TRUNCATE {table_name}")


def main():
    mongo_client, mongo_db = get_mongo_database()
    cassandra_cluster, cassandra_session = get_cassandra_session()
    keyspace = os.getenv("CASSANDRA_KEYSPACE", "marketplace")

    try:
        apply_schema(cassandra_session)
        cassandra_session.set_keyspace(keyspace)
        truncate_tables(cassandra_session)

        order_count = 0
        view_count = 0
        review_count = 0
        top_product_count = 0

        orders_query = """
            INSERT INTO orders_by_user (
                user_id,
                order_created_at,
                order_id,
                order_status,
                payment_status,
                total_amount,
                shipping_city,
                shipping_country,
                items_json
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        for order in mongo_db.orders.find().sort("_id", 1):
            cassandra_session.execute(
                orders_query,
                (
                    order["user_id"],
                    order["created_at"],
                    order["_id"],
                    order["order_status"],
                    order["payment"]["payment_status"],
                    Decimal(str(order["total_amount"])),
                    order["shipping_address"]["city"],
                    order["shipping_address"]["country"],
                    json.dumps(order["items"]),
                ),
            )
            order_count += 1

        views_query = """
            INSERT INTO product_views_by_user (
                user_id,
                viewed_at,
                product_id,
                product_name,
                category_id,
                category_name
            ) VALUES (%s, %s, %s, %s, %s, %s)
        """
        for user in mongo_db.users.find().sort("_id", 1):
            for view in user.get("product_views", []):
                cassandra_session.execute(
                    views_query,
                    (
                        user["_id"],
                        view["viewed_at"],
                        view["product_id"],
                        view["product_name"],
                        view["category"]["id"],
                        view["category"]["name"],
                    ),
                )
                view_count += 1

        reviews_query = """
            INSERT INTO reviews_by_product (
                product_id,
                created_at,
                user_id,
                user_name,
                rating,
                comment
            ) VALUES (%s, %s, %s, %s, %s, %s)
        """
        top_products_query = """
            INSERT INTO top_products_by_category (
                category_id,
                views_count,
                product_id,
                category_name,
                product_name,
                seller_id,
                price
            ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        for product in mongo_db.products.find().sort("_id", 1):
            for review in product.get("reviews", []):
                cassandra_session.execute(
                    reviews_query,
                    (
                        product["_id"],
                        review["created_at"],
                        review["user_id"],
                        review.get("user_name", "Unknown User"),
                        review["rating"],
                        review["comment"],
                    ),
                )
                review_count += 1

            cassandra_session.execute(
                top_products_query,
                (
                    product["category"]["id"],
                    int(product.get("view_count", 0)),
                    product["_id"],
                    product["category"]["name"],
                    product["name"],
                    product["seller_id"],
                    Decimal(str(product["price"])),
                ),
            )
            top_product_count += 1

        print("Migrated MongoDB data to Cassandra successfully.")
        print(
            f"Inserted {order_count} rows into orders_by_user, "
            f"{view_count} rows into product_views_by_user, "
            f"{review_count} rows into reviews_by_product, and "
            f"{top_product_count} rows into top_products_by_category."
        )
    finally:
        mongo_client.close()
        cassandra_cluster.shutdown()


if __name__ == "__main__":
    main()


