🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

# 📦 WB Stocks & Honest Sign Microservice (`wb_stocks_service`)

![Python](https://shields.io)
![FastAPI](https://shields.io)
![Wildberries API](https://shields.io)
![Asyncio](https://shields.io)

An asynchronous **Python (FastAPI)** microservice for automated multi-warehouse FBS inventory synchronization and DataMatrix / Honest Sign (`SGTIN` / `KIZ`) serialization code binding via the official **Wildberries API**.

---

### ✨ Key Features

* **🔄 Multi-Warehouse Inventory Sync (`sync_service.py` + `csv_parser.py`):**
  * Background polling of ERP/inventory feeds (`essentq.ru` / MoySklad / 1C / CSV) with batched stock updates across Wildberries FBS warehouses and built-in rate-limit handling (`429 Too Many Requests`).
* **🏷 Automated Serialization Code Binding (`sgtin_service.py` + `wb_client.py`):**
  * Continuous tracking of new FBS assembly orders, validation of DataMatrix / Honest Sign codes, and automated API attachment prior to shipment.
* **🖥 Web Monitoring Dashboard (`main.py` + `templates/index.html`):**
  * Live sync telemetry (`state.json`), structured logging (`logger_setup.py`), and manual trigger controls.

---

### ⚡ Quick Start

1. **Clone the repository and create a virtual environment:**
   git clone https://github.com
   cd wb_stocks_service
   python -m venv .venv
   .venv\Scripts\activate

2. **Install dependencies and configure `.env`:**
   pip install fastapi uvicorn httpx pydantic-settings python-dotenv jinja2
   cp .env.example .env

3. **Start the microservice:**
   python main.py
   # Open monitoring UI: http://127.0.0.1:8000

---

### 👤 Author

* **Developer:** Ivan ([https://github.com](https://github.com))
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
├── requirements.txt
├── run.log
├── sgtin_service.py
├── state.json
├── sync_service.py
└── wb_client.py
```
