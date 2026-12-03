# Kiln & Clay — a Flask e-commerce demo

A small, complete e-commerce site built with Python (Flask) and SQLite. No
external services or paid accounts required to run it locally.

## Features

- Product catalog with category filtering
- Product detail pages
- Session-based shopping cart (add, update quantity, remove)
- Checkout form with basic validation
- Order storage in SQLite (`store.db`, created automatically on first run)
- Stock is decremented when an order is placed
- Custom-designed, responsive UI (no template-store look — see `static/css/style.css`)

## Setup

```bash
cd ecommerce
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

The database (`store.db`) and its 12 seed products are created automatically
the first time you run the app. Delete `store.db` to reset the shop.

## Project structure

```
ecommerce/
├── app.py                 # All routes, DB access, cart/checkout logic
├── requirements.txt
├── store.db                # created on first run (SQLite)
├── static/
│   └── css/style.css      # design system
└── templates/
    ├── base.html
    ├── index.html          # catalog / hero
    ├── product.html        # product detail
    ├── cart.html
    ├── checkout.html
    └── confirmation.html
```

## Notes on going to production

This is a learning/demo-grade app. Before deploying it for real:

- Replace `app.secret_key` in `app.py` with a securely generated, secret value
  (e.g. loaded from an environment variable), and turn `debug=False` off.
- Add a real payment processor (e.g. Stripe Checkout) — this demo does not
  collect payment.
- Add user accounts/authentication if you want order history per customer.
- Move from SQLite to Postgres/MySQL for concurrent production traffic.
- Add server-side rate limiting and CSRF protection (e.g. Flask-WTF) on forms.
- Serve static files via a CDN or reverse proxy (e.g. nginx) rather than Flask.

## Extending it

- Swap the seed data in `SEED_PRODUCTS` (in `app.py`) for your own products.
- Product "photos" are CSS color swatches by design (keeps the repo
  dependency-free); swap the `.swatch` div in the templates for `<img>` tags
  once you have real product photography.

## Expanded demo catalog
60 items (12 original designs and 48 illustrative glaze editions), search and price/name sorting. Images of editions are digitally tinted illustrations, not photographs of actual inventory. Existing database IDs and stock are retained; missing catalog IDs are inserted on startup. Demo only; do not enter real personal or payment details.
