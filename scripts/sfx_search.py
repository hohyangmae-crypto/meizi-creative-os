#!/usr/bin/env python3
"""梅子专属免费无版权（CC0 / BY）视频音效检索与下载小工具（纯 Python 标准库，免 API Key）。
用法：
  python3 sfx_search.py search "whoosh transition" --license cc0 -n 8
  python3 sfx_search.py search "forest wind birds" --license cc0 -n 8 --urls
  python3 sfx_search.py download ./sfx_out fs:123456 fs:789012
"""

from __future__ import annotations

import argparse
import html
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Dict, List

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) MeiziSFX/1.0"}
CACHE = Path.home() / ".cache" / "meizi-sfx"
INDEX = CACHE / "index.json"

FS_LICENSE = {
    "cc0": '"Creative Commons 0"',
    "by": '("Attribution" OR "Creative Commons 0")',
    "any": None,
}
FS_LIC_SHORT = {
    "Creative Commons 0": "CC0",
    "Attribution": "BY",
    "Attribution NonCommercial": "BY-NC",
    "Sampling+": "Sampling+",
}
FS_SORT = {
    "downloads": "Downloads (most first)",
    "rating": "Rating (highest first)",
    "relevance": "Automatic by relevance",
    "short": "Duration (shortest first)",
}


def fetch(url: str, timeout: int = 30, tries: int = 3) -> bytes:
    last_err: Exception | None = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (i + 1))
    raise RuntimeError(f"Fetch failed for {url}: {last_err}")


def load_index() -> Dict[str, dict]:
    try:
        return json.loads(INDEX.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_index(rows: List[dict]) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    idx = load_index()
    for r in rows:
        idx[r["key"]] = r
    INDEX.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")


def cmd_search(args: argparse.Namespace) -> None:
    q = {"q": args.query, "s": FS_SORT[args.sort]}
    if FS_LICENSE[args.license]:
        q["f"] = "license:" + FS_LICENSE[args.license]
    pages = list(range(args.page, args.page + args.pages))
    urls = [f"https://freesound.org/search/?{urllib.parse.urlencode({**q, 'page': p})}" for p in pages]
    with ThreadPoolExecutor(max_workers=len(urls)) as ex:
        htmls = [b.decode("utf-8", errors="ignore") for b in ex.map(fetch, urls)]

    rows: List[dict] = []
    seen = set()
    for h in htmls:
        for blk in h.split('class="bw-search__result"')[1:]:
            def g(k: str) -> str:
                m = re.search(rf'data-{k}="([^"]*)"', blk)
                return m.group(1) if m else ""

            sid = g("sound-id")
            if not sid or sid in seen:
                continue
            seen.add(sid)
            lic_m = re.search(r'title="License: ([^"]+)"', blk)
            rt_m = re.search(r'aria-label="Average rating of ([\d.]+)"', blk)
            rn_m = re.search(r'bw-rating__count[^>]*>\((\d+)\)', blk)
            desc_m = re.search(r'<div class="max-h-60px[^"]*"\s*>\s*(.*?)\s*</div>', blk, re.S)
            dl = int(g("num-downloads") or 0)
            mp3_url = g("mp3").replace("-lq.mp3", "-hq.mp3")
            rows.append(
                {
                    "key": f"fs:{sid}",
                    "title": html.unescape(g("title")),
                    "dur": f"{float(g('duration') or 0):.1f}s",
                    "author": g("username"),
                    "license": FS_LIC_SHORT.get(lic_m.group(1), lic_m.group(1)) if lic_m else "?",
                    "url": mp3_url,
                    "downloads": dl,
                    "stats": f"↓{dl} ★{rt_m.group(1)}({rn_m.group(1)})" if rt_m and rn_m else f"↓{dl} ★-",
                    "desc": html.unescape(re.sub(r"<[^>]+>|\s+", " ", desc_m.group(1))).strip()[:90] if desc_m else "",
                }
            )

    if args.sort == "relevance":
        rows.sort(key=lambda r: -r["downloads"])

    top = rows[: args.limit]
    save_index(top)
    if not top:
        print("(未检索到匹配音效，建议换更简短的英文关键词，如 whoosh / paper flip / camera shutter)")
        return
    for r in top:
        cols = [r["key"], r["title"], r["dur"], r["stats"], r["license"], r["desc"]]
        if args.urls:
            cols.append(r["url"])
        print("\t".join(cols))


def cmd_download(args: argparse.Namespace) -> None:
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    idx = load_index()

    def dl_one(key: str) -> str:
        item = idx.get(key)
        if not item or not item.get("url"):
            return f"SKIP {key} (未在缓存中找到，请先 search)"
        safe_title = re.sub(r"[^a-zA-Z0-9_-]+", "_", item["title"]).strip("_")[:48] or key.replace(":", "_")
        dest = out_dir / f"{key.replace(':', '_')}_{safe_title}.mp3"
        dest.write_bytes(fetch(item["url"], timeout=60))
        credit = f" | Credit: {item['author']} ({item['license']})" if item["license"] != "CC0" else " | CC0 免费商用"
        return f"OK -> {dest}{credit}"

    with ThreadPoolExecutor(max_workers=4) as ex:
        for msg in ex.map(dl_one, args.keys):
            print(msg)


def main() -> None:
    ap = argparse.ArgumentParser(description="梅子免费音效检索工具 (Freesound CC0/BY)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="搜索音效")
    s.add_argument("query", help="英文关键词（如 whoosh, camera shutter, forest wind, page turn）")
    s.add_argument("--license", choices=["cc0", "by", "any"], default="cc0")
    s.add_argument("--sort", choices=["relevance", "downloads", "rating", "short"], default="relevance")
    s.add_argument("-n", "--limit", type=int, default=8)
    s.add_argument("--page", type=int, default=1)
    s.add_argument("--pages", type=int, default=2)
    s.add_argument("--urls", action="store_true", help="输出试听直链")
    s.set_defaults(func=cmd_search)

    d = sub.add_parser("download", help="批量下载已检索音效")
    d.add_argument("out_dir", help="保存目录")
    d.add_argument("keys", nargs="+", help="音效 key，例如 fs:123456")
    d.set_defaults(func=cmd_download)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
