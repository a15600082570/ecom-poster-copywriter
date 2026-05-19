# 电商图文创作师（ecom-poster-copywriter）

> OpenClaw / ClawHub 上的电商图文 agent skill：
> 用过往文案 + 图片作风格指引，结合新产品图，产出**多平台**（小红书 / 微博 / 抖音 / 淘宝 / 朋友圈）调性一致的文案 + 海报。
>
> **核心特色**：内置「Muse Only / The Row / Lemaire 同调」editorial 大片工作流，一行命令复刻 editorial 级海报，告别 AI 微商感。

---

## 这个 skill 解决什么问题

| 痛点 | 解法 |
|---|---|
| 通用 AI 生图丑、土、微商感 | 内置 6 个高端 preset + 1 个 Muse Only 同调工作流 |
| 节日海报必现月亮/灯笼/毛笔字 | `chinese_editorial_muse` 工作流硬约束反节日符号 |
| 同品牌海报模特换来换去 | brand 内置恒定模特脸（`model_face.png`）自动注入 |
| 多平台调性手抖（小红书写成淘宝感） | 按平台自动套用 `PLATFORM_STYLES.md` 调性规范 |
| 极限词、敏感词漏检 | 全局 + 品牌双层禁用词清单 |

---

## 安装

### OpenClaw / ClawHub 用户

```bash
# 通过 ClawHub（如果已发布）
clawhub install ecom-poster-copywriter

# 或从 GitHub 直接安装（飞书 / 网页端 agent 都支持）
告诉你的 OpenClaw agent："请从 https://github.com/<你的GitHub用户名>/ecom-poster-copywriter 安装 skill"
```

### 手动安装（Cursor / 本地 agent）

```bash
git clone https://github.com/<你的GitHub用户名>/ecom-poster-copywriter \
  ~/.agents/skills/ecom-poster-copywriter

cd ~/.agents/skills/ecom-poster-copywriter
pip install -r requirements.txt
```

### 配置 API Key（**唯一需要的 key**）

去 [火山引擎 ARK 控制台](https://console.volcengine.com/ark) 申请，然后：

```bash
echo 'export ARK_API_KEY=你的key' >> ~/.zshrc
source ~/.zshrc
```

**自检**：
```bash
python3 ~/.agents/skills/ecom-poster-copywriter/scripts/doctor.py
```
全部 `[OK]` 即可使用。

---

## 触发方式（OpenClaw）

任意一句话包含以下任一关键词，skill 会自动加载：

> 电商文案 / 详情页 / 主图 / 海报 / 种草 / 节日营销 / 双11 / 618 / 端午 / 中秋 / 春节 / 品牌物料 / banner / 朋友圈图 / 高级感 / editorial / 杂志大片 / Muse Only / 暮色盎然

触发后 agent 会**先问 4 件事**（品牌 / 平台 / 产出类型 / 是否参考风格库），全部答完才开始动手。

---

## 工作流速览

### 通用海报流程

```bash
# 1. 建品牌（首次）
python3 scripts/init_brand.py --brand mybrand

# 2. 入库往期素材（可选，给 agent 参考调性）
python3 scripts/ingest_copy.py --brand mybrand --json '{...}'
python3 scripts/ingest_image.py --brand mybrand --json '{...}'

# 3. 出图（按品类挑 preset）
python3 scripts/generate_image.py \
  --brand mybrand --platform 小红书 \
  --product-image new_product.png \
  --prompt "..." \
  --preset editorial --validate-prompt
```

### 高端 editorial 大片流程（Muse Only / The Row 同调）

```bash
# 1. 建品牌时启用版面预设
python3 scripts/init_brand.py \
  --brand musefirst --layout editorial_muse \
  --brand-name-en "Muse Only"

# 2. 放恒定模特脸（系列大片同模特一致性的秘密）
cp /path/to/model.jpg ~/ecom-poster-copywriter/brands/musefirst/model_face.png

# 3. 出图（agent 只写产品+文案，版面/色板/烫金字自动注入）
python3 scripts/generate_image.py \
  --brand musefirst --platform 小红书 \
  --product-image new_product.png \
  --prompt "保留模特脸 100% 不变，将服装替换为：[产品]。
            【文案】左侧小字英文：[英文 sentence]
                    左侧小字中文：[对应中文 sentence]" \
  --preset chinese_editorial_muse --validate-prompt
```

详见 `WORKFLOW.md` 和 `PROMPT_GUIDE.md § 12`。

---

## 文档导航

| 文档 | 何时读 |
|---|---|
| `SKILL.md` | agent 入口，包含铁律和触发规则 |
| `WORKFLOW.md` | 接到任务后的详细工作流（含 § 4.5 高端大片工作流）|
| `PROMPT_GUIDE.md` | 写 prompt 必读，§ 11 高端感视觉词典，§ 12 品牌级版面工程 |
| `PLATFORM_STYLES.md` | 各平台（小红书/微博/抖音/淘宝）调性 + 极限词清单 |
| `IMAGE_PROVIDERS.md` | 默认 Seedream 5.0，如何切换 Nano Banana / Flux |
| `config.example.yaml` | 配置模板（复制到 `~/ecom-poster-copywriter/config.yaml` 后修改）|

---

## 支持的图片生成 Provider

默认 **Seedream 5.0**（火山引擎豆包，`doubao-seedream-5-0-260128`），仅需 `ARK_API_KEY`。

如需切换：
- Nano Banana / Flux / SD3：见 `IMAGE_PROVIDERS.md`
- 添加新 provider：参考 `scripts/providers/seedream.py` 的接口实现

---

## 内置 7 个风格 preset

| preset | 适用场景 |
|---|---|
| `luxury` | 奢侈品广告级（The Row / Jil Sander 静谧美学）|
| `editorial` | Vogue / Kinfolk 杂志大片 |
| `minimal` | 极简 ins 风（美妆 / 家居 / 3C）|
| `cinematic` | 电影感（A24 / Wes Anderson 美学）|
| `cozy` | 日系生活感（食品 / 母婴 / 居家）|
| `bold` | 潮流爆发感（大促 / 双11 / 618）|
| `chinese_editorial_muse` | **Muse Only 同调系列大片**（需配 brand poster_template + model_face）|

---

## 能力边界

### ✅ 能做
- 静态图片：海报 / 主图 / 配图 / banner / 朋友圈图
- 电商文案：种草 / 详情页 / 主图标题 / 口播稿 / 微博 / 朋友圈
- 图上叠字（Pillow）
- 多品牌风格库管理

### ❌ 不做
- 视频 / 短视频脚本 / GIF / 动态海报 → 用剪映 / CapCut / Sora
- 真人 KOL 实拍 → AI 模特图可以，实拍超出范围
- 直播话术 / 主播脚本
- 营销日历 / 节点规划
- 店铺装修 / 详情页代码
- 自动发布
- 数据分析 / ROI / 投放优化

---

## License

MIT
