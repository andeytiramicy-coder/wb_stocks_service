import argparse
import asyncio
import contextlib
import time
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from config import settings
from sync_service import load_state, run_sync_cycle

sync_lock = asyncio.Lock()
templates = Jinja2Templates(directory="templates")


async def safe_sync_cycle() -> dict:
    async with sync_lock:
        return await run_sync_cycle()


async def scheduler_loop() -> None:
    while True:
        started = time.monotonic()
        await safe_sync_cycle()
        elapsed = time.monotonic() - started
        sleep_sec = max(1.0, settings.sync_interval - elapsed)
        await asyncio.sleep(sleep_sec)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(scheduler_loop())
    try:
        yield
    finally:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(title="WB Stocks Sync Service", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    state = load_state()
    return templates.TemplateResponse(request=request, name="index.html", context={"state": state})


@app.get("/api/status")
async def get_status():
    return JSONResponse(load_state())


@app.post("/api/sync-now")
async def sync_now():
    if sync_lock.locked():
        return JSONResponse({"status": "busy", "message": "Синхронизация уже выполняется"}, status_code=409)
    state = await safe_sync_cycle()
    return JSONResponse(state)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Сервис синхронизации остатков Wildberries FBS")
    parser.add_argument("--once", action="store_true", help="Выполнить ровно один проход синхронизации и завершиться")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.once:
        result = asyncio.run(safe_sync_cycle())
        print(f"Проход завершён: status={result['status']}, updated={result['updated']}/{result['total']}, errors={len(result['errors'])}")
    else:
        uvicorn.run("main:app", host=settings.host, port=settings.port, reload=False)
