# Wildberries Stocks & Inventory Analytics Microservice

![Python](https://img.shields.io/badge/wb_stocks_service-active-2EA043)
![Asyncio](https://img.shields.io/badge/wb_stocks_service-active-2EA043)
![REST API](https://img.shields.io/badge/wb_stocks_service-active-2EA043)
![Wildberries API](https://img.shields.io/badge/wb_stocks_service-active-2EA043)

> **Asynchronous Wildberries Warehouse & Inventory Analytics Microservice built on Python `asyncio`.** Continuously polls WB Marketplace/Statistics APIs across fulfillment warehouses, computes SKU turnover velocity and days-of-supply (`DOS`), dispatches low-stock alerts, and exposes a clean REST API for BI dashboards and ERP integrations.

---

## Key Features

- **Asynchronous Warehouse Polling Engine:** Fetches multi-warehouse stock snapshots (`FBO` / `FBS`), in-transit quantities, and order velocity concurrently via non-blocking HTTP clients with exponential backoff and rate-limit compliance.
- **Inventory Turnover & Days-of-Supply (`DOS`) Analytics:** Calculates rolling 7-day, 14-day, and 30-day average daily sales (`ADS`), stockout runway in days, and recommended replenishment volumes per SKU and warehouse.
- **Proactive Low-Stock & Anomaly Alerting:** Monitors critical SKU thresholds and sudden stock drops, pushing real-time notifications to Telegram chats or webhook endpoints with cooldown deduplication.
- **RESTful Analytics & Reporting Endpoints:** Exposes JSON endpoints for querying current warehouse balances, historical stock deltas, ABC/XYZ turnover classifications, and replenishment forecasts.
- **Idempotent Time-Series Persistence:** Records timestamped inventory snapshots in async relational/SQLite storage, enabling historical trend reconstruction and audit trails without duplicate entries.
- **Resilient Background Scheduler:** Runs periodic sync cycles on configurable intervals alongside the HTTP server, featuring graceful shutdown, structured JSON/console logging, and health-check probes.

---

## Architecture

| Component / Layer | Module Responsibility | Technical Stack & Flow |
| :--- | :--- | :--- |
| **REST API Gateway** | Exposes `/health`, `/stocks`, `/analytics/turnover`, and `/alerts` endpoints with query filtering and pagination. | Python `asyncio`, FastAPI / aiohttp, Pydantic DTOs |
| **Background Sync Scheduler** | Triggers periodic stock & sales ingestion jobs, prevents overlapping runs, and handles graceful cancellation. | `asyncio.Task`, Periodic Loop, State Lock |
| **Wildberries API Client** | Authenticates via WB API tokens, handles pagination/cursors, and retries HTTP `429`/`5xx` responses with jitter. | `aiohttp` / `httpx.AsyncClient`, Token Bucket |
| **Turnover & Forecast Engine** | Aggregates historical sales vs. available balances to compute `ADS`, turnover ratio, and `Days of Supply`. | Pure Python Analytics, Rolling Window Math |
| **Alert & Notification Dispatcher** | Evaluates SKU balances against warning/critical thresholds and dispatches deduplicated alerts to Telegram/Webhooks. | Async HTTP Notifier, Alert State Cache |
| **Async Persistence Repository** | Stores warehouse snapshots, SKU metadata, and alert history with indexed lookups by `nmId`, `barcode`, and `warehouseName`. | Async SQLite / PostgreSQL, Idempotent Upserts |
| **Configuration & Telemetry** | Loads `.env` secrets, validates numeric thresholds, and emits structured operational logs. | `pydantic-settings` / `dotenv`, Structured Logger |

---

## Configuration (`.env`)

Create a `.env` file in the project root (`C:\Projects\wb_stocks_service\.env`) based on the parameters below:

```ini
# Wildberries API Credentials
WB_API_TOKEN=your_wildberries_statistics_or_marketplace_token
WB_API_BASE_URL=https://wildberries.ru

# HTTP Server & Database
APP_HOST=0.0.0.0
APP_PORT=8080
DATABASE_URL=sqlite+aiosqlite:///./wb_stocks.db

# Polling & Analytics Windows
POLL_INTERVAL_SECONDS=900
TURNOVER_WINDOW_DAYS=14
LOW_STOCK_DAYS_THRESHOLD=7
CRITICAL_STOCK_DAYS_THRESHOLD=3

# Alerting (Telegram / Webhook)
TELEGRAM_BOT_TOKEN=123456:ABC-DEF_your_bot_token
TELEGRAM_CHAT_ID=-1001234567890
ALERT_COOLDOWN_MINUTES=360
```

---

## Quick Start

### 1. Environment & Dependencies

```bash
cd C:\Projects\wb_stocks_service
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Launch the Microservice

```bash
# Start REST API + asynchronous Wildberries stock poller
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

### 3. Representative API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service liveness check, last sync timestamp, and poller status. |
| `GET` | `/api/v1/stocks` | Current stock levels grouped by `nmId` (article), size, and warehouse. |
| `GET` | `/api/v1/analytics/turnover` | Calculated `ADS`, turnover rate, `Days of Supply`, and reorder recommendations. |
| `GET` | `/api/v1/alerts/low-stock` | Active SKUs falling below `LOW_STOCK_DAYS_THRESHOLD` or `CRITICAL_STOCK_DAYS_THRESHOLD`. |
| `POST` | `/api/v1/sync/trigger` | Manually triggers an immediate out-of-schedule Wildberries stock synchronization. |

---

## Project Structure

```text
wb_stocks_service/
├── .backups/
│   ├── ai_advisor.py.125939.bak
│   ├── ai_advisor.py.130000.bak
│   ├── app.py.130017.bak
│   ├── config.py.192847.bak
│   ├── csv_parser.py.192811.bak
│   ├── index.html.130033.bak
│   ├── index.html.193110.bak
│   ├── mini.js.130054.bak
│   ├── README.md.111906.bak
│   ├── README.md.162948.bak
│   ├── README.md.191928.bak
│   ├── README.md.193123.bak
│   ├── README.md.205416.bak
│   ├── README.md.210539.bak
│   ├── scraper.py.130112.bak
│   ├── scraper.py.130151.bak
│   ├── scraper.py.130209.bak
│   ├── scraper.py.130227.bak
│   ├── sync_service.py.154627.bak
│   ├── sync_service.py.155509.bak
│   ├── sync_service.py.160159.bak
│   ├── sync_service.py.161129.bak
│   ├── sync_service.py.165612.bak
│   ├── sync_service.py.193028.bak
│   ├── wb_client.py.160621.bak
│   ├── wb_client.py.160929.bak
│   ├── wb_client.py.165527.bak
│   ├── wb_client.py.192828.bak
│   └── wb_client.py.195432.bak
├── exchange/
│   ├── stocks.csv
│   └── коды_маркировки.txt
├── reports/
│   ├── last_report.txt
│   ├── report_2026-12-08_17-08-55.txt
│   ├── report_2026-12-08_19-22-08.txt
│   ├── report_2026-12-08_19-31-45.txt
│   ├── report_2026-12-08_19-33-21.txt
│   ├── report_2026-12-08_19-35-08.txt
│   ├── report_2026-12-08_19-35-21.txt
│   ├── report_2026-12-08_19-37-22.txt
│   ├── report_2026-12-08_19-37-39.txt
│   ├── report_2026-12-08_19-39-35.txt
│   ├── report_2026-12-08_19-39-47.txt
│   ├── report_2026-12-08_19-43-22.txt
│   ├── report_2026-12-08_19-44-34.txt
│   ├── report_2026-12-08_19-44-49.txt
│   ├── report_2026-12-08_19-45-48.txt
│   ├── report_2026-12-08_19-46-48.txt
│   ├── report_2026-12-08_19-48-49.txt
│   ├── report_2026-12-08_19-49-26.txt
│   ├── report_2026-12-08_19-50-26.txt
│   ├── report_2026-12-08_19-51-05.txt
│   ├── report_2026-12-08_19-52-05.txt
│   ├── report_2026-12-08_19-52-30.txt
│   ├── report_2026-12-08_19-56-17.txt
│   ├── report_2026-12-08_19-57-35.txt
│   ├── report_2026-12-08_19-58-55.txt
│   ├── report_2026-12-08_20-00-11.txt
│   ├── report_2026-12-08_20-01-30.txt
│   ├── report_2026-12-08_20-02-48.txt
│   ├── report_2026-12-08_20-04-07.txt
│   ├── report_2026-12-08_20-05-26.txt
│   ├── report_2026-12-08_20-07-43.txt
│   ├── report_2026-12-11_16-19-08.txt
│   ├── report_2026-12-11_16-20-07.txt
│   └── report_2026-12-11_16-21-07.txt
├── templates/
│   └── index.html
├── .env
├── .env.example
├── .gitignore
├── .watcher_req_mtime
├── ai_session.md
├── check_api.py
├── config.py
├── csv_parser.py
├── logger_setup.py
├── main.py
├── pack_submit.py
├── PROJECT_CONTEXT.txt
├── README.md
├── README.ru.md
├── requirements.txt
├── run.log
├── sgtin_service.py
├── state.json
├── sync_service.py
├── tasks.txt
├── update_gh_meta.py
├── wb_client.py
└── wb_stocks_service_submit.zip
```

---

## Operational Notes

- **WB API Rate Limits:** Wildberries Statistics endpoints enforce strict per-minute quotas (`429 Too Many Requests`). Keep `POLL_INTERVAL_SECONDS` at `>= 300` seconds in production and rely on built-in exponential backoff.
- **Zero-Sales Edge Cases:** SKUs with zero sales over `TURNOVER_WINDOW_DAYS` report `days_of_supply = null` (or `inf`) rather than raising division-by-zero errors, and are flagged separately as slow-moving inventory.
