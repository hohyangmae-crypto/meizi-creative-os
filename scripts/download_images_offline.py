#!/usr/bin/env python3
"""可选脚本：将 atlas_504.json 中的全部 504 张主效果图下载到本地 assets/atlas_images/ 做 100% 纯断网离线备份。
注意：默认 HTML 直接高速加载 atlas.letz.ai 官方公开 WebP 图片（适合轻量化推送到 GitHub Pages）；
如需完全断网离线浏览，运行本脚本即可，并会自动生成离线版数据索引。
"""

from __future__ import annotations

import concurrent.futures
import json
import urllib.request
from pathlib import Path

ROOT = Path("/Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os")
DATA_JSON = ROOT / "data" / "atlas_504.json"
IMG_DIR = ROOT / "assets" / "atlas_images"
HEADERS = {"User-Agent": "Mozilla/5.0 MeiziCreativeOS-OfflineBackup/1.0"}


def main() -> None:
    data = json.loads(DATA_JSON.read_text(encoding="utf-8"))
    IMG_DIR.mkdir(parents=True, exist_ok=True)

    def download_one(item):
        url = item.get("image", "")
        if not url:
            return None
        fname = f"{item['slug']}.webp"
        dest = IMG_DIR / fname
        if not dest.exists():
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                dest.write_bytes(resp.read())
        item["localImage"] = f"./assets/atlas_images/{fname}"
        return fname

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        results = list(ex.map(download_one, data["items"]))

    ok = sum(1 for r in results if r)
    DATA_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "data" / "atlas_504.js").write_text(
        "window.MEIZI_ATLAS_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"离线图片备份完成：{ok}/{len(data['items'])} 张已保存至 {IMG_DIR}")


if __name__ == "__main__":
    main()
