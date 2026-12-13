# 📦 WB Stocks & Honest Sign Service (`wb_stocks_service`)

![Python](https://shields.io)
![FastAPI](https://shields.io)
![Wildberries API](https://shields.io)
![Asyncio](https://shields.io)

Асинхронный микросервис на **Python (FastAPI)** для автоматической синхронизации товарных остатков по нескольким складам (FBS) и привязки кодов маркировки **Честного знака (КИЗ / SGTIN)** к сборочным заданиям через официальное **Wildberries API**.

---

### ✨ Ключевые возможности

* **🔄 Мультискладская синхронизация остатков (`sync_service.py` + `csv_parser.py`):**
  * Фоновый опрос учётных систем (`essentq.ru` / МойСклад / 1С / CSV-фиды) и пакетное обновление остатков по складам Wildberries с защитой от Rate Limit (`429 Too Many Requests`).
* **🏷 Автоматическая привязка кодов маркировки (`sgtin_service.py` + `wb_client.py`):**
  * Отслеживание новых сборочных заданий FBS, валидация кодов DataMatrix / Честного знака (КИЗ) и отправка привязки через API WB до момента отгрузки.
* **🖥 Веб-панель мониторинга (`main.py` + `templates/index.html`):**
  * Живой контроль состояния синхронизации (`state.json`), логирование операций (`logger_setup.py`) и ручной запуск проверок.

---

### ⚡ Быстрый старт

1. **Клонируйте репозиторий и создайте виртуальное окружение:**
   git clone https://github.com
   cd wb_stocks_service
   python -m venv .venv
   .venv\Scripts\activate

2. **Установите зависимости и настройте `.env`:**
   pip install fastapi uvicorn httpx pydantic-settings python-dotenv jinja2
   cp .env.example .env

3. **Запустите сервис:**
   python main.py
   # Откройте панель управления: http://127.0.0.1:8000

---

### 👤 Автор

* **Разработчик:** Иван ([https://github.com](https://github.com))
* **Telegram для связи:** [@aoriastra](https://t.me)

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
