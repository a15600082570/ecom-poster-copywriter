#!/usr/bin/env python3
"""把图片连同其特征描述存入品牌的图片库。

由 agent 看图、抽取视觉特征、组装 JSON 后调用此脚本。
本脚本只负责：复制图片文件到 assets/、追加元数据到 images.jsonl。

用法 A：批量 JSON
    python3 ingest_image.py --brand brandA --json '[
        {"path":"~/imgs/a.jpg","platform":"小红书","summary":"奶咖色调极简...",...},
        ...
    ]'

用法 B：单条命令行
    python3 ingest_image.py --brand brandA --add \\
        --path ~/imgs/a.jpg --platform 小红书 \\
        --summary "奶咖色调极简产品图" --tags "极简,ins风"

字段约定（全部可选，除 path 和 platform）：
    path             图片本地路径（必填）
    platform         小红书/微博/抖音/淘宝/通用（必填）
    summary          一句话风格摘要（强烈推荐）
    scene_type       纯产品图/模特/场景/海报
    background       背景描述
    color_palette    主色列表
    lighting         光照
    composition      构图
    subject          主体
    text_overlay     {has_text, position, style}
    style_tags       风格标签列表
    mood             氛围
    notes            备注
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from common import (
    append_jsonl,
    ensure_brand,
    load_config,
    load_json_arg,
    short_id,
)

REQUIRED = {"path", "platform"}


def normalize_row(row: dict, assets_dir: Path, *, copy_files: bool) -> dict:
    missing = REQUIRED - set(k for k, v in row.items() if v)
    if missing:
        raise SystemExit(f"条目缺少必填字段 {missing}: {row}")
    row = dict(row)
    src = Path(row["path"]).expanduser()
    if not src.exists():
        raise SystemExit(f"图片不存在：{src}")
    img_id = row.get("id") or f"img_{short_id(str(src) + src.name)}"
    ext = src.suffix.lower() or ".jpg"
    dst = assets_dir / f"{img_id}{ext}"
    if copy_files:
        shutil.copy2(src, dst)
    row["id"] = img_id
    row["original_path"] = str(src)
    row["path"] = str(dst)
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--json", help="JSON 数组（文件路径或内联 JSON）")
    ap.add_argument("--add", action="store_true")
    ap.add_argument("--path", help="单条图片路径")
    ap.add_argument("--platform", choices=["小红书", "微博", "抖音", "淘宝", "通用"])
    ap.add_argument("--summary")
    ap.add_argument("--scene-type", dest="scene_type")
    ap.add_argument("--background")
    ap.add_argument("--color-palette", dest="color_palette", help="逗号分隔")
    ap.add_argument("--style-tags", dest="style_tags", help="逗号分隔")
    ap.add_argument("--mood")
    ap.add_argument("--notes")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    d = ensure_brand(args.brand, cfg)
    assets_dir = d / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out_jsonl = d / "images.jsonl"

    rows: list[dict] = []
    if args.json:
        data = load_json_arg(args.json)
        if isinstance(data, dict):
            data = [data]
        rows.extend(data)
    if args.add:
        if not (args.path and args.platform):
            sys.exit("--add 模式需要 --path 和 --platform")
        single = {
            "path": args.path,
            "platform": args.platform,
            "summary": args.summary,
            "scene_type": args.scene_type,
            "background": args.background,
            "color_palette": [t.strip() for t in args.color_palette.split(",")] if args.color_palette else None,
            "style_tags": [t.strip() for t in args.style_tags.split(",")] if args.style_tags else None,
            "mood": args.mood,
            "notes": args.notes,
        }
        rows.append({k: v for k, v in single.items() if v is not None})

    if not rows:
        sys.exit("没有任何条目可入库，使用 --json 或 --add")

    normalized = [normalize_row(r, assets_dir, copy_files=not args.dry_run) for r in rows]

    if args.dry_run:
        print(json.dumps(normalized, ensure_ascii=False, indent=2))
        print(f"[dry-run] 共 {len(normalized)} 张，未写入也未复制")
        return

    append_jsonl(out_jsonl, normalized)
    print(f"[ok] 追加 {len(normalized)} 张 → {out_jsonl}")
    print(f"     图片已复制到 {assets_dir}")


if __name__ == "__main__":
    main()
