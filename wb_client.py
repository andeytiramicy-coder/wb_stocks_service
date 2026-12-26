import asyncio
import json
from typing import Any
import httpx
from config import settings
from logger_setup import log_http_exchange


def _parse_body(resp: httpx.Response) -> Any:
    if not resp.content:
        return None
    try:
        return resp.json()
    except Exception:
        return resp.text


def _extract_rate_delay(headers: httpx.Headers, names: tuple[str, ...]) -> float | None:
    for h_name in names:
        raw_val = headers.get(h_name)
        if raw_val:
            try:
                parsed_val = float(raw_val)
                if parsed_val > 0:
                    return parsed_val + 0.5
            except ValueError:
                pass
    return None


class WBClient:
    def __init__(self) -> None:
        self._headers = {
            "Authorization": settings.wb_token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._client = httpx.AsyncClient(headers=self._headers, timeout=30.0)

    async def close(self) -> None:
        await self._client.aclose()

    async def _respect_rate_limit(self, resp: httpx.Response) -> None:
        remaining = resp.headers.get("x-ratelimit-remaining")
        if remaining is not None and remaining.strip() == "0":
            delay = _extract_rate_delay(resp.headers, ("x-ratelimit-reset", "x-ratelimit-retry"))
            if delay:
                await asyncio.sleep(delay)

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        json_body: Any = None,
        max_attempts: int = 0,
    ) -> tuple[bool, Any]:
        attempt = 0
        backoff = 1.0
        while True:
            attempt += 1
            try:
                resp = await self._client.request(method, url, json=json_body)
                parsed = _parse_body(resp)
                log_http_exchange(
                    method=method,
                    url=url,
                    req_headers=self._headers,
                    req_body=json_body,
                    status_code=resp.status_code,
                    resp_headers=dict(resp.headers),
                    resp_body=parsed,
                    attempt=attempt,
                )
                if 200 <= resp.status_code < 300:
                    await self._respect_rate_limit(resp)
                    return True, parsed
                if resp.status_code == 429 or resp.status_code >= 500:
                    if max_attempts > 0 and attempt >= max_attempts:
                        return False, f"HTTP {resp.status_code}: превышено число попыток ({max_attempts})"
                    header_delay = _extract_rate_delay(
                        resp.headers, ("x-ratelimit-retry", "retry-after", "x-ratelimit-reset")
                    )
                    delay = header_delay if header_delay is not None else max(backoff, 15.0)
                    print(f"  [429/5xx] Пауза {delay:.1f} сек перед повтором {url}...", flush=True)
                    await asyncio.sleep(delay)
                    backoff = min(backoff * 2, 30.0)
                    continue
                await self._respect_rate_limit(resp)
                err_text = json.dumps(parsed, ensure_ascii=False) if isinstance(parsed, (dict, list)) else str(parsed)
                return False, f"HTTP {resp.status_code}: {err_text}"
            except httpx.RequestError as exc:
                log_http_exchange(
                    method=method,
                    url=url,
                    req_headers=self._headers,
                    req_body=json_body,
                    status_code=None,
                    resp_headers=None,
                    resp_body=None,
                    attempt=attempt,
                    error=str(exc),
                )
                if max_attempts > 0 and attempt >= max_attempts:
                    return False, f"Сетевая ошибка после {max_attempts} попыток: {exc}"
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 30.0)

    async def get_warehouses_map(self) -> dict[str, int]:
        url = f"{settings.marketplace_api_url}/api/v3/warehouses"
        ok, data = await self._request_with_retry("GET", url)
        if not ok or not isinstance(data, list) or not data:
            raise RuntimeError(f"Не удалось получить склады продавца: {data}")
        wh_map: dict[str, int] = {}
        for wh in data:
            wh_id = int(wh["id"])
            wh_name = str(wh.get("name") or f"Склад {wh_id}").strip()
            wh_map[wh_name] = wh_id
            wh_map[wh_name.lower()] = wh_id
        return wh_map

    async def get_warehouse_id(self) -> int:
        if settings.warehouse_id is not None:
            return settings.warehouse_id
        wh_map = await self.get_warehouses_map()
        return next(iter(wh_map.values()))

    async def get_barcode_to_chrt_id_map(self) -> dict[str, int]:
        url = f"{settings.content_api_url}/content/v2/get/cards/list"
        sku_map: dict[str, int] = {}
        cursor: dict[str, Any] = {"limit": 100}
        while True:
            payload = {"settings": {"cursor": cursor, "filter": {"withPhoto": -1}}}
            ok, data = await self._request_with_retry("POST", url, json_body=payload)
            if not ok or not isinstance(data, dict):
                raise RuntimeError(f"Ошибка загрузки карточек: {data}")
            cards = data.get("cards") or []
            for card in cards:
                for size in card.get("sizes") or []:
                    chrt_id = size.get("chrtID") or size.get("chrtId")
                    if chrt_id is None:
                        continue
                    for sku in size.get("skus") or []:
                        if sku:
                            sku_map[str(sku)] = int(chrt_id)
            resp_cursor = data.get("cursor") or {}
            total = int(resp_cursor.get("total", 0))
            if total < 100 or not cards:
                break
            cursor = {
                "limit": 100,
                "updatedAt": resp_cursor.get("updatedAt"),
                "nmID": resp_cursor.get("nmID"),
            }
        return sku_map

    async def get_all_barcodes(self) -> list[str]:
        sku_map = await self.get_barcode_to_chrt_id_map()
        return list(sku_map.keys())

    async def update_single_stock(self, warehouse_id: int, chrt_id: int, amount: int) -> tuple[bool, str | None]:
        return await self.update_stocks_batch(warehouse_id, [(chrt_id, amount)])

    async def update_stocks_batch(
        self, warehouse_id: int, items_chunk: list[tuple[int, int]]
    ) -> tuple[bool, str | None]:
        url = f"{settings.marketplace_api_url}/api/v3/stocks/{warehouse_id}"
        payload = {
            "stocks": [
                {"chrtId": int(chrt_id), "amount": int(amount)}
                for chrt_id, amount in items_chunk
            ]
        }
        ok, data = await self._request_with_retry("PUT", url, json_body=payload)
        return (True, None) if ok else (False, str(data))

    async def get_new_orders(self) -> list[dict[str, Any]]:
        url = f"{settings.marketplace_api_url}/api/v3/orders/new"
        ok, data = await self._request_with_retry("GET", url, max_attempts=3)
        if not ok:
            raise RuntimeError(f"Ошибка получения новых сборочных заданий: {data}")
        if isinstance(data, dict):
            return list(data.get("orders") or [])
        if isinstance(data, list):
            return list(data)
        return []

    async def attach_order_sgtin(self, order_id: int, sgtin: str) -> tuple[bool, str | None]:
        url = f"{settings.marketplace_api_url}/api/v3/orders/{int(order_id)}/meta/sgtin"
        payload = {"sgtins": [sgtin]}
        ok, data = await self._request_with_retry("PUT", url, json_body=payload, max_attempts=3)
        return (True, None) if ok else (False, str(data))
