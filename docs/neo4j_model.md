# Neo4j Model

The Neo4j model represents the marketplace as a graph of nodes and relationships.

## Nodes

- `User`
- `Product`
- `Category`

## Relationships

- `(:User)-[:BOUGHT]->(:Product)`
- `(:User)-[:REVIEWED]->(:Product)`
- `(:User)-[:VIEWED]->(:Product)`
- `(:User)-[:FOLLOWS]->(:User)`
- `(:Product)-[:BELONGS_TO]->(:Category)`

## Why a Graph Is Useful

A graph database becomes very natural when the main questions are about connections.

Examples:

- which products are popular among users I follow?
- which users viewed a product but did not buy it?
- which categories connect buyers with similar interests?

These questions are harder to express clearly in normalized tables, but they are natural in Cypher.

## Recommendation Value

Neo4j is especially useful for recommendation-style features because it can traverse social and behavioral relationships quickly.

In this project, the graph model is the final stage because it brings together:

- social links from follows
- purchase behavior from orders
- engagement data from views and reviews
- category relationships for product discovery
