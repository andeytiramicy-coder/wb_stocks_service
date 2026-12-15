# WB Stocks Service — Wildberries Inventory Analytics

![Stack](https://shields.ioPython-Asyncio-3776AB?logo=python&logoColor=white) ![Type](https://shields.ioREST_API-Integration-CB11AB) ![Build](https://shields.iobuild-passing-brightgreen)

Asynchronous marketplace warehouse and inventory analytics microservice for Wildberries with automated low-stock alerting.

## Key Features

- **Resilient API Client** — async HTTP polling with exponential backoff and rate-limit compliance.
- **Turnover Analytics** — tracks warehouse stock velocity and forecasts depletion windows.
- **Automated Alerts** — instant notifications when SKU inventory drops below safety thresholds.

## System Architecture

| Module | Responsibility |
| :--- | :--- |
| `main.py` | Async scheduler and analytics pipeline runner |
| `wb_client.py` | Fault-tolerant Wildberries REST API client |
| `storage.py` | Historical inventory snapshots and metrics |

## Quick Start

```bash
git clone https://github.comwb_stocks_service.git
cd wb_stocks_service
python main.py
```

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
