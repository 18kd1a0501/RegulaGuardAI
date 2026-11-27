import re
import sqlite3
import pandas as pd

from pathlib import Path


RULES = [
    (
        r"aadhaar|aadhar|passport|pan_number|^pan$",
        "Government Identity",
        "High",
        "Encrypt, mask and restrict access"
    ),
    (
        r"account_number|card_number|cvv|iban",
        "Financial Identifier",
        "High",
        "Encryption and strict access controls"
    ),
    (
        r"password|secret|api_key|token",
        "Authentication Secret",
        "High",
        "Use secure credential storage"
    ),
    (
        r"diagnosis|medical|health|biometric",
        "Health or Biometric Data",
        "High",
        "Restrict access and review necessity"
    ),
    (
        r"balance|transaction_amount|salary|income",
        "Financial Information",
        "High",
        "Restrict access and encrypt data"
    ),
    (
        r"email|mobile|phone|telephone",
        "Contact Information",
        "Medium",
        "Mask values and restrict access"
    ),
    (
        r"customer_name|employee_name|full_name|first_name|last_name|^name$",
        "Personal Identity",
        "Medium",
        "Review purpose and access permissions"
    ),
    (
        r"date_of_birth|birth_date|^dob$|^age$",
        "Demographic Information",
        "Medium",
        "Review collection and retention"
    ),
    (
        r"address|^city$|postal_code|pin_code|location",
        "Location Information",
        "Medium",
        "Review necessity and retention"
    ),
    (
        r"customer_id|employee_id|user_id|account_id|transaction_id",
        "Linkable Identifier",
        "Medium",
        "Apply pseudonymization where appropriate"
    )
]


VALUE_PATTERNS = [
    (
        r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$",
        "Contact Information",
        "Medium",
        "Mask email addresses"
    ),
    (
        r"^[A-Z]{5}[0-9]{4}[A-Z]$",
        "Potential PAN Identifier",
        "High",
        "Verify classification and encrypt"
    ),
    (
        r"^(?:\+91[- ]?)?[6-9][0-9]{9}$",
        "Potential Mobile Number",
        "Medium",
        "Verify classification and mask values"
    )
]


def classify_column(column, values):

    name = re.sub(
        r"[^a-z0-9]+",
        "_",
        str(column).lower()
    )

    for pattern, category, risk, action in RULES:

        if re.search(pattern, name):

            return {
                "classification": category,
                "risk": risk,
                "personal_data": True,
                "detection_method": "Column name",
                "recommendation": action
            }

    samples = [
        str(v).strip()
        for v in values
        if pd.notna(v)
    ][:20]

    for pattern, category, risk, action in VALUE_PATTERNS:

        matches = sum(
            bool(re.fullmatch(pattern, v))
            for v in samples
        )

        if (
            len(samples) >= 2
            and matches / len(samples) >= 0.8
        ):

            return {
                "classification": category,
                "risk": risk,
                "personal_data": True,
                "detection_method": "Value pattern",
                "recommendation": action
            }

    return {
        "classification": "Not identified",
        "risk": "Low",
        "personal_data": False,
        "detection_method": "No matching rule",
        "recommendation": "Review business context"
    }


def scan_dataframe(df, table_name):

    findings = []

    for column in df.columns:

        result = classify_column(
            column,
            df[column].tolist()
        )

        result.update({
            "table": table_name,
            "column": str(column),
            "data_type": str(df[column].dtype),
            "samples_checked": len(df)
        })

        findings.append(result)

    return findings


def scan_sqlite(database_path):

    findings = []

    uri = (
        Path(database_path).resolve().as_uri()
        + "?mode=ro"
    )

    conn = sqlite3.connect(uri, uri=True)

    try:

        conn.execute("PRAGMA query_only = ON")

        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        for (table_name,) in tables:

            safe_name = table_name.replace(
                '"', '""'
            )

            df = pd.read_sql_query(
                f'SELECT * FROM "{safe_name}" LIMIT 20',
                conn
            )

            findings.extend(
                scan_dataframe(df, table_name)
            )

    finally:

        conn.close()

    return findings