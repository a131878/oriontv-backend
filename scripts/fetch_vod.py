#!/usr/bin/env python3
"""抓取 sources.json 中配置的所有公开采集接口，生成 GitHub Pages 静态数据 docs/data/list.json"""
import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

UA = (
    "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
)
ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "docs" / "data" / "sources.json"
OUT = ROOT / "docs" / "data" / "list.json"

DEFAULT_SOURCES = [
    {"name": "360资源", "api": "https://360zy.com/api.php/provide/vod", "pages": 30, "enabled": True},
]
MAX_PAGES = 40
MAX_EPISODES = 120
MAX_SOURCE_ITEMS = 320
MAX_ITEMS = 1200
GROUPS = [
    {"id": 1, "name": "电影"},
    {"id": 2, "name": "连续剧"},
    {"id": 3, "name": "综艺"},
    {"id": 4, "name": "动漫"},
]
BAN_GROUP_IDS = {5, 17, 18, 41}
BAN_WORDS = [
    "伦理", "福利", "里番", "门事件", "萝莉", "制服诱惑", "国产传媒",
    "cosplay", "黑丝", "无码", "有码", "swag", "网红主播", "色情",
    "同性", "写真热舞", "理论片", "三级",
]


def http_json(url, retries=3):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": UA, "Accept": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8", "ignore"))
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1.5 * (i + 1))
    print("fetch failed:", url, last, file=sys.stderr)
    return None


def parse_episodes(item):
    raw = str(item.get("vod_play_url") or "")
    if ".m3u8" not in raw:
        return []
    for line in raw.split("$$$"):
        eps = []
        for seg in line.split("#"):
            seg = seg.strip()
            if "$" not in seg:
                continue
            name, url = seg.split("$", 1)
            url = url.strip()
            if ".m3u8" in url and url.startswith("http"):
                eps.append([name.strip()[:20], url])
        if eps:
            return eps[:MAX_EPISODES]
    return []


def bad(text):
    t = (text or "").lower()
    return any(w.lower() in t for w in BAN_WORDS)


def make_item(it, group_id, src_key, src_name):
    name = str(it.get("vod_name") or "").strip()
    if not name or bad(name):
        return None
    type_name = str(it.get("type_name") or "")
    if bad(type_name):
        return None
    eps = parse_episodes(it)
    if not eps:
        return None
    pic = str(it.get("vod_pic") or it.get("vod_pic_thumb") or "")
    if pic:
        pic = pic.replace("https://", "//").replace("http://", "//")
    vid = str(it.get("vod_id") or "")
    if not vid:
        return None
    return {
        "i": src_key + "-" + vid,
        "t": name,
        "p": pic,
        "r": str(it.get("vod_remarks") or ""),
        "y": str(it.get("vod_year") or ""),
        "g": group_id,
        "c": type_name,
        "s": src_name,
        "e": eps,
    }


def fetch_source(src):
    name = str(src.get("name") or "").strip() or "未命名源"
    api = str(src.get("api") or "").strip().rstrip("/")
    try:
        pages = int(src.get("pages") or 10)
    except Exception:  # noqa: BLE001
        pages = 10
    pages = max(1, min(MAX_PAGES, pages))
    key = hashlib.md5(api.encode("utf-8")).hexdigest()[:4]
    items = []
    seen = set()
    err = ""
    if not api.startswith("http"):
        return items, {"name": name, "api": api, "items": 0, "pages": 0, "error": "接口地址无效"}
    for pg in range(1, pages + 1):
        data = http_json(f"{api}?ac=videolist&pg={pg}&limit=20")
        if not data:
            if pg == 1:
                err = "接口请求失败"
            break
        lst = data.get("list") or []
        if not lst:
            break
        for it in lst:
            try:
                gid = int(it.get("type_id_1"))
            except Exception:  # noqa: BLE001
                continue
            if gid in BAN_GROUP_IDS or gid not in (1, 2, 3, 4):
                continue
            item = make_item(it, gid, key, name)
            if not item or item["i"] in seen:
                continue
            seen.add(item["i"])
            items.append(item)
            if len(items) >= MAX_SOURCE_ITEMS:
                break
        if len(items) >= MAX_SOURCE_ITEMS:
            break
        time.sleep(0.15)
    stat = {"name": name, "api": api, "items": len(items), "pages": pages, "error": err}
    return items, stat


def load_sources():
    try:
        data = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
        arr = data.get("sources") if isinstance(data, dict) else data
        if isinstance(arr, list) and arr:
            return arr
    except Exception as e:  # noqa: BLE001
        print("sources.json read failed:", e, file=sys.stderr)
    return DEFAULT_SOURCES


def main():
    sources = [s for s in load_sources() if isinstance(s, dict) and s.get("enabled", True)]
    all_items = []
    seen = set()
    stats = []
    for src in sources:
        items, stat = fetch_source(src)
        stats.append(stat)
        for it in items:
            if it["i"] in seen:
                continue
            seen.add(it["i"])
            all_items.append(it)
            if len(all_items) >= MAX_ITEMS:
                break
        if len(all_items) >= MAX_ITEMS:
            print("reached MAX_ITEMS, stop early", file=sys.stderr)
            break

    if not all_items and OUT.exists():
        # 全部源失败时保留旧数据，避免页面变空
        print("no items fetched, keep old data", file=sys.stderr)
        sys.exit(0)

    payload = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "groups": [{"id": g["id"], "name": g["name"]} for g in GROUPS],
        "stats": stats,
        "items": all_items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print("items:", len(all_items), "size:", OUT.stat().st_size, "bytes")
    for s in stats:
        print(f"  - {s['name']}: {s['items']} items (pages={s['pages']}) {s['error']}")


if __name__ == "__main__":
    main()
