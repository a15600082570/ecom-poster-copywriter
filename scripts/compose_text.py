#!/usr/bin/env python3
"""在图上叠加文字。强烈推荐用这个而不是让 AI 生成带文字的图。

模板定义在 brands/<brand>/brand.yaml 的 text_templates 字段。
内置 hero / minimal 两个，可按需扩展。

用法：
    python3 compose_text.py \\
      --image outputs/2026-05-19/image-001.png \\
      --brand brandA --template hero \\
      --title "通勤显瘦连衣裙" --price "¥199" --tag "限时直降100"

字段是 free-form 的：模板里定义哪些 key，就传哪些 --<key>。
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

from common import brand_dir, load_config


# 常见中文字体优先级，找不到就用 PIL 默认
DEFAULT_FONT_CANDIDATES = [
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/STHeiti Medium.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]


def load_font(size: int, font_path: str | None = None) -> ImageFont.FreeTypeFont:
    if font_path and Path(font_path).exists():
        return ImageFont.truetype(font_path, size)
    for c in DEFAULT_FONT_CANDIDATES:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    sys.stderr.write("[warn] 找不到中文字体，退回 PIL 默认（中文可能乱码）\n")
    return ImageFont.load_default()


def resolve_pos(pos, img_size, text_size) -> tuple[int, int]:
    """pos 可以是 [x, y] 或字符串 'center'。"""
    iw, ih = img_size
    tw, th = text_size
    x, y = pos
    if x == "center":
        x = (iw - tw) // 2
    if y == "center":
        y = (ih - th) // 2
    return int(x), int(y)


def draw_block(draw: ImageDraw.ImageDraw, img: Image.Image, spec: dict, text: str) -> None:
    font = load_font(spec.get("font_size", 64), spec.get("font_path"))
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x, y = resolve_pos(spec.get("pos", [40, 40]), img.size, (tw, th))

    # 背景色块（适合 tag / 价格条）
    if bg := spec.get("bg"):
        pad = spec.get("bg_pad", 16)
        draw.rectangle([x - pad, y - pad, x + tw + pad, y + th + pad], fill=bg)

    color = spec.get("color", "#222222")
    stroke_w = spec.get("stroke_width", 0)
    stroke_c = spec.get("stroke_fill", "#ffffff")
    draw.text((x, y), text, font=font, fill=color, stroke_width=stroke_w, stroke_fill=stroke_c)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True, help="底图路径")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--template", required=True, help="brand.yaml 中 text_templates 下的模板名")
    ap.add_argument("--out", default="", help="输出路径，默认在同目录加 -composed 后缀")
    # 通过 --field=value 形式接收任意字段
    # （也支持 --title --price --tag 等位置参数，下面拼到 kv 里）
    args, unknown = ap.parse_known_args()

    cfg = load_config()
    brand_yaml = brand_dir(args.brand, cfg) / "brand.yaml"
    brand_info = yaml.safe_load(brand_yaml.read_text(encoding="utf-8")) if brand_yaml.exists() else {}
    templates = (brand_info.get("text_templates") or {})
    spec = templates.get(args.template)
    if not spec:
        sys.exit(f"模板 {args.template} 不在 {brand_yaml} 的 text_templates 中")

    # 解析 --xxx VALUE 形式
    kv: dict[str, str] = {}
    i = 0
    while i < len(unknown):
        a = unknown[i]
        if a.startswith("--"):
            k = a.lstrip("-")
            if "=" in k:
                kk, vv = k.split("=", 1)
                kv[kk] = vv
                i += 1
            elif i + 1 < len(unknown):
                kv[k] = unknown[i + 1]
                i += 2
            else:
                i += 1
        else:
            i += 1

    img = Image.open(os.path.expanduser(args.image)).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    for field, field_spec in spec.items():
        text = kv.get(field, "")
        if not text:
            continue
        draw_block(draw, img, field_spec, text)

    out_img = Image.alpha_composite(img, overlay).convert("RGB")
    if args.out:
        out_path = Path(os.path.expanduser(args.out))
    else:
        ip = Path(os.path.expanduser(args.image))
        out_path = ip.with_name(ip.stem + "-composed.png")
    out_img.save(out_path)
    print(f"[ok] {out_path}")


if __name__ == "__main__":
    main()
