from __future__ import annotations

import os
from pprint import pprint

from dotenv import load_dotenv
from neo4j import GraphDatabase


def main():
    load_dotenv()
    driver = GraphDatabase.driver(
        os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        auth=(os.getenv("NEO4J_USER", "neo4j"), os.getenv("NEO4J_PASSWORD", "password")),
    )

    try:
        with driver.session() as session:
            print("1. Recent purchase relationships")
            result = session.run(
                """
                MATCH (u:User)-[r:BOUGHT]->(p:Product)
                RETURN u.id AS user_id, p.id AS product_id, p.name AS product_name, r.quantity AS quantity, r.order_id AS order_id
                ORDER BY r.order_id DESC
                LIMIT 5
                """
            )
            pprint([record.data() for record in result])

            print("\n2. Highly rated products from followed users")
            result = session.run(
                """
                MATCH (u:User)-[:FOLLOWS]->(friend:User)-[r:REVIEWED]->(p:Product)
                WHERE r.rating >= 4
                RETURN u.id AS user_id, friend.full_name AS reviewer, p.name AS product_name, r.rating AS rating, r.comment AS comment
                ORDER BY r.rating DESC
                LIMIT 5
                """
            )
            pprint([record.data() for record in result])

            print("\n3. Most viewed products grouped by category")
            result = session.run(
                """
                MATCH (c:Category)<-[:BELONGS_TO]-(p:Product)<-[v:VIEWED]-(:User)
                RETURN c.id AS category_id, c.name AS category_name, p.id AS product_id, p.name AS product_name, count(v) AS total_views
                ORDER BY total_views DESC, category_id ASC, product_id ASC
                LIMIT 5
                """
            )
            pprint([record.data() for record in result])
    finally:
        driver.close()


if __name__ == "__main__":
    main()
