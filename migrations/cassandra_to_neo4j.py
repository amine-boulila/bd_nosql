from __future__ import annotations

import json
import os
import time

from cassandra.cluster import Cluster
from dotenv import load_dotenv
from neo4j import GraphDatabase
from pymongo import MongoClient


CONSTRAINTS = (
    "CREATE CONSTRAINT user_id_unique IF NOT EXISTS FOR (u:User) REQUIRE u.id IS UNIQUE",
    "CREATE CONSTRAINT product_id_unique IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE",
    "CREATE CONSTRAINT category_id_unique IF NOT EXISTS FOR (c:Category) REQUIRE c.id IS UNIQUE",
)


def to_iso(value):
    return value.isoformat() if hasattr(value, "isoformat") else value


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
    keyspace = os.getenv("CASSANDRA_KEYSPACE", "marketplace")

    for attempt in range(1, 31):
        try:
            cluster = Cluster([host], port=port)
            session = cluster.connect(keyspace)
            return cluster, session
        except Exception as exc:
            if attempt == 30:
                raise
            print(f"Cassandra not ready yet ({exc}). Retrying in 5 seconds...")
            time.sleep(5)


def get_neo4j_driver():
    load_dotenv()
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "password")

    for attempt in range(1, 21):
        try:
            driver = GraphDatabase.driver(uri, auth=(user, password))
            with driver.session() as session:
                session.run("RETURN 1")
            return driver
        except Exception as exc:
            if attempt == 20:
                raise
            print(f"Neo4j not ready yet ({exc}). Retrying in 3 seconds...")
            time.sleep(3)


def create_constraints(session):
    for statement in CONSTRAINTS:
        session.run(statement)


def merge_user(session, user_id, full_name=None, username=None, city=None, country=None, joined_at=None):
    session.run(
        """
        MERGE (u:User {id: $user_id})
        SET u.full_name = COALESCE($full_name, u.full_name),
            u.username = COALESCE($username, u.username),
            u.city = COALESCE($city, u.city),
            u.country = COALESCE($country, u.country),
            u.joined_at = COALESCE($joined_at, u.joined_at)
        """,
        user_id=user_id,
        full_name=full_name,
        username=username,
        city=city,
        country=country,
        joined_at=joined_at,
    )


def merge_product(session, product_id, product_name=None, seller_id=None, price=None):
    session.run(
        """
        MERGE (p:Product {id: $product_id})
        SET p.name = COALESCE($product_name, p.name),
            p.seller_id = COALESCE($seller_id, p.seller_id),
            p.price = COALESCE($price, p.price)
        """,
        product_id=product_id,
        product_name=product_name,
        seller_id=seller_id,
        price=price,
    )


def merge_category(session, category_id, category_name=None):
    session.run(
        """
        MERGE (c:Category {id: $category_id})
        SET c.name = COALESCE($category_name, c.name)
        """,
        category_id=category_id,
        category_name=category_name,
    )


def main():
    mongo_client, mongo_db = get_mongo_database()
    cassandra_cluster, cassandra_session = get_cassandra_session()
    neo4j_driver = get_neo4j_driver()

    try:
        with neo4j_driver.session() as graph_session:
            create_constraints(graph_session)

            user_count = 0
            category_links = 0
            follow_count = 0
            view_count = 0
            review_count = 0
            bought_count = 0

            for user in mongo_db.users.find().sort("_id", 1):
                merge_user(
                    graph_session,
                    user_id=user["_id"],
                    full_name=user.get("full_name"),
                    username=user.get("username"),
                    city=user.get("location", {}).get("city"),
                    country=user.get("location", {}).get("country"),
                    joined_at=to_iso(user.get("joined_at")),
                )
                user_count += 1

            for row in cassandra_session.execute("SELECT * FROM top_products_by_category"):
                merge_product(
                    graph_session,
                    product_id=row.product_id,
                    product_name=row.product_name,
                    seller_id=row.seller_id,
                    price=float(row.price) if row.price is not None else None,
                )
                merge_category(graph_session, row.category_id, row.category_name)
                graph_session.run(
                    """
                    MATCH (p:Product {id: $product_id})
                    MATCH (c:Category {id: $category_id})
                    MERGE (p)-[:BELONGS_TO]->(c)
                    """,
                    product_id=row.product_id,
                    category_id=row.category_id,
                )
                category_links += 1

            for user in mongo_db.users.find().sort("_id", 1):
                for following_id in user.get("following_ids", []):
                    graph_session.run(
                        """
                        MERGE (u1:User {id: $follower_id})
                        MERGE (u2:User {id: $following_id})
                        MERGE (u1)-[:FOLLOWS]->(u2)
                        """,
                        follower_id=user["_id"],
                        following_id=following_id,
                    )
                    follow_count += 1

            for row in cassandra_session.execute("SELECT * FROM product_views_by_user"):
                merge_user(graph_session, user_id=row.user_id)
                merge_product(graph_session, product_id=row.product_id, product_name=row.product_name)
                graph_session.run(
                    """
                    MATCH (u:User {id: $user_id})
                    MATCH (p:Product {id: $product_id})
                    MERGE (u)-[r:VIEWED {viewed_at: $viewed_at}]->(p)
                    SET r.product_id = $product_id
                    """,
                    user_id=row.user_id,
                    product_id=row.product_id,
                    viewed_at=to_iso(row.viewed_at),
                )
                view_count += 1

            for row in cassandra_session.execute("SELECT * FROM reviews_by_product"):
                merge_user(graph_session, user_id=row.user_id, full_name=row.user_name)
                merge_product(graph_session, product_id=row.product_id)
                graph_session.run(
                    """
                    MATCH (u:User {id: $user_id})
                    MATCH (p:Product {id: $product_id})
                    MERGE (u)-[r:REVIEWED {created_at: $created_at}]->(p)
                    SET r.rating = $rating,
                        r.comment = $comment
                    """,
                    user_id=row.user_id,
                    product_id=row.product_id,
                    created_at=to_iso(row.created_at),
                    rating=row.rating,
                    comment=row.comment,
                )
                review_count += 1

            for row in cassandra_session.execute("SELECT * FROM orders_by_user"):
                merge_user(graph_session, user_id=row.user_id)
                for item in json.loads(row.items_json):
                    merge_product(graph_session, product_id=item["product_id"], product_name=item.get("product_name"))
                    graph_session.run(
                        """
                        MATCH (u:User {id: $user_id})
                        MATCH (p:Product {id: $product_id})
                        MERGE (u)-[r:BOUGHT {order_id: $order_id, product_id: $product_id}]->(p)
                        SET r.quantity = $quantity,
                            r.unit_price = $unit_price,
                            r.subtotal = $subtotal,
                            r.ordered_at = $ordered_at
                        """,
                        user_id=row.user_id,
                        product_id=item["product_id"],
                        order_id=row.order_id,
                        quantity=item["quantity"],
                        unit_price=float(item["unit_price"]),
                        subtotal=float(item["subtotal"]),
                        ordered_at=to_iso(row.order_created_at),
                    )
                    bought_count += 1

        print("Migrated Cassandra data to Neo4j successfully.")
        print(
            f"Merged {user_count} users, {category_links} product-category links, {follow_count} follows, "
            f"{view_count} views, {review_count} reviews, and {bought_count} purchase relationships."
        )
    finally:
        mongo_client.close()
        cassandra_cluster.shutdown()
        neo4j_driver.close()


if __name__ == "__main__":
    main()

