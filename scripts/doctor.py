#!/usr/bin/env python3
"""「电商图文创作师」环境诊断 —— 新用户安装后第一件事跑这个。

用法：
    python3 doctor.py              # 完整诊断（含 Seedream ping）
    python3 doctor.py --no-network # 仅检查本地（不调任何外部 API）
"""
from __future__ import annotations

import argparse
import importlib
import os
import sys

from common import config_path, load_config, storage_root

_USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
OK = "\033[92m[OK]\033[0m" if _USE_COLOR else "[OK]"
WARN = "\033[93m[WARN]\033[0m" if _USE_COLOR else "[WARN]"
FAIL = "\033[91m[FAIL]\033[0m" if _USE_COLOR else "[FAIL]"


def check_python_deps() -> bool:
    print("\n== 1. Python 依赖 ==")
    needed = ["requests", "yaml", "PIL"]
    ok = True
    for mod in needed:
        try:
            importlib.import_module(mod)
            print(f"  {OK} {mod}")
        except ImportError:
            print(f"  {FAIL} {mod} 未安装")
            ok = False
    if not ok:
        print("  → 修复：pip install -r ~/.agents/skills/ecom-poster-copywriter/requirements.txt")
    return ok


def check_config() -> dict | None:
    print("\n== 2. 配置文件 ==")
    p = config_path()
    cfg = load_config()
    if not cfg:
        print(f"  {FAIL} 配置为空，请检查 {p} 的 YAML 语法")
        return None
    print(f"  {OK} 配置文件 {p}")
    img_cfg = cfg.get("image", {})
    provider = img_cfg.get("provider", "seedream")
    model = img_cfg.get(provider, {}).get("model", "")
    print(f"  {OK} provider={provider}  model={model}")
    return cfg


def check_env() -> bool:
    print("\n== 3. API Key ==")
    v = os.environ.get("ARK_API_KEY", "")
    if v:
        print(f"  {OK} ARK_API_KEY 已设置 ({_mask(v)})")
        return True
    print(f"  {FAIL} ARK_API_KEY 未设置")
    print(f"        修复：echo 'export ARK_API_KEY=你的key' >> ~/.zshrc && source ~/.zshrc")
    print(f"        在 https://console.volcengine.com/ark 控制台「API Key 管理」创建")
    return False


def check_storage() -> bool:
    print("\n== 4. 数据目录 ==")
    root = storage_root(load_config())
    print(f"  {OK} 工作目录：{root}")
    brands_dir = root / "brands"
    if brands_dir.exists():
        brands = [p.name for p in brands_dir.iterdir() if p.is_dir()]
        if brands:
            print(f"  {OK} 已注册品牌：{brands}")
        else:
            print(f"  {WARN} 尚无品牌；让 agent 调 init_brand.py 创建第一个")
    else:
        print(f"  {WARN} 尚无品牌；让 agent 调 init_brand.py 创建第一个")
    return True


def check_seedream_ping(cfg: dict) -> bool:
    """最便宜的连通性测试：用最小尺寸生成一张图。"""
    print("\n== 5. Seedream 连通性 ==")
    if not os.environ.get("ARK_API_KEY"):
        print(f"  {WARN} 跳过（无 ARK_API_KEY）")
        return False
    try:
        from providers.seedream import SeedreamProvider
        import requests
        prov = SeedreamProvider(cfg.get("image", {}).get("seedream", {}))
        url = f"{prov.base_url}/images/generations"
        r = requests.post(
            url,
            headers=prov._headers(),
            json={
                "model": prov.model,
                "prompt": "一只可爱的柴犬",
                "size": "1024x1024",
                "response_format": "url",
                "watermark": False,
                "sequential_image_generation": "disabled",
                "stream": False,
            },
            timeout=60,
        )
        if r.status_code == 200:
            print(f"  {OK} 调用成功（model={prov.model}）")
            return True
        print(f"  {FAIL} HTTP {r.status_code}: {r.text[:300]}")
        return False
    except Exception as e:
        print(f"  {FAIL} 调用异常：{e}")
        return False


def _mask(s: str) -> str:
    return "***" if len(s) <= 8 else f"{s[:4]}...{s[-4:]}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-network", action="store_true", help="跳过实际 API 调用")
    args = ap.parse_args()

    print("=" * 60)
    print("「电商图文创作师」环境诊断")
    print("=" * 60)

    deps_ok = check_python_deps()
    cfg = check_config()
    check_env()
    check_storage()

    if not args.no_network and deps_ok and cfg:
        check_seedream_ping(cfg)

    print("\n" + "=" * 60)
    print("看到 [FAIL] 需要修复；[WARN] 通常无需处理。")
    print("=" * 60)


if __name__ == "__main__":
    main()
