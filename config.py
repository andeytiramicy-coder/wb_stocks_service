import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _parse_optional_int(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    return int(value.strip())


@dataclass(frozen=True)
class Settings:
    wb_token: str
    content_api_url: str
    marketplace_api_url: str
    common_api_url: str
    warehouse_id: int | None
    csv_path: str
    sgtin_path: str
    sync_interval: int
    request_delay: float
    host: str
    port: int


def load_settings() -> Settings:
    return Settings(
        wb_token=os.getenv("WB_TOKEN", "").strip(),
        content_api_url=os.getenv("CONTENT_API_URL", "https://essentq.ru").rstrip("/"),
        marketplace_api_url=os.getenv("MARKETPLACE_API_URL", "https://essentq.ru").rstrip("/"),
        common_api_url=os.getenv("COMMON_API_URL", "https://essentq.ru").rstrip("/"),
        warehouse_id=_parse_optional_int(os.getenv("WAREHOUSE_ID")),
        csv_path=os.getenv("CSV_PATH", "./exchange/stocks.csv").strip(),
        sgtin_path=os.getenv("SGTIN_PATH", "./exchange/коды_маркировки.txt").strip(),
        sync_interval=int(os.getenv("SYNC_INTERVAL", "60")),
        request_delay=float(os.getenv("REQUEST_DELAY", "0.25")),
        host=os.getenv("HOST", "0.0.0.0").strip(),
        port=int(os.getenv("PORT", "8000")),
    )


settings = load_settings()
