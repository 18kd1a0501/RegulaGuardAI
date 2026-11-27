import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent

DB_PATH = BASE / "data/sample_bank.db"

DB_PATH.parent.mkdir(
    parents=True,
    exist_ok=True
)

with sqlite3.connect(DB_PATH) as conn:

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS customers (
            customer_id INTEGER PRIMARY KEY,
            customer_name TEXT,
            email TEXT,
            mobile_number TEXT,
            aadhaar_number TEXT,
            pan_number TEXT,
            date_of_birth TEXT,
            address TEXT,
            city TEXT
        );

        CREATE TABLE IF NOT EXISTS bank_accounts (
            account_id INTEGER PRIMARY KEY,
            customer_id INTEGER,
            account_number TEXT,
            account_type TEXT,
            balance REAL,
            branch_code TEXT,
            ifsc_code TEXT
        );

        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id INTEGER PRIMARY KEY,
            account_id INTEGER,
            transaction_amount REAL,
            transaction_date TEXT,
            transaction_type TEXT,
            merchant_name TEXT
        );
    """)

    conn.executemany("""
        INSERT OR IGNORE INTO customers
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            1, "Demo Customer One",
            "customer1@example.com",
            "0000000001",
            "DEMO-AADHAAR-001",
            "DEMO-PAN-001",
            "1995-01-01",
            "Sample Address 1",
            "Chennai"
        ),
        (
            2, "Demo Customer Two",
            "customer2@example.com",
            "0000000002",
            "DEMO-AADHAAR-002",
            "DEMO-PAN-002",
            "1998-05-15",
            "Sample Address 2",
            "Mumbai"
        )
    ])

    conn.executemany("""
        INSERT OR IGNORE INTO bank_accounts
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            101, 1, "DEMO-ACC-001",
            "Savings", 25000,
            "BR001", "DEMO0000001"
        ),
        (
            102, 2, "DEMO-ACC-002",
            "Current", 75000,
            "BR002", "DEMO0000002"
        )
    ])

    conn.executemany("""
        INSERT OR IGNORE INTO transactions
        VALUES (?, ?, ?, ?, ?, ?)
    """, [
        (
            1001, 101, 1500,
            "2026-11-25",
            "Debit", "Demo Store"
        ),
        (
            1002, 102, 5000,
            "2026-11-26",
            "Credit", "Demo Business"
        )
    ])

print("Sample database created successfully")
print(DB_PATH)