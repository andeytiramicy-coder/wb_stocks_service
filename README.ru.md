🇬🇧 [English version](README.md) | 🇷🇺 **Русская версия**

# 📦 Микросервис остатков и Честного ЗНАКа для Wildberries (`wb_stocks_service`)

![Python](https://shields.io)
![FastAPI](https://shields.io)
![Wildberries API](https://shields.io)
![Честный ЗНАК](https://shields.io)

Асинхронный микросервис на **Python (FastAPI)** для автоматической синхронизации товарных остатков по складам **Wildberries FBS** и привязки кодов маркировки **Честный ЗНАК (DataMatrix / КИЗ / SGTIN)** к сборочным заданиям через официальное API Wildberries.

---

## ✨ Основные возможности

* **🔄 Мультискладская синхронизация остатков (`sync_service.py` + `csv_parser.py`)**
  * Фоновый опрос и парсинг ERP/CSV-выгрузок (`essentq.ru` / МойСклад / 1С / локальные файлы) с пакетной отправкой остатков по складам FBS (`PUT /api/v3/stocks/{warehouseId}`).
* **🏷 Автоматическая привязка кодов маркировки (`sgtin_service.py` + `pack_submit.py`)**
  * Мониторинг новых сборочных заданий FBS, валидация кодов DataMatrix (`КИЗ` / `SGTIN`) из каталога `exchange/` и автоматическая передача кодов в WB до отгрузки.
* **🛡 Отказоустойчивый асинхронный клиент (`wb_client.py`)**
  * Встроенные повторы запросов, экспоненциальная задержка при лимитах `429 Too Many Requests` / сбоях `5xx` и контроль таймаутов через `httpx`.
* **🖥 Веб-панель мониторинга (`main.py` + `templates/index.html`)**
  * Отображение актуального статуса синхронизации (`state.json`), ротация логов (`logger_setup.py`), диагностика токена (`check_api.py`) и ручной запуск задач из браузера.

---

## 🏗 Архитектура системы

```mermaid
flowchart LR
    ERP[(Выгрузка ERP / CSV\nexchange/stocks.csv)] --> Parser[csv_parser.py]
    Codes[(Коды маркировки\nexchange/*.txt)] --> Sgtin[sgtin_service.py]
    
    Parser --> Sync[sync_service.py\nВоркер остатков]
    Sync --> Client[wb_client.py\nAsync HTTP + Rate Limit]
    Sgtin --> Client
    
    Client <--> WB((Wildberries API\nStocks & Orders v3))
    
    Main[main.py\nFastAPI + Web UI] --> Sync
    Main --> Sgtin
    Main --> State[(state.json и run.log)]
```

### Структура проекта

```text
wb_stocks_service/
├── exchange/               # Входящие CSV-остатки и файлы с кодами DataMatrix
├── templates/
│   └── index.html          # Веб-интерфейс мониторинга и ручного управления
├── check_api.py            # Проверка валидности токена и доступа к WB API
├── config.py               # Конфигурация окружения и привязка складов
├── csv_parser.py           # Нормализация и валидация CSV-фидов
├── logger_setup.py         # Настройка структурированного логирования
├── main.py                 # Точка входа FastAPI и планировщик фоновых воркеров
├── pack_submit.py          # Пакетная сборка заказов и отправка маркировки
├── sgtin_service.py        # Сопоставление кодов Честный ЗНАК со сборочными заданиями
├── sync_service.py         # Воркер синхронизации остатков по складам FBS
├── wb_client.py            # Асинхронная обёртка над Wildberries REST API
├── requirements.txt        # Зависимости Python
├── README.md               # Документация на английском языке
└── README.ru.md            # Документация на русском языке
```

---

## ⚡ Быстрый запуск

### 1. Клонирование и установка зависимостей

    git clone https://github.com
    cd wb_stocks_service
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

### 2. Настройка `.env`

Создайте файл `.env` в корне проекта:

    WB_API_TOKEN=ваш_токен_wildberries_api
    WAREHOUSE_ID=123456
    STOCKS_FEED_URL=https://example.com
    SYNC_INTERVAL_SEC=300
    HOST=127.0.0.1
    PORT=8000

### 3. Проверка API и запуск сервиса

    python check_api.py
    python main.py

Веб-панель мониторинга будет доступна по адресу **http://127.0.0.1:8000**.

---

## 👤 Автор и контакты

* **Разработчик:** Иван ([@andeytiramicy-coder](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)
