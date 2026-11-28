#!/usr/bin/env python3
"""将 styles/personal_style_kits.json 同步生成网页直读的 data/style_kits.js。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path("/Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os")
SRC = ROOT / "styles" / "personal_style_kits.json"
DST = ROOT / "data" / "style_kits.js"


def main() -> None:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(
        "window.MEIZI_STYLE_KITS = " + json.dumps(data, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"DONE! Synced {len(data.get('kits', []))} style kits -> {DST}")


if __name__ == "__main__":
    main()
