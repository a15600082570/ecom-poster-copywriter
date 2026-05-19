#!/usr/bin/env python3
"""调 Seedream 生成配图。

由 agent 完成所有"理解 / 写 prompt / 挑参考图"的工作，
本脚本只负责把这些参数喂给 Seedream（或其它 provider）并保存结果。

用法：
    python3 generate_image.py \\
        --brand brandA \\
        --platform 抖音 \\
        --prompt "保留产品图中的连衣裙不变，将其放置在海边沙滩场景..." \\
        --product-image ~/new/dress.jpg \\
        --reference-images img_aaa.jpg img_bbb.jpg \\
        --aspect 9:16 \\
        --n 2

参考图既可以是本地路径，也可以是品牌图片库里的 ID
（如 img_xxx，会自动从 brands/<brand>/assets/ 解析）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from common import (
    aspect_to_size,
    ensure_brand,
    load_config,
    short_id,
    today_outputs,
)
from providers import get_provider


# ============================================================
# 风格预设：每个 preset 自动追加一段"高端感关键词包"
# 这是出图品质的关键。agent 应默认带 --preset。
# 详细词典与适配建议见 PROMPT_GUIDE.md § 11
# ============================================================

STYLE_PRESETS = {
    "luxury": (
        "奢侈品广告级摄影质感，editorial 风格大片，"
        "Hasselblad 中画幅胶片质感，柔和自然光，"
        "低饱和高级灰与大地色系，大量负空间与留白，"
        "微妙的暖色阴影，电影色彩分级，"
        "精致的材质细节呈现，杂志封面级审美。"
        "原相机直出质感，真实材质纹理，微妙颗粒感，"
        "拒绝塑料感与 CG 渲染感，避免过曝与过度饱和。"
    ),
    "editorial": (
        "Vogue / Kinfolk 杂志大片质感，editorial photography，"
        "35mm 胶片机摄影，Kodak Portra 400 胶片色彩，"
        "柔光自然光，复古文艺氛围，"
        "低饱和柔和色调，留白与构图讲究，"
        "真实纸张印刷质感。"
        "原相机直出，微妙颗粒感，自然不完美的真实细节，"
        "避免数码感、塑料感、CG 渲染感。"
    ),
    "minimal": (
        "极简静物摄影，ins 风原相机质感，"
        "莫兰迪低饱和色系（奶咖 / 米白 / 雾灰 / 燕麦），"
        "大量负空间留白，中心或三分构图，"
        "柔和漫射自然光，几乎无阴影，"
        "日系小清新审美，山下英子风极简家居。"
        "真实纹理，微妙颗粒感，避免油腻渲染与过度饱和。"
    ),
    "cinematic": (
        "电影感摄影，宽幅画面感，"
        "戏剧化光影对比，强方向性光源，"
        "电影级色彩分级（青橙调 / 复古褪色），"
        "浅景深与背景虚化，主体高光突出，"
        "A24 电影美学审美。"
        "胶片颗粒感，真实质感，避免数码塑料感。"
    ),
    "cozy": (
        "日系生活感摄影，温暖治愈氛围，"
        "室内自然光透过窗户柔射，原木质感与暖色调，"
        "柔和柔光，烟火气家庭场景，"
        "低饱和原相机直出，居家真实感，"
        "参考视觉：川内伦子 / Apartamento 杂志风。"
        "真实材质纹理，微妙颗粒感，避免 CG 渲染感。"
    ),
    "bold": (
        "高对比潮流海报感，强视觉冲击，"
        "高饱和品牌色 + 互补色撞色，"
        "霓虹光或硬光戏剧化打光，"
        "潮酷街拍质感，运动感与张力，"
        "适度的赛博朋克或 Y2K 美学元素，"
        "明确的视觉焦点与节奏感。"
        "真实质感，避免廉价 PS 感。"
    ),
    # ────────────────────────────────────────────────────────
    # 重磅：基于「Muse Only / The Row / Lemaire」逆向工程的中文 editorial 海报模板
    # 用前提：① 品牌 brand.yaml 里配了 poster_template ② 品牌目录有 model_face.png
    # 该 preset 会自动从 brand.yaml.poster_template 注入版面/色板/品牌烫金字
    # 详见 PROMPT_GUIDE.md § 12
    # ────────────────────────────────────────────────────────
    "chinese_editorial_muse": (
        "Vogue / Kinfolk 杂志大片质感，editorial photography，"
        "35mm 胶片机摄影，Kodak Portra 400 胶片色彩，柔和顶光+左上 45° 侧光，"
        "脸部高光在额头与鼻梁，右侧形成柔和暖灰色阴影，发梢逆光金边，"
        "皮肤真实毛孔与轻微瑕疵（绝对禁止瓷化磨皮），衣服真实材质纹理（针织肌理/水洗肌理/弹力质感清晰可见），"
        "微妙胶片颗粒感，广告级精修质感但保留真实细节，"
        "拒绝塑料感、CG 渲染感、AI 数码感、过曝、过度饱和。"
        "【绝对禁止】月亮、灯笼、雪花、樱花、烟花、爱心、节日金色书法字、"
        "卡通元素、表情符号、emoji、贴图式装饰、纯白 #FFFFFF 背景、紫色背景、梦幻渐变。"
    ),
}


def render_brand_layout(poster_tpl: dict) -> str:
    """把 brand.yaml.poster_template 渲染成一段精确的版面工程 prompt。
    这是 Muse Only 同调系列大片可以批量复刻的关键。
    """
    if not poster_tpl:
        return ""
    bn = poster_tpl.get("brand_name_en", "Brand")
    prim = poster_tpl.get("primary_color", "#C4965A")
    cap = poster_tpl.get("caption_color", "#888888")
    bg = poster_tpl.get("background_gradient", ["#F5F5F2", "#ECEAE6"])
    palette = poster_tpl.get("color_palette_lock", ["#F5F5F2", "#C4965A", "#1A1A18"])
    font_brand = poster_tpl.get("font_brand", "Allura / Snell Roundhand calligraphic")
    font_cap_en = poster_tpl.get("font_caption_en", "italic serif")
    font_cap_zh = poster_tpl.get("font_caption_zh", "thin sans-serif")
    festival = poster_tpl.get("festival_strategy", "no_symbol")

    festival_note = (
        "【节日处理】严禁任何节日符号（月亮/灯笼/烟花/康乃馨/节日金字），节日感只通过左侧小字文案传达。"
        if festival == "no_symbol"
        else "【节日处理】允许小尺度抽象节日插画元素（不超过画面 5%），主版面不变。"
    )

    return (
        f"\n\n【严格版面（必须遵守）】纵向 3:4 海报，三栏布局：\n"
        f"  • 左侧 25%：留白带，放两行小字。上行斜体英文 sentence（{font_cap_en}），"
        f"下行简体中文 sentence（{font_cap_zh}），字号极小约画面高度 1/40，"
        f"颜色 {cap}，左对齐，字距宽松。\n"
        f"  • 中央 50%：主体带，模特半身或全身，3/4 侧身站立，长直黑发自然被风吹动向右飘动并与右侧大字咬合，"
        f"圆环耳环（hoop earrings），表情冷淡克制不笑，平视镜头。\n"
        f"  • 右侧 25%：竖向手写花体英文 \"{bn}\"（{font_brand}），"
        f"焦糖金色 {prim}，笔画纤细，字号占画面高度 90%，从右上斜飘至右下，与模特头发优雅交错。\n"
        f"【背景】暖灰白微弱渐变，左上 {bg[0]} 渐变至右下 {bg[1]}，"
        f"绝对禁止纯白 #FFFFFF，绝对禁止任何图案、装饰、纹理、物品。\n"
        f"【色彩铁律】整张图严格只用 {len(palette)}+1 种颜色：{', '.join(palette)} + 服装本色，"
        f"严禁出现紫色、亮金、纯红、黄色月亮等任何其它颜色。\n"
        f"{festival_note}\n"
        f"【模特一致性】保持参考图中的模特脸部特征（眉眼鼻唇比例、发型轮廓）100% 不变，只替换其身上的服装。"
    )


def apply_preset(prompt: str, preset: str | None, poster_tpl: dict | None = None) -> str:
    if not preset:
        return prompt
    if preset not in STYLE_PRESETS:
        raise SystemExit(
            f"未知 preset: {preset}。可选：{', '.join(STYLE_PRESETS)}（详见 PROMPT_GUIDE.md § 11）"
        )
    out = f"{prompt}\n\n【风格指引（{preset}）】{STYLE_PRESETS[preset]}"
    # chinese_editorial_muse 必须配合 brand.yaml.poster_template 才能发挥
    if preset == "chinese_editorial_muse":
        if poster_tpl:
            out += render_brand_layout(poster_tpl)
        else:
            out += (
                "\n\n[警告] 未在 brand.yaml 找到 poster_template 字段。"
                "强烈建议运行：python3 init_brand.py --brand <你的品牌> "
                "--layout editorial_muse --brand-name-en '<你的英文品牌名>' --force "
                "来生成版面模板，否则出图无法达到 Muse Only 同调水准。"
            )
    return out


PROMPT_VALIDATION_RULES = [
    # (检查函数, 错误等级, 提示信息)
    (
        lambda p: len(p) < 100,
        "FAIL",
        "prompt 长度 < 100 字：太短了，模型会自由发挥。请按 PROMPT_GUIDE.md 的 10 元素法补全到 150-300 字。",
    ),
    (
        lambda p: len(p) > 500,
        "WARN",
        "prompt 长度 > 500 字：过长，关键信息会被稀释。建议精简到 150-300 字。",
    ),
    (
        lambda p: not any(k in p for k in ["保留", "保持", "不变", "完全一致", "维持"]),
        "FAIL",
        "缺少『保留产品本体』声明：产品大概率会被画歪/替换。请在第一句明确『保留产品图中的XX本体不变』。",
    ),
    (
        lambda p: not any(k in p for k in ["光", "照明", "时刻"]),
        "WARN",
        "未指定光照：出图常显得平。建议加『黄金时刻柔光 / 顶光 / 逆光 / 侧光』等。",
    ),
    (
        lambda p: not any(k in p for k in ["构图", "中心", "三分", "对角", "近景", "中景", "远景", "竖", "横", "方"]),
        "WARN",
        "未指定构图与镜头：主体位置/大小将随机。建议加『3:4 竖构图，中心三分法』等。",
    ),
    (
        lambda p: not any(k in p for k in ["色", "调", "色调"]),
        "WARN",
        "未指定色调：色彩风格不可控。建议加『主色奶咖+辅以暖橘』等。",
    ),
    (
        lambda p: not any(k in p for k in ["留白", "底部", "顶部", "区域", "空白"]),
        "WARN",
        "未指定文字留白区：后期叠字会无处可放。建议加『底部 25% 留白便于后期叠加标题』。",
    ),
    (
        lambda p: any(w in p for w in ["最佳", "第一", "独家", "唯一", "国家级", "央视推荐", "顶级"]),
        "FAIL",
        "prompt 含极限词：可能被渲染到图上。请替换或删除。",
    ),
]


# 高端感/反AI感关键词。出现在 prompt（或叠加 preset 后的最终 prompt）里才算"出图大概率高级"
HIGH_END_KEYWORDS = [
    # 摄影质感类
    "胶片", "Hasselblad", "Leica", "Kodak", "35mm", "中画幅", "Portra",
    "原相机", "颗粒感", "颗粒", "胶片色彩", "editorial", "Vogue", "Kinfolk",
    # 美学参考类
    "杂志", "大片", "广告级", "奢侈品", "高级感", "高级灰", "莫兰迪",
    "极简", "电影感", "电影色彩", "纪实",
    # 反 AI 词
    "真实质感", "真实材质", "真实纹理", "不完美", "去 AI", "去AI",
    "拒绝塑料", "避免数码感", "避免过曝", "避免油腻",
    # 光影类（高级版）
    "自然光", "柔光", "漫射", "黄金时刻", "侧光", "逆光", "暮光",
]


# 容易导致"AI 味"的提示词（应避免）
AI_SMELL_KEYWORDS = [
    "高清", "8K", "4K", "超高清", "精美", "完美", "梦幻",
    "唯美", "绝美", "震撼", "炫酷",
]


_LAYOUT_OWNED_BY_PRESET = {"chinese_editorial_muse"}


def validate_prompt(prompt: str, preset: str | None = None) -> tuple[list[str], list[str]]:
    """返回 (fails, warns)。fails 非空时建议不要继续生成。"""
    fails: list[str] = []
    warns: list[str] = []
    skip_layout_checks = preset in _LAYOUT_OWNED_BY_PRESET
    for check, level, msg in PROMPT_VALIDATION_RULES:
        # 这两条规则在 chinese_editorial_muse 这种"全包版面预设"下由 preset 接管，跳过原 prompt 检查
        if skip_layout_checks and ("构图" in msg or "留白" in msg):
            continue
        if check(prompt):
            (fails if level == "FAIL" else warns).append(msg)

    # 高端感关键词检测：无 preset 时强制要求 prompt 自带，否则出图大概率"网图感"
    if not preset:
        hit = sum(1 for k in HIGH_END_KEYWORDS if k.lower() in prompt.lower())
        if hit < 2:
            warns.append(
                f"prompt 缺少『高端感/反 AI 感』关键词（命中 {hit} 个，建议 ≥ 2 个）。"
                "强烈建议加 --preset editorial/luxury/minimal/cinematic/cozy/bold；"
                "或在 prompt 里手动加『胶片质感 / 杂志大片 / 原相机 / 自然光 / 真实材质纹理』等词。"
                "详见 PROMPT_GUIDE.md § 11。"
            )

    # AI 味词检测
    smelly = [w for w in AI_SMELL_KEYWORDS if w in prompt]
    if smelly:
        warns.append(
            f"prompt 含『AI 味词』：{smelly}。这些词反而会让出图更油更假。"
            "建议替换为具体的摄影/质感词，如『胶片颗粒、原相机直出、真实材质纹理』。"
        )

    return fails, warns


def resolve_ref(ref: str, brand_dir: Path) -> str:
    """把 'img_xxx' 这种 ID 解析为 brands/<brand>/assets/ 下的真实路径。"""
    if ref.startswith("http://") or ref.startswith("https://"):
        return ref
    p = Path(ref).expanduser()
    if p.exists():
        return str(p)
    # 当 ID 处理
    assets = brand_dir / "assets"
    for f in assets.glob(f"{ref}.*"):
        return str(f)
    raise SystemExit(f"参考图既不是文件也不是品牌库 ID：{ref}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brand", required=True)
    ap.add_argument("--platform", required=True, choices=["小红书", "微博", "抖音", "淘宝"])
    ap.add_argument("--prompt", required=True, help="完整的中文 prompt（由 agent 撰写）")
    ap.add_argument("--product-image", required=True, help="新产品图路径")
    ap.add_argument("--reference-images", nargs="*", default=[], help="参考图（路径或品牌库 ID）")
    ap.add_argument("--aspect", default="", help="比例如 3:4 / 9:16；不填则按平台默认")
    ap.add_argument("--size", default="", help="直接指定像素，如 1440x2560；优先级高于 --aspect")
    ap.add_argument("--n", type=int, default=0)
    ap.add_argument("--provider", default="", help="覆盖 config.image.provider")
    ap.add_argument("--dry-run", action="store_true", help="只打印请求参数，不实际调用")
    ap.add_argument(
        "--preset",
        choices=list(STYLE_PRESETS),
        help="风格预设，自动追加高端感关键词包。强烈建议默认带一个。"
        " luxury=奢侈品广告级；editorial=Vogue杂志大片；minimal=极简ins；"
        " cinematic=电影感；cozy=日系生活感；bold=潮流爆发感；"
        " chinese_editorial_muse=Muse Only 同调中文海报（需配 brand.yaml.poster_template）。"
        " 详见 PROMPT_GUIDE.md § 11/§ 12",
    )
    ap.add_argument(
        "--no-brand-model-face",
        action="store_true",
        help="禁用『品牌恒定模特参考脸』自动注入（默认会自动把 brands/<brand>/model_face.png 加入参考图首位）",
    )
    ap.add_argument(
        "--validate-prompt",
        action="store_true",
        help="预检 prompt 质量（推荐）。FAIL 时直接退出不调 API，节省额度。",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="忽略 --validate-prompt 的 FAIL 警告强行生成（不推荐）",
    )
    args = ap.parse_args()

    cfg = load_config()
    d = ensure_brand(args.brand, cfg)

    # 读 brand.yaml.poster_template（chinese_editorial_muse preset 必需，其它 preset 可选）
    import yaml
    brand_yaml = d / "brand.yaml"
    brand_meta: dict = {}
    if brand_yaml.exists():
        try:
            brand_meta = yaml.safe_load(brand_yaml.read_text(encoding="utf-8")) or {}
        except Exception as e:
            print(f"[warn] 读取 brand.yaml 失败：{e}")
    poster_tpl = brand_meta.get("poster_template") or {}

    n = args.n or cfg.get("generation", {}).get("image_n", 2)
    if args.size:
        size = args.size
    else:
        # poster_template.aspect > 平台默认
        aspect = args.aspect or poster_tpl.get("aspect") or cfg.get("generation", {}).get("default_aspect", {}).get(args.platform, "1:1")
        size = aspect_to_size(aspect)

    provider_name = args.provider or cfg.get("image", {}).get("provider", "seedream")

    ref_paths: list[str] = [args.product_image]

    # 自动注入 brand model_face 作为恒定参考脸（Muse Only 同模特一致性的秘密）
    if not args.no_brand_model_face and poster_tpl:
        face_name = poster_tpl.get("model_face_file", "model_face.png")
        face_path = d / face_name
        if face_path.exists():
            ref_paths.append(str(face_path))
            print(f"[info] 自动注入品牌恒定模特脸：{face_path}")
        else:
            print(f"[tip] ⚠ 品牌已配 poster_template 但缺 {face_path}，模特一致性将无法保证。"
                  f"建议把一张标准模特正面照拷到该路径。")

    for r in args.reference_images:
        ref_paths.append(resolve_ref(r, d))
    ref_paths = ref_paths[:10]

    final_prompt = apply_preset(args.prompt, args.preset, poster_tpl=poster_tpl)

    print(f"[info] provider={provider_name}  size={size}  n={n}  preset={args.preset or '（无，建议加）'}")
    print(f"[info] product_image={args.product_image}")
    print(f"[info] reference_images({len(ref_paths)-1}): {ref_paths[1:]}")
    print(f"[info] prompt ({len(final_prompt)} 字):\n  {final_prompt}\n")

    if not args.preset:
        print("[tip] ⚠ 没加 --preset，出图大概率偏'网图感'。强烈建议加 --preset editorial/luxury/minimal/cinematic/cozy/bold 之一")
        print("     详见 PROMPT_GUIDE.md § 11 高端感视觉词典。")

    if args.validate_prompt:
        fails, warns = validate_prompt(args.prompt, preset=args.preset)
        if warns:
            print("[prompt 校验] 警告：")
            for w in warns:
                print(f"  ⚠  {w}")
        if fails:
            print("[prompt 校验] 严重问题：")
            for f in fails:
                print(f"  ✗ {f}")
            if not args.force:
                sys.exit(
                    "\n生成已中止。请按 PROMPT_GUIDE.md 修复 prompt 后重试，"
                    "或加 --force 强行生成（不推荐，浪费 API 额度）。"
                )
        if not fails and not warns:
            print("[prompt 校验] ✓ 通过")

    if args.dry_run:
        print("[dry-run] 不实际调用 provider")
        return

    provider = get_provider(provider_name, cfg)
    blobs = provider.generate(
        final_prompt,
        reference_images=ref_paths,
        size=size,
        n=n,
    )

    out_dir = today_outputs(args.brand, cfg)
    base = f"image-{args.platform}-{short_id(final_prompt)}"
    paths: list[Path] = []
    for i, b in enumerate(blobs, 1):
        p = out_dir / f"{base}-{i}.png"
        p.write_bytes(b)
        paths.append(p)
        print(f"[saved] {p}")

    meta = out_dir / f"{base}.json"
    meta.write_text(
        json.dumps(
            {
                "brand": args.brand,
                "platform": args.platform,
                "size": size,
                "provider": provider_name,
                "preset": args.preset,
                "prompt_user": args.prompt,
                "prompt_final": final_prompt,
                "product_image": args.product_image,
                "reference_images": ref_paths[1:],
                "outputs": [str(p) for p in paths],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[meta]  {meta}")


if __name__ == "__main__":
    main()
