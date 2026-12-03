from flask import Flask, jsonify, request, g
from flask_cors import CORS
import psycopg
import secrets
import hashlib
import time
from functools import wraps
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from backend.database import (
        initialize_db,
        get_db_connection,
        put_db_connection
    )
except ModuleNotFoundError:
    from database import (
        initialize_db,
        get_db_connection,
        put_db_connection
    )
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

        connection = None

        try:
            connection = get_db_connection()

            admin = connection.execute("""
                SELECT users.id, users.name, users.email, users.role,
                       auth_sessions.expires_at
                FROM auth_sessions
                JOIN users ON users.id = auth_sessions.user_id
                WHERE auth_sessions.token_hash = %s
            """, (token_hash,)).fetchone()

        except psycopg.Error:
            return jsonify({"error": "Unable to verify admin session"}), 500

        finally:
            if connection is not None:
                put_db_connection(connection)

        if not admin:
            return jsonify({"error": "Invalid admin session!"}), 401

        expires_at = admin["expires_at"]

        if expires_at <= datetime.now():
            return jsonify({"error": "Your session has expired. Please login again."}), 401

        if admin["role"] != "admin":
            return jsonify({"error": "Admin access only!"}), 403

        g.admin_user = admin

        return view_function(*args, **kwargs)

    return decorated_function


# CUSTOMER AUTHENTICATION
def customer_required(view_function):
    @wraps(view_function)
    def decorated_function(*args, **kwargs):

        authorization = request.headers.get("Authorization", "")

        if not authorization.startswith("Bearer "):
            return jsonify({"error": "Customer login required!"}), 401

        token = authorization.split(" ", 1)[1]
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        connection = None

        try:
            connection = get_db_connection()

            customer = connection.execute("""
                SELECT users.id, users.name, users.email, users.role,
                       auth_sessions.expires_at
                FROM auth_sessions
                JOIN users ON users.id = auth_sessions.user_id
                WHERE auth_sessions.token_hash = %s
            """, (token_hash,)).fetchone()

        except psycopg.Error:
            return jsonify({"error": "Unable to verify customer session"}), 500

        finally:
            if connection is not None:
                put_db_connection(connection)

        if not customer:
            return jsonify({"error": "Invalid customer session!"}), 401

        expires_at = customer["expires_at"]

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

@app.route("/api/categories", methods=["GET"])
def get_categories():
    connection = None

    try:
        connection = get_db_connection()

        categories = connection.execute(
            "SELECT * FROM categories ORDER BY id DESC"
        ).fetchall()

        return jsonify([dict(category) for category in categories])

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch categories"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)



@app.route("/api/categories", methods=["POST"])
@admin_required
def add_category():
    data = request.get_json()

    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Category name is required"}), 400

    connection = None

    try:
        connection = get_db_connection()

        connection.execute(
            "INSERT INTO categories (name) VALUES (%s)",
            (name,)
        )
        connection.commit()

        return jsonify({"message": "Category added successfully!"}), 201

    except psycopg.IntegrityError:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Category already exists"}), 409

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to add category"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


@app.route("/api/categories/<int:category_id>", methods=["PUT"])
@admin_required
def update_category(category_id):
    data = request.get_json()
    name = data.get("name", "").strip()

    if not name:
        return jsonify({"error": "Category name is required"}), 400

    connection = None

    try:
        connection = get_db_connection()

        result = connection.execute(
            "UPDATE categories SET name = %s WHERE id = %s",
            (name, category_id)
        )

        connection.commit()

        if result.rowcount == 0:
            return jsonify({"error": "Category not found"}), 404

        return jsonify({"message": "Category updated successfully!"})

    except psycopg.IntegrityError:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Category already exists"}), 409

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to update category"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)



@app.route("/api/categories/<int:category_id>", methods=["DELETE"])
@admin_required
def delete_category(category_id):
    connection = None

    try:
        connection = get_db_connection()

        result = connection.execute(
            "DELETE FROM categories WHERE id = %s",
            (category_id,)
        )

        connection.commit()

        if result.rowcount == 0:
            return jsonify({"error": "Category not found"}), 404

        return jsonify({"message": "Category deleted successfully!"})

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to delete category"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


# PRODUCT MANAGEMENT API


@app.route("/api/products", methods=["GET"])
def get_products():
    connection = None

    try:
        connection = get_db_connection()

        products = connection.execute(
            "SELECT * FROM products"
        ).fetchall()

        return jsonify([dict(product) for product in products])

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch products"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


# USER REGISTRATION


# USER REGISTRATION

@app.route("/api/register", methods=["POST"])
def register_user():
    data = request.get_json()

    if not data or not data.get("name") or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Name, email and password are required"}), 400

    password_hash = generate_password_hash(data["password"])

    connection = None

    try:
        connection = get_db_connection()

        connection.execute(
            """INSERT INTO users (name, email, password_hash, role)
               VALUES (%s, %s, %s, %s)""",
            (data["name"], data["email"], password_hash, "customer")
        )

        connection.commit()

        return jsonify({"message": "Registration successful!"}), 201

    except psycopg.IntegrityError:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Email already exists"}), 400

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Registration failed"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)

# FORGOT PASSWORD


# FORGOT PASSWORD

@app.route("/api/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json()
    email = data.get("email", "").strip().lower()

    if not email:
        return jsonify({"message": "Email is required"}), 400

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if user:
            token = secrets.token_urlsafe(32)
            expires_at = datetime.now() + timedelta(minutes=15)

            cursor.execute("""
                UPDATE password_reset_tokens
                SET used = 1
                WHERE user_id = %s
            """, (user["id"],))

            cursor.execute("""
                INSERT INTO password_reset_tokens
                (user_id, token, expires_at)
                VALUES (%s, %s, %s)
            """, (user["id"], token, expires_at))

        connection.commit()

        return jsonify({
            "message": "If the email is registered, password reset instructions will be sent."
        }), 200

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to process password reset"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


@app.route("/api/simple-reset-password", methods=["POST"])
def simple_reset_password():
    data = request.get_json()

    email = data.get("email", "").strip().lower()
    new_password = data.get("new_password", "")

    if not email or not new_password:
        return jsonify({"message": "Email and new password are required"}), 400

    if len(new_password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            return jsonify({"message": "Email address not found"}), 404

        password_hash = generate_password_hash(new_password)

        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (password_hash, user["id"])
        )

        connection.commit()

        return jsonify({"message": "Password updated successfully!"}), 200

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"message": "Unable to update password"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


@app.route("/api/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json()

    token = data.get("token", "").strip()
    new_password = data.get("new_password", "")

    if not token or not new_password:
        return jsonify({"message": "Token and new password are required"}), 400

    if len(new_password) < 8:
        return jsonify({"message": "Password must be at least 8 characters"}), 400

    connection = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT user_id FROM password_reset_tokens
            WHERE token = %s AND used = 0 AND expires_at > %s
        """, (token, datetime.now()))

        reset_record = cursor.fetchone()

        if not reset_record:
            return jsonify({"message": "Invalid or expired reset token"}), 400

        password_hash = generate_password_hash(new_password)

        cursor.execute("""
            UPDATE users SET password_hash = %s
            WHERE id = %s
        """, (password_hash, reset_record["user_id"]))

        cursor.execute("""
            UPDATE password_reset_tokens SET used = 1
            WHERE token = %s
        """, (token,))

        connection.commit()

        return jsonify({"message": "Password reset successfully"}), 200

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"message": "Unable to reset password"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


# LOGIN

@app.route("/api/login", methods=["POST"])
def login_user():
    data = request.get_json()

    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Email and password are required"}), 400

    connection = None

    try:
        start_time = time.perf_counter()
        connection = get_db_connection()
        print("Database connection time:", time.perf_counter() - start_time)

        query_start = time.perf_counter()

        user = connection.execute(
            "SELECT * FROM users WHERE email = %s",
            (data["email"],)
        ).fetchone()

        print("User query time:", time.perf_counter() - query_start)

        password_start = time.perf_counter()

        password_valid = (
            user is not None and check_password_hash(
                user["password_hash"], data["password"]
            )
        )

        print("Password verification time:", time.perf_counter() - password_start)

        if not password_valid:
            return jsonify({"error": "Invalid email or password"}), 401

        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        expires_at = datetime.now() + timedelta(hours=8)

        session_start = time.perf_counter()

        connection.execute("""
            INSERT INTO auth_sessions (user_id, token_hash, expires_at)
            VALUES (%s, %s, %s)
        """, (user["id"], token_hash, expires_at))

        connection.commit()

        print("Session save time:", time.perf_counter() - session_start)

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

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to login"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)

@app.route("/api/products/<int:product_id>", methods=["PUT"])
@admin_required
def update_product(product_id):
    data = request.get_json()

    required_fields = ["name", "category", "price", "stock"]

    if not data or not all(field in data for field in required_fields):
        return jsonify({"error": "All product fields are required"}), 400

    connection = None

    try:
        price = float(data["price"])
        stock = int(data["stock"])

        if price < 0 or stock < 0:
            return jsonify({
                "error": "Price and stock cannot be negative"
            }), 400

        connection = get_db_connection()

        existing_product = connection.execute(
            """
            SELECT id FROM products
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(%s))
            AND id <> %s
            """,
            (data["name"], product_id)
        ).fetchone()

        if existing_product:
            return jsonify({
                "error": "This product already exists. Please edit the existing product instead."
            }), 409

        cursor = connection.execute(
            """
            UPDATE products
            SET name = %s,
                category = %s,
                price = %s,
                stock = %s,
                image = %s
            WHERE id = %s
            """,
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

        if cursor.rowcount == 0:
            return jsonify({"error": "Product not found"}), 404

        return jsonify({
            "message": "Product updated successfully!"
        }), 200

    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid price or stock value"
        }), 400

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({
            "error": "Unable to update product"
        }), 500

    finally:
        if connection is not None:
            put_db_connection(connection)

# USER MANAGEMENT API


@app.route("/api/users", methods=["GET"])
@admin_required
def get_users():
    connection = None

    try:
        connection = get_db_connection()

        users = connection.execute(
            "SELECT id, name, email FROM users ORDER BY id DESC"
        ).fetchall()

        return jsonify([dict(user) for user in users])

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch users"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


@app.route("/api/products/<int:product_id>", methods=["DELETE"])
@admin_required
def delete_product(product_id):
    connection = None

    try:
        connection = get_db_connection()

        cursor = connection.execute(
            "DELETE FROM products WHERE id = %s",
            (product_id,)
        )

        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Product not found"}), 404

        return jsonify({"message": "Product deleted successfully!"})

    except psycopg.Error:
        if connection is not None:
            connection.rollback()

        return jsonify({"error": "Unable to delete product"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)

# ORDER MANAGEMENT API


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
                "SELECT * FROM products WHERE id = %s FOR UPDATE",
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
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id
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

        order_id = cursor.fetchone()["id"]

        # Save discounted item prices and update stock
        for line in order_lines:
            effective_unit_price = (
                line["final_total"] / line["quantity"]
            )

            connection.execute(
                """
                INSERT INTO order_items
                (order_id, product_id, quantity, price)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    order_id,
                    line["product_id"],
                    line["quantity"],
                    float(effective_unit_price)
                )
            )

            connection.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s",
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

    except psycopg.Error:
        connection.rollback()
        return jsonify({"error": "Unable to place order"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


@app.route("/api/orders", methods=["GET"])
@admin_required
def get_orders():
    connection = None

    try:
        connection = get_db_connection()

        orders = connection.execute(
            "SELECT * FROM orders ORDER BY created_at DESC"
        ).fetchall()

        return jsonify([dict(order) for order in orders])

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch orders"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)

# GET ORDERS BELONGING TO THE LOGGED-IN CUSTOMER


@app.route("/api/my-orders", methods=["GET"])
@customer_required
def get_my_orders():
    connection = None

    try:
        connection = get_db_connection()

        orders = connection.execute(
            "SELECT * FROM orders WHERE user_id = %s ORDER BY created_at DESC",
            (g.customer_user["id"],)
        ).fetchall()

        my_orders = []

        for order in orders:
            items = connection.execute("""
                SELECT order_items.*, products.name AS product_name
                FROM order_items
                JOIN products ON order_items.product_id = products.id
                WHERE order_items.order_id = %s
            """, (order["id"],)).fetchall()

            my_orders.append({
                "order": dict(order),
                "items": [dict(item) for item in items]
            })

        return jsonify(my_orders)

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch your orders"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)



@app.route("/api/orders/<int:order_id>", methods=["GET"])
@admin_required
def get_order_details(order_id):
    connection = None

    try:
        connection = get_db_connection()

        order = connection.execute(
            "SELECT * FROM orders WHERE id = %s",
            (order_id,)
        ).fetchone()

        if order is None:
            return jsonify({"error": "Order not found"}), 404

        items = connection.execute("""
            SELECT order_items.*, products.name AS product_name
            FROM order_items
            JOIN products ON order_items.product_id = products.id
            WHERE order_items.order_id = %s
        """, (order_id,)).fetchall()

        return jsonify({
            "order": dict(order),
            "items": [dict(item) for item in items]
        })

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch order details"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


# ADMIN DASHBOARD STATS


@app.route("/api/admin/stats", methods=["GET"])
@admin_required
def get_admin_stats():
    connection = None

    try:
        connection = get_db_connection()

        total_products = connection.execute(
            "SELECT COUNT(*) AS total FROM products"
        ).fetchone()["total"]

        total_customers = connection.execute(
            "SELECT COUNT(*) AS total FROM users"
        ).fetchone()["total"]

        total_orders = connection.execute(
            "SELECT COUNT(*) AS total FROM orders"
        ).fetchone()["total"]

        total_revenue = connection.execute(
            "SELECT COALESCE(SUM(total_price), 0) AS total FROM orders"
        ).fetchone()["total"]

        return jsonify({
            "total_products": total_products,
            "total_customers": total_customers,
            "total_orders": total_orders,
            "total_revenue": total_revenue
        })

    except psycopg.Error:
        return jsonify({"error": "Unable to fetch admin statistics"}), 500

    finally:
        if connection is not None:
            put_db_connection(connection)


if __name__ == "__main__":
    app.run(debug=True)
