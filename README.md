# Entrupy Engineering Intern Assignment: Price Monitor

A full-stack Product Price Monitoring System built with FastAPI, SQLite, and a modern Vanilla JS/CSS frontend.

## Installation & Setup

1. **Clone & Environment**
   Ensure you have Python 3.9 installed. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the Application**
   ```bash
   uvicorn app.main:app --reload
   ```

4. **Access UI**
   Open your browser to: [http://localhost:8000/](http://localhost:8000/)

5. **Run Tests**
   ```bash
   pytest test_main.py -v
   ```

## API Documentation
All endpoints require the Header: `X-API-Key: super-secret-key`

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/refresh` | Trigger async background data refresh from sample JSONs. |
| GET | `/api/v1/products` | List/Filter products. Query params: `source`, `min_price`, `limit`, etc. |
| GET | `/api/v1/products/{id}`| Single product details & price history array. |
| GET | `/api/v1/analytics` | Aggregate stats dashboard API. |

## Design Decisions

### How does your price history scale?
**Current (SQLite)**: We use the `price_histories` table with indexing on `(product_id, recorded_at)` and rely on SQLAlchemy bulk operations. 
**If millions of rows**: SQLite's concurrency model (file locks) breaks down with high concurrent writes. We would migrate to **PostgreSQL**. Instead of one massive table, we would use **Table Partitioning** by date/month for `price_histories`. We would also consider TimescaleDB to handle massive time-series operations efficiently rather than basic B-Tree index scans.

### How did you implement notification of price changes?
Instead of blocking our async ingestion loop by waiting for webhook HTTP calls, we use the **Transactional Outbox Pattern**:
1. When a price diff is observed, the system creates an `EventOutbox` record inside the same SQLite transaction.
2. A separate `asyncio.create_task` loop (`notifier.py`) continually polls the outbox for "pending" events.
3. It simulates HTTP calls to webhooks and includes a robust **exponential backoff** retry strategy (retries 5 times dynamically spaced out), ensuring that target system outages don't result in lost notifications.

### How would you extend this system to 100+ data sources?
The collector currently simulates network requests by reading local JSON files.
For 100+ sources:
1. **Collector Microservices**: Move the fetching logic to distributed Celery workers or Kafka consumers. Each worker specializes in a unique source scraper (using Playwright or specialized APIs).
2. **Schema Registry**: Enforce a strict intermediate JSON contract rather than doing the transformation in the single DB process.
3. **Queueing System**: Push the raw JSONs into an SQS or RabbitMQ queue.
4. **Rate Limiting**: We'd need to stagger crawling frequencies dynamically via our database.

### Known limitations
- Webhooks are currently simulated; there is no dynamic generic webhook endpoints register via an API.
- We rely on `asyncio.sleep` to mimic real-world async backoff due to local file IO being near-instantaneous.
- The default SQLite configuration can suffer under intense concurrent reads/writes without WAL enabled, though `aiosqlite` threads it carefully.

## Code Originality
Development was split into logical incremental commits ranging from DB setup, scraping mocks, UI, and backend APIs.
