#!/usr/bin/env python3
"""梅子专属高颜值 PPTX 生成器（直连 personal_style_kits.json 6 套风格皮肤）。

用法：
  /Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os/.venv/bin/python \
    build_pptx_deck.py deck_spec.json output.pptx

deck_spec.json 示例：
{
  "kit": "apple-minimal-tech",
  "font": "PingFang SC",
  "slides": [
    {"type": "cover", "kicker": "2026 Q4 经营汇报", "title": "标题文字", "subtitle": "副标题说明"},
    {"type": "kpi", "title": "核心经营指标", "items": [{"label": "指标", "value": "94.3%", "note": "说明"}]},
    {"type": "cards", "title": "三大增长支柱", "items": [{"tag": "01", "title": "标题", "body": "要点说明"}]},
    {"type": "compare", "title": "现状 vs 目标", "leftTitle": "现状", "leftItems": ["..."], "rightTitle": "目标", "rightItems": ["..."]},
    {"type": "bullets", "title": "行动清单", "subtitle": "一句话总结", "items": ["第一条", "第二条"]},
    {"type": "closing", "title": "感谢观看", "subtitle": "梅子♣️ Studio"}
  ]
}
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

KITS_PATH = Path("/Users/songfenglin/.gemini/antigravity/scratch/meizi-creative-os/styles/personal_style_kits.json")


def hex_to_rgb(hex_str: str) -> RGBColor:
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_palette(kit_id: str) -> Dict[str, RGBColor]:
    data = json.loads(KITS_PATH.read_text(encoding="utf-8"))
    chosen = next((k for k in data["kits"] if k["id"] == kit_id), data["kits"][0])
    p = chosen["palette"]
    return {k: hex_to_rgb(v) for k, v in p.items()}


def set_bg(slide, color: RGBColor) -> None:
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_textbox(slide, left, top, width, height, text, font_name, size_pt, color, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(0.04)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def add_rounded_card(slide, left, top, width, height, fill_color: RGBColor, line_color: RGBColor | None = None):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.06
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if line_color is not None:
        shape.line.color.rgb = line_color
        shape.line.width = Pt(1)
    else:
        shape.line.fill.background()
    return shape


def add_header(slide, title: str, subtitle: str, pal: Dict[str, RGBColor], font: str, page_no: int) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.55), Inches(0.5), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = pal["accent"]
    bar.line.fill.background()
    add_textbox(slide, 0.8, 0.72, 10.8, 0.7, title, font, 30, pal["ink"], bold=True)
    if subtitle:
        add_textbox(slide, 0.8, 1.38, 10.8, 0.45, subtitle, font, 15, pal["muted"])
    add_textbox(slide, 11.8, 6.95, 0.8, 0.3, f"{page_no:02d}", font, 11, pal["muted"], align=PP_ALIGN.RIGHT)


def build_deck(spec: Dict[str, Any], out_path: Path) -> int:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    pal = load_palette(spec.get("kit", "apple-minimal-tech"))
    font = spec.get("font", "PingFang SC")
    slides: List[Dict[str, Any]] = spec.get("slides", [])

    for idx, s in enumerate(slides, start=1):
        slide = prs.slides.add_slide(blank)
        set_bg(slide, pal["bg"])
        stype = s.get("type", "bullets")

        if stype in ("cover", "closing"):
            accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(2.05), Inches(0.9), Inches(0.1))
            accent_bar.fill.solid()
            accent_bar.fill.fore_color.rgb = pal["accent"]
            accent_bar.line.fill.background()
            if s.get("kicker"):
                add_textbox(slide, 0.95, 2.32, 11.2, 0.45, s["kicker"], font, 16, pal["accent"], bold=True)
            add_textbox(slide, 0.95, 2.85, 11.4, 1.6, s.get("title", ""), font, 44, pal["ink"], bold=True)
            if s.get("subtitle"):
                add_textbox(slide, 0.95, 4.65, 10.5, 0.9, s["subtitle"], font, 19, pal["muted"])

        elif stype == "kpi":
            add_header(slide, s.get("title", ""), s.get("subtitle", ""), pal, font, idx)
            items = s.get("items", [])[:4]
            n = max(len(items), 1)
            gap = 0.32
            card_w = (11.73 - gap * (n - 1)) / n
            for i, it in enumerate(items):
                x = 0.8 + i * (card_w + gap)
                add_rounded_card(slide, x, 2.25, card_w, 3.6, pal["surface"])
                add_textbox(slide, x + 0.25, 2.55, card_w - 0.5, 0.45, it.get("label", ""), font, 14, pal["muted"], bold=True)
                add_textbox(slide, x + 0.25, 3.2, card_w - 0.5, 1.0, str(it.get("value", "")), font, 40, pal["accent"], bold=True)
                add_textbox(slide, x + 0.25, 4.45, card_w - 0.5, 1.1, it.get("note", ""), font, 13.5, pal["ink"])

        elif stype == "cards":
            add_header(slide, s.get("title", ""), s.get("subtitle", ""), pal, font, idx)
            items = s.get("items", [])[:4]
            n = max(len(items), 1)
            gap = 0.3
            card_w = (11.73 - gap * (n - 1)) / n
            for i, it in enumerate(items):
                x = 0.8 + i * (card_w + gap)
                add_rounded_card(slide, x, 2.1, card_w, 4.35, pal["surface"])
                if it.get("tag"):
                    add_textbox(slide, x + 0.25, 2.35, card_w - 0.5, 0.4, it["tag"], font, 13, pal["accent"], bold=True)
                add_textbox(slide, x + 0.25, 2.8, card_w - 0.5, 0.75, it.get("title", ""), font, 19, pal["ink"], bold=True)
                add_textbox(slide, x + 0.25, 3.65, card_w - 0.5, 2.5, it.get("body", ""), font, 14, pal["muted"])

        elif stype == "compare":
            add_header(slide, s.get("title", ""), s.get("subtitle", ""), pal, font, idx)
            for col_i, (t_key, items_key, accent_col) in enumerate(
                [("leftTitle", "leftItems", pal["muted"]), ("rightTitle", "rightItems", pal["accent"])]
            ):
                x = 0.8 + col_i * 6.02
                add_rounded_card(slide, x, 2.1, 5.7, 4.45, pal["surface"])
                add_textbox(slide, x + 0.3, 2.38, 5.1, 0.55, s.get(t_key, ""), font, 20, accent_col, bold=True)
                body = "\n\n".join(f"•  {line}" for line in s.get(items_key, []))
                add_textbox(slide, x + 0.3, 3.1, 5.1, 3.2, body, font, 15, pal["ink"])

        else:  # bullets
            add_header(slide, s.get("title", ""), s.get("subtitle", ""), pal, font, idx)
            add_rounded_card(slide, 0.8, 2.05, 11.73, 4.55, pal["surface"])
            body = "\n\n".join(f"▸  {line}" for line in s.get("items", []))
            add_textbox(slide, 1.15, 2.4, 11.0, 3.9, body, font, 17, pal["ink"])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    return len(prs.slides)


def main() -> None:
    if len(sys.argv) != 3:
        print("Usage: build_pptx_deck.py <spec.json> <output.pptx>")
        sys.exit(1)
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    count = build_deck(spec, Path(sys.argv[2]))
    print(f"OK! Generated {sys.argv[2]} ({count} slides)")


if __name__ == "__main__":
    main()
