#!/usr/bin/env python3
"""抓取 360 资源公开采集接口，生成 GitHub Pages 静态数据 docs/data/list.json"""
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://360zy.com/api.php/provide/vod"
UA = (
    "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
)
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "data" / "list.json"

GROUPS = [
    {"id": 1, "name": "电影"},
    {"id": 2, "name": "连续剧"},
    {"id": 3, "name": "综艺"},
    {"id": 4, "name": "动漫"},
]
LATEST_PAGES = 30
MAX_EPISODES = 120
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


def make_item(it, group_id):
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
    return {
        "i": str(it.get("vod_id") or ""),
        "t": name,
        "p": pic,
        "r": str(it.get("vod_remarks") or ""),
        "y": str(it.get("vod_year") or ""),
        "g": group_id,
        "c": type_name,
        "e": eps,
    }


def fetch_latest():
    items = []
    for pg in range(1, LATEST_PAGES + 1):
        data = http_json(f"{API}?ac=videolist&pg={pg}&limit=20")
        if not data:
            break
        for it in data.get("list") or []:
            try:
                gid = int(it.get("type_id_1"))
            except Exception:  # noqa: BLE001
                continue
            if gid in BAN_GROUP_IDS or gid not in (1, 2, 3, 4):
                continue
            item = make_item(it, gid)
            if item:
                items.append(item)
    return items


def main():
    seen = {}
    for it in fetch_latest():
        if it["i"] not in seen:
            seen[it["i"]] = it

    items = sorted(seen.values(), key=lambda x: x["i"], reverse=True)
    payload = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "360资源",
        "groups": [{"id": g["id"], "name": g["name"]} for g in GROUPS],
        "items": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    print("items:", len(items), "size:", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
