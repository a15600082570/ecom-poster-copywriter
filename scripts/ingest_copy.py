#!/usr/bin/env python3
"""把文案条目存入品牌的文案库。

由 agent 负责理解原文、抽取特征、整理成 JSON 后调用此脚本。
本脚本只负责：去重、生成 ID、追加到 copies.jsonl。

用法 A：批量 JSON（推荐 agent 一次入库多条）
    python3 ingest_copy.py --brand brandA --json features.json
    python3 ingest_copy.py --brand brandA --json '[{"raw_text":"...","platform":"小红书",...}]'

用法 B：单条命令行（手测方便）
    python3 ingest_copy.py --brand brandA --add \\
        --platform 小红书 --text "原文..." \\
        --tone 真诚种草 --tags "通勤,显瘦"

每条记录的字段约定（全部可选，除 raw_text 和 platform）：
    raw_text       原文（必填）
    platform       小红书/微博/抖音/淘宝（必填）
    category       品类
    tone           调性
    structure      文案结构
    hook_pattern   开头钩子类型
    keywords       关键词列表
    selling_points 卖点列表
    cta            行动号召
    length         字数
    tags           其他自定义标签
    notes          备注（agent 想对这条文案做的说明）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import (
    append_jsonl,
    ensure_brand,
    load_config,
    load_json_arg,
    read_jsonl,
    short_id,
    write_jsonl,
)

REQUIRED = {"raw_text", "platform"}


def normalize_row(row: dict) -> dict:
    missing = REQUIRED - set(k for k, v in row.items() if v)
    if missing:
        raise SystemExit(f"条目缺少必填字段 {missing}: {row}")
    row = dict(row)
    row.setdefault("id", f"copy_{short_id(row['raw_text'])}")
    # 自动补 length
    if "length" not in row:
        row["length"] = len(row["raw_text"])
    return row


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--json", help="JSON 数组（文件路径或内联 JSON 字符串）")
    ap.add_argument("--add", action="store_true", help="单条添加模式，配合 --platform/--text/...")
    ap.add_argument("--platform", choices=["小红书", "微博", "抖音", "淘宝"])
    ap.add_argument("--text", help="单条原文")
    ap.add_argument("--tone")
    ap.add_argument("--category")
    ap.add_argument("--tags", help="逗号分隔")
    ap.add_argument("--keywords", help="逗号分隔")
    ap.add_argument("--selling-points", dest="selling_points", help="逗号分隔")
    ap.add_argument("--cta")
    ap.add_argument("--hook-pattern", dest="hook_pattern")
    ap.add_argument("--structure")
    ap.add_argument("--notes")
    ap.add_argument("--dedupe", action="store_true", help="按 raw_text 去重整理整个文件")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    cfg = load_config()
    d = ensure_brand(args.brand, cfg)
    out_jsonl = d / "copies.jsonl"

    rows: list[dict] = []
    if args.json:
        data = load_json_arg(args.json)
        if isinstance(data, dict):
            data = [data]
        rows.extend(data)
    if args.add:
        if not (args.platform and args.text):
            sys.exit("--add 模式需要 --platform 和 --text")
        single = {
            "raw_text": args.text,
            "platform": args.platform,
            "tone": args.tone,
            "category": args.category,
            "tags": [t.strip() for t in args.tags.split(",")] if args.tags else None,
            "keywords": [t.strip() for t in args.keywords.split(",")] if args.keywords else None,
            "selling_points": [t.strip() for t in args.selling_points.split(",")] if args.selling_points else None,
            "cta": args.cta,
            "hook_pattern": args.hook_pattern,
            "structure": args.structure,
            "notes": args.notes,
        }
        rows.append({k: v for k, v in single.items() if v is not None})

    if not rows:
        sys.exit("没有任何条目可入库，使用 --json 或 --add")

    normalized = [normalize_row(r) for r in rows]

    if args.dry_run:
        print(json.dumps(normalized, ensure_ascii=False, indent=2))
        print(f"[dry-run] 共 {len(normalized)} 条，未写入")
        return

    if args.dedupe:
        existing = read_jsonl(out_jsonl)
        all_rows = existing + normalized
        seen: dict[str, dict] = {}
        for r in all_rows:
            seen[r["id"]] = r  # 后写入的覆盖
        write_jsonl(out_jsonl, list(seen.values()))
        print(f"[ok] 去重后总计 {len(seen)} 条 → {out_jsonl}")
    else:
        append_jsonl(out_jsonl, normalized)
        print(f"[ok] 追加 {len(normalized)} 条 → {out_jsonl}")


if __name__ == "__main__":
    main()
