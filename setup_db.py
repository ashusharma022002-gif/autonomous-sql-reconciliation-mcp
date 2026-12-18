import sqlite3

conn = sqlite3.connect("enterprise_reconciliation.db")
cursor = conn.cursor()

cursor.execute("DROP TABLE IF EXISTS ORDERS_SOURCE")
cursor.execute("DROP TABLE IF EXISTS ORDERS_WAREHOUSE")

cursor.execute("""
CREATE TABLE ORDERS_SOURCE (
    ORDER_ID INT PRIMARY KEY,
    CUSTOMER_NAME TEXT,
    REGION TEXT,
    ORDER_AMOUNT REAL,
    STATUS TEXT,
    UPDATED_AT TEXT
)
""")

cursor.execute("""
CREATE TABLE ORDERS_WAREHOUSE (
    ORDER_ID INT PRIMARY KEY,
    CUSTOMER_NAME TEXT,
    REGION TEXT,
    ORDER_AMOUNT REAL,
    STATUS TEXT,
    UPDATED_AT TEXT
)
""")

source_rows = [
    (1001, "Roche Diagnostics", "EMEA", 42000.00, "COMPLETED", "2026-12-15"),
    (1002, "Assent Compliance", "NA", 18500.50, "COMPLETED", "2026-12-15"),
    (1003, "BioTech Labs", "APAC", 12300.00, "PENDING", "2026-12-16"),
    (1004, "MedCore Systems", "NA", 29000.00, "COMPLETED", "2026-12-16"),
    (1005, "Global Supply Inc", "EMEA", 54000.00, "COMPLETED", "2026-12-17"),
]

# Intentional discrepancies for the agent to catch:
# 1) ORDER_ID 1004 has 26500.00 in Warehouse vs 29000.00 in Source ($2,500 drift)
# 2) ORDER_ID 1005 is completely missing from Warehouse
warehouse_rows = [
    (1001, "Roche Diagnostics", "EMEA", 42000.00, "COMPLETED", "2026-12-15"),
    (1002, "Assent Compliance", "NA", 18500.50, "COMPLETED", "2026-12-15"),
    (1003, "BioTech Labs", "APAC", 12300.00, "PENDING", "2026-12-16"),
    (1004, "MedCore Systems", "NA", 26500.00, "COMPLETED", "2026-12-16"),
]

cursor.executemany("INSERT INTO ORDERS_SOURCE VALUES (?, ?, ?, ?, ?, ?)", source_rows)
cursor.executemany("INSERT INTO ORDERS_WAREHOUSE VALUES (?, ?, ?, ?, ?, ?)", warehouse_rows)

conn.commit()
conn.close()
print("SUCCESS: 'enterprise_reconciliation.db' created with sample tables!")
