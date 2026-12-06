import asyncio
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from nepse import AsyncNepse

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
CACHE_SECONDS = 30

app = FastAPI(title="Simple NEPSE Dashboard")

app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_methods=["GET"],allow_headers=["*"],)

nepse = AsyncNepse()
nepse.setTLSVerification(False)

_cache: dict = {"data": None, "at": 0.0}
_lock = asyncio.Lock()


def _build_dashboard(summary, indices, gainers, losers, price_volume):
    nepse_index = next(
        (item for item in indices if item.get("index") == "NEPSE Index"),
        indices[0] if indices else None,
    )

    stocks = []
    for item in price_volume:
        ltp = item.get("lastTradedPrice")
        if not ltp:
            continue
        stocks.append(
            {
                "symbol": item.get("symbol", ""),
                "name": item.get("securityName", ""),
                "ltp": ltp,
                "changePercent": item.get("percentageChange", 0),
                "previousClose": item.get("previousClose", 0),
                "volume": item.get("totalTradeQuantity", 0),
            }
        )
    stocks.sort(key=lambda stock: stock["symbol"])

    return {
        "index": {
            "name": "NEPSE Index",
            "close": nepse_index.get("close", 0) if nepse_index else 0,
            "change": nepse_index.get("change", 0) if nepse_index else 0,
            "changePercent": nepse_index.get("perChange", 0) if nepse_index else 0,
            "high": nepse_index.get("high", 0) if nepse_index else 0,
            "low": nepse_index.get("low", 0) if nepse_index else 0,
        },
        "summary": [
            {"label": row.get("detail", ""), "value": row.get("value", 0)}
            for row in summary
        ],
        "gainers": gainers,
        "losers": losers,
        "stocks": stocks,
        "updatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


async def _fetch_dashboard():
    summary, indices, gainers, losers, price_volume = await asyncio.gather(
        nepse.getSummary(),
        nepse.getNepseIndex(),
        nepse.getTopGainers(),
        nepse.getTopLosers(),
        nepse.getPriceVolume(),
    )
    return _build_dashboard(summary, indices, gainers, losers, price_volume)


@app.get("/api/health")
@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/dashboard")
async def dashboard():
    now = time.monotonic()
    if _cache["data"] is not None and now - _cache["at"] < CACHE_SECONDS:
        return _cache["data"]

    async with _lock:
        if _cache["data"] is not None and time.monotonic() - _cache["at"] < CACHE_SECONDS:
            return _cache["data"]

        try:
            data = await _fetch_dashboard()
        except Exception as exc:
            logger.exception("Failed to fetch NEPSE data")
            if _cache["data"] is not None:
                logger.warning("Serving stale cached data")
                return _cache["data"]
            raise HTTPException(status_code=502, detail="Could not fetch NEPSE data. Try again shortly.") from exc

        _cache["data"] = data
        _cache["at"] = time.monotonic()
        return data


if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
else:
    logger.warning("Frontend directory not found: %s", FRONTEND_DIR)
