import sqlite3

DB_NAME = "ns_transport.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Sales table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        invoice_no INTEGER,
        company_id INTEGER,
        customer_id INTEGER,
        from_location TEXT,
        to_location TEXT,
        amount REAL,
        helpers_json TEXT,
        payment_method TEXT,
        credit INTEGER,
        tax REAL,
        type TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    # Helpers table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS helpers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        total_wage REAL DEFAULT 0
    )
    """)

    # Companies table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT
    )
    """)

    # Customers table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        company_id INTEGER,
        name TEXT,
        FOREIGN KEY (company_id) REFERENCES companies(id)
    )
    """)

    conn.commit()
    conn.close()

# ----- Companies -----
def list_companies():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name FROM companies ORDER BY id DESC")
    companies = [{"id": row[0], "name": row[1]} for row in cursor.fetchall()]
    conn.close()
    return companies

def add_company(name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO companies (name) VALUES (?)", (name,))
    conn.commit()
    company_id = cursor.lastrowid
    conn.close()
    return company_id

# ----- Customers -----
def list_customers():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, company_id FROM customers ORDER BY id DESC")
    customers = [{"id": row[0], "name": row[1], "company_id": row[2]} for row in cursor.fetchall()]
    conn.close()
    return customers

def add_customer(company_id, name):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO customers (company_id, name) VALUES (?, ?)", (company_id, name))
    conn.commit()
    customer_id = cursor.lastrowid
    conn.close()
    return customer_id

# ----- Helpers -----
def list_helpers():
    conn = get_connection()
    cursor = conn.cursor()
    # Assuming helpers table has id, name, total_wage
    # And sales table has helpers_json with helper names in it
    cursor.execute("SELECT id, name, total_wage FROM helpers ORDER BY id DESC")
    helpers = []
    for row in cursor.fetchall():
        helper_id, name, total_wage = row
        # Count sales where this helper is present in helpers_json
        cursor.execute("SELECT COUNT(*) FROM sales WHERE helpers_json LIKE ?", [f'%"{name}"%'])
        sales_count = cursor.fetchone()[0]
        helpers.append({
            "id": helper_id,
            "name": name,
            "total_wage": total_wage,
            "sales_count": sales_count
        })
    conn.close()
    return helpers


def add_helper(name, wage, sale_id=None):
    conn = get_connection()
    cursor = conn.cursor()
    # Adds a helper and their wage
    cursor.execute("INSERT INTO helpers (name, total_wage) VALUES (?, ?)", (name, wage))
    conn.commit()
    conn.close()

def update_helper_amount(helper_id, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE helpers SET total_wage = COALESCE(total_wage, 0) + ? WHERE id = ?", (amount, helper_id))
    conn.commit()
    conn.close()

# ----- Sales -----
import json

def list_sales():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT s.id as invoice_no, 
               c.name as company_name, 
               cu.name as customer_name,
               s.from_location, s.to_location, s.amount, s.tax, s.type,
               s.helpers_json, s.created_at
        FROM sales s
        LEFT JOIN companies c ON s.company_id = c.id
        LEFT JOIN customers cu ON s.customer_id = cu.id
        ORDER BY s.id DESC
    """)
    rows = cursor.fetchall()
    sales = []
    for row in rows:
        sales.append({
            "invoice_no": row[0],
            "company_name": row[1],
            "customer_name": row[2],
            "from_location": row[3],
            "to_location": row[4],
            "amount": row[5],
            "tax": row[6],
            "type": row[7],
            "helpers_json": row[8],
            "created_at": row[9]
        })
    conn.close()
    return sales

def save_sale(sale):
    conn = get_connection()
    cursor = conn.cursor()
    helpers_json = json.dumps(sale.get("helpers", []))
    cursor.execute("""
        INSERT INTO sales (company_id, customer_id, from_location, to_location, amount, helpers_json, payment_method, credit, type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        sale["company_id"], sale["customer_id"], sale["from_location"], sale["to_location"],
        sale["amount"], helpers_json, sale["payment_method"], sale["credit"], sale["type"]
    ))
    conn.commit()
    invoice_no = cursor.lastrowid
    conn.close()
    return invoice_no

def get_sale(invoice_no):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sales WHERE id=?", (invoice_no,))
    row = cursor.fetchone()
    conn.close()
    return row

# ----- Settings (optional stubs if used elsewhere) -----
def get_setting(key):
    # For demo; implement as needed
    return None

def set_setting(key, value):
    # For demo; implement as needed
    pass

# ----- Totals for AccountsWindow -----
def totals():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(amount) FROM sales")
    total_sales = cursor.fetchone()[0] or 0
    cursor.execute("SELECT SUM(total_wage) FROM helpers")
    helpers_paid = cursor.fetchone()[0] or 0
    conn.close()
    return {"total_sales": total_sales, "helpers_paid": helpers_paid}

def update_sale(invoice_no, sale):
    conn = get_connection()
    cursor = conn.cursor()
    helpers_json = json.dumps(sale.get("helpers", []))
    cursor.execute("""
        UPDATE sales SET
            company_id = ?,
            customer_id = ?,
            from_location = ?,
            to_location = ?,
            amount = ?,
            helpers_json = ?,
            payment_method = ?,
            credit = ?,
            type = ?
        WHERE id = ?
    """, (
        sale["company_id"], sale["customer_id"], sale["from_location"], sale["to_location"],
        sale["amount"], helpers_json, sale["payment_method"], sale["credit"], sale["type"], invoice_no
    ))
    conn.commit()
    conn.close()

def delete_sale(invoice_no):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sales WHERE id = ?", (invoice_no,))
    conn.commit()
    conn.close()