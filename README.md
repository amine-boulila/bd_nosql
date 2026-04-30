# NoSQL Migration Project: Social Marketplace

This project is a small educational pipeline that models the same social e-commerce domain in four database paradigms:

PostgreSQL -> MongoDB -> Cassandra -> Neo4j

The idea is to start from a clean normalized relational schema, then reshape the same data into a document model, a query-oriented wide-column model, and finally a graph model focused on relationships.

## Project Goal

The project demonstrates how one marketplace domain can be represented differently depending on the strengths of each database:

- PostgreSQL stores the source of truth in normalized relational tables.
- MongoDB groups related data into rich documents.
- Cassandra denormalizes data into tables designed for specific queries.
- Neo4j turns interactions into nodes and relationships for graph analysis.

## Architecture

The platform domain includes:

- users
- categories
- products
- orders
- order_items
- payments
- reviews
- follows
- product_views

Data flow:

1. PostgreSQL stores the normalized source data.
2. `postgres_to_mongo.py` builds document collections.
3. `mongo_to_cassandra.py` builds query-oriented Cassandra tables.
4. `cassandra_to_neo4j.py` builds a graph for relationship analysis.

## Folder Structure

```text
project/
|-- docker-compose.yml
|-- README.md
|-- requirements.txt
|-- .env.example
|-- postgres/
|   |-- schema.sql
|   `-- init_postgres.py
|-- migrations/
|   |-- postgres_to_mongo.py
|   |-- mongo_to_cassandra.py
|   `-- cassandra_to_neo4j.py
|-- mongodb/
|   `-- sample_queries.py
|-- cassandra/
|   |-- schema.cql
|   `-- sample_queries.py
|-- neo4j/
|   `-- sample_queries.py
`-- docs/
    |-- relational_model.md
    |-- mongodb_model.md
    |-- cassandra_model.md
    `-- neo4j_model.md
```

## Setup

Recommended Python version: `3.11` or `3.13`.

The Cassandra Python driver used in this project is most reliable on Python `3.11` to `3.13`. Python `3.14` may fail because the Cassandra driver does not officially support it yet.

1. Start the required containers:

```bash
docker compose up -d
```

2. Install Python dependencies:

```bash
pip install -r requirements.txt
```

3. Optionally copy `.env.example` to `.env` and adjust connection values if needed.

## Docker Services and Ports

Docker Compose starts only:

- Cassandra: `localhost:9042`
- Cassandra Web UI: `http://localhost:3000`
- Neo4j Browser: `http://localhost:7474`
- Neo4j Bolt: `bolt://localhost:7687`

PostgreSQL and MongoDB are expected to be installed and running locally:

- PostgreSQL: usually `localhost:5432`
- MongoDB: usually `localhost:27017`

## Execution Order

Run the scripts in this order:

1. Start your local PostgreSQL and MongoDB services.
2. `docker compose up -d`
3. `python postgres/init_postgres.py`
4. `python migrations/postgres_to_mongo.py`
5. `python migrations/mongo_to_cassandra.py`
6. `python migrations/cassandra_to_neo4j.py`

Note: Cassandra usually takes longer to become ready than PostgreSQL or MongoDB. The scripts include retry loops to make this easier.

## How Each Database Model Is Different

### PostgreSQL

The relational model is normalized:

- each concept has its own table
- relationships are expressed with foreign keys
- redundant data is minimized
- updates stay consistent

### MongoDB

The document model groups data that is often read together:

- product reviews are embedded inside product documents
- order items are embedded inside order documents
- user profiles stay as single documents with social and viewing information

### Cassandra

The wide-column model is designed around exact read patterns:

- `orders_by_user`
- `product_views_by_user`
- `reviews_by_product`
- `top_products_by_category`

The tables are denormalized on purpose so reads are fast and predictable.

### Neo4j

The graph model is useful when relationships are the main story:

- who follows whom
- which users viewed, reviewed, or bought products
- which category each product belongs to

This is the most natural model for recommendation-style questions.

## Example Queries

You can run the included demo scripts:

- `python mongodb/sample_queries.py` to inspect embedded product and order documents.
- `python cassandra/sample_queries.py` to test the query-oriented tables.
- `python neo4j/sample_queries.py` to explore graph relationships and recommendation-style reads.

## Suggested Demo Story

1. Show the normalized PostgreSQL tables and explain foreign keys.
2. Show one MongoDB product document with embedded reviews.
3. Show Cassandra tables designed around exact queries.
4. Show Neo4j relationships for follows, views, reviews, and purchases.

## Notes for a University Report

- The same domain is intentionally remodeled several times.
- The migration scripts are written in Python for readability.
- The code favors clarity over advanced optimization.
- The sample data is realistic enough for demonstrations without making the project too large.
