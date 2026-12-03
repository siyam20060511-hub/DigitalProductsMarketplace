# PixelMarket — Digital Products Marketplace

A full-stack HND Web Application Development project. It provides a responsive digital-product catalogue, product detail pages, customer registration/login, role-based admin product management, demo checkout, and order history.

## Technology
- Python 3 standard library (`http.server`) — server-side routing and business logic
- SQLite — relational persistent storage with primary/foreign keys and constraints
- HTML5/CSS3 — responsive interface
- JavaScript is not required for the core workflows

## Run locally
1. Install Python 3.10 or later.
2. Open a terminal in this folder.
3. Run `python app.py`.
4. Visit `http://127.0.0.1:8000`.

The database `marketplace.db` is created and seeded automatically on first run.

## Demo administrator
- Email: `admin@marketplace.test`
- Password: `Admin123!`

Change the demo password and set a unique `APP_SECRET` before any deployment. This is an academic demonstration, not a production payment service. Checkout records a `PAID_TEST` order and does not collect real money.

## Main routes
- `/` home page
- `/catalog` search/filter catalogue
- `/product/1` product details
- `/register`, `/login`, `/logout`
- `/buy` demo checkout (POST)
- `/orders` customer order history
- `/admin` admin dashboard (admin role required)

## Database
Tables: `users`, `categories`, `products`, `orders`, `order_items`, `reviews`. Schema is in `database/schema.sql`.

## Security notes
Passwords are PBKDF2-HMAC-SHA256 hashed with per-password random salts. Sessions use HMAC-signed cookies with HttpOnly and SameSite=Lax. Server-side input validation, parameterized SQL, role checks, foreign keys and output HTML escaping are applied. For production, add HTTPS, CSRF tokens, secure cookie flags, rate limiting, stronger session rotation, audit logging, file storage/CDN, and a real payment provider with verified webhooks.

## Tests
See `docs/test-cases.md`. Screenshots in `screenshots/` were captured from the locally running application. Deployment and external payment integration are documented as pending, not claimed as completed.
