#!/usr/bin/env python3
"""列出品牌的文案 / 图片库，输出 JSON 给 agent 用来挑选样例。

不做向量检索 —— agent 自己根据元数据决定挑哪几条作为 few-shot。
对于电商场景每个品牌通常几十到几百条样本，这完全够用。

用法：
    python3 list_library.py --brand brandA --kind copy
    python3 list_library.py --brand brandA --kind copy --platform 小红书
    python3 list_library.py --brand brandA --kind image --platform 抖音 --limit 50
    python3 list_library.py --brand brandA --kind image --ids img_xxx,img_yyy   # 取详细
"""
from __future__ import annotations

import argparse
import json

from common import ensure_brand, load_config, read_jsonl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--kind", required=True, choices=["copy", "image"])
    ap.add_argument("--platform", choices=["小红书", "微博", "抖音", "淘宝", "通用"])
    ap.add_argument("--ids", help="按 ID 过滤，逗号分隔；用于按 ID 拉详细记录")
    ap.add_argument("--limit", type=int, default=0, help="最多返回多少条，0 = 不限")
    ap.add_argument("--brief", action="store_true", help="只输出关键字段，节省 token")
    args = ap.parse_args()

    cfg = load_config()
    d = ensure_brand(args.brand, cfg)
    file = d / ("copies.jsonl" if args.kind == "copy" else "images.jsonl")
    rows = read_jsonl(file)

    if args.platform:
        rows = [r for r in rows if r.get("platform") in (args.platform, "通用")]
    if args.ids:
        ids = {x.strip() for x in args.ids.split(",")}
        rows = [r for r in rows if r.get("id") in ids]
    if args.limit:
        rows = rows[: args.limit]

    if args.brief:
        if args.kind == "copy":
            rows = [
                {
                    "id": r.get("id"),
                    "platform": r.get("platform"),
                    "tone": r.get("tone"),
                    "keywords": r.get("keywords"),
                    "preview": (r.get("raw_text") or "")[:60],
                }
                for r in rows
            ]
        else:
            rows = [
                {
                    "id": r.get("id"),
                    "platform": r.get("platform"),
                    "summary": r.get("summary"),
                    "style_tags": r.get("style_tags"),
                    "color_palette": r.get("color_palette"),
                    "path": r.get("path"),
                }
                for r in rows
            ]

    print(json.dumps({"count": len(rows), "items": rows}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
