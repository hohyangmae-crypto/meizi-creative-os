#!/usr/bin/env python3
"""全量同步两份真实创意资产到本地 Meizi Creative OS 数据层：
1. 从 atlas.letz.ai 官方公开只读 Agent API 拉取全部 504 个视觉效果图元数据、样图 URL 与官方 Prompt，
   并自动附加「年代分组」与「中文跨场景款式流派分类」，生成 data/atlas_504.json 和 data/atlas_504.js。
2. 解析本机已安装的 video-talkcraft 108 张真实口播动效配方卡，生成 data/motion_library.json 和 data/motion_library.js。
"""

from __future__ import annotations

import concurrent.futures
import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path("/Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os")
DATA_DIR = ROOT / "data"
TAXONOMY_PATH = Path(
    "/Users/songfenglin/.gemini/config/plugins/video-talkcraft/skills/video-talkcraft/references/taxonomy.md"
)
BASE_URL = "https://atlas.letz.ai"
HEADERS = {"User-Agent": "Mozilla/5.0 MeiziCreativeOS-AtlasSync/1.0"}


def fetch_json(path_or_url: str, retries: int = 3) -> Dict[str, Any]:
    url = path_or_url if path_or_url.startswith("http") else f"{BASE_URL}{path_or_url}"
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            time.sleep(0.4 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def classify_style_cn(item: Dict[str, Any]) -> Tuple[str, List[str]]:
    """按画面媒介、工艺和美学流派归类为清晰直观的中文「款式」维度（跨工作场景通用）。"""
    kind = item.get("kind", "")
    chapter = item.get("chapter")
    decade = item.get("decade") or ""
    blob = " ".join(
        [
            item.get("title", ""),
            item.get("dating", ""),
            item.get("identify", ""),
            item.get("principle", ""),
            item.get("era", ""),
        ]
    ).lower()

    # 机器/AI 章节优先映射清晰款式
    chapter_map = {
        1: ("线条轮廓与结构提取", ["科技感口播", "设计白模", "海报版式"]),
        2: ("抠像遮罩与空间控制", ["短视频合成", "电商换景", "AI工作流"]),
        3: ("色彩量化与风格配色", ["胶片调色", "电商视觉", "品牌色板"]),
        4: ("印刷网点与复古抖动", ["杂志拼贴", "潮牌海报", "封面质感"]),
        5: ("故障艺术与复古电视信号", ["科技感转场", "音乐MV", "冲击片头"]),
        6: ("空间畸变与镜头光学", ["电影运镜", "产品大片", "视觉冲击"]),
        7: ("动态滤波与光影氛围", ["情绪氛围", "电影呼吸感", "背景底床"]),
        8: ("生成式AI与前卫实验", ["概念提案", "科技口播", "未来视觉"]),
    }
    if kind == "digital" and chapter in chapter_map:
        return chapter_map[chapter]

    # 历史图谱按工艺与美学款式归类（不按单一行业锁死）
    if any(
        k in blob
        for k in [
            "engraving", "lithograph", "woodcut", "etching", "halftone", "screenprint",
            "risograph", "dither", "ascii", "pixel", "print", "poster", "collage",
            "photomontage", "airbrush", "illustration", "comic", "manga", "letterpress",
            "woodblock", "mezzotint", "stipple", "linocut", "xerox", "zine", "typography",
        ]
    ):
        return ("版画印刷与拼贴插画", ["封面海报", "杂志手账", "品牌主视觉"])

    if any(
        k in blob
        for k in [
            "glitch", "vhs", "crt", "scanline", "datamosh", "interlac", "analog video",
            "television", "broadcast", "vaporwave", "cyber", "neon", "chroma key",
            "greenscreen", "gif", "slit-scan", "synth", "pixelation", "compression",
        ]
    ):
        return ("故障艺术与复古电视信号", ["科技感转场", "冲击片头", "创意短片"])

    if any(
        k in blob
        for k in [
            "3d", "cgi", "ray tracing", "voxel", "wireframe", "gaussian", "nerf",
            "parallax", "isometric", "polygon", "occlusion", "stereoscop", "hologra",
            "anaglyph", "vr", "ar ", "augmented", "motion capture", "bullet time",
            "morphing", "warping", "projection mapping", "particle",
        ]
    ):
        return ("3D空间与数字特效", ["科技感口播", "产品展示", "未来视觉"])

    if any(
        k in blob
        for k in [
            "anamorphic", "bokeh", "flare", "fisheye", "tilt-shift", "long exposure",
            "double exposure", "multiple exposure", "slow motion", "time-lapse", "timelapse",
            "zoom", "dolly", "vignette", "infrared", "ultraviolet", "pinhole", "macro",
            "aerial", "drone", "panorama", "360", "lens", "optics", "kaleidoscope",
            "prism", "mirror", "silhouette", "chiaroscuro", "backlit", "bloom",
        ]
    ):
        return ("镜头光学与电影运镜", ["户外大片", "电影感Vlog", "商业摄影"])

    if any(
        k in blob
        for k in [
            "daguerre", "ambrotype", "tintype", "cyanotype", "calotype", "albumen",
            "heliograph", "wet plate", "collodion", "platinum", "gum bichromate",
            "anthotype", "polaroid", "kodachrome", "technicolor", "autochrome",
            "sepia", "film grain", "super 8", "16mm", "35mm", "lomography", "cross-process",
            "solarization", "sabattier", "photogram", "cyan", "monochrome", "silver gelatin",
            "instant film", "bleach bypass", "day for night", "hand-tinted",
        ]
    ):
        return ("古典摄影与胶片冲洗", ["治愈氛围", "人像质感", "复古记忆"])

    if any(
        k in blob
        for k in [
            "animation", "stop-motion", "stop motion", "claymation", "rotoscop",
            "cel ", "zoetrope", "thaumatrope", "phenakist", "flipbook", "puppet",
            "animatronic", "miniature", "matte painting", "rear projection", "front projection",
            "pepper's ghost", "diorama", "double", "optical printer", "compositing",
        ]
    ):
        return ("动画定格与电影奇观", ["创意叙事", "转场灵感", "品牌短片"])

    if any(
        k in blob
        for k in [
            "ai", "diffusion", "gan", "neural", "deepfake", "style transfer", "generative",
            "prompt", "latent", "deepdream",
        ]
    ):
        return ("生成式AI与前卫实验", ["概念提案", "科技口播", "未来视觉"])

    # 按年代兜底归类
    if decade in {"1820s", "1830s", "1840s", "1850s", "1860s", "1870s", "1880s", "1890s"}:
        return ("古典摄影与胶片冲洗", ["复古氛围", "艺术参考", "品牌故事"])
    if decade in {"1900s", "1910s", "1920s", "1930s", "1940s", "1950s", "1960s"}:
        return ("电影特效与经典影像", ["电影感叙事", "复古海报", "质感升级"])
    if decade in {"1970s", "1980s", "1990s"}:
        return ("胶片与复古电子视觉", ["复古质感", "封面设计", "节奏剪辑"])
    return ("当代数字与多媒视觉", ["科技感短视频", "电商视觉", "现代品牌"])


def get_era_period(kind: str, decade: str | None) -> str:
    if kind == "digital" or not decade:
        return "AI与机器视觉"
    y = int(decade[:4])
    if y < 1890:
        return "1820s–1880s｜摄影与光学起源"
    if y < 1940:
        return "1890s–1930s｜早期电影与默片黄金"
    if y < 1980:
        return "1940s–1970s｜胶片彩色与暗房实验"
    if y < 2000:
        return "1980s–1990s｜电子录像与早期数字"
    return "2000s–2020s｜数字电影与AI视觉"


def extract_prompt(raw_prompt: Any) -> str:
    if isinstance(raw_prompt, str):
        return raw_prompt.strip()
    if isinstance(raw_prompt, dict):
        for k in ("text", "prompt", "default", "value", "en"):
            if isinstance(raw_prompt.get(k), str) and raw_prompt[k].strip():
                return raw_prompt[k].strip()
        return json.dumps(raw_prompt, ensure_ascii=False)
    return ""


def sync_atlas() -> Dict[str, Any]:
    root_meta = fetch_json("/api/public/atlas")
    all_catalog: List[Dict[str, Any]] = []
    offset = 0
    limit = 100
    while True:
        page = fetch_json(f"/api/public/atlas/catalog?offset={offset}&limit={limit}")
        batch = page.get("effects", [])
        all_catalog.extend(batch)
        if not page.get("next") or len(batch) == 0:
            break
        offset += limit

    print(f"Catalog loaded: {len(all_catalog)} items. Fetching full details...")

    def fetch_one(entry: Dict[str, Any]) -> Dict[str, Any]:
        slug = entry["slug"]
        detail = fetch_json(f"/api/public/atlas/effects/{slug}")
        eff = detail.get("effect", {}) or {}
        body = eff.get("body", []) or []
        body_map = {b.get("label", "").lower(): b.get("text", "") for b in body if isinstance(b, dict)}

        image_rel = eff.get("image") or ""
        image_url = f"{BASE_URL}{image_rel}" if image_rel.startswith("/") else image_rel

        gallery_raw = detail.get("gallery") or []
        gallery_urls: List[str] = []
        for g in gallery_raw[:4]:
            if isinstance(g, str):
                gallery_urls.append(f"{BASE_URL}{g}" if g.startswith("/") else g)
            elif isinstance(g, dict):
                src = g.get("src") or g.get("image") or g.get("url") or ""
                if src:
                    gallery_urls.append(f"{BASE_URL}{src}" if src.startswith("/") else src)

        prompt_text = extract_prompt(detail.get("prompt"))
        item: Dict[str, Any] = {
            "slug": slug,
            "title": eff.get("name") or entry.get("title") or slug,
            "kind": entry.get("kind") or eff.get("kind") or "historical",
            "decade": entry.get("decade") or eff.get("decade"),
            "chapter": entry.get("chapter") or eff.get("chapter"),
            "era": entry.get("era") or eff.get("decade") or "",
            "period": get_era_period(entry.get("kind", "historical"), entry.get("decade")),
            "dating": eff.get("dating") or "",
            "image": image_url,
            "gallery": gallery_urls,
            "identify": body_map.get("identify", ""),
            "principle": body_map.get("principle", ""),
            "example": body_map.get("example", ""),
            "funFact": eff.get("funFact") or "",
            "prompt": prompt_text,
            "articleUrl": f"{BASE_URL}/effect/{slug}",
        }
        style_cn, scenes = classify_style_cn(item)
        item["styleCn"] = style_cn
        item["recommendedScenes"] = scenes
        return item

    items: List[Dict[str, Any]] = []
    failed: List[str] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        future_map = {ex.submit(fetch_one, e): e["slug"] for e in all_catalog}
        done_cnt = 0
        for fut in concurrent.futures.as_completed(future_map):
            slug = future_map[fut]
            try:
                items.append(fut.result())
            except Exception as exc:
                failed.append(f"{slug}: {exc}")
            done_cnt += 1
            if done_cnt % 100 == 0 or done_cnt == len(all_catalog):
                print(f"  Progress: {done_cnt}/{len(all_catalog)} (failed: {len(failed)})")

    # 排序：先历史按年代升序，再 AI 机器章节 1-8 升序，组内按标题
    def sort_key(x: Dict[str, Any]) -> Tuple[int, str, int, str]:
        if x["kind"] == "historical":
            return (0, x.get("decade") or "9999s", 0, x["title"].lower())
        return (1, "9999s", int(x.get("chapter") or 99), x["title"].lower())

    items.sort(key=sort_key)

    payload = {
        "source": "https://atlas.letz.ai",
        "syncedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(items),
        "historical": sum(1 for x in items if x["kind"] == "historical"),
        "digital": sum(1 for x in items if x["kind"] == "digital"),
        "decades": root_meta.get("decades", []),
        "chapters": root_meta.get("chapters", []),
        "failed": failed,
        "items": items,
    }
    return payload


def sync_motion_library() -> Dict[str, Any]:
    text = TAXONOMY_PATH.read_text(encoding="utf-8")
    categories = {"字幕花字", "强调标注", "数据信息图", "素材呈现", "转场结构", "人物互动", "运镜"}
    cards: List[Dict[str, Any]] = []
    seen = set()
    current_cat = ""
    # 模式1：标准分节格式  - **slug** [标记] 中文名 · P0 · 高 —— 描述
    p_std = re.compile(
        r"^- \*\*([a-z0-9\-]+)\*\*\s+([^·]+?)\s*·\s*(P[012])\s*·\s*([低中高])\s*——\s*(.+)$"
    )
    # 模式2：后三批格式  - **slug** ◆/◉/◎ 中文名 · P0/P1/P2 · 类别——描述
    p_batch = re.compile(
        r"^- \*\*([a-z0-9\-]+)\*\*\s+([^·]+?)\s*·\s*(P[012])\s*·\s*([^—]+?)\s*——\s*(.+)$"
    )
    # 模式3：实战卡格式  - **slug** ★ 中文名 · P0/P1——描述
    p_star = re.compile(
        r"^- \*\*([a-z0-9\-]+)\*\*\s+([^·]+?)\s*·\s*(P[012])\s*——\s*(.+)$"
    )

    for line in text.splitlines():
        s = line.strip()
        if s.startswith("## "):
            heading = s[3:].strip()
            current_cat = heading if heading in categories else ""
            continue
        if not s.startswith("- **"):
            continue

        slug = cn_name = prio = energy = cat = desc = ""
        m1 = p_std.match(s)
        m2 = p_batch.match(s)
        m3 = p_star.match(s)
        if m1 and current_cat:
            slug, cn_name, prio, energy, desc = m1.groups()
            cat = current_cat
        elif m2:
            slug, cn_name, prio, cat_raw, desc = m2.groups()
            cat = cat_raw.strip()
            energy = "高" if any(k in desc for k in ("急推", "硬切", "甩入", "咬合", "过冲", "震")) else ("低" if any(k in desc for k in ("慢滚", "压暗", "底床", "淡入")) else "中")
        elif m3:
            slug, cn_name, prio, desc = m3.groups()
            cat = "素材呈现" if slug == "pencil-sketch-draw" else "转场结构"
            energy = "高" if any(k in slug for k in ("black-slam", "whip", "overexpose")) else ("低" if "pullback" in slug else "中")
        else:
            continue

        if cat not in categories or slug in seen:
            continue
        seen.add(slug)
        cn_name = re.sub(r"[★◆◇◈◉◎◦]+", "", cn_name).strip()
        cards.append(
            {
                "slug": slug.strip(),
                "nameCn": cn_name,
                "category": cat,
                "priority": prio.strip(),
                "energy": energy.strip(),
                "desc": desc.strip(),
                "sourcePlugin": "video-talkcraft",
            }
        )

    return {
        "syncedAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "talkcraftCount": len(cards),
        "hyperframesSummary": {
            "totalApprox": 450,
            "categories": [
                {"name": "Transitions 转场", "examples": ["beat-freeze-cut", "chromatic-radial-split", "cinematic-zoom"]},
                {"name": "Overlays & Lower Thirds 叠层/人名条", "examples": ["camcorder-hud", "editorial-flash-overlay", "lt-clean-bar"]},
                {"name": "Titles & Kinetic Type 动态标题", "examples": ["canopy-part-title", "code-slice-hero", "bottom-up-letters"]},
                {"name": "Social & UI Cards 社交/对话卡片", "examples": ["ai-chat-reveal", "chatgpt-exchange", "before-after-wipe"]},
                {"name": "Charts & Maps 数据/地图", "examples": ["bar-chart-race", "data-chart", "code-diff"]},
                {"name": "3D, Textures & Camera 3D/胶片/运镜", "examples": ["aurora", "grain-overlay", "camera-scan-gate"]},
            ],
        },
        "cards": cards,
    }


def main() -> None:
    import sys

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    motion_only = "--motion-only" in sys.argv
    atlas_total = 0
    if not motion_only:
        atlas_data = sync_atlas()
        atlas_total = atlas_data["total"]
        (DATA_DIR / "atlas_504.json").write_text(
            json.dumps(atlas_data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        (DATA_DIR / "atlas_504.js").write_text(
            "window.MEIZI_ATLAS_DATA = " + json.dumps(atlas_data, ensure_ascii=False) + ";\n",
            encoding="utf-8",
        )
    else:
        atlas_total = json.loads((DATA_DIR / "atlas_504.json").read_text(encoding="utf-8")).get("total", 0)

    motion_data = sync_motion_library()
    (DATA_DIR / "motion_library.json").write_text(
        json.dumps(motion_data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "motion_library.js").write_text(
        "window.MEIZI_MOTION_DATA = " + json.dumps(motion_data, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    print(
        f"DONE! Atlas items: {atlas_total} | Talkcraft cards parsed: {motion_data['talkcraftCount']}"
    )


if __name__ == "__main__":
    main()
