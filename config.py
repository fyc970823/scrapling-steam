BASE_URL = "https://store.steampowered.com/search/"
MAX_TAGS = 5
USE_STEAM_PRICE_FILTER = False

# Steam 標籤 ID -> 顯示名稱（ID 依我的印象整理，請見下方驗證說明）
TAGS = {
    "19": "動作",
    "21": "冒險",
    "122": "角色扮演",
    "9": "策略",
    "599": "模擬",
    "492": "獨立",
    "597": "休閒",
    "701": "運動",
    "699": "競速",
    "1667": "恐怖",
    "1664": "解謎",
    "1695": "開放世界",
    "3859": "多人",
    "1685": "合作",
    "1663": "第一人稱射擊",
    "1662": "生存",
}

# 選項代號 -> (顯示名稱, Steam 的 sort_by 值)
SORTS = {
    "relevance": ("預設（相關度）", ""),
    "released": ("發售日（新到舊）", "Released_DESC"),
    "price_asc": ("價格（低到高）", "Price_ASC"),
    "price_desc": ("價格（高到低）", "Price_DESC"),
    "reviews": ("使用者評價", "Reviews_DESC"),
}