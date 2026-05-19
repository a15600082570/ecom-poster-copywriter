"""共用工具：配置、路径、JSONL、极限词检查、尺寸换算。

设计原则：本 skill 不再独立调任何文本 / 视觉 LLM。
- 「理解 / 抽特征 / 写文案 / 选样例」全部由 agent（OpenClaw / Cursor 里的 LLM）完成。
- 本 skill 只负责：文件 IO、检索（输出元数据给 agent 挑）、调 Seedream 生图、Pillow 叠字。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable

import yaml


# ---------- 路径与配置 ----------

DEFAULT_ROOT = Path(os.path.expanduser("~/ecom-poster-copywriter"))


def storage_root(cfg: dict | None = None) -> Path:
    if cfg and cfg.get("storage", {}).get("root"):
        return Path(os.path.expanduser(cfg["storage"]["root"]))
    return DEFAULT_ROOT


def config_path() -> Path:
    return DEFAULT_ROOT / "config.yaml"


def load_config() -> dict:
    """加载用户配置；首次使用自动从 example 拷贝一份到 ~/ecom-poster-copywriter/config.yaml。"""
    p = config_path()
    example = Path(__file__).resolve().parent.parent / "config.example.yaml"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        if example.exists():
            import shutil
            shutil.copy2(example, p)
            sys.stderr.write(
                f"[info] 首次使用，已自动创建配置：{p}\n"
                f"        默认配置已可直接使用，只需 export ARK_API_KEY=...\n"
            )
        else:
            sys.stderr.write(f"[warn] {p} 与 {example} 都不存在\n")
            return {}
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def brand_dir(brand: str, cfg: dict | None = None) -> Path:
    return storage_root(cfg) / "brands" / brand


def ensure_brand(brand: str, cfg: dict | None = None) -> Path:
    d = brand_dir(brand, cfg)
    if not d.exists():
        raise SystemExit(
            f"品牌 {brand} 还未初始化。请先运行：python3 init_brand.py --brand {brand}"
        )
    return d


def today_outputs(brand: str, cfg: dict | None = None) -> Path:
    from datetime import date
    d = brand_dir(brand, cfg) / "outputs" / date.today().isoformat()
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------- JSONL ----------

def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    sys.stderr.write(f"[warn] 跳过无效 JSON 行：{line[:80]}\n")
    return out


def append_jsonl(p: Path, rows: Iterable[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_jsonl(p: Path, rows: Iterable[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


# ---------- 极限词检查 ----------

def check_forbidden(text: str, words: list[str]) -> list[str]:
    return [w for w in words if w in text]


# ---------- 杂项 ----------

def short_id(s: str, n: int = 8) -> str:
    import hashlib
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:n]


def load_json_arg(value: str) -> list | dict:
    """支持 --json arg 既可以是文件路径，也可以是直接的 JSON 字符串。"""
    value = value.strip()
    if value.startswith("[") or value.startswith("{"):
        return json.loads(value)
    p = Path(os.path.expanduser(value))
    if not p.exists():
        raise SystemExit(f"--json 参数既不是合法 JSON 也不是存在的文件：{value[:60]}")
    return json.loads(p.read_text(encoding="utf-8"))


def aspect_to_size(aspect: str, prefer: str = "2K") -> str:
    """把 '3:4' / '16:9' 这种转成 Seedream 推荐的像素值。"""
    table = {
        "1:1": "2048x2048",
        "4:3": "2304x1728",
        "3:4": "1728x2304",
        "16:9": "2560x1440",
        "9:16": "1440x2560",
        "3:2": "2496x1664",
        "2:3": "1664x2496",
        "21:9": "3024x1296",
    }
    return table.get(aspect, prefer)
