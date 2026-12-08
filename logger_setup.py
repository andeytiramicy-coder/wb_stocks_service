import json
import logging
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any


def _mask_headers(headers: dict[str, Any] | None) -> dict[str, Any]:
    if not headers:
        return {}
    masked: dict[str, Any] = {}
    for k, v in headers.items():
        if k.lower() == "authorization" and isinstance(v, str):
            masked[k] = f"{v[:8]}***" if len(v) > 8 else "***"
        else:
            masked[k] = v
    return masked


def setup_api_logger(log_path: str | Path = "logs/wb_api.log") -> logging.Logger:
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("wb_api_jsonl")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:
        handler = RotatingFileHandler(
            filename=path,
            maxBytes=2 * 1024 * 1024,
            backupCount=2,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    return logger


api_logger = setup_api_logger()


def log_http_exchange(
    method: str,
    url: str,
    req_headers: dict[str, Any] | None,
    req_body: Any,
    status_code: int | None,
    resp_headers: dict[str, Any] | None,
    resp_body: Any,
    attempt: int = 1,
    error: str | None = None,
) -> None:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "attempt": attempt,
        "request": {
            "method": method,
            "url": url,
            "headers": _mask_headers(req_headers),
            "body": req_body,
        },
        "response": {
            "status_code": status_code,
            "headers": dict(resp_headers) if resp_headers else {},
            "body": resp_body,
        },
        "error": error,
    }
    api_logger.info(json.dumps(record, ensure_ascii=False, default=str))
