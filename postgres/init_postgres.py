from __future__ import annotations

import os
import random
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from faker import Faker
from psycopg2.extras import Json, execute_batch


USER_COUNT = 20
CATEGORY_COUNT = 8
PRODUCT_COUNT = 50
ORDER_COUNT = 40
ORDER_ITEM_COUNT = 100
REVIEW_COUNT = 60
FOLLOW_COUNT = 45
PRODUCT_VIEW_COUNT = 220


def get_connection():
    load_dotenv()

    for attempt in range(1, 21):
        try:
            return psycopg2.connect(
                host=os.getenv("POSTGRES_HOST", "localhost"),
                port=os.getenv("POSTGRES_PORT", "5432"),
                dbname=os.getenv("POSTGRES_DB", "marketplace"),
                user=os.getenv("POSTGRES_USER", "marketplace"),
                password=os.getenv("POSTGRES_PASSWORD", "marketplace"),
            )
        except UnicodeDecodeError as exc:
            raise RuntimeError(
                "Unable to connect to PostgreSQL with the configured host/port. "
                "On Windows this can happen when another local PostgreSQL service is "
                "listening on the same port as the Docker container. Check POSTGRES_HOST, "
                "POSTGRES_PORT, and whether the Docker PostgreSQL service is actually the "
                "one answering on that port."
            ) from exc
        except psycopg2.OperationalError as exc:
            if attempt == 20:
                raise
            print(f"PostgreSQL not ready yet ({exc}). Retrying in 3 seconds...")
            time.sleep(3)


def load_schema(cursor) -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    cursor.execute(schema_path.read_text(encoding="utf-8-sig"))


def build_categories():
    return [
        {"id": 1, "name": "Fashion", "description": "Clothing, shoes, and wearable accessories."},
        {"id": 2, "name": "Electronics", "description": "Phones, gadgets, and everyday electronics."},
        {"id": 3, "name": "Beauty", "description": "Personal care, skincare, and cosmetics."},
        {"id": 4, "name": "Home Decor", "description": "Decor pieces and practical home accessories."},
        {"id": 5, "name": "Sports", "description": "Fitness gear, outdoor items, and activewear."},
        {"id": 6, "name": "Books", "description": "Printed books, study guides, and journals."},
        {"id": 7, "name": "Grocery", "description": "Packaged food, drinks, and kitchen staples."},
        {"id": 8, "name": "Art & Collectibles", "description": "Handmade art, prints, and collectible items."},
    ]


def build_users(fake: Faker, now: datetime):
    locations = [
        ("Lagos", "Nigeria"),
        ("Abuja", "Nigeria"),
        ("Accra", "Ghana"),
        ("Nairobi", "Kenya"),
        ("Cape Town", "South Africa"),
        ("Casablanca", "Morocco"),
        ("Cairo", "Egypt"),
        ("Kigali", "Rwanda"),
        ("Dakar", "Senegal"),
        ("London", "United Kingdom"),
    ]

    users = []
    for user_id in range(1, USER_COUNT + 1):
        first_name = fake.first_name()
        last_name = fake.last_name()
        city, country = random.choice(locations)
        users.append(
            {
                "id": user_id,
                "username": f"{first_name.lower()}_{last_name.lower()}_{user_id}",
                "email": f"{first_name.lower()}.{last_name.lower()}{user_id}@example.com",
                "full_name": f"{first_name} {last_name}",
                "bio": fake.sentence(nb_words=12),
                "city": city,
                "country": country,
                "joined_at": now - timedelta(days=random.randint(120, 900)),
            }
        )
    return users


def build_product_attributes(category_name: str, fake: Faker):
    colors = ["black", "white", "blue", "green", "red", "beige"]
    brands = ["Nova", "Urban Leaf", "Peak", "Aster", "Kiln", "BrightCo", "Atlas"]
    conditions = ["new", "like new", "gently used"]

    if category_name == "Fashion":
        return {
            "brand": random.choice(brands),
            "color": random.choice(colors),
            "size": random.choice(["S", "M", "L", "XL"]),
            "condition": random.choice(conditions),
            "material": random.choice(["cotton", "linen", "denim"]),
        }
    if category_name == "Electronics":
        return {
            "brand": random.choice(brands),
            "color": random.choice(colors),
            "condition": random.choice(["new", "refurbished"]),
            "warranty_months": random.choice([6, 12, 24]),
        }
    if category_name == "Beauty":
        return {
            "brand": random.choice(brands),
            "skin_type": random.choice(["all", "dry", "oily", "sensitive"]),
            "volume_ml": random.choice([50, 100, 200]),
        }
    if category_name == "Home Decor":
        return {
            "brand": random.choice(brands),
            "color": random.choice(colors),
            "material": random.choice(["wood", "ceramic", "glass", "metal"]),
        }
    if category_name == "Sports":
        return {
            "brand": random.choice(brands),
            "color": random.choice(colors),
            "size": random.choice(["compact", "standard", "pro"]),
        }
    if category_name == "Books":
        return {
            "author_style": random.choice(["academic", "practical", "storytelling"]),
            "language": random.choice(["English", "French"]),
            "format": random.choice(["paperback", "hardcover"]),
        }
    if category_name == "Grocery":
        return {
            "brand": random.choice(brands),
            "package_size": random.choice(["250g", "500g", "1kg"]),
            "organic": random.choice([True, False]),
        }
    return {
        "artist": fake.last_name(),
        "color": random.choice(colors),
        "material": random.choice(["canvas", "paper", "clay", "mixed media"]),
    }


def build_product_name(category_name: str):
    catalog = {
        "Fashion": ["Jacket", "Sneakers", "Handbag", "Summer Dress", "Trousers", "Hoodie"],
        "Electronics": ["Wireless Earbuds", "Smart Lamp", "Bluetooth Speaker", "Phone Stand", "Webcam", "Power Bank"],
        "Beauty": ["Face Serum", "Body Butter", "Lip Set", "Hair Oil", "Cleanser", "Sunscreen"],
        "Home Decor": ["Wall Mirror", "Table Vase", "Throw Pillow", "Desk Organizer", "Floor Lamp", "Planter"],
        "Sports": ["Yoga Mat", "Running Belt", "Water Bottle", "Resistance Band", "Fitness Gloves", "Camping Mug"],
        "Books": ["Business Guide", "Revision Notes", "Cookbook", "Poetry Collection", "Design Workbook", "Travel Journal"],
        "Grocery": ["Coffee Beans", "Herbal Tea", "Granola Mix", "Spice Pack", "Honey Jar", "Dried Fruit Box"],
        "Art & Collectibles": ["Art Print", "Ceramic Bowl", "Beaded Bracelet", "Sketch Set", "Vintage Postcard", "Mini Sculpture"],
    }
    adjectives = ["Classic", "Modern", "Bold", "Compact", "Premium", "Everyday", "Handmade"]
    return f"{random.choice(adjectives)} {random.choice(catalog[category_name])}"


def build_products(fake: Faker, categories, users, now: datetime):
    price_ranges = {
        "Fashion": (18, 140),
        "Electronics": (25, 260),
        "Beauty": (10, 80),
        "Home Decor": (15, 180),
        "Sports": (12, 150),
        "Books": (8, 45),
        "Grocery": (5, 35),
        "Art & Collectibles": (20, 220),
    }

    products = []
    user_ids = [user["id"] for user in users]
    for product_id in range(1, PRODUCT_COUNT + 1):
        category = categories[(product_id - 1) % CATEGORY_COUNT]
        low, high = price_ranges[category["name"]]
        price = Decimal(str(round(random.uniform(low, high), 2)))
        products.append(
            {
                "id": product_id,
                "seller_id": random.choice(user_ids),
                "category_id": category["id"],
                "name": build_product_name(category["name"]),
                "description": fake.sentence(nb_words=18),
                "price": price,
                "stock": random.randint(5, 60),
                "attributes": build_product_attributes(category["name"], fake),
                "created_at": now - timedelta(days=random.randint(10, 180)),
            }
        )
    return products


def build_orders(fake: Faker, products, users, now: datetime):
    user_ids = [user["id"] for user in users]
    user_lookup = {user["id"]: user for user in users}
    order_statuses = ["delivered", "shipped", "processing", "cancelled"]
    payment_methods = ["card", "bank transfer", "mobile money", "paypal"]

    orders = []
    order_items = []
    payments = []
    purchased_pairs = []

    item_distribution = [3] * 20 + [2] * 20
    random.shuffle(item_distribution)

    next_order_item_id = 1
    for order_id in range(1, ORDER_COUNT + 1):
        buyer_id = random.choice(user_ids)
        buyer = user_lookup[buyer_id]
        order_created_at = now - timedelta(
            days=random.randint(1, 90),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        order_status = random.choices(order_statuses, weights=[24, 8, 6, 2], k=1)[0]

        available_products = [product for product in products if product["seller_id"] != buyer_id]
        chosen_products = random.sample(available_products, item_distribution[order_id - 1])

        total_amount = Decimal("0.00")
        for product in chosen_products:
            quantity = random.randint(1, 3)
            subtotal = (product["price"] * quantity).quantize(Decimal("0.01"))
            order_items.append(
                {
                    "id": next_order_item_id,
                    "order_id": order_id,
                    "product_id": product["id"],
                    "quantity": quantity,
                    "unit_price": product["price"],
                    "subtotal": subtotal,
                }
            )
            purchased_pairs.append(
                {
                    "user_id": buyer_id,
                    "product_id": product["id"],
                    "ordered_at": order_created_at,
                }
            )
            next_order_item_id += 1
            total_amount += subtotal

        orders.append(
            {
                "id": order_id,
                "buyer_id": buyer_id,
                "order_status": order_status,
                "shipping_address": fake.street_address(),
                "shipping_city": buyer["city"],
                "shipping_country": buyer["country"],
                "created_at": order_created_at,
                "total_amount": total_amount.quantize(Decimal("0.01")),
            }
        )

        payment_status = "refunded" if order_status == "cancelled" else "paid"
        payments.append(
            {
                "id": order_id,
                "order_id": order_id,
                "payment_method": random.choice(payment_methods),
                "payment_status": payment_status,
                "transaction_reference": f"TXN-{order_id:04d}-{random.randint(1000, 9999)}",
                "amount": total_amount.quantize(Decimal("0.01")),
                "paid_at": order_created_at + timedelta(hours=random.randint(1, 48)),
            }
        )

    assert len(order_items) == ORDER_ITEM_COUNT
    return orders, order_items, payments, purchased_pairs


def build_review_comment(rating: int):
    comments = {
        5: [
            "Excellent quality and exactly as described.",
            "Fast delivery and the product looks great.",
            "Very happy with this purchase.",
        ],
        4: [
            "Good product and worth the price.",
            "Looks nice and works well so far.",
            "Solid experience overall.",
        ],
        3: [
            "Decent item, but there is room for improvement.",
            "Average experience and acceptable quality.",
        ],
        2: [
            "The item arrived, but it did not fully match my expectations.",
            "Usable, though the finish could be better.",
        ],
    }
    return random.choice(comments[rating])


def build_reviews(purchased_pairs, now: datetime):
    unique_pairs = {}
    for pair in purchased_pairs:
        key = (pair["product_id"], pair["user_id"])
        unique_pairs.setdefault(key, pair["ordered_at"])

    candidates = list(unique_pairs.items())
    random.shuffle(candidates)

    reviews = []
    for review_id, ((product_id, user_id), ordered_at) in enumerate(candidates[:REVIEW_COUNT], start=1):
        rating = random.choices([5, 4, 3, 2], weights=[7, 6, 2, 1], k=1)[0]
        review_created_at = min(now, ordered_at + timedelta(days=random.randint(1, 20)))
        reviews.append(
            {
                "id": review_id,
                "product_id": product_id,
                "user_id": user_id,
                "rating": rating,
                "comment": build_review_comment(rating),
                "created_at": review_created_at,
            }
        )
    return reviews


def build_follows(now: datetime):
    follows = []
    seen_pairs = set()
    user_ids = list(range(1, USER_COUNT + 1))

    while len(follows) < FOLLOW_COUNT:
        follower_id, following_id = random.sample(user_ids, 2)
        key = (follower_id, following_id)
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        follows.append(
            {
                "follower_id": follower_id,
                "following_id": following_id,
                "created_at": now - timedelta(days=random.randint(1, 180)),
            }
        )
    return follows


def build_product_views(products, now: datetime):
    product_views = []
    product_ids = [product["id"] for product in products]
    user_ids = list(range(1, USER_COUNT + 1))

    for view_id in range(1, PRODUCT_VIEW_COUNT + 1):
        product_views.append(
            {
                "id": view_id,
                "user_id": random.choice(user_ids),
                "product_id": random.choice(product_ids),
                "viewed_at": now - timedelta(
                    days=random.randint(0, 60),
                    hours=random.randint(0, 23),
                    minutes=random.randint(0, 59),
                ),
            }
        )
    return product_views


def insert_data(cursor, users, categories, products, orders, order_items, payments, reviews, follows, product_views):
    execute_batch(
        cursor,
        """
        INSERT INTO users (id, username, email, full_name, bio, city, country, joined_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        [
            (
                user["id"],
                user["username"],
                user["email"],
                user["full_name"],
                user["bio"],
                user["city"],
                user["country"],
                user["joined_at"],
            )
            for user in users
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO categories (id, name, description)
        VALUES (%s, %s, %s)
        """,
        [(category["id"], category["name"], category["description"]) for category in categories],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO products (id, seller_id, category_id, name, description, price, stock, attributes, created_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        [
            (
                product["id"],
                product["seller_id"],
                product["category_id"],
                product["name"],
                product["description"],
                product["price"],
                product["stock"],
                Json(product["attributes"]),
                product["created_at"],
            )
            for product in products
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO orders (id, buyer_id, order_status, shipping_address, shipping_city, shipping_country, created_at, total_amount)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """,
        [
            (
                order["id"],
                order["buyer_id"],
                order["order_status"],
                order["shipping_address"],
                order["shipping_city"],
                order["shipping_country"],
                order["created_at"],
                order["total_amount"],
            )
            for order in orders
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO order_items (id, order_id, product_id, quantity, unit_price, subtotal)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        [
            (
                item["id"],
                item["order_id"],
                item["product_id"],
                item["quantity"],
                item["unit_price"],
                item["subtotal"],
            )
            for item in order_items
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO payments (id, order_id, payment_method, payment_status, transaction_reference, amount, paid_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        [
            (
                payment["id"],
                payment["order_id"],
                payment["payment_method"],
                payment["payment_status"],
                payment["transaction_reference"],
                payment["amount"],
                payment["paid_at"],
            )
            for payment in payments
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO reviews (id, product_id, user_id, rating, comment, created_at)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        [
            (
                review["id"],
                review["product_id"],
                review["user_id"],
                review["rating"],
                review["comment"],
                review["created_at"],
            )
            for review in reviews
        ],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO follows (follower_id, following_id, created_at)
        VALUES (%s, %s, %s)
        """,
        [(follow["follower_id"], follow["following_id"], follow["created_at"]) for follow in follows],
    )

    execute_batch(
        cursor,
        """
        INSERT INTO product_views (id, user_id, product_id, viewed_at)
        VALUES (%s, %s, %s, %s)
        """,
        [
            (
                view["id"],
                view["user_id"],
                view["product_id"],
                view["viewed_at"],
            )
            for view in product_views
        ],
    )


def reset_sequences(cursor):
    for table_name in [
        "users",
        "categories",
        "products",
        "orders",
        "order_items",
        "payments",
        "reviews",
        "product_views",
    ]:
        cursor.execute(
            f"""
            SELECT setval(
                pg_get_serial_sequence('{table_name}', 'id'),
                COALESCE((SELECT MAX(id) FROM {table_name}), 1),
                true
            )
            """
        )


def main():
    random.seed(42)
    Faker.seed(42)
    fake = Faker()
    now = datetime.now(timezone.utc)

    categories = build_categories()
    users = build_users(fake, now)
    products = build_products(fake, categories, users, now)
    orders, order_items, payments, purchased_pairs = build_orders(fake, products, users, now)
    reviews = build_reviews(purchased_pairs, now)
    follows = build_follows(now)
    product_views = build_product_views(products, now)

    connection = get_connection()
    try:
        with connection:
            with connection.cursor() as cursor:
                load_schema(cursor)
                insert_data(
                    cursor,
                    users,
                    categories,
                    products,
                    orders,
                    order_items,
                    payments,
                    reviews,
                    follows,
                    product_views,
                )
                reset_sequences(cursor)
        print("PostgreSQL initialized successfully.")
        print(
            "Inserted "
            f"{len(users)} users, "
            f"{len(categories)} categories, "
            f"{len(products)} products, "
            f"{len(orders)} orders, "
            f"{len(order_items)} order items, "
            f"{len(payments)} payments, "
            f"{len(reviews)} reviews, "
            f"{len(follows)} follows, and "
            f"{len(product_views)} product views."
        )
    finally:
        connection.close()


if __name__ == "__main__":
    main()


