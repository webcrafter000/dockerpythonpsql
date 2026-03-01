import time
from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from database import Base, SessionLocal, engine
from models.customer import Customer
from services.ingestion import fetch_all_customers, ingest_customers

app = FastAPI()


def init_db(retries=10, delay_seconds=2):
    last_error = None
    for _ in range(retries):
        try:
            Base.metadata.create_all(bind=engine)
            return
        except OperationalError as exc:
            last_error = exc
            time.sleep(delay_seconds)
    raise last_error


@app.on_event("startup")
def on_startup():
    init_db()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def serialize_customer(customer):
    return {
        "customer_id": customer.customer_id,
        "first_name": customer.first_name,
        "last_name": customer.last_name,
        "email": customer.email,
        "phone": customer.phone,
        "address": customer.address,
        "date_of_birth": customer.date_of_birth.isoformat() if customer.date_of_birth else None,
        "account_balance": float(customer.account_balance) if customer.account_balance is not None else None,
        "created_at": customer.created_at.isoformat() if customer.created_at else None,
    }


@app.post("/api/ingest")
def ingest():
    try:
        customers = fetch_all_customers()
        ingest_customers(customers)
        return {"status": "success", "records_processed": len(customers)}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/api/customers")
def list_customers(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Customer).count()
    offset = (page - 1) * limit
    customers = (
        db.query(Customer)
        .order_by(Customer.customer_id)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return {
        "data": [serialize_customer(c) for c in customers],
        "total": total,
        "page": page,
        "limit": limit,
    }


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    customer = db.query(Customer).filter(Customer.customer_id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return serialize_customer(customer)
