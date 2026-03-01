# Data Pipeline

## Run
```bash
docker compose up -d --build
```

## Test
```bash
curl "http://localhost:5000/api/customers?page=1&limit=5"
curl -X POST "http://localhost:8000/api/ingest"
curl "http://localhost:8000/api/customers?page=1&limit=5"
```

## Endpoints
- Flask: /api/health, /api/customers, /api/customers/{id}
- FastAPI: /api/ingest, /api/customers, /api/customers/{id}
