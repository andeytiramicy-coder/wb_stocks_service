import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from config import settings
from csv_parser import parse_stocks_csv
from sgtin_service import process_fbs_markings
from wb_client import WBClient

STATE_FILE = Path("state.json")
REPORTS_DIR = Path("reports")
MIN_REQUEST_INTERVAL = 0.2
BATCH_SIZE = 1000


def load_state() -> dict[str, Any]:
    default = {
        "last_run": None, "duration_sec": 0.0, "status": "never_run",
        "mode": "normal", "total": 0, "updated": 0, "sgtin_attached": 0,
        "warehouses": {}, "errors": [],
    }
    if not STATE_FILE.exists():
        return default
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        for k, v in default.items():
            data.setdefault(k, v)
        return data
    except Exception:
        default["status"] = "error"
        default["errors"] = [{"barcode": "", "reason": "Ошибка чтения state.json"}]
        return default


def save_state(state: dict[str, Any]) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _resolve_warehouse_id(wh_name: str, wh_map: dict[str, int]) -> int | None:
    key = wh_name.strip()
    if key in wh_map:
        return wh_map[key]
    low = key.lower()
    if low in wh_map:
        return wh_map[low]
    for k, v in wh_map.items():
        if low in k.lower() or k.lower() in low:
            return v
    return None


def save_text_report(state: dict[str, Any], zero_ok: list[str], other_ok: list[tuple[str, str, int]]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts_slug = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    wh_lines = [f"  {k}: {v} шт." for k, v in state.get("warehouses", {}).items()] or ["  (нет)"]
    err_lines = [f"  [{e.get('barcode') or '—'}] {e.get('reason')}" for e in state["errors"]] or ["  Ошибок нет!"]
    lines = [
        "=== ОТЧЁТ СИНХРОНИЗАЦИИ ОСТАТКОВ И МАРКИРОВКИ WILDBERRIES ===",
        f"Запуск: {state['last_run']} | Длительность: {state['duration_sec']} сек | Статус: {state['status']}",
        f"Обновлено: {state['updated']}/{state['total']} | Маркировок (КИЗ): {state['sgtin_attached']} | Ошибок: {len(state['errors'])}",
        "", "--- ПО СКЛАДАМ ---", *wh_lines,
        "", f"--- ОБНУЛЕНО ({len(zero_ok)}) ---", *(f"  0 -> {b}" for b in zero_ok[:60]),
        "", f"--- ОБНОВЛЕНО ({len(other_ok)}) ---", *(f"  [{w}] {a} -> {b}" for w, b, a in other_ok[:50]),
        "", f"--- ОШИБКИ ({len(state['errors'])}) ---", *err_lines,
    ]
    report_text = "\n".join(lines) + "\n"
    (REPORTS_DIR / "last_report.txt").write_text(report_text, encoding="utf-8")
    (REPORTS_DIR / f"report_{ts_slug}.txt").write_text(report_text, encoding="utf-8")


async def run_sync_cycle() -> dict[str, Any]:
    started_ts = time.perf_counter()
    started_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    errors: list[dict[str, str]] = []
    zero_ok: list[str] = []
    other_ok: list[tuple[str, str, int]] = []
    wh_stats: dict[str, int] = {}
    updated = total = sgtin_attached = 0
    mode = "multi_warehouse"

    client = WBClient()
    try:
        wh_map = await client.get_warehouses_map()
        barcode_map = await client.get_barcode_to_chrt_id_map()
        parsed = parse_stocks_csv(settings.csv_path)
        errors.extend(parsed.errors)
        min_interval = max(MIN_REQUEST_INTERVAL, settings.request_delay)

        plan: dict[str, tuple[int, list[tuple[str, int, int]]]] = {}
        if parsed.is_empty:
            mode = "zero_all (файл пуст или отсутствует)"
            seen: set[int] = set()
            for wh_name, wh_id in wh_map.items():
                if wh_id not in seen:
                    seen.add(wh_id)
                    plan[wh_name] = (wh_id, [(bc, cid, 0) for bc, cid in barcode_map.items()])
        else:
            for wh_name, stocks in parsed.stocks_by_warehouse.items():
                wh_id = _resolve_warehouse_id(wh_name, wh_map)
                if wh_id is None:
                    errors.append({"barcode": wh_name, "reason": f"Склад '{wh_name}' не найден в WB"})
                    continue
                items: list[tuple[str, int, int]] = []
                for bc, amount in sorted(stocks.items(), key=lambda x: x[1]):
                    cid = barcode_map.get(bc)
                    if cid is None:
                        errors.append({"barcode": bc, "reason": f"Склад '{wh_name}': баркод не найден в карточках"})
                    else:
                        items.append((bc, cid, amount))
                plan[wh_name] = (wh_id, items)

        total = sum(len(v[1]) for v in plan.values())
        print(f"[{started_iso}] Старт синхронизации: {total} поз. по {len(plan)} складам", flush=True)

        for wh_name, (wh_id, items) in plan.items():
            wh_updated = 0
            chunks = [items[i : i + BATCH_SIZE] for i in range(0, len(items), BATCH_SIZE)]
            for chunk in chunks:
                t0 = time.perf_counter()
                ok, err = await client.update_stocks_batch(wh_id, [(cid, amt) for _, cid, amt in chunk])
                if ok:
                    updated += len(chunk)
                    wh_updated += len(chunk)
                    for bc, _, amt in chunk:
                        (zero_ok.append(f"{wh_name}:{bc}") if amt == 0 else other_ok.append((wh_name, bc, amt)))
                else:
                    for bc, _, _ in chunk:
                        errors.append({"barcode": bc, "reason": f"[{wh_name}] {err or 'Ошибка API'}"})
                wait = min_interval - (time.perf_counter() - t0)
                if wait > 0:
                    await asyncio.sleep(wait)
            wh_stats[f"{wh_name} (ID {wh_id})"] = wh_updated
            print(f"  Склад '{wh_name}' (ID {wh_id}): {wh_updated}/{len(items)}", flush=True)

        sgtin_attached = await process_fbs_markings(client, errors, min_interval)
        status = "ok" if not errors else "completed_with_errors"
    except Exception as exc:
        status = "failed"
        errors.append({"barcode": "", "reason": f"Критический сбой: {exc}"})
    finally:
        await client.close()

    state = {
        "last_run": started_iso,
        "duration_sec": round(time.perf_counter() - started_ts, 2),
        "status": status,
        "mode": mode,
        "total": total,
        "updated": updated,
        "sgtin_attached": sgtin_attached,
        "warehouses": wh_stats,
        "errors": errors,
    }
    save_state(state)
    save_text_report(state, zero_ok, other_ok)
    return state
