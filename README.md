# E-Mart — Full-Stack E-Commerce App

A full-stack e-commerce web application built with **Flask** and **SQLite**, supporting two roles — **customers**, who can browse products, manage a cart, check out, and track orders; and **admins**, who manage the product catalog, view customers, and move orders through their fulfillment lifecycle.

This started as a single-file training project (~1,200 lines in one `app.py`) and was later restructured into a modular Flask application using the **application factory + blueprint pattern**, with a pass to fix bugs, clean up dead code, and tidy up the front end. Both the "before" architecture and the process of getting it to "after" are described below, since that refactor is as much a part of this project as the feature set.

## Features

**Customer**
- Registration and login, session-based auth
- Product catalog with category filtering (client-side)
- Shopping cart: add, adjust quantity, remove items
- Checkout flow with a mock payment page (credit card / UPI) and order confirmation
- Order tracking through five statuses: Confirmed → In Transit → Delivered / Cancelled / Returned
- Profile management: edit delivery address, change password
- Leave feedback on delivered items

**Admin**
- Add, update, and delete products
- View all registered customers
- View and manage orders, advancing their status (Confirmed → In Transit → Delivered)

## How it works

The app follows a fairly standard Flask request/response cycle, with no JavaScript framework — Jinja2 renders HTML on the server, and a handful of small vanilla JS scripts handle things like the category filter, showing/hiding the payment form, and submitting "Add to Cart" without a full page reload.

**Application factory (`app/__init__.py`)** — rather than a single global `Flask(__name__)` object, the app is built by a `create_app()` function. This is the standard pattern for anything beyond a toy script: it keeps configuration out of import-time side effects and makes the app trivial to reconfigure (e.g. pointing at a different database) without editing code.

**Blueprints (`app/routes/`)** — the ~30 routes are split across six blueprints by feature area (`main`, `auth`, `admin`, `customer`, `cart`, `orders`) instead of living in one file. Each blueprint only imports what it needs and registers its own URL rules; `create_app()` just registers all six.

**Data access (`app/db.py`)** — every route needs a SQLite connection and cursor, and needs to guarantee both get closed even if a query throws. Instead of repeating that boilerplate in every route, `get_db_cursor()` is a context manager used like:

```python
with get_db_cursor() as (conn, cursor):
    cursor.execute("SELECT ...")
    conn.commit()
```

**A typical request — adding an item to the cart:**
1. The customer clicks "Add to Cart" on `userHome.html`; a small JS handler intercepts the form submit and sends it via `fetch()` instead of a full page reload.
2. `cart.addToCart()` checks the session for a logged-in user, looks up the product's price, and either inserts a new `Cart` row or bumps the quantity on an existing one.
3. Because the request was flagged as AJAX (`X-Requested-With` header), the route returns a small JSON acknowledgement instead of redirecting — the page shows a "Product added successfully!" message without reloading.
4. A normal (non-JS) form submission to the same route still works and redirects back to the product list, so the feature degrades gracefully.

**Database (`database/init_db.py`)** — a standalone script creates the SQLite schema (`CustomerData`, `AdminData`, `Products`, `Cart`, `OrderDetails`) and seeds a demo admin account plus ten sample products. It's idempotent (`CREATE TABLE IF NOT EXISTS`, `INSERT OR IGNORE`), so re-running it is harmless.

## Tech stack

- **Backend:** Flask (Python), application factory + blueprint architecture
- **Database:** SQLite, accessed via the standard library `sqlite3` module (no ORM)
- **Frontend:** Jinja2 templates, hand-written HTML/CSS, vanilla JS (no build step, no frameworks)

## Project structure

```
Ecommerce Fullstack Project/
├── app/
│   ├── __init__.py        # Application factory
│   ├── config.py          # Config (secret key, DB path)
│   ├── db.py               # Shared SQLite connection helper
│   ├── routes/             # One blueprint per feature area
│   │   ├── main.py         # Home page
│   │   ├── auth.py         # Login, registration, logout
│   │   ├── admin.py        # Admin console: products, customers, orders
│   │   ├── customer.py     # Customer home, profile, address
│   │   ├── cart.py         # Shopping cart
│   │   └── orders.py       # Checkout, payment, order history
│   ├── templates/          # Jinja2 templates
│   │   ├── adminLayout.html      # Base layout + nav for admin pages
│   │   ├── customerLayout.html   # Base layout + nav for customer pages
│   │   └── ...                   # Page templates that extend one of the above
│   └── static/              # CSS, images
├── database/
│   └── init_db.py          # One-time DB setup script (tables + sample data)
├── logging_config/
│   └── config.py           # File logging config (login/registration events)
├── run.py                  # Entry point
├── requirements.txt
└── EcommerceDB.db           # SQLite database file (created by init_db.py, gitignored)
```

## Getting started

1. Create a virtual environment:

   **Windows (PowerShell / cmd):**
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

   **macOS / Linux:**
   ```
   python3 -m venv venv
   source venv/bin/activate
   ```

   This creates a `venv/` folder with an isolated copy of Python for this project. It's created locally (not committed to the repo — see `.gitignore`) because it contains platform-specific files that don't carry over between operating systems.

2. Install dependencies into the virtual environment:

   ```
   pip install -r requirements.txt
   ```

3. Initialize the database (creates `EcommerceDB.db` with the required tables, a demo admin account, and sample products):

   ```
   python database/init_db.py
   ```

4. Run the app:

   ```
   python run.py
   ```

   The app will be available at `http://127.0.0.1:5000`.

## Demo admin login

The init script creates one demo admin account for local testing:

- **Admin ID:** `1000000`
- **Password:** `Adminpassword1#`

This is only meant for local/demo use. If you ever deploy this beyond your own machine, change the admin password and set a real `SECRET_KEY` environment variable instead of relying on the default in `app/config.py`.