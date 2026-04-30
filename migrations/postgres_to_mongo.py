from __future__ import annotations

import os
import time
from collections import defaultdict

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor
from pymongo import MongoClient


COLLECTIONS = ("users", "products", "orders")


def get_postgres_connection():
    load_dotenv()

    for attempt in range(1, 21):
        try:
            return psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=os.getenv("POSTGRES_PORT", "5432"),
                dbname=os.getenv("POSTGRES_DB", "marketplace"),
                user=os.getenv("POSTGRES_USER", "marketplace"),
                password=os.getenv("POSTGRES_PASSWORD", "marketplace"),
                cursor_factory=RealDictCursor,
            )
        except psycopg2.OperationalError as exc:
            if attempt == 20:
                raise
            print(f"PostgreSQL not ready yet ({exc}). Retrying in 3 seconds...")
            time.sleep(3)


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


def fetch_all(cursor, query: str):
    cursor.execute(query)
    return cursor.fetchall()


def main():
    postgres_connection = get_postgres_connection()
    mongo_client, mongo_db = get_mongo_database()

    try:
        with postgres_connection.cursor() as cursor:
            users = fetch_all(cursor, "SELECT * FROM users ORDER BY id")
            categories = fetch_all(cursor, "SELECT * FROM categories ORDER BY id")
            products = fetch_all(cursor, "SELECT * FROM products ORDER BY id")
            reviews = fetch_all(
                cursor,
                """
                SELECT r.*, u.full_name
                FROM reviews r
                JOIN users u ON u.id = r.user_id
                ORDER BY r.created_at
                """,
            )
            orders = fetch_all(cursor, "SELECT * FROM orders ORDER BY id")
            order_items = fetch_all(
                cursor,
                """
                SELECT oi.*, p.name AS product_name
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                ORDER BY oi.id
                """,
            )
            payments = fetch_all(cursor, "SELECT * FROM payments ORDER BY id")
            follows = fetch_all(cursor, "SELECT * FROM follows ORDER BY follower_id, following_id")
            product_views = fetch_all(
                cursor,
                """
                SELECT
                    pv.id,
                    pv.user_id,
                    pv.product_id,
                    pv.viewed_at,
                    p.name AS product_name,
                    p.category_id,
                    c.name AS category_name
                FROM product_views pv
                JOIN products p ON p.id = pv.product_id
                JOIN categories c ON c.id = p.category_id
                ORDER BY pv.id
                """,
            )

        category_lookup = {category["id"]: category for category in categories}
        payment_lookup = {payment["order_id"]: payment for payment in payments}

        reviews_by_product = defaultdict(list)
        for review in reviews:
            reviews_by_product[review["product_id"]].append(
                {
                    "user_id": review["user_id"],
                    "user_name": review["full_name"],
                    "rating": review["rating"],
                    "comment": review["comment"],
                    "created_at": review["created_at"],
                }
            )

        items_by_order = defaultdict(list)
        for item in order_items:
            items_by_order[item["order_id"]].append(
                {
                    "product_id": item["product_id"],
                    "product_name": item["product_name"],
                    "quantity": item["quantity"],
                    "unit_price": float(item["unit_price"]),
                    "subtotal": float(item["subtotal"]),
                }
            )

        following_by_user = defaultdict(list)
        followers_by_user = defaultdict(list)
        for follow in follows:
            following_by_user[follow["follower_id"]].append(follow["following_id"])
            followers_by_user[follow["following_id"]].append(follow["follower_id"])

        views_by_user = defaultdict(list)
        view_count_by_product = defaultdict(int)
        for view in product_views:
            views_by_user[view["user_id"]].append(
                {
                    "product_id": view["product_id"],
                    "product_name": view["product_name"],
                    "category": {
                        "id": view["category_id"],
                        "name": view["category_name"],
                    },
                    "viewed_at": view["viewed_at"],
                }
            )
            view_count_by_product[view["product_id"]] += 1

        user_documents = []
        for user in users:
            user_documents.append(
                {
                    "_id": user["id"],
                    "username": user["username"],
                    "email": user["email"],
                    "full_name": user["full_name"],
                    "bio": user["bio"],
                    "location": {
                        "city": user["city"],
                        "country": user["country"],
                    },
                    "joined_at": user["joined_at"],
                    "following_ids": following_by_user[user["id"]],
                    "follower_ids": followers_by_user[user["id"]],
                    "product_views": sorted(
                        views_by_user[user["id"]],
                        key=lambda entry: entry["viewed_at"],
                        reverse=True,
                    ),
                }
            )

        product_documents = []
        for product in products:
            category = category_lookup[product["category_id"]]
            product_documents.append(
                {
                    "_id": product["id"],
                    "seller_id": product["seller_id"],
                    "name": product["name"],
                    "description": product["description"],
                    "category": {
                        "id": category["id"],
                        "name": category["name"],
                    },
                    "price": float(product["price"]),
                    "stock": product["stock"],
                    "attributes": product["attributes"] or {},
                    "created_at": product["created_at"],
                    "view_count": view_count_by_product[product["id"]],
                    "reviews": reviews_by_product[product["id"]],
                }
            )

        order_documents = []
        for order in orders:
            payment = payment_lookup[order["id"]]
            order_documents.append(
                {
                    "_id": order["id"],
                    "user_id": order["buyer_id"],
                    "order_status": order["order_status"],
                    "created_at": order["created_at"],
                    "shipping_address": {
                        "address": order["shipping_address"],
                        "city": order["shipping_city"],
                        "country": order["shipping_country"],
                    },
                    "total_amount": float(order["total_amount"]),
                    "items": items_by_order[order["id"]],
                    "payment": {
                        "payment_method": payment["payment_method"],
                        "payment_status": payment["payment_status"],
                        "transaction_reference": payment["transaction_reference"],
                        "amount": float(payment["amount"]),
                        "paid_at": payment["paid_at"],
                    },
                }
            )

        for collection_name in COLLECTIONS:
            mongo_db[collection_name].delete_many({})

        if user_documents:
            mongo_db.users.insert_many(user_documents)
        if product_documents:
            mongo_db.products.insert_many(product_documents)
        if order_documents:
            mongo_db.orders.insert_many(order_documents)

        print("Migrated PostgreSQL data to MongoDB successfully.")
        print(
            f"Inserted {len(user_documents)} user documents, "
            f"{len(product_documents)} product documents, and "
            f"{len(order_documents)} order documents."
        )
    finally:
        postgres_connection.close()
        mongo_client.close()


if __name__ == "__main__":
    main()
