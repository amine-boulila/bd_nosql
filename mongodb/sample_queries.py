from __future__ import annotations

import os
from pprint import pprint

from bson.json_util import dumps
from dotenv import load_dotenv
from pymongo import MongoClient


def main():
    load_dotenv()
    client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    database = client[os.getenv("MONGO_DB", "marketplace")]

    try:
        print("1. One product document with embedded reviews")
        product = database.products.find_one({}, sort=[("view_count", -1), ("_id", 1)])
        print(dumps(product, indent=2))

        print("\n2. Orders for one existing buyer with embedded items")
        example_order = database.orders.find_one({}, sort=[("created_at", -1)])
        if example_order:
            buyer_id = example_order["user_id"]
            orders = list(database.orders.find({"user_id": buyer_id}).sort("created_at", -1).limit(3))
            print(dumps(orders, indent=2))
        else:
            print("No order documents found.")

        print("\n3. Top viewed products by category")
        pipeline = [
            {
                "$project": {
                    "name": 1,
                    "view_count": 1,
                    "category_name": "$category.name",
                    "price": 1,
                }
            },
            {"$sort": {"category_name": 1, "view_count": -1}},
            {"$limit": 5},
        ]
        pprint(list(database.products.aggregate(pipeline)))
    finally:
        client.close()


if __name__ == "__main__":
    main()
