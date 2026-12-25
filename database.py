import sqlite3
import os

DB_PATH = "data/business.db"


# =====================================
# DATABASE CONNECTION
# =====================================

def get_connection():
    os.makedirs("data", exist_ok=True)
    return sqlite3.connect(DB_PATH)


# =====================================
# CREATE DATABASE
# =====================================

def create_database():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            total REAL NOT NULL,
            sale_date TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT UNIQUE NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            price REAL NOT NULL DEFAULT 0,
            low_stock_level INTEGER NOT NULL DEFAULT 5,
            cost_price REAL NOT NULL DEFAULT 0
        )
    """)

    # Expenses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expense_name TEXT NOT NULL,
            category TEXT NOT NULL,
            amount REAL NOT NULL,
            expense_date TEXT NOT NULL,
            description TEXT
        )
    """)

    # Safely check existing sales columns
    cursor.execute("PRAGMA table_info(sales)")
    existing_sales_columns = [
        column[1] for column in cursor.fetchall()
    ]

    if "customer_name" not in existing_sales_columns:
        cursor.execute("""
            ALTER TABLE sales
            ADD COLUMN customer_name TEXT DEFAULT 'Walk-in Customer'
        """)

    if "customer_phone" not in existing_sales_columns:
        cursor.execute("""
            ALTER TABLE sales
            ADD COLUMN customer_phone TEXT
        """)

    # Safely migrate existing products table
    cursor.execute("PRAGMA table_info(products)")
    existing_product_columns = [
        column[1] for column in cursor.fetchall()
    ]

    if "cost_price" not in existing_product_columns:
        cursor.execute("""
            ALTER TABLE products
            ADD COLUMN cost_price REAL NOT NULL DEFAULT 0
        """)

    conn.commit()
    conn.close()


# =====================================
# ADD PRODUCT
# =====================================

def add_product(
    product_name,
    quantity,
    price,
    low_stock_level,
    cost_price=0
):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO products (
                product_name,
                quantity,
                price,
                low_stock_level,
                cost_price
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            product_name,
            quantity,
            price,
            low_stock_level,
            cost_price
        ))

        conn.commit()
        return True, "Product added successfully!"

    except sqlite3.IntegrityError:
        return False, "This product already exists."

    finally:
        conn.close()


# =====================================
# GET ALL PRODUCTS
# =====================================

def get_all_products():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            product_name,
            quantity,
            price,
            low_stock_level
        FROM products
        ORDER BY product_name
    """)

    products = cursor.fetchall()
    conn.close()

    return products


# =====================================
# GET PRODUCTS WITH COST PRICE
# =====================================

def get_all_products_with_cost():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            product_name,
            quantity,
            price,
            low_stock_level,
            cost_price
        FROM products
        ORDER BY product_name
    """)

    products = cursor.fetchall()
    conn.close()

    return products


# =====================================
# UPDATE PRODUCT STOCK
# =====================================

def update_product_stock(product_id, quantity):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            UPDATE products
            SET quantity = quantity + ?
            WHERE id = ?
        """, (quantity, product_id))

        conn.commit()

        if cursor.rowcount > 0:
            return True, "Stock updated successfully!"

        return False, "Product not found."

    finally:
        conn.close()


# =====================================
# INVENTORY SUMMARY
# =====================================

def get_inventory_summary():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COUNT(*),
            COALESCE(SUM(quantity), 0),
            COALESCE(SUM(quantity * price), 0),
            COALESCE(SUM(
                CASE
                    WHEN quantity <= low_stock_level THEN 1
                    ELSE 0
                END
            ), 0)
        FROM products
    """)

    summary = cursor.fetchone()
    conn.close()

    return summary


# =====================================
# ADD SALE WITH CUSTOMER DETAILS
# =====================================

def add_sale(
    product_name,
    quantity,
    price,
    total,
    sale_date,
    customer_name="Walk-in Customer",
    customer_phone=None
):
    conn = get_connection()

    try:
        cursor = conn.cursor()
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT quantity
            FROM products
            WHERE product_name = ?
        """, (product_name,))

        product = cursor.fetchone()

        if product is None:
            conn.rollback()
            return False, "Product not found in inventory."

        available_stock = product[0]

        if quantity > available_stock:
            conn.rollback()
            return False, f"Only {available_stock} units are available."

        cursor.execute("""
            UPDATE products
            SET quantity = quantity - ?
            WHERE product_name = ?
        """, (quantity, product_name))

        cursor.execute("""
            INSERT INTO sales (
                product_name,
                quantity,
                price,
                total,
                sale_date,
                customer_name,
                customer_phone
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            product_name,
            quantity,
            price,
            total,
            sale_date,
            customer_name,
            customer_phone
        ))

        conn.commit()
        return True, "Sale recorded and inventory updated!"

    except Exception as e:
        conn.rollback()
        return False, f"Error recording sale: {e}"

    finally:
        conn.close()


# =====================================
# GET ALL SALES
# =====================================

def get_all_sales():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM sales
        ORDER BY id DESC
    """)

    sales = cursor.fetchall()
    conn.close()

    return sales


# =====================================
# SALES SUMMARY
# =====================================

def get_sales_summary():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COALESCE(SUM(total), 0),
            COUNT(*),
            COALESCE(SUM(quantity), 0),
            COUNT(DISTINCT product_name)
        FROM sales
    """)

    summary = cursor.fetchone()
    conn.close()

    return summary


# =====================================
# UPDATE PRODUCT DETAILS
# =====================================

def update_product_details(
    product_id,
    product_name,
    price,
    low_stock_level,
    cost_price=None
):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        if cost_price is None:
            cursor.execute("""
                UPDATE products
                SET product_name = ?,
                    price = ?,
                    low_stock_level = ?
                WHERE id = ?
            """, (
                product_name,
                price,
                low_stock_level,
                product_id
            ))

        else:
            cursor.execute("""
                UPDATE products
                SET product_name = ?,
                    price = ?,
                    low_stock_level = ?,
                    cost_price = ?
                WHERE id = ?
            """, (
                product_name,
                price,
                low_stock_level,
                cost_price,
                product_id
            ))

        if cursor.rowcount > 0:
            conn.commit()
            return True, "Product details updated successfully!"

        return False, "Product not found."

    except sqlite3.IntegrityError:
        return False, "A product with this name already exists."

    finally:
        conn.close()


# =====================================
# ADD EXPENSE
# =====================================

def add_expense(
    expense_name,
    category,
    amount,
    expense_date,
    description=""
):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO expenses (
                expense_name,
                category,
                amount,
                expense_date,
                description
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            expense_name,
            category,
            amount,
            expense_date,
            description
        ))

        conn.commit()
        return True, "Expense added successfully!"

    except Exception as e:
        return False, f"Error adding expense: {e}"

    finally:
        conn.close()


# =====================================
# GET ALL EXPENSES
# =====================================

def get_all_expenses():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            expense_name,
            category,
            amount,
            expense_date,
            description
        FROM expenses
        ORDER BY expense_date DESC, id DESC
    """)

    expenses = cursor.fetchall()
    conn.close()

    return expenses


# =====================================
# DELETE EXPENSE
# =====================================

def delete_expense(expense_id):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            DELETE FROM expenses
            WHERE id = ?
        """, (expense_id,))

        conn.commit()

        if cursor.rowcount > 0:
            return True, "Expense deleted successfully!"

        return False, "Expense not found."

    finally:
        conn.close()


# =====================================
# EXPENSE SUMMARY
# =====================================

def get_expense_summary():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COALESCE(SUM(amount), 0),
            COUNT(*),
            COALESCE(AVG(amount), 0)
        FROM expenses
    """)

    summary = cursor.fetchone()
    conn.close()

    return summary
