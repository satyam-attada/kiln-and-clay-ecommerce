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


SEED_PRODUCTS += [('Riverstone Mug — Sandstone Edition', 'Mugs', 'Sandstone', '#B6A18A', 3400, 'Sandstone finish on the riverstone mug form. A small-batch stoneware design for everyday use and display.', 17, 1, 8), ('Ash Speckle Mug — Sandstone Edition', 'Mugs', 'Sandstone', '#B6A18A', 3600, 'Sandstone finish on the ash speckle mug form. A small-batch stoneware design for everyday use and display.', 17, 2, 11), ('Ochre Slip Bowl — Sandstone Edition', 'Bowls', 'Sandstone', '#B6A18A', 4800, 'Sandstone finish on the ochre slip bowl form. A small-batch stoneware design for everyday use and display.', 17, 3, 14), ('Charcoal Nesting Bowls (Set of 3) — Sandstone Edition', 'Bowls', 'Sandstone', '#B6A18A', 9000, 'Sandstone finish on the charcoal nesting bowls (set of 3) form. A small-batch stoneware design for everyday use and display.', 17, 4, 17), ('Clay Red Pitcher — Sandstone Edition', 'Pitchers', 'Sandstone', '#B6A18A', 6000, 'Sandstone finish on the clay red pitcher form. A small-batch stoneware design for everyday use and display.', 17, 5, 20), ('Glaze Blue Carafe — Sandstone Edition', 'Pitchers', 'Sandstone', '#B6A18A', 6400, 'Sandstone finish on the glaze blue carafe form. A small-batch stoneware design for everyday use and display.', 17, 6, 23), ('Plaster White Plate — Sandstone Edition', 'Plates', 'Sandstone', '#B6A18A', 4100, 'Sandstone finish on the plaster white plate form. A small-batch stoneware design for everyday use and display.', 17, 7, 9), ('Ochre Rim Plate — Sandstone Edition', 'Plates', 'Sandstone', '#B6A18A', 4400, 'Sandstone finish on the ochre rim plate form. A small-batch stoneware design for everyday use and display.', 17, 8, 12), ('Speckle Tumbler (Pair) — Sandstone Edition', 'Cups', 'Sandstone', '#B6A18A', 4600, 'Sandstone finish on the speckle tumbler (pair) form. A small-batch stoneware design for everyday use and display.', 17, 9, 15), ('Slate Espresso Cup — Sandstone Edition', 'Cups', 'Sandstone', '#B6A18A', 2600, 'Sandstone finish on the slate espresso cup form. A small-batch stoneware design for everyday use and display.', 17, 10, 18), ('Charcoal Vase, Tall — Sandstone Edition', 'Vases', 'Sandstone', '#B6A18A', 6800, 'Sandstone finish on the charcoal vase, tall form. A small-batch stoneware design for everyday use and display.', 17, 11, 21), ('Clay Red Vase, Squat — Sandstone Edition', 'Vases', 'Sandstone', '#B6A18A', 5400, 'Sandstone finish on the clay red vase, squat form. A small-batch stoneware design for everyday use and display.', 17, 12, 24), ('Riverstone Mug — Sage Green Edition', 'Mugs', 'Sage Green', '#778B73', 3600, 'Sage Green finish on the riverstone mug form. A small-batch stoneware design for everyday use and display.', 18, 1, 9), ('Ash Speckle Mug — Sage Green Edition', 'Mugs', 'Sage Green', '#778B73', 3800, 'Sage Green finish on the ash speckle mug form. A small-batch stoneware design for everyday use and display.', 18, 2, 12), ('Ochre Slip Bowl — Sage Green Edition', 'Bowls', 'Sage Green', '#778B73', 5000, 'Sage Green finish on the ochre slip bowl form. A small-batch stoneware design for everyday use and display.', 18, 3, 15), ('Charcoal Nesting Bowls (Set of 3) — Sage Green Edition', 'Bowls', 'Sage Green', '#778B73', 9200, 'Sage Green finish on the charcoal nesting bowls (set of 3) form. A small-batch stoneware design for everyday use and display.', 18, 4, 18), ('Clay Red Pitcher — Sage Green Edition', 'Pitchers', 'Sage Green', '#778B73', 6200, 'Sage Green finish on the clay red pitcher form. A small-batch stoneware design for everyday use and display.', 18, 5, 21), ('Glaze Blue Carafe — Sage Green Edition', 'Pitchers', 'Sage Green', '#778B73', 6600, 'Sage Green finish on the glaze blue carafe form. A small-batch stoneware design for everyday use and display.', 18, 6, 24), ('Plaster White Plate — Sage Green Edition', 'Plates', 'Sage Green', '#778B73', 4300, 'Sage Green finish on the plaster white plate form. A small-batch stoneware design for everyday use and display.', 18, 7, 10), ('Ochre Rim Plate — Sage Green Edition', 'Plates', 'Sage Green', '#778B73', 4600, 'Sage Green finish on the ochre rim plate form. A small-batch stoneware design for everyday use and display.', 18, 8, 13), ('Speckle Tumbler (Pair) — Sage Green Edition', 'Cups', 'Sage Green', '#778B73', 4800, 'Sage Green finish on the speckle tumbler (pair) form. A small-batch stoneware design for everyday use and display.', 18, 9, 16), ('Slate Espresso Cup — Sage Green Edition', 'Cups', 'Sage Green', '#778B73', 2800, 'Sage Green finish on the slate espresso cup form. A small-batch stoneware design for everyday use and display.', 18, 10, 19), ('Charcoal Vase, Tall — Sage Green Edition', 'Vases', 'Sage Green', '#778B73', 7000, 'Sage Green finish on the charcoal vase, tall form. A small-batch stoneware design for everyday use and display.', 18, 11, 22), ('Clay Red Vase, Squat — Sage Green Edition', 'Vases', 'Sage Green', '#778B73', 5600, 'Sage Green finish on the clay red vase, squat form. A small-batch stoneware design for everyday use and display.', 18, 12, 8), ('Riverstone Mug — Midnight Blue Edition', 'Mugs', 'Midnight Blue', '#344B65', 3800, 'Midnight Blue finish on the riverstone mug form. A small-batch stoneware design for everyday use and display.', 19, 1, 10), ('Ash Speckle Mug — Midnight Blue Edition', 'Mugs', 'Midnight Blue', '#344B65', 4000, 'Midnight Blue finish on the ash speckle mug form. A small-batch stoneware design for everyday use and display.', 19, 2, 13), ('Ochre Slip Bowl — Midnight Blue Edition', 'Bowls', 'Midnight Blue', '#344B65', 5200, 'Midnight Blue finish on the ochre slip bowl form. A small-batch stoneware design for everyday use and display.', 19, 3, 16), ('Charcoal Nesting Bowls (Set of 3) — Midnight Blue Edition', 'Bowls', 'Midnight Blue', '#344B65', 9400, 'Midnight Blue finish on the charcoal nesting bowls (set of 3) form. A small-batch stoneware design for everyday use and display.', 19, 4, 19), ('Clay Red Pitcher — Midnight Blue Edition', 'Pitchers', 'Midnight Blue', '#344B65', 6400, 'Midnight Blue finish on the clay red pitcher form. A small-batch stoneware design for everyday use and display.', 19, 5, 22), ('Glaze Blue Carafe — Midnight Blue Edition', 'Pitchers', 'Midnight Blue', '#344B65', 6800, 'Midnight Blue finish on the glaze blue carafe form. A small-batch stoneware design for everyday use and display.', 19, 6, 8), ('Plaster White Plate — Midnight Blue Edition', 'Plates', 'Midnight Blue', '#344B65', 4500, 'Midnight Blue finish on the plaster white plate form. A small-batch stoneware design for everyday use and display.', 19, 7, 11), ('Ochre Rim Plate — Midnight Blue Edition', 'Plates', 'Midnight Blue', '#344B65', 4800, 'Midnight Blue finish on the ochre rim plate form. A small-batch stoneware design for everyday use and display.', 19, 8, 14), ('Speckle Tumbler (Pair) — Midnight Blue Edition', 'Cups', 'Midnight Blue', '#344B65', 5000, 'Midnight Blue finish on the speckle tumbler (pair) form. A small-batch stoneware design for everyday use and display.', 19, 9, 17), ('Slate Espresso Cup — Midnight Blue Edition', 'Cups', 'Midnight Blue', '#344B65', 3000, 'Midnight Blue finish on the slate espresso cup form. A small-batch stoneware design for everyday use and display.', 19, 10, 20), ('Charcoal Vase, Tall — Midnight Blue Edition', 'Vases', 'Midnight Blue', '#344B65', 7200, 'Midnight Blue finish on the charcoal vase, tall form. A small-batch stoneware design for everyday use and display.', 19, 11, 23), ('Clay Red Vase, Squat — Midnight Blue Edition', 'Vases', 'Midnight Blue', '#344B65', 5800, 'Midnight Blue finish on the clay red vase, squat form. A small-batch stoneware design for everyday use and display.', 19, 12, 9), ('Riverstone Mug — Rose Clay Edition', 'Mugs', 'Rose Clay', '#B57970', 4000, 'Rose Clay finish on the riverstone mug form. A small-batch stoneware design for everyday use and display.', 20, 1, 11), ('Ash Speckle Mug — Rose Clay Edition', 'Mugs', 'Rose Clay', '#B57970', 4200, 'Rose Clay finish on the ash speckle mug form. A small-batch stoneware design for everyday use and display.', 20, 2, 14), ('Ochre Slip Bowl — Rose Clay Edition', 'Bowls', 'Rose Clay', '#B57970', 5400, 'Rose Clay finish on the ochre slip bowl form. A small-batch stoneware design for everyday use and display.', 20, 3, 17), ('Charcoal Nesting Bowls (Set of 3) — Rose Clay Edition', 'Bowls', 'Rose Clay', '#B57970', 9600, 'Rose Clay finish on the charcoal nesting bowls (set of 3) form. A small-batch stoneware design for everyday use and display.', 20, 4, 20), ('Clay Red Pitcher — Rose Clay Edition', 'Pitchers', 'Rose Clay', '#B57970', 6600, 'Rose Clay finish on the clay red pitcher form. A small-batch stoneware design for everyday use and display.', 20, 5, 23), ('Glaze Blue Carafe — Rose Clay Edition', 'Pitchers', 'Rose Clay', '#B57970', 7000, 'Rose Clay finish on the glaze blue carafe form. A small-batch stoneware design for everyday use and display.', 20, 6, 9), ('Plaster White Plate — Rose Clay Edition', 'Plates', 'Rose Clay', '#B57970', 4700, 'Rose Clay finish on the plaster white plate form. A small-batch stoneware design for everyday use and display.', 20, 7, 12), ('Ochre Rim Plate — Rose Clay Edition', 'Plates', 'Rose Clay', '#B57970', 5000, 'Rose Clay finish on the ochre rim plate form. A small-batch stoneware design for everyday use and display.', 20, 8, 15), ('Speckle Tumbler (Pair) — Rose Clay Edition', 'Cups', 'Rose Clay', '#B57970', 5200, 'Rose Clay finish on the speckle tumbler (pair) form. A small-batch stoneware design for everyday use and display.', 20, 9, 18), ('Slate Espresso Cup — Rose Clay Edition', 'Cups', 'Rose Clay', '#B57970', 3200, 'Rose Clay finish on the slate espresso cup form. A small-batch stoneware design for everyday use and display.', 20, 10, 21), ('Charcoal Vase, Tall — Rose Clay Edition', 'Vases', 'Rose Clay', '#B57970', 7400, 'Rose Clay finish on the charcoal vase, tall form. A small-batch stoneware design for everyday use and display.', 20, 11, 24), ('Clay Red Vase, Squat — Rose Clay Edition', 'Vases', 'Rose Clay', '#B57970', 6000, 'Rose Clay finish on the clay red vase, squat form. A small-batch stoneware design for everyday use and display.', 20, 12, 10)]

def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(SCHEMA)
    db.execute("BEGIN IMMEDIATE")
    for product_id, product in enumerate(SEED_PRODUCTS, 1):
        db.execute("INSERT OR IGNORE INTO products (id, name, category, glaze, glaze_hex, price_cents, description, batch_no, piece_no, stock) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (product_id, *product))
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
    q = request.args.get("q", "").strip()
    sort = request.args.get("sort", "newest")
    ordering = {"newest": "batch_no DESC, piece_no ASC", "price_low": "price_cents ASC, id ASC", "price_high": "price_cents DESC, id ASC", "name": "name ASC"}.get(sort, "batch_no DESC, piece_no ASC")
    clauses, params = [], []
    if category:
        clauses.append("category = ?")
        params.append(category)
    if q:
        clauses.append("(name LIKE ? OR glaze LIKE ? OR category LIKE ?)")
        params.extend([f"%{q}%"] * 3)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    products = db.execute("SELECT * FROM products" + where + " ORDER BY " + ordering, params).fetchall()
    categories = [
        row["category"]
        for row in db.execute("SELECT DISTINCT category FROM products ORDER BY category")
    ]
    return render_template(
        "index.html", products=products, categories=categories, active_category=category, q=q, sort=sort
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
