#!/usr/bin/env python3
"""触发本 skill 后【强制第一步】。

输出一段标准化的"询问 + 边界声明"文本。agent 应当把脚本输出原样转发给用户，
然后等待用户回答 4 件事后才能进入实际工作流。

不要绕过这一步。绕过 = 跑偏的开始。

用法：
    python3 start_task.py [--hint "用户原话片段，用于猜测节日/平台等"]
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from common import storage_root, load_config


HOLIDAYS = {
    '春节': '中国红 + 金 + 暖黄，灯笼/福字/烟花/红包；用「快乐」或「安康」皆可',
    '元宵': '暖橙 + 红，花灯/汤圆/灯谜',
    '情人节': '玫粉 + 酒红 + 香槟金，玫瑰/礼盒/烛光',
    '妇女节': '玫粉 + 香槟 + 雾灰，花束/丝带',
    '清明': '青绿 + 烟灰，青团/嫩柳；用「安康」不用「快乐」',
    '端午': '青绿 + 朱红 + 金黄，粽子/艾草/龙舟/五彩绳；用「安康」不用「快乐」',
    '七夕': '紫蓝 + 玫粉 + 月白，鹊桥/月亮/星空/玫瑰',
    '中秋': '暖橘 + 金 + 月白，月饼/明月/桂花/玉兔/灯笼；用「快乐」或「团圆」',
    '国庆': '红 + 金 + 黄，国旗/烟花/华表',
    '双11': '品牌红 + 金 + 黑，购物车/火焰/倒计时/闪电',
    '双12': '红 + 香槟金，礼盒/绸带/星光',
    '圣诞': '圣诞红 + 墨绿 + 雪白，圣诞树/雪花/礼物/麋鹿',
    '元旦': '香槟金 + 深蓝 + 红，烟花/倒计时/香槟',
    '618': '京东红/天猫红 + 金，礼盒/购物车/闪电/数字 618',
}


def detect_holiday(hint: str) -> str | None:
    for k in HOLIDAYS:
        if k in hint:
            return k
    return None


def list_existing_brands() -> list[str]:
    root = storage_root(load_config())
    brands_dir = root / "brands"
    if not brands_dir.exists():
        return []
    return sorted([p.name for p in brands_dir.iterdir() if p.is_dir()])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hint", default="", help="用户原话片段，用于猜测节日 / 平台")
    args = ap.parse_args()

    brands = list_existing_brands()
    holiday = detect_holiday(args.hint)
    ark_ok = bool(os.environ.get("ARK_API_KEY"))

    print("━" * 60)
    print("📣 请把以下内容【完整原样】转发给用户，等用户回完再动手。")
    print("━" * 60)
    print()

    # 节日特别提示
    if holiday:
        print(f"📅 检测到节日：**{holiday}**")
        print(f"   视觉与文化要点：{HOLIDAYS[holiday]}")
        print()

    # 能力边界声明
    print("⚙️ **先说清本图文创作师的能力边界**：")
    print("- ✅ 能做：静态图片（海报/主图/banner/朋友圈图）、文案（种草/详情/口播/微博/朋友圈）、图上叠字")
    print("- ❌ 不做：视频 / 短视频脚本 / GIF / 动态海报 / 直播话术 / 营销日历规划 / 店铺装修 / 自动发布")
    print("  > 如果你要这些，建议用：剪映、CapCut、Sora、可灵（视频）；其它工具规划营销日历")
    print()

    # 必问 4 件事
    print("🛑 **要开始之前，请回答 4 件事**：")
    print()
    print("**① 哪个品牌？**")
    if brands:
        print(f"   当前已有品牌：{', '.join(brands)}")
        print(f"   选一个，或告诉我新品牌名（我会自动创建）")
    else:
        print(f"   目前还没有任何品牌。告诉我品牌名，我会自动创建。")
    print()
    print("**② 投放到哪些平台？**（可多选）")
    print("   - 小红书（3:4 图 / 第一人称种草 / 80-250 字）")
    print("   - 微博（16:9 图 / 带 #话题# / 50-140 字）")
    print("   - 抖音（9:16 图 / 口播稿 / 30-80 字强钩子）")
    print("   - 淘宝（1:1 主图 + 长详情页 / 卖点结构化）")
    print("   - 朋友圈（1:1 或 9:16 / 类小红书种草）")
    print("   - 其它（请告诉我，会按通用电商套路写）")
    print()
    print("**③ 要什么产出？**")
    print("   - 只写文案")
    print("   - 只出图")
    print("   - 文案 + 图都要")
    print()
    print("**④ 要不要用品牌往期风格库？**")
    print("   - 是，参考品牌过往风格")
    print("   - 不用，按通用套路写")
    print("   - 我现在补几条往期素材给你入库，再开始写")
    print()

    # API key 提醒
    if not ark_ok:
        print("⚠️ **顺便提醒**：你还没设 ARK_API_KEY，如果选「要出图」需要先设置。")
        print("   1. https://console.volcengine.com/ark 创建 key")
        print("   2. echo 'export ARK_API_KEY=你的key' >> ~/.zshrc && source ~/.zshrc")
        print()

    print("━" * 60)
    print("（脚本输出结束。等用户回答以上 4 件事后再进入工作流。）")
    print("━" * 60)


if __name__ == "__main__":
    main()
