
import sqlite3
from pathlib import Path
from html.parser import HTMLParser
import re

# MARTO project paths
BASE_DIR = Path(__file__).resolve().parent.parent
HTML_FILE = BASE_DIR / "frontend" / "products.html"
DB_FILE = BASE_DIR / "marto.db"

# Keep this True until we verify the preview.
DRY_RUN = False

# Website names mapped to existing database names
ALIASES = {
    "fresh tomatoes": "tomato",
    "fresh avocado": "avocado",
    "fresh onions": "fresh onion"
}


class ProductParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.products = []
        self.current_product = None
        self.card_depth = 0
        self.current_field = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)

        if tag == "div" and "product-card" in attrs.get("class", "").split():
            self.current_product = {
                "category": attrs.get("data-category", "essentials"),
                "image": "",
                "name": "",
                "price": 0
            }
            self.card_depth = 1
            return

        if self.current_product is None:
            return

        if tag == "div":
            self.card_depth += 1

        elif tag == "img" and not self.current_product["image"]:
            self.current_product["image"] = attrs.get("src", "")

        elif tag == "h3":
            self.current_field = "name"

        elif tag == "p":
            self.current_field = "price"

    def handle_data(self, data):
        if self.current_product is None or not self.current_field:
            return

        value = data.strip()

        if self.current_field == "name":
            self.current_product["name"] += value

        elif self.current_field == "price":
            match = re.search(r"\d+(?:\.\d+)?", value)
            if match:
                self.current_product["price"] = float(match.group())

    def handle_endtag(self, tag):
        if self.current_product is None:
            return

        if tag in ("h3", "p"):
            self.current_field = None

        elif tag == "div":
            self.card_depth -= 1

            if self.card_depth == 0:
                product = self.current_product

                if product["name"] and product["price"] > 0:
                    self.products.append(product)

                self.current_product = None
                self.current_field = None


# Read website products
parser = ProductParser()
parser.feed(HTML_FILE.read_text(encoding="utf-8"))

print("MARTO PRODUCT SYNCHRONIZATION")
print("-----------------------------")
print("Products found:", len(parser.products))

connection = sqlite3.connect(DB_FILE)
cursor = connection.cursor()

added = 0
updated = 0

try:
    for product in parser.products:
        website_name = product["name"].strip()
        lookup_name = ALIASES.get(
            website_name.lower(),
            website_name
        )

        existing = cursor.execute(
            """
            SELECT id FROM products
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
            """,
            (lookup_name,)
        ).fetchone()

        if existing:
            print("UPDATE:", website_name)

            cursor.execute(
                """
                UPDATE products
                SET category = ?, price = ?, image = ?
                WHERE id = ?
                """,
                (
                    product["category"],
                    product["price"],
                    product["image"],
                    existing[0]
                )
            )
            updated += 1

        else:
            print("ADD:", website_name)

            cursor.execute(
                """
                INSERT INTO products
                (name, category, price, stock, image)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    website_name,
                    product["category"],
                    product["price"],
                    100,
                    product["image"]
                )
            )
            added += 1

    if DRY_RUN:
        connection.rollback()
        print("\nPREVIEW ONLY: No database changes were saved.")
    else:
        connection.commit()
        print("\nDatabase changes saved successfully!")

    print("Products added:", added)
    print("Products updated:", updated)
    print("Existing stock quantities preserved.")

except Exception:
    connection.rollback()
    raise

finally:
    connection.close()
