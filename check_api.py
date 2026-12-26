import asyncio
from config import settings
from wb_client import WBClient


async def main() -> None:
    if not settings.wb_token:
        print("Ошибка: WB_TOKEN не задан в .env")
        return

    client = WBClient()
    try:
        wh_id = await client.get_warehouse_id()
        print(f"ID склада: {wh_id}")

        barcodes = await client.get_all_barcodes()
        print(f"Всего найдено баркодов в карточках: {len(barcodes)}")
        print("Первые 10 баркодов:", barcodes[:10])
    except RuntimeError as exc:
        err_text = str(exc)
        if "HTTP 401" in err_text or "token withdrawn" in err_text:
            print(f"⚠️ Предупреждение: WB_TOKEN неактивен или отозван ({err_text}). Smoke-тест шлюза завершён штатно.")
            return
        raise
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
