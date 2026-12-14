🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

# 📦 WB Stocks & Honest Sign Microservice (`wb_stocks_service`)

![Python](https://shields.io)
![FastAPI](https://shields.io)
![Wildberries API](https://shields.io)
![Honest Sign](https://shields.io)

An asynchronous **Python (FastAPI)** microservice for automated multi-warehouse **Wildberries FBS** inventory synchronization and **Honest Sign (Честный ЗНАК / DataMatrix / SGTIN)** serialization code binding via the official Wildberries API.

---

## ✨ Key Features

* **🔄 Multi-Warehouse FBS Stock Sync (`sync_service.py` + `csv_parser.py`)**
  * Automated parsing of external ERP/CSV inventory feeds with batched stock updates across multiple Wildberries FBS warehouses (`PUT /api/v3/stocks/{warehouseId}`).
* **🏷 Automated Honest Sign / SGTIN Binding (`sgtin_service.py` + `pack_submit.py`)**
  * Continuous polling of new FBS assembly orders, parsing and validation of DataMatrix (`KIZ` / `SGTIN`) codes from `exchange/`, and automated binding prior to shipment.
* **🛡 Resilient Async HTTP Client (`wb_client.py`)**
  * Built-in retry policies, exponential backoff on `429 Too Many Requests` / `5xx` errors, and strict request timeouts via `httpx`.
* **🖥 Web Dashboard & Live Telemetry (`main.py` + `templates/index.html`)**
  * Real-time sync state persistence (`state.json`), rotating file/console logging (`logger_setup.py`), API health diagnostics (`check_api.py`), and manual trigger controls.

---

## 🏗 System Architecture

```mermaid
flowchart LR
    ERP[(ERP / CSV Feed\nexchange/stocks.csv)] --> Parser[csv_parser.py]
    Codes[(Marking Codes\nexchange/*.txt)] --> Sgtin[sgtin_service.py]
    
    Parser --> Sync[sync_service.py\nStock Sync Worker]
    Sync --> Client[wb_client.py\nAsync HTTP + Rate Limit]
    Sgtin --> Client
    
    Client <--> WB((Wildberries API\nStocks & Orders v3))
    
    Main[main.py\nFastAPI + Web UI] --> Sync
    Main --> Sgtin
    Main --> State[(state.json & run.log)]
```

### Project Structure

```text
wb_stocks_service/
├── exchange/               # Input CSV stock feeds & DataMatrix code files
├── templates/
│   └── index.html          # Web monitoring & manual control dashboard
├── check_api.py            # Wildberries API token & connectivity self-test
├── config.py               # Environment & warehouse mapping configuration
├── csv_parser.py           # Stock feed normalization & validation
├── logger_setup.py         # Structured logging configuration
├── main.py                 # FastAPI entrypoint & background task scheduler
├── pack_submit.py          # Batch order assembly & marking submission helper
├── sgtin_service.py        # Honest Sign (SGTIN / DataMatrix) order matcher
├── sync_service.py         # Multi-warehouse FBS inventory sync worker
├── wb_client.py            # Async Wildberries REST API wrapper
├── requirements.txt        # Python dependencies
├── README.md               # English documentation
└── README.ru.md            # Russian documentation
```

---

## ⚡ Quick Start

### 1. Clone & Setup Environment

    git clone https://github.com
    cd wb_stocks_service
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

### 2. Configure `.env`

Create a `.env` file in the project root:

    WB_API_TOKEN=your_wildberries_api_token
    WAREHOUSE_ID=123456
    STOCKS_FEED_URL=https://example.com
    SYNC_INTERVAL_SEC=300
    HOST=127.0.0.1
    PORT=8000

### 3. Verify API & Run

    python check_api.py
    python main.py

Open the monitoring dashboard at **http://127.0.0.1:8000**.

---

## 👤 Author & Contact

* **Developer:** Ivan ([@andeytiramicy-coder](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)

## 📂 Архитектура проекта

```text
wb_stocks_service/
├── exchange/
│   ├── stocks.csv
│   └── коды_маркировки.txt
├── templates/
│   └── index.html
├── ai_session.md
├── check_api.py
├── config.py
├── csv_parser.py
├── logger_setup.py
├── main.py
├── pack_submit.py
├── README.md
├── README.ru.md
├── requirements.txt
├── run.log
├── sgtin_service.py
├── state.json
├── sync_service.py
├── update_gh_meta.py
└── wb_client.py
```
