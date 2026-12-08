import asyncio
import json
from pathlib import Path
from config import settings
from wb_client import WBClient

USED_SGTINS_FILE = Path("used_sgtins.json")


def load_used_sgtins() -> set[str]:
    if not USED_SGTINS_FILE.exists():
        return set()
    try:
        raw = json.loads(USED_SGTINS_FILE.read_text(encoding="utf-8"))
        return set(raw) if isinstance(raw, list) else set()
    except Exception:
        return set()


def save_used_sgtins(used: set[str]) -> None:
    USED_SGTINS_FILE.write_text(json.dumps(sorted(used), ensure_ascii=False, indent=2), encoding="utf-8")


def extract_barcode_from_sgtin(code: str) -> str | None:
    clean = code.strip()
    if clean.startswith("01") and len(clean) >= 16 and clean[2:16].isdigit():
        gtin14 = clean[2:16]
        return gtin14[1:] if gtin14.startswith("0") else gtin14
    return None


def load_available_sgtins(filepath: str | Path, used: set[str]) -> dict[str, list[str]]:
    path = Path(filepath)
    if not path.exists() or not path.is_file():
        return {}
    by_bc: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        code = line.strip()
        if not code or code in used:
            continue
        bc = extract_barcode_from_sgtin(code)
        if bc:
            by_bc.setdefault(bc, []).append(code)
    return by_bc


async def process_fbs_markings(
    client: WBClient, errors: list[dict[str, str]], min_interval: float
) -> int:
    used = load_used_sgtins()
    available = load_available_sgtins(settings.sgtin_path, used)
    if not available:
        return 0

    try:
        orders = await client.get_new_orders()
    except Exception as exc:
        errors.append({"barcode": "FBS_ORDERS", "reason": f"Не удалось получить заказы для маркировки: {exc}"})
        return 0

    attached = 0
    for order in orders:
        order_id = order.get("id")
        if order_id is None:
            continue
        skus = [str(s).strip() for s in (order.get("skus") or []) if s]
        matched_bc = next((bc for bc in skus if available.get(bc)), None)
        if not matched_bc:
            continue
        code = available[matched_bc][0]
        ok, err = await client.attach_order_sgtin(int(order_id), code)
        if ok:
            available[matched_bc].pop(0)
            used.add(code)
            attached += 1
            print(f"  [КИЗ] Задание {order_id} ({matched_bc}) <- код маркировки привязан", flush=True)
        else:
            errors.append({"barcode": matched_bc, "reason": f"Задание {order_id}: ошибка привязки КИЗ ({err})"})
        await asyncio.sleep(min_interval)

    if attached > 0:
        save_used_sgtins(used)
    return attached
