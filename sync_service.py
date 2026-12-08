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
REPORTS_DIR = Path("reports")
MIN_REQUEST_INTERVAL = 0.2
BATCH_SIZE = 1000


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


def save_text_report(state: dict[str, Any], zero_ok: list[str], other_ok: list[tuple[str, int]]) -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    ts_slug = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    lines = [
        "=== ОТЧЁТ СИНХРОНИЗАЦИИ ОСТАТКОВ WILDBERRIES ===",
        f"Дата и время запуска: {state['last_run']}",
        f"Длительность: {state['duration_sec']} сек",
        f"Статус: {state['status']} | Режим: {state['mode']}",
        f"Всего к отправке: {state['total']} | Успешно обновлено: {state['updated']} | Ошибок: {len(state['errors'])}",
        "",
        f"--- ОБНУЛЁННЫЕ ТОВАРЫ (остаток = 0), всего: {len(zero_ok)} ---",
    ]
    if zero_ok:
        lines.extend(f"  0 шт. -> {bc}" for bc in zero_ok)
    else:
        lines.append("  (нет)")

    lines.append("")
    lines.append(f"--- ОСТАЛЬНЫЕ ТОВАРЫ (успешно), всего: {len(other_ok)} ---")
    if other_ok:
        lines.extend(f"  {amt} шт. -> {bc}" for bc, amt in other_ok[:50])
        if len(other_ok) > 50:
            lines.append(f"  ... и ещё {len(other_ok) - 50} позиций")
    else:
        lines.append("  (нет)")

    lines.append("")
    lines.append(f"--- ОШИБКИ И ПРОПУЩЕННЫЕ СТРОКИ ({len(state['errors'])}) ---")
    if state["errors"]:
        lines.extend(f"  [{e.get('barcode') or '—'}] {e.get('reason')}" for e in state["errors"])
    else:
        lines.append("  Ошибок нет, всё в порядке!")

    report_text = "\n".join(lines) + "\n"
    (REPORTS_DIR / "last_report.txt").write_text(report_text, encoding="utf-8")
    (REPORTS_DIR / f"report_{ts_slug}.txt").write_text(report_text, encoding="utf-8")


async def run_sync_cycle() -> dict[str, Any]:
    started_ts = time.perf_counter()
    started_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    errors: list[dict[str, str]] = []
    zero_ok: list[str] = []
    other_ok: list[tuple[str, int]] = []
    updated = 0
    total = 0
    mode = "normal"

    client = WBClient()
    try:
        warehouse_id = await client.get_warehouse_id()
        barcode_map = await client.get_barcode_to_chrt_id_map()
        parsed = parse_stocks_csv(settings.csv_path)
        errors.extend(parsed.errors)

        items: list[tuple[str, int, int]] = []
        if parsed.is_empty:
            mode = "zero_all (файл пуст или отсутствует)"
            items = [(bc, chrt_id, 0) for bc, chrt_id in barcode_map.items()]
        else:
            sorted_stocks = sorted(parsed.stocks.items(), key=lambda x: x[1])
            for bc, amount in sorted_stocks:
                chrt_id = barcode_map.get(bc)
                if chrt_id is None:
                    errors.append({"barcode": bc, "reason": "Баркод не найден в карточках WB"})
                else:
                    items.append((bc, chrt_id, amount))

        total = len(items)
        chunks = [items[i : i + BATCH_SIZE] for i in range(0, total, BATCH_SIZE)]
        print(
            f"[{started_iso}] Старт синхронизации: {total} товаров в {len(chunks)} батчах по {BATCH_SIZE} (склад {warehouse_id})",
            flush=True,
        )
        min_interval = max(MIN_REQUEST_INTERVAL, settings.request_delay)
        for batch_idx, chunk in enumerate(chunks):
            req_start = time.perf_counter()
            payload_chunk = [(chrt_id, amount) for _, chrt_id, amount in chunk]
            ok, err = await client.update_stocks_batch(warehouse_id, payload_chunk)
            if ok:
                updated += len(chunk)
                for barcode, _, amount in chunk:
                    if amount == 0:
                        zero_ok.append(barcode)
                    else:
                        other_ok.append((barcode, amount))
            else:
                reason = err or "Неизвестная ошибка API при отправке батча"
                for barcode, _, _ in chunk:
                    errors.append({"barcode": barcode, "reason": reason})
                print(f"  [!] Ошибка батча {batch_idx + 1}/{len(chunks)}: {reason}", flush=True)

            done_cnt = min((batch_idx + 1) * BATCH_SIZE, total)
            print(f"  Прогресс: {done_cnt}/{total} (успешно: {updated})", flush=True)

            if batch_idx < len(chunks) - 1:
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
    save_text_report(state, zero_ok, other_ok)
    return state
