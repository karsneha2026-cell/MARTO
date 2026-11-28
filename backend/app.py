from flask import Flask, jsonify, request, g
from flask_cors import CORS
import sqlite3
import secrets
import hashlib
from functools import wraps
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from database import initialize_db, get_db_connection

app = Flask(__name__)
CORS(app)
initialize_db()
# ADMIN AUTHENTICATION
def admin_required(view_function):
    @wraps(view_function)
    def decorated_function(*args, **kwargs):

        authorization = request.headers.get("Authorization", "")

        if not authorization.startswith("Bearer "):
            return jsonify({"error": "Admin login required!"}), 401

        token = authorization.split(" ", 1)[1]
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        connection = get_db_connection()

        admin = connection.execute("""
            SELECT users.id, users.name, users.email, users.role,
                   auth_sessions.expires_at
            FROM auth_sessions
            JOIN users ON users.id = auth_sessions.user_id
            WHERE auth_sessions.token_hash = ?
        """, (token_hash,)).fetchone()

        connection.close()

        if not admin:
            return jsonify({"error": "Invalid admin session!"}), 401

        expires_at = datetime.fromisoformat(admin["expires_at"])

        if expires_at <= datetime.now():
            return jsonify({"error": "Your session has expired. Please login again."}), 401

        if admin["role"] != "admin":
            return jsonify({"error": "Admin access only!"}), 403

        g.admin_user = admin

        return view_function(*args, **kwargs)

    return decorated_function

# MARTO LOGOUT
@app.route("/api/logout", methods=["POST"])
def logout_user():

    authorization = request.headers.get("Authorization", "")

    if not authorization.startswith("Bearer "):
        return jsonify({"error": "Login token required!"}), 401

    token = authorization.split(" ", 1)[1]
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    connection = get_db_connection()

    result = connection.execute(
        "DELETE FROM auth_sessions WHERE token_hash = ?",
        (token_hash,)
    )

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        return jsonify({"error": "Invalid or expired session!"}), 401

    return jsonify({
        "message": "Logged out successfully!"
    }), 200

# CUSTOMER AUTHENTICATION
def customer_required(view_function):
    @wraps(view_function)
    def decorated_function(*args, **kwargs):

        authorization = request.headers.get("Authorization", "")

        if not authorization.startswith("Bearer "):
            return jsonify({"error": "Customer login required!"}), 401

        token = authorization.split(" ", 1)[1]
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        connection = get_db_connection()

        customer = connection.execute("""
            SELECT users.id, users.name, users.email, users.role,
                   auth_sessions.expires_at
            FROM auth_sessions
            JOIN users ON users.id = auth_sessions.user_id
            WHERE auth_sessions.token_hash = ?
        """, (token_hash,)).fetchone()

        connection.close()

        if not customer:
            return jsonify({"error": "Invalid customer session!"}), 401

        expires_at = datetime.fromisoformat(customer["expires_at"])

        if expires_at <= datetime.now():
            return jsonify({"error": "Session expired. Please login again."}), 401

        if customer["role"] not in ("customer", "admin"):
            return jsonify({"error": "Login required!"}), 403
        g.customer_user = customer

        return view_function(*args, **kwargs)

    return decorated_function

@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to MARTO Backend!",
        "status": "Running successfully"
    })
# CATEGORY MANAGEMENT API

# Get all categories
@app.route("/api/categories", methods=["GET"])
def get_categories():
    connection = get_db_connection()

    categories = connection.execute(
        "SELECT * FROM categories ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return jsonify([dict(category) for category in categories])


# Add a new category
@app.route("/api/categories", methods=["POST"])
@admin_required
def add_category():
    data = request.get_json()

    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Category name is required"}), 400

    connection = get_db_connection()

    try:
        connection.execute(
            "INSERT INTO categories (name) VALUES (?)",
            (name,)
        )
        connection.commit()

        return jsonify({"message": "Category added successfully!"}), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Category already exists"}), 409

    finally:
        connection.close()
        # Update a category
@app.route("/api/categories/<int:category_id>", methods=["PUT"])
@admin_required
def update_category(category_id):
    data = request.get_json()
    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Category name is required"}), 400

    connection = get_db_connection()

    try:
        result = connection.execute(
            "UPDATE categories SET name = ? WHERE id = ?",
            (name, category_id)
        )

        connection.commit()

        if result.rowcount == 0:
            return jsonify({"error": "Category not found"}), 404

        return jsonify({"message": "Category updated successfully!"})

    except sqlite3.IntegrityError:
        return jsonify({"error": "Category already exists"}), 409

    finally:
        connection.close()


# Delete a category
@app.route("/api/categories/<int:category_id>", methods=["DELETE"])
@admin_required
def delete_category(category_id):
    connection = get_db_connection()

    result = connection.execute(
        "DELETE FROM categories WHERE id = ?",
        (category_id,)
    )

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        return jsonify({"error": "Category not found"}), 404

    return jsonify({"message": "Category deleted successfully!"})
@app.route("/api/products", methods=["GET"])
def get_products():
    from database import get_db_connection

    connection = get_db_connection()
    products = connection.execute(
        "SELECT * FROM products"
    ).fetchall()
    connection.close()
    return jsonify([dict(product) for product in products])

# Add a new product
@app.route("/api/products", methods=["POST"])
@admin_required
def add_product():
    data = request.get_json()

    required_fields = ["name", "category", "price", "stock"]

    if not data or not all(field in data for field in required_fields):
        return jsonify({"error": "All product fields are required"}), 400

    try:
        price = float(data["price"])
        stock = int(data["stock"])

        if price < 0 or stock < 0:
            return jsonify({"error": "Price and stock cannot be negative"}), 400

        connection = get_db_connection()

        cursor = connection.execute(
            """INSERT INTO products (name, category, price, stock, image)
               VALUES (?, ?, ?, ?, ?)""",
            (
                data["name"],
                data["category"],
                price,
                stock,
                data.get("image", "")
            )
        )

        connection.commit()
        product_id = cursor.lastrowid
        connection.close()

        return jsonify({
            "message": "Product added successfully!",
            "product_id": product_id
        }), 201

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid price or stock value"}), 400

@app.route("/api/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    connection = get_db_connection()
        
    product = connection.execute(
        "SELECT * FROM products WHERE id = ?",
        (product_id,)
    ).fetchone()

    connection.close()

    if product is None:
        return jsonify({"error": "Product not found"}), 404

    return jsonify(dict(product))
@app.route("/api/products/<int:product_id>", methods=["PUT"])
@admin_required
def update_product(product_id):
    data = request.get_json()

    required_fields = ["name", "category", "price", "stock"]

    if not data or not all(field in data for field in required_fields):
        return jsonify({"error": "All product fields are required"}), 400

    try:
        price = float(data["price"])
        stock = int(data["stock"])

        if price < 0 or stock < 0:
            return jsonify({"error": "Price and stock cannot be negative"}), 400

        connection = get_db_connection()
        existing_product = connection.execute(
            "SELECT id FROM products WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))",
            (data["name"],)
        ).fetchone()

        if existing_product:
            connection.close()
            return jsonify({
                "error": "This product already exists. Please edit the existing product instead."
            }), 409
        cursor = connection.execute(
            """UPDATE products
               SET name = ?, category = ?, price = ?, stock = ?, image = ?
               WHERE id = ?""",
            (
                data["name"],
                data["category"],
                price,
                stock,
                data.get("image", ""),
                product_id
            )
        )

        connection.commit()
        connection.close()

        if cursor.rowcount == 0:
            return jsonify({"error": "Product not found"}), 404

        return jsonify({"message": "Product updated successfully!"})

    except (ValueError, TypeError):
        return jsonify({"error": "Invalid price or stock value"}), 400

@app.route("/api/products/<int:product_id>", methods=["DELETE"])
@admin_required
def delete_product(product_id):
    connection = get_db_connection()

    cursor = connection.execute(
        "DELETE FROM products WHERE id = ?",
        (product_id,)
    )

    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        return jsonify({"error": "Product not found"}), 404

    return jsonify({"message": "Product deleted successfully!"})  
@app.route("/api/register", methods=["POST"])
def register_user():
    data = request.get_json()

    if not data or not data.get("name") or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Name, email and password are required"}), 400

    password_hash = generate_password_hash(data["password"])

    connection = get_db_connection()

    try:
        connection.execute(
          "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
(data["name"], data["email"], password_hash, "customer") 
        )

        connection.commit()

        return jsonify({"message": "Registration successful!"}), 201

    except Exception:
        return jsonify({"error": "Email already exists or registration failed"}), 400
    finally:
        connection.close()
@app.route("/api/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json()
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"message": "Email is required"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()

    if user:
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(minutes=15)

        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE user_id = ?
        """, (user["id"],))

        cursor.execute("""
            INSERT INTO password_reset_tokens
            (user_id, token, expires_at)
            VALUES (?, ?, ?)
        """, (user["id"], token, expires_at))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "If the email is registered, password reset instructions will be sent."
    }), 200
@app.route("/api/simple-reset-password", methods=["POST"])
def simple_reset_password():
    data = request.get_json()

    email = data.get("email", "").strip().lower()
    new_password = data.get("new_password", "")

    if not email or not new_password:
        return jsonify({"message": "Email and new password are required"}), 400

    if len(new_password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()

    if not user:
        connection.close()
        return jsonify({"message": "Email address not found"}), 404

    password_hash = generate_password_hash(new_password)

    cursor.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (password_hash, user["id"])
    )

    connection.commit()
    connection.close()

    return jsonify({"message": "Password updated successfully!"}), 200    
@app.route("/api/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json()

    token = data.get("token", "").strip()
    new_password = data.get("new_password", "")

    if not token or not new_password:
        return jsonify({"message": "Token and new password are required"}), 400

    if len(new_password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT user_id FROM password_reset_tokens
        WHERE token = ? AND used = 0 AND expires_at > ?
    """, (token, datetime.now()))

    reset_record = cursor.fetchone()

    if not reset_record:
        connection.close()
        return jsonify({"message": "Invalid or expired reset token"}), 400

    password_hash = generate_password_hash(new_password)

    cursor.execute("""
        UPDATE users SET password_hash = ?
        WHERE id = ?
    """, (password_hash, reset_record["user_id"]))

    cursor.execute("""
        UPDATE password_reset_tokens SET used = 1
        WHERE token = ?
    """, (token,))

    connection.commit()
    connection.close()

    return jsonify({"message": "Password reset successfully"}), 200   
@app.route("/api/login", methods=["POST"])
def login_user():
    data = request.get_json()

    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Email and password are required"}), 400

    connection = get_db_connection()

    user = connection.execute(
        "SELECT * FROM users WHERE email = ?",
        (data["email"],)
    ).fetchone()

    if user is None or not check_password_hash(
        user["password_hash"], data["password"]
    ):
        connection.close()
        return jsonify({"error": "Invalid email or password"}), 401

    # Generate a secure login token
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()

    # Set session expiry to 8 hours
    expires_at = datetime.now() + timedelta(hours=8)

    connection.execute("""
        INSERT INTO auth_sessions (user_id, token_hash, expires_at)
        VALUES (?, ?, ?)
    """, (user["id"], token_hash, expires_at.isoformat()))

    connection.commit()
    connection.close()

    return jsonify({
        "message": "Login successful!",
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }
    }), 200
    # USER MANAGEMENT API

@app.route("/api/users", methods=["GET"])
@admin_required
def get_users():
    connection = get_db_connection()

    users = connection.execute(
        "SELECT id, name, email FROM users ORDER BY id DESC"
    ).fetchall()

    connection.close()

    return jsonify([dict(user) for user in users])

@app.route("/api/orders", methods=["POST"])
@customer_required
def place_order():
    data = request.get_json()

    if not data or not data.get("customer_name") or not data.get("items"):
        return jsonify({"error": "Customer name and order items are required"}), 400

    from decimal import Decimal, ROUND_HALF_UP

    def money(value):
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    connection = get_db_connection()

    try:
        connection.execute("BEGIN IMMEDIATE")

        # Validate and combine duplicate product entries
        quantities = {}

        for item in data["items"]:
            product_id = item.get("product_id")
            quantity = item.get("quantity")

            if type(product_id) is not int or type(quantity) is not int or quantity <= 0:
                raise ValueError("Invalid product ID or quantity")

            quantities[product_id] = quantities.get(product_id, 0) + quantity

        # Validate coupon
        coupon_code = (data.get("coupon_code") or "").strip().upper()

        if coupon_code and coupon_code != "MARTO10":
            raise ValueError("Invalid coupon code")

        flash_products = {
            "fresh tomatoes",
            "fresh potatoes",
            "fresh onions"
        }

        festive_products = {
            "chocolate cake",
            "sweet mangoes",
            "fresh strawberries"
        }

        bogo_products = {
            "fresh cookies",
            "fresh donuts"
        }

        combo_products = {
            "fresh bread",
            "fresh butter"
        }

        order_lines = []
        cart_names = set()
        subtotal = Decimal("0.00")

        # Check products and stock using database prices
        for product_id, quantity in quantities.items():
            product = connection.execute(
                "SELECT * FROM products WHERE id = ?",
                (product_id,)
            ).fetchone()

            if product is None:
                raise ValueError(f"Product {product_id} not found")

            if product["stock"] < quantity:
                raise ValueError(f"Not enough stock for {product['name']}")

            name = product["name"].strip().lower()
            price = Decimal(str(product["price"]))
            original_total = money(price * quantity)

            cart_names.add(name)
            subtotal += original_total

            order_lines.append({
                "product_id": product_id,
                "quantity": quantity,
                "name": name,
                "price": price,
                "original_total": original_total
            })

        # Apply automatic offers
        combo_is_available = combo_products.issubset(cart_names)
        automatic_subtotal = Decimal("0.00")

        for line in order_lines:
            name = line["name"]
            quantity = line["quantity"]
            price = line["price"]
            original_total = line["original_total"]

            if name in flash_products:
                discounted_total = money(original_total * Decimal("0.80"))

            elif name in festive_products:
                discounted_total = money(original_total * Decimal("0.85"))

            elif name in bogo_products:
                paid_quantity = quantity - (quantity // 2)
                discounted_total = money(price * paid_quantity)

            elif name in combo_products and combo_is_available:
                discounted_total = money(original_total * Decimal("0.90"))

            else:
                discounted_total = original_total

            line["automatic_total"] = discounted_total
            automatic_subtotal += discounted_total

        # Apply MARTO10 after automatic offers
        coupon_discount = Decimal("0.00")

        if coupon_code and automatic_subtotal > 0:
            coupon_discount = money(
                automatic_subtotal * Decimal("0.10")
            )

        # Distribute coupon discount across order items
        remaining_coupon = coupon_discount
        final_total = Decimal("0.00")

        for index, line in enumerate(order_lines):
            automatic_total = line["automatic_total"]

            if coupon_discount == 0:
                item_coupon_discount = Decimal("0.00")

            elif index == len(order_lines) - 1:
                item_coupon_discount = remaining_coupon

            else:
                item_coupon_discount = money(
                    coupon_discount * automatic_total / automatic_subtotal
                )
                item_coupon_discount = min(
                    item_coupon_discount,
                    remaining_coupon
                )

            remaining_coupon -= item_coupon_discount

            line["final_total"] = automatic_total - item_coupon_discount
            final_total += line["final_total"]

        subtotal = money(subtotal)
        final_total = money(final_total)
        discount_amount = money(subtotal - final_total)

        # Save order with discount information
        cursor = connection.execute(
            """
            INSERT INTO orders
            (user_id, customer_name, total_price,
             subtotal_price, discount_amount, coupon_code)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                g.customer_user["id"],
                data["customer_name"],
                float(final_total),
                float(subtotal),
                float(discount_amount),
                coupon_code or None
            )
        )

        order_id = cursor.lastrowid

        # Save discounted item prices and update stock
        for line in order_lines:
            effective_unit_price = (
                line["final_total"] / line["quantity"]
            )

            connection.execute(
                """
                INSERT INTO order_items
                (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
                """,
                (
                    order_id,
                    line["product_id"],
                    line["quantity"],
                    float(effective_unit_price)
                )
            )

            connection.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (line["quantity"], line["product_id"])
            )

        connection.commit()

        return jsonify({
            "message": "Order placed successfully!",
            "order_id": order_id,
            "subtotal": float(subtotal),
            "discount_amount": float(discount_amount),
            "coupon_code": coupon_code or None,
            "total_price": float(final_total)
        }), 201

    except ValueError as error:
        connection.rollback()
        return jsonify({"error": str(error)}), 400

    except sqlite3.Error:
        connection.rollback()
        return jsonify({"error": "Unable to place order"}), 500

    finally:
        connection.close()

@app.route("/api/orders", methods=["GET"])
@admin_required
def get_orders():
    connection = get_db_connection()

    orders = connection.execute(
        "SELECT * FROM orders ORDER BY created_at DESC"
    ).fetchall()

    connection.close()

    return jsonify([dict(order) for order in orders])
 # Get orders belonging to the logged-in customer
@app.route("/api/my-orders", methods=["GET"])
@customer_required
def get_my_orders():
    connection = get_db_connection()

    orders = connection.execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
        (g.customer_user["id"],)
    ).fetchall()

    my_orders = []

    for order in orders:
        items = connection.execute("""
            SELECT order_items.*, products.name AS product_name
            FROM order_items
            JOIN products ON order_items.product_id = products.id
            WHERE order_items.order_id = ?
        """, (order["id"],)).fetchall()

        my_orders.append({
            "order": dict(order),
            "items": [dict(item) for item in items]
        })

    connection.close()

    return jsonify(my_orders)   
@app.route("/api/orders/<int:order_id>", methods=["GET"])
@admin_required
def get_order_details(order_id):
    connection = get_db_connection()

    order = connection.execute(
        "SELECT * FROM orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if order is None:
        connection.close()
        return jsonify({"error": "Order not found"}), 404

    items = connection.execute("""
        SELECT order_items.*, products.name AS product_name
        FROM order_items
        JOIN products ON order_items.product_id = products.id
        WHERE order_items.order_id = ?
    """, (order_id,)).fetchall()

    connection.close()

    return jsonify({
        "order": dict(order),
        "items": [dict(item) for item in items]
    })
@app.route("/api/admin/stats", methods=["GET"])
@admin_required
def get_admin_stats():
    connection = get_db_connection()

    total_products = connection.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_customers = connection.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    total_orders = connection.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    total_revenue = connection.execute(
        "SELECT COALESCE(SUM(total_price), 0) FROM orders"
    ).fetchone()[0]

    connection.close()

    return jsonify({
        "total_products": total_products,
        "total_customers": total_customers,
        "total_orders": total_orders,
        "total_revenue": total_revenue
    })
if __name__ == "__main__":
    app.run(debug=True)