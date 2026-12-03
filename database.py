
import sqlite3
from datetime import datetime, timedelta

DATABASE_NAME = "tengesa.db"


def connect():
    return sqlite3.connect(DATABASE_NAME)


def create_tables():
    connection = connect()
    cursor = connection.cursor()

    # Products and inventory
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            buying_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0
        )
    """)

    # Business sales
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total REAL NOT NULL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # Business expenses
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Add historical buying price to existing sales databases
    cursor.execute("PRAGMA table_info(sales)")
    columns = [column[1] for column in cursor.fetchall()]

    if "buying_price_at_sale" not in columns:
        cursor.execute("""
            ALTER TABLE sales
            ADD COLUMN buying_price_at_sale REAL
        """)

    # Preserve existing sales by estimating their original cost
    cursor.execute("""
        UPDATE sales
        SET buying_price_at_sale = (
            SELECT buying_price
            FROM products
            WHERE products.id = sales.product_id
        )
        WHERE buying_price_at_sale IS NULL
    """)

    connection.commit()
    connection.close()


def seed_demo_data():
    """Add synthetic records once so a fresh public demo has useful charts."""
    connection = connect()
    cursor = connection.cursor()
    cursor.execute("BEGIN IMMEDIATE")
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] > 0:
        connection.commit()
        connection.close()
        return

    demo_products = [
        ("Cooking oil 2L · sample", 3.20, 4.50, 16),
        ("Sugar 2kg · sample", 2.00, 2.80, 27),
        ("Laundry soap · sample", 0.75, 1.10, 35),
    ]
    product_ids = {}
    for name, buying_price, selling_price, quantity in demo_products:
        cursor.execute(
            """
            INSERT INTO products (name, buying_price, selling_price, quantity)
            VALUES (?, ?, ?, ?)
            """,
            (name, buying_price, selling_price, quantity),
        )
        product_ids[name] = cursor.lastrowid

    today = datetime.now()
    demo_sales = [
        ("Cooking oil 2L · sample", 2, 4.50, 1),
        ("Sugar 2kg · sample", 3, 2.80, 2),
        ("Laundry soap · sample", 4, 1.10, 3),
        ("Cooking oil 2L · sample", 1, 4.50, 5),
        ("Sugar 2kg · sample", 2, 2.80, 7),
        ("Laundry soap · sample", 3, 1.10, 9),
        ("Cooking oil 2L · sample", 2, 4.50, 12),
        ("Sugar 2kg · sample", 1, 2.80, 16),
    ]
    for product_name, quantity, unit_price, days_ago in demo_sales:
        product = next(item for item in demo_products if item[0] == product_name)
        sold_at = (today - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            INSERT INTO sales
                (product_id, quantity, unit_price, total, date, buying_price_at_sale)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                product_ids[product_name],
                quantity,
                unit_price,
                quantity * unit_price,
                sold_at,
                product[1],
            ),
        )

    demo_expenses = [
        ("Sample electricity expense", 18.00, 4),
        ("Sample delivery expense", 8.50, 10),
        ("Sample packaging expense", 5.25, 18),
    ]
    for description, amount, days_ago in demo_expenses:
        spent_at = (today - timedelta(days=days_ago)).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            "INSERT INTO expenses (description, amount, date) VALUES (?, ?, ?)",
            (description, amount, spent_at),
        )

    connection.commit()
    connection.close()


if __name__ == "__main__":
    create_tables()
    print("Tengesa AI database created successfully!")
