#!/usr/bin/env python3
"""新建一个品牌目录与 brand.yaml 模板。

用法：
    python3 init_brand.py --brand brandA --platforms 小红书 微博 抖音 淘宝
"""
from __future__ import annotations

import argparse
import sys
import yaml

from common import brand_dir, storage_root, load_config


LAYOUT_PRESETS = {
    "editorial_muse": {
        # 灵感来源：暮色盎然 Muse Only / The Row / Lemaire 极简 editorial 海报
        # 用法：模特/服装 i2i，纵向 3:4 海报，左小字+中模特+右烫金英文大字
        "aspect": "3:4",
        "brand_name_en": "Brand",     # 烫金大字必须改成你的品牌英文名
        "primary_color": "#C4965A",   # 烫金字色：焦糖金
        "caption_color": "#888888",   # 左侧小字色：浅灰
        "background_gradient": ["#F5F5F2", "#ECEAE6"],  # 左上→右下 暖灰白
        "color_palette_lock": ["#F5F5F2", "#C4965A", "#1A1A18"],  # 仅允许这 3 色 + 服装本色
        "font_brand": "Allura / Snell Roundhand / Didot calligraphic（花体英文）",
        "font_caption_en": "italic serif（斜体衬线英文）",
        "font_caption_zh": "thin sans-serif（极细黑体 / 思源宋体 Light）",
        "model_face_file": "model_face.png",  # 放在品牌目录根，agent 用作恒定模特参考
        "festival_strategy": "no_symbol",  # 节日感只通过文案，禁画月亮/灯笼/节日金字
        "layout_zones": {
            "left_25": "left 25% empty, two-line caption (italic English on top + Chinese below), small font ~1/40 image height, light grey #888, left-aligned",
            "center_50": "center 50%, full or half body model on subtle warm-grey-white gradient background, 3/4 turn side body, face calm, hair flowing naturally to the right",
            "right_25": "right 25% vertical handwritten calligraphic English brand name in caramel gold #C4965A, thin strokes, font height 90% of image, diagonal from upper-right to lower-right",
        },
    },
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True, help="品牌名（用作目录名，建议英文）")
    ap.add_argument(
        "--platforms",
        nargs="+",
        default=["小红书", "微博", "抖音", "淘宝"],
        help="该品牌投放的平台列表",
    )
    ap.add_argument("--description", default="", help="品牌简介，agent 写文案时会参考")
    ap.add_argument("--audience", default="", help="目标人群描述")
    ap.add_argument(
        "--layout",
        choices=list(LAYOUT_PRESETS),
        help="海报版面预设（如 editorial_muse = Muse Only 同调）；不填则不预设版面",
    )
    ap.add_argument(
        "--brand-name-en",
        default="",
        help="烫金大字用的英文品牌名（如 'Muse Only'），仅当 --layout 指定时生效",
    )
    ap.add_argument("--force", action="store_true", help="若已存在仍覆盖 brand.yaml")
    args = ap.parse_args()

    cfg = load_config()
    root = storage_root(cfg)
    root.mkdir(parents=True, exist_ok=True)

    d = brand_dir(args.brand, cfg)
    (d / "assets").mkdir(parents=True, exist_ok=True)
    (d / "products").mkdir(parents=True, exist_ok=True)
    (d / "outputs").mkdir(parents=True, exist_ok=True)

    brand_yaml = d / "brand.yaml"
    if brand_yaml.exists() and not args.force:
        print(f"[skip] {brand_yaml} 已存在（加 --force 覆盖）")
    else:
        payload = {
            "name": args.brand,
            "description": args.description,
            "audience": args.audience,
            "platforms": args.platforms,
            # 各平台 tone 的覆盖项，留空则用 PLATFORM_STYLES.md 默认
            "tone_overrides": {p: "" for p in args.platforms},
            # 文字模板：compose_text.py 会读
            "text_templates": {
                "hero": {
                    "title": {"pos": [80, 80], "font_size": 96, "color": "#222222"},
                    "price": {"pos": [80, 220], "font_size": 64, "color": "#e63946"},
                    "tag": {"pos": [80, 320], "font_size": 36, "color": "#ffffff", "bg": "#e63946"},
                },
                "minimal": {
                    "title": {"pos": ["center", 120], "font_size": 72, "color": "#222222"},
                },
            },
            # 品牌专属禁忌词（叠加在全局之上）
            "forbidden_words": [],
        }
        if args.layout:
            poster_tpl = dict(LAYOUT_PRESETS[args.layout])
            if args.brand_name_en:
                poster_tpl["brand_name_en"] = args.brand_name_en
            payload["poster_template"] = poster_tpl
        with open(brand_yaml, "w", encoding="utf-8") as f:
            yaml.safe_dump(payload, f, allow_unicode=True, sort_keys=False)
        print(f"[ok] 已创建 {brand_yaml}")

    # 初始化空的库文件
    for fn in ("copies.jsonl", "images.jsonl"):
        p = d / fn
        if not p.exists():
            p.touch()
            print(f"[ok] 已创建 {p}")

    print(f"\n下一步：")
    print(f"  入库文案：python3 ingest_copy.py --brand {args.brand} --json <由 agent 整理好的 JSON>")
    print(f"  入库图片：python3 ingest_image.py --brand {args.brand} --json <由 agent 整理好的 JSON>")
    print(f"  查看库：  python3 list_library.py --brand {args.brand} --kind copy --brief")

    if args.layout:
        face_target = d / "model_face.png"
        print()
        print(f"⚠ 已启用版面预设 [{args.layout}]，但还缺一步：")
        print(f"   把你品牌的『恒定模特参考脸』拷贝/链接到：")
        print(f"     {face_target}")
        print(f"   （这是 Muse Only 一类系列大片同模特一致性的秘密——")
        print(f"    一张脸 i2i 出整个系列。generate_image.py 会自动把它作为参考图）")
        if not args.brand_name_en:
            print()
            print(f"⚠ 你没指定 --brand-name-en，烫金大字将默认为 'Brand'。")
            print(f"   推荐运行：python3 init_brand.py --brand {args.brand} --layout {args.layout} --brand-name-en 'YourBrand' --force")


if __name__ == "__main__":
    main()
