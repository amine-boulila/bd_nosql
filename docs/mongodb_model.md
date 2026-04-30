# MongoDB Model

The MongoDB model reshapes the same marketplace into flexible documents.

## Main Collections

- `users`
- `products`
- `orders`

## Why Embedded Documents Are Used

MongoDB works well when related data is usually read together.

### Products

Each product document embeds:

- category summary
- attributes
- reviews

This makes it easy to load one product and immediately see its details and customer feedback.

### Orders

Each order document embeds:

- order items
- payment information
- shipping data

This fits the common pattern of fetching one order as a complete object.

### Users

Each user document stores:

- profile data
- follower and following IDs
- product view history

## Why This Model Is Useful

MongoDB reduces the number of joins needed for read-heavy application features. The tradeoff is that some information is duplicated on purpose, especially inside product and order documents.

In this project, MongoDB is a good step after PostgreSQL because it shows how normalized tables can be reorganized into application-friendly documents.
