import os
from datetime import datetime
from decimal import Decimal
import requests
import dlt
from database import DATABASE_URL


FLASK_BASE_URL = os.getenv("FLASK_BASE_URL", "http://mock-server:5000")


def normalize_customer(customer):
    normalized = dict(customer)
    dob = normalized.get("date_of_birth")
    if dob:
        normalized["date_of_birth"] = datetime.strptime(dob, "%Y-%m-%d").date()
    created_at = normalized.get("created_at")
    if created_at:
        normalized["created_at"] = datetime.fromisoformat(created_at)
    balance = normalized.get("account_balance")
    if balance is not None:
        normalized["account_balance"] = Decimal(str(balance))
    return normalized


def fetch_all_customers(limit=50):
    all_customers = []
    page = 1
    while True:
        response = requests.get(
            f"{FLASK_BASE_URL}/api/customers",
            params={"page": page, "limit": limit},
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        data = payload.get("data", [])
        if not data:
            break
        all_customers.extend(data)
        total = payload.get("total")
        if total is not None and len(all_customers) >= total:
            break
        page += 1
    return [normalize_customer(c) for c in all_customers]


def ingest_customers(customers):
    os.environ.setdefault("DESTINATION__POSTGRES__CREDENTIALS", DATABASE_URL)
    pipeline = dlt.pipeline(destination="postgres", dataset_name="public")
    load_info = pipeline.run(
        customers,
        table_name="customers",
        write_disposition="merge",
        primary_key="customer_id",
    )
    return load_info
