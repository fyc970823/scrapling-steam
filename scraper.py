import asyncio
import re
from urllib.parse import urlencode
from config import BASE_URL, SORTS, USE_STEAM_PRICE_FILTER
from scrapling.fetchers import AsyncFetcher

REQUEST_GAP = 1.5  # 多標籤時，每次請求之間的間隔（秒）


def clean(text):
    return (text or "").replace("\n", " ").strip()


def build_url(term, tag, max_price, sort, specials, free_only):
    params = {"cc": "tw", "l": "tchinese", "category1": "998", "ndl": "1"}
    if term:
        params["term"] = term
    if tag:
        params["tags"] = tag
    if free_only:
        params["maxprice"] = "free"
    elif max_price is not None and USE_STEAM_PRICE_FILTER:
        params["maxprice"] = str(max_price)
    sort_value = SORTS[sort][1]
    if sort_value:
        params["sort_by"] = sort_value
    if specials:
        params["specials"] = "1"
    return f"{BASE_URL}?{urlencode(params)}"


def parse_rows(page):
    games = []
    for row in page.css("a.search_result_row"):
        appid = row.attrib.get("data-ds-appid", "")
        if not appid.isdigit():  # 跳過合輯、套裝
            continue

        price_text = clean(row.css(".discount_final_price::text").get()) or "免費／未定價"
        num = re.search(r"\d[\d,]*(?:\.\d+)?", price_text)
        price_value = int(round(float(num.group().replace(",", "")))) if num else 0

        tip = row.css(".search_review_summary::attr(data-tooltip-html)").get() or ""
        tip = clean(re.sub(r"<br\s*/?>", "，", tip))
        pct = re.search(r"(\d+)%", tip)

        games.append({
            "name": clean(row.css(".title::text").get()),
            "released": clean(row.css(".search_released::text").get()) or "—",
            "price": price_text,
            "price_num": price_value,
            "discount": clean(row.css(".discount_pct::text").get()),
            "review": tip or "尚無評價",
            "pct": int(pct.group(1)) if pct else -1,
            "img": row.css("img::attr(src)").get() or "",
            "link": f"https://store.steampowered.com/app/{appid}/",
        })
    return games


async def fetch_one(term, tag, max_price, sort, specials, free_only):
    url = build_url(term, tag, max_price, sort, specials, free_only)
    print("[steam]", url, flush=True)  # 除錯用：在執行 uvicorn 的終端機可以看到實際網址
    page = await AsyncFetcher.get(url, stealthy_headers=True, timeout=20)
    if page.status != 200:
        raise RuntimeError(f"Steam 回應 {page.status}")
    return parse_rows(page)


def merge_lists(lists):
    """輪流從每個標籤的結果取一款，去掉重複。"""
    seen, merged = set(), []
    longest = max((len(lst) for lst in lists), default=0)
    for i in range(longest):
        for lst in lists:
            if i < len(lst) and lst[i]["link"] not in seen:
                seen.add(lst[i]["link"])
                merged.append(lst[i])
    return merged


def release_key(text):
    m = re.search(r"(\d{4})\D+(\d{1,2})\D+(\d{1,2})", text or "")
    return tuple(int(x) for x in m.groups()) if m else (0, 0, 0)


def sort_games(games, sort):
    if sort == "price_asc":
        return sorted(games, key=lambda g: g["price_num"])
    if sort == "price_desc":
        return sorted(games, key=lambda g: -g["price_num"])
    if sort == "reviews":
        return sorted(games, key=lambda g: -g["pct"])
    if sort == "released":
        return sorted(games, key=lambda g: release_key(g["released"]), reverse=True)
    return games


async def search_steam(term, tags, min_price, max_price, sort, specials, free_only, limit):
    tag_list = tags or [""]
    lists = []
    for i, tag in enumerate(tag_list):
        if i > 0:
            await asyncio.sleep(REQUEST_GAP)
        lists.append(await fetch_one(term, tag, max_price, sort, specials, free_only))

    if len(lists) > 1:
        games = sort_games(merge_lists(lists), sort)
    else:
        games = lists[0]

    raw_count = len(games)  # 價格篩選前，Steam 實際給了幾款
    print("[price]", [(g["name"][:20], g["price_num"]) for g in games[:5]], flush=True)

    # 價格由我們自己檢查（以目前售價、含折扣為準），不完全依賴 Steam 的篩選
    if not free_only:
        if min_price > 0:
            games = [g for g in games if g["price_num"] >= min_price]
        if max_price is not None:
            games = [g for g in games if g["price_num"] <= max_price]

    return games[:limit], raw_count