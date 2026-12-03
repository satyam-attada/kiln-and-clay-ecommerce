"""
Kiln & Clay — a small e-commerce site for a handmade stoneware studio.

Run with:
    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000
"""

import os
import sqlite3
from datetime import datetime

from flask import Flask, g, render_template, request, redirect, url_for, session, flash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "store.db")

app = Flask(__name__)
import os
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    glaze TEXT NOT NULL,
    glaze_hex TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    description TEXT NOT NULL,
    batch_no INTEGER NOT NULL,
    piece_no INTEGER NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    address TEXT NOT NULL,
    city TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    total_cents INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    product_name TEXT NOT NULL,
    qty INTEGER NOT NULL,
    price_cents INTEGER NOT NULL
);
"""

SEED_PRODUCTS = [
    # name, category, glaze, glaze_hex, price_cents, description, batch_no, piece_no, stock
    ("Riverstone Mug", "Mugs", "Slate Glaze", "#3C5A63", 3200,
     "A wide-bellied mug thrown in stoneware and dipped in a slate-blue glaze that "
     "pools darker at the base. Holds 12oz, fits most brewers.", 14, 3, 18),
    ("Ash Speckle Mug", "Mugs", "Ash Speckle", "#8B8072", 3400,
     "Finished with an ash-flecked matte glaze for a sandy, tactile surface. "
     "A quiet everyday mug for coffee or tea.", 14, 7, 11),
    ("Ochre Slip Bowl", "Bowls", "Ochre Slip", "#C08A3E", 4600,
     "A shallow serving bowl brushed with an ochre slip under a clear glaze, "
     "showing every brushstroke. Good for salads or fruit.", 12, 2, 9),
    ("Charcoal Nesting Bowls (Set of 3)", "Bowls", "Charcoal Matte", "#2B2620", 8800,
     "Three nesting bowls in a deep charcoal matte, thrown to stack cleanly "
     "for storage. Sized for prep, serving, and snacks.", 11, 1, 6),
    ("Clay Red Pitcher", "Pitchers", "Clay Red", "#8B4A3B", 5800,
     "A one-litre pitcher with a pulled handle and pinched spout, glazed in "
     "an oxidized clay-red that darkens near the rim.", 9, 4, 7),
    ("Glaze Blue Carafe", "Pitchers", "Glaze Blue", "#3C5A63", 6200,
     "Slim carafe for water or cold brew, glazed in the studio's signature "
     "deep glaze blue with a satin finish.", 9, 8, 5),
    ("Plaster White Plate", "Plates", "Plaster White", "#EDE6DA", 3900,
     "A dinner plate in an unglazed plaster-white body with a glossy well, "
     "designed to let food color be the accent.", 16, 2, 14),
    ("Ochre Rim Plate", "Plates", "Ochre Slip", "#C08A3E", 4200,
     "Matches the Ochre Slip Bowl. A dipped rim in ochre over a plaster-white "
     "body, glossy well.", 16, 5, 12),
    ("Speckle Tumbler (Pair)", "Cups", "Ash Speckle", "#8B8072", 4400,
     "Two short tumblers for water, wine, or whiskey, in the same ash-speckle "
     "glaze as the mugs.", 14, 12, 10),
    ("Slate Espresso Cup", "Cups", "Slate Glaze", "#3C5A63", 2400,
     "A small-format cup for espresso or a short pour, glazed slate-blue "
     "inside and out.", 14, 15, 20),
    ("Charcoal Vase, Tall", "Vases", "Charcoal Matte", "#2B2620", 6600,
     "A tall single-stem vase in matte charcoal, narrow neck, weighted base. "
     "Good for dried or fresh stems.", 11, 6, 8),
    ("Clay Red Vase, Squat", "Vases", "Clay Red", "#8B4A3B", 5200,
     "A low, wide vase in oxidized clay-red, built for arrangements with "
     "short stems or a single bloom.", 9, 11, 6),
]


def init_db():
    first_run = not os.path.exists(DB_PATH)
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    if first_run:
        db.executemany(
            "INSERT INTO products "
            "(name, category, glaze, glaze_hex, price_cents, description, batch_no, piece_no, stock) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            SEED_PRODUCTS,
        )
        db.commit()
    db.close()


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------

@app.template_filter("usd")
def usd(cents):
    return "${:,.2f}".format(cents / 100)


def get_cart():
    """Session cart is {product_id_str: qty}. Returns list of line items + total."""
    cart = session.get("cart", {})
    if not cart:
        return [], 0
    db = get_db()
    ids = [int(pid) for pid in cart.keys()]
    placeholders = ",".join("?" * len(ids))
    rows = db.execute(
        f"SELECT * FROM products WHERE id IN ({placeholders})", ids
    ).fetchall()
    products_by_id = {row["id"]: row for row in rows}

    items = []
    total_cents = 0
    for pid_str, qty in cart.items():
        pid = int(pid_str)
        product = products_by_id.get(pid)
        if not product:
            continue
        line_total = product["price_cents"] * qty
        total_cents += line_total
        items.append({"product": product, "qty": qty, "line_total_cents": line_total})
    return items, total_cents


@app.context_processor
def inject_cart_count():
    cart = session.get("cart", {})
    count = sum(cart.values())
    return {"cart_count": count}


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    db = get_db()
    category = request.args.get("category")
    if category:
        products = db.execute(
            "SELECT * FROM products WHERE category = ? ORDER BY batch_no DESC, piece_no ASC",
            (category,),
        ).fetchall()
    else:
        products = db.execute(
            "SELECT * FROM products ORDER BY batch_no DESC, piece_no ASC"
        ).fetchall()
    categories = [
        row["category"]
        for row in db.execute("SELECT DISTINCT category FROM products ORDER BY category")
    ]
    return render_template(
        "index.html", products=products, categories=categories, active_category=category
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("That piece isn't in the catalog.", "error")
        return redirect(url_for("index"))
    related = db.execute(
        "SELECT * FROM products WHERE category = ? AND id != ? LIMIT 3",
        (product["category"], product_id),
    ).fetchall()
    return render_template("product.html", product=product, related=related)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
def cart_add(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("That piece isn't in the catalog.", "error")
        return redirect(url_for("index"))

    qty = max(1, int(request.form.get("qty", 1)))
    cart = session.get("cart", {})
    key = str(product_id)
    cart[key] = min(product["stock"], cart.get(key, 0) + qty)
    session["cart"] = cart
    flash(f"Added {product['name']} to your cart.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/cart/update", methods=["POST"])
def cart_update():
    cart = session.get("cart", {})
    for key, value in request.form.items():
        if not key.startswith("qty_"):
            continue
        pid = key.replace("qty_", "")
        try:
            qty = int(value)
        except ValueError:
            continue
        if qty <= 0:
            cart.pop(pid, None)
        else:
            cart[pid] = qty
    session["cart"] = cart
    flash("Cart updated.", "success")
    return redirect(url_for("cart_view"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
def cart_remove(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart
    return redirect(url_for("cart_view"))


@app.route("/cart")
def cart_view():
    items, total_cents = get_cart()
    return render_template("cart.html", items=items, total_cents=total_cents)


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total_cents = get_cart()
    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        address = request.form.get("address", "").strip()
        city = request.form.get("city", "").strip()
        postal_code = request.form.get("postal_code", "").strip()

        errors = []
        if not name:
            errors.append("Name is required.")
        if not email or "@" not in email:
            errors.append("A valid email is required.")
        if not address:
            errors.append("Shipping address is required.")
        if not city:
            errors.append("City is required.")
        if not postal_code:
            errors.append("Postal code is required.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("checkout.html", items=items, total_cents=total_cents, form=request.form)

        db = get_db()
        cur = db.execute(
            "INSERT INTO orders (name, email, address, city, postal_code, total_cents, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, email, address, city, postal_code, total_cents, datetime.utcnow().isoformat()),
        )
        order_id = cur.lastrowid
        for item in items:
            db.execute(
                "INSERT INTO order_items (order_id, product_id, product_name, qty, price_cents) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, item["product"]["id"], item["product"]["name"], item["qty"],
                 item["product"]["price_cents"]),
            )
            # naive stock decrement, never below zero
            db.execute(
                "UPDATE products SET stock = MAX(0, stock - ?) WHERE id = ?",
                (item["qty"], item["product"]["id"]),
            )
        db.commit()
        session["cart"] = {}
        return redirect(url_for("order_confirmation", order_id=order_id))

    return render_template("checkout.html", items=items, total_cents=total_cents, form={})


@app.route("/order/<int:order_id>")
def order_confirmation(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        flash("We couldn't find that order.", "error")
        return redirect(url_for("index"))
    order_items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order_id,)
    ).fetchall()
    return render_template("confirmation.html", order=order, order_items=order_items)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
else:
    # also initialize when imported (e.g. by a WSGI server)
    init_db()
