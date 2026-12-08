import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from config import settings
from csv_parser import parse_stocks_csv
from wb_client import WBClient

STATE_FILE = Path("state.json")
MIN_REQUEST_INTERVAL = 0.2


def load_state() -> dict[str, Any]:
    if not STATE_FILE.exists():
        return {
            "last_run": None,
            "duration_sec": 0.0,
            "status": "never_run",
            "mode": "normal",
            "total": 0,
            "updated": 0,
            "errors": [],
        }
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {
            "last_run": None,
            "duration_sec": 0.0,
            "status": "error",
            "mode": "normal",
            "total": 0,
            "updated": 0,
            "errors": [{"barcode": "", "reason": "Ошибка чтения state.json"}],
        }


def save_state(state: dict[str, Any]) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


async def run_sync_cycle() -> dict[str, Any]:
    started_ts = time.perf_counter()
    started_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    errors: list[dict[str, str]] = []
    updated = 0
    total = 0
    mode = "normal"

    client = WBClient()
    try:
        warehouse_id = await client.get_warehouse_id()
        parsed = parse_stocks_csv(settings.csv_path)
        errors.extend(parsed.errors)

        if parsed.is_empty:
            mode = "zero_all (файл пуст или отсутствует)"
            barcodes = await client.get_all_barcodes()
            items = [(bc, 0) for bc in barcodes]
        else:
            items = sorted(parsed.stocks.items(), key=lambda x: 0 if x[1] == 0 else 1)

        total = len(items)
        min_interval = max(MIN_REQUEST_INTERVAL, settings.request_delay)
        for idx, (barcode, amount) in enumerate(items):
            req_start = time.perf_counter()
            ok, err = await client.update_single_stock(warehouse_id, barcode, amount)
            if ok:
                updated += 1
            else:
                errors.append({"barcode": barcode, "reason": err or "Неизвестная ошибка API"})
            if idx < total - 1:
                elapsed = time.perf_counter() - req_start
                wait_sec = min_interval - elapsed
                if wait_sec > 0:
                    await asyncio.sleep(wait_sec)

        status = "ok" if not errors else "completed_with_errors"
    except Exception as exc:
        status = "failed"
        errors.append({"barcode": "", "reason": f"Критический сбой цикла: {exc}"})
    finally:
        await client.close()

    state = {
        "last_run": started_iso,
        "duration_sec": round(time.perf_counter() - started_ts, 2),
        "status": status,
        "mode": mode,
        "total": total,
        "updated": updated,
        "errors": errors,
    }
    save_state(state)
    return state
