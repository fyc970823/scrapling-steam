import asyncio
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from config import MAX_TAGS, SORTS, TAGS
from scraper import search_steam

BASE_DIR = Path(__file__).parent
CACHE_TTL = 600          # 同樣條件 10 分鐘內用快取
MIN_INTERVAL = 1.5       # 兩次搜尋之間至少間隔幾秒

app = FastAPI(title="Steam 遊戲搜尋")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

_cache = {}
_lock = asyncio.Lock()
_state = {"last": 0.0}


@app.get("/")
def index():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/options")
def options():
    return {
        "tags": [{"id": k, "name": v} for k, v in TAGS.items()],
        "sorts": [{"id": k, "name": v[0]} for k, v in SORTS.items()],
        "max_tags": MAX_TAGS,
    }


@app.get("/api/search")
async def search(
    q: str = Query("", max_length=60),
    tags: list[str] = Query(default=[]),
    min_price: int = Query(0, ge=0, le=100000),
    max_price: int | None = Query(None, ge=0, le=100000),
    sort: str = "relevance",
    specials: bool = False,
    free_only: bool = False,
    limit: int = Query(30, ge=1, le=50),
):
    if sort not in SORTS:
        raise HTTPException(400, "不支援的排序方式")
    if any(t not in TAGS for t in tags):
        raise HTTPException(400, "不支援的遊戲種類")
    if len(set(tags)) > MAX_TAGS:
        raise HTTPException(400, f"最多只能選 {MAX_TAGS} 種遊戲種類")
    if max_price is not None and min_price > max_price:
        raise HTTPException(400, "最低價格不能大於最高價格")

    q = q.strip()
    tag_list = sorted(set(tags))
    key = (q, tuple(tag_list), min_price, max_price, sort, specials, free_only, limit)
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL:
        return hit[1]

    async with _lock:  # 一次只讓一個搜尋去打 Steam
        wait = MIN_INTERVAL - (time.monotonic() - _state["last"])
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            games, raw_count = await search_steam(
                q, tag_list, min_price, max_price, sort, specials, free_only, limit
            )
        except Exception as exc:
            raise HTTPException(502, f"向 Steam 取得資料失敗：{exc}")
        finally:
            _state["last"] = time.monotonic()

    result = {"count": len(games), "raw_count": raw_count, "games": games}
    if len(_cache) > 200:
        _cache.clear()
    _cache[key] = (time.monotonic(), result)
    return result