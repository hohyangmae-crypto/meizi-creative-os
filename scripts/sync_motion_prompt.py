#!/usr/bin/env python3
"""从开源项目 showheyohtaki/motion-prompt (MIT) 拉取全部 11 套官方简体中文词库（264 个电影运镜、
光影布光、物理动效、图表图解与艺术风格术语），生成本地 data/motion_prompt_264.json 与 .js。
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path("/Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os")
DATA_DIR = ROOT / "data"
BASE_RAW = "https://raw.githubusercontent.com/showheyohtaki/motion-prompt/main/packs"
HEADERS = {"User-Agent": "Mozilla/5.0 MeiziCreativeOS-MotionPromptSync/1.0"}

PACKS = [
    ("camera", "电影运镜与转场", "运镜"),
    ("camera2", "电影运镜与转场（进阶）", "运镜"),
    ("photo", "摄影光影与布光打法", "光影"),
    ("motion", "物理与动态图形动效", "动效"),
    ("motion2", "物理与动态图形动效（进阶）", "动效"),
    ("diagram", "商业图表与信息图解", "图表"),
    ("artstyle", "生图视觉艺术风格", "艺术风"),
    ("ui", "界面交互组件词汇", "网页与UI"),
    ("lp", "网页与落地页动效 1", "网页与UI"),
    ("lp2", "网页与落地页动效 2", "网页与UI"),
    ("lp3", "网页与落地页动效 3", "网页与UI"),
]

ROW_RE = re.compile(
    r"^\|\s*\[(#\d+)\]\((https?://[^)]+)\)\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$"
)


def fetch_pack(pack_info: tuple[str, str, str]) -> List[Dict[str, Any]]:
    slug, pack_label, group_cn = pack_info
    url = f"{BASE_RAW}/{slug}/README.zh-Hans.md"
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        text = resp.read().decode("utf-8")

    items: List[Dict[str, Any]] = []
    current_section = pack_label
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            current_section = s[3:].strip()
            continue
        m = ROW_RE.match(s)
        if not m:
            continue
        code, demo_url, name_cn, name_en, meaning, prompt_cn = m.groups()
        items.append(
            {
                "id": code,
                "num": int(code[1:]),
                "pack": slug,
                "packLabel": pack_label,
                "group": group_cn,
                "section": current_section,
                "nameCn": name_cn.strip(),
                "nameEn": name_en.strip(),
                "meaning": meaning.strip(),
                "promptCn": prompt_cn.strip(),
                "demoUrl": demo_url.strip(),
            }
        )
    return items


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    all_items: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for batch in ex.map(fetch_pack, PACKS):
            all_items.extend(batch)

    all_items.sort(key=lambda x: x["num"])
    payload = {
        "source": "https://github.com/showheyohtaki/motion-prompt",
        "galleryUrl": "https://showheyohtaki.github.io/motion-prompt/",
        "license": "MIT",
        "syncedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(all_items),
        "groups": ["运镜", "光影", "动效", "图表", "艺术风", "网页与UI"],
        "items": all_items,
    }
    (DATA_DIR / "motion_prompt_264.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "motion_prompt_264.js").write_text(
        "window.MEIZI_MOTION_PROMPT_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"DONE! Synced {len(all_items)} motion-prompt items across {len(PACKS)} packs.")


if __name__ == "__main__":
    main()
