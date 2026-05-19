# 详细工作流

> SKILL.md 是入口和铁律；本文是 agent 进入实际工作流后的操作手册。

---

## 0. 前置检查（每次接到任务都跑）

进入工作流前已经通过 `start_task.py` 完成了 4 件事的澄清。继续之前：

```bash
ls ~/ecom-poster-copywriter/brands/  # 看用户提到的品牌在不在
```

- 不在 → 先 `init_brand.py` 建一个
- 用户要出图但 `echo $ARK_API_KEY` 为空 → **停下来**让用户先设 key，不要先发文案后说"图等会儿"

如果用户要用风格库，先看库存：

```bash
python3 list_library.py --brand <brand> --kind copy --platform <p> --brief
python3 list_library.py --brand <brand> --kind image --platform <p> --brief
```

- `count: 0` → 主动告诉用户"该平台还没入库样本，按通用套路写。要不要先入库几条往期素材？"
- `count < 3` → 提示"样本较少，结果可能不太稳定"
- `count >= 3` → 挑相似样例做参考

---

## 1. 新建品牌（一次性）

```bash
python3 init_brand.py --brand brandA --platforms 小红书 微博 抖音 淘宝 \
  --description "小众设计师女装" --audience "25-35岁通勤女性"
```

---

## 2. 入库往期文案（agent 编排）

agent 自己读每条 → 抽特征 → 组装 JSON → 调脚本。

字段约定（除 `raw_text` 和 `platform` 外都可选）：
```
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
```

调用：

```bash
python3 ingest_copy.py --brand brandA --json <文件或内联 JSON>
# 单条快速：python3 ingest_copy.py --brand brandA --add --platform 小红书 --text "..." --tone 真诚种草
```

---

## 3. 入库往期图片（agent 编排）

agent 看图 → 抽视觉特征 → 调脚本。

```jsonc
[{
  "path": "~/old_imgs/a.jpg",
  "platform": "小红书",
  "summary": "奶咖色调极简产品图，居中构图，原木桌面背景",
  "scene_type": "纯产品图",
  "color_palette": ["奶咖", "原木", "米白"],
  "lighting": "柔光",
  "composition": "中心",
  "style_tags": ["极简", "ins风", "莫兰迪"],
  "mood": "清新"
}]
```

```bash
python3 ingest_image.py --brand brandA --json <JSON>
```

---

## 4. 写文案（agent 直接做，不调任何脚本）

1. `list_library.py --kind copy --platform xxx --brief` 看摘要
2. 挑 3-5 条相似的，`--ids xxx,yyy` 拉详细原文
3. 看用户的新产品图（agent 自带视觉能力）
4. 参考 [PLATFORM_STYLES.md](PLATFORM_STYLES.md) 该平台规范
5. 写出 N 版候选（默认 3 版）
6. 自查极限词（参考 `~/ecom-poster-copywriter/config.yaml` 的 `forbidden_words`）

---

## 4.5 ⭐ 想做 Muse Only 同调系列大片？走品牌大片工作流

如果用户要做的是**高端服装/配饰/香水**类，且想要 **"暮色盎然 Muse Only / The Row / Lemaire"** 那种 editorial 大片质感（左小字+中模特+右烫金英文），**强制走这条工作流**而不是 § 5 通用流程。详见 [PROMPT_GUIDE.md § 12](PROMPT_GUIDE.md)。

### 三步法

**Step 1（仅第一次）建带版面预设的品牌**
```bash
python3 init_brand.py --brand <英文品牌名> --layout editorial_muse \
  --brand-name-en "<烫金大字用的英文品牌名，如 'Muse Only'>"
```

**Step 2（仅第一次）放恒定模特参考脸**
```bash
cp /用户给的模特正面照 ~/ecom-poster-copywriter/brands/<brand>/model_face.png
```
- 没有？让用户提供一张，**或先用一张通用亚洲女模特图占位**（之后会被替换）
- 这是系列大片同模特一致性的关键

**Step 3（每次出新海报）一条命令**
```bash
python3 generate_image.py \
  --brand <brand> --platform <小红书/微博/抖音/淘宝> \
  --product-image /产品图.png \
  --prompt "基于参考图保留同一张模特脸 100% 不变，将服装替换为：<具体产品>。
            【文案】左侧小字英文：<英文 sentence>
                    左侧小字中文：<对应中文 sentence>" \
  --preset chinese_editorial_muse \
  --validate-prompt
```

**关键好处**：
- agent **不用再写"版面、色板、字体、烫金字、节日反符号"**——这些已固化在 brand 模板里自动注入
- 模特脸通过 `model_face.png` 自动注入参考图，整个系列一致
- 版面比例（3:4）也自动来自模板

---

## 5. 生成新配图（核心，必读 [PROMPT_GUIDE.md](PROMPT_GUIDE.md)）

### 五步流程

**Step 1**：看产品图，提取 5 个产品关键词（品类/材质/颜色/版型/特色）

**Step 2**：查品牌库挑参考图
```bash
python3 list_library.py --brand brandA --kind image --platform 抖音 --brief
```

**Step 3**：从参考图提取 5 个风格关键词（色调/光照/场景/构图/氛围）

**Step 4**：按 PROMPT_GUIDE 的「10 元素法」拼接 prompt（150-300 字）

10 个必含元素：
1. 主体声明（"保留产品图中的 X 本体不变"——第一句必须）
2. 场景与背景
3. 构图与镜头
4. 光照（类型 + 方向）
5. 色调（主色 + 辅色）
6. 质感材质
7. 艺术风格
8. 技术参数（4K、镜头、景深）
9. 氛围词
10. 文字留白区

**Step 5**：**根据品类选 preset**（PROMPT_GUIDE.md § 11 高端感视觉词典，**不选 preset 出图 90% 是网图感**）

| 品类 | 默认 preset |
|---|---|
| 高端服饰 / 设计师品牌 / 香水 / 珠宝 | `luxury` 或 `editorial` |
| 美妆 / 家居 / 3C / 配饰 / 文具 | `minimal` 或 `editorial` |
| 食品 / 母婴 / 家电 / 居家服 / 鲜花 | `cozy` |
| 运动 / 潮牌 / 数码 / 大促 / 双11 / 618 | `bold` 或 `cinematic` |
| 旅游 / 户外 / 生活方式 | `cinematic` 或 `editorial` |

**Step 6**：调脚本（**必带 `--preset` 和 `--validate-prompt`**）

```bash
python3 generate_image.py \
  --brand brandA --platform 抖音 \
  --prompt "<150-300 字完整 prompt>" \
  --product-image ~/new/dress.jpg \
  --reference-images img_abc img_def \
  --aspect 9:16 --n 2 \
  --preset editorial \
  --validate-prompt
```

### 出图迭代

1. **第一反应：换 preset**——比改 prompt 见效快得多。例如用户说"还不够高级" → 从 `minimal` 换 `editorial` / `luxury`；说"还想再潮一点" → 换 `bold` / `cinematic`
2. 还是不满意，按 [PROMPT_GUIDE.md § 9](PROMPT_GUIDE.md) 的"局部调整"修 prompt
3. 不要在 prompt 里堆「高清 / 8K / 完美 / 唯美」这类词——会触发 AI 味检测警告，反而拉低出图质感

---

## 6. 文字叠加（出主图必备）

```bash
python3 compose_text.py \
  --image outputs/2026-05-19/image-xxx-1.png \
  --brand brandA --template hero \
  --title "通勤显瘦连衣裙" --price "¥199" --tag "限时直降100"
```

模板定义在 `brands/<brand>/brand.yaml` 的 `text_templates`。

---

## 7. 节日 / 大促主题

当用户提到节日（端午 / 中秋 / 春节 / 七夕 / 双11 / 618 等）：

1. 在 `start_task.py --hint` 里带上原话，脚本会自动检测节日并输出视觉/文化要点
2. 节日视觉元素详见 [PROMPT_GUIDE.md § 5](PROMPT_GUIDE.md)
3. 文化用词雷区：
   - 端午、清明 → 用「安康」，不用「快乐」
   - 中秋、春节 → 「快乐」或「团圆」都可
4. **不要编**价格 / 折扣 / 截止时间 / 库存 / 满减规则

---

## 8. 一气呵成：种草帖套装

当用户说"出一套小红书种草帖"：

```
Task Progress:
- [ ] 1. list_library copy → 挑 5 条相似文案 → 写 3 版新文案候选
- [ ] 2. 让用户选 1 版（或自动选评分最高）
- [ ] 3. list_library image → 挑 2-3 张参考图 → 写 prompt
- [ ] 4. generate_image.py 出 3 张配图（封面 + 2 张内页）
- [ ] 5. （可选）compose_text.py 给封面加标题
- [ ] 6. 打包到 outputs/YYYY-MM-DD/
```

---

## 9. 输出汇报模板

完成任务后用这个结构回复用户：

```markdown
## 生成完成

**品牌**：brandA ｜ **平台**：小红书 ｜ **参考样例**：copy_aaa, copy_bbb + img_ccc

### 文案候选
1. （推荐）...
2. ...
3. ...

### 图片候选
- outputs/2026-05-19/image-xxx-1.png
- outputs/2026-05-19/image-xxx-2.png

### 下一步建议
- 想改文案语气：告诉我"更活泼 / 更高级 / 更紧迫"
- 想换背景色：让我重写 prompt 再调 generate_image.py
- 想加文字：用 compose_text.py
```

---

## 10. 故障排查

**第一步**：

```bash
python3 ~/.agents/skills/ecom-poster-copywriter/scripts/doctor.py
```

| 现象 | 处理 |
|---|---|
| `[FAIL] ARK_API_KEY 未设置` | `echo 'export ARK_API_KEY=...' >> ~/.zshrc && source ~/.zshrc` |
| `[FAIL] Seedream HTTP 429 / 403` | 控制台检查额度 / 实名认证 |
| `[FAIL] PIL 未安装` | `pip install -r ~/.agents/skills/ecom-poster-copywriter/requirements.txt` |
| 召回样例明显不同品类 | 该平台样本不够，先 `ingest_copy.py` 多入库一些 |
| 产品被画歪 | prompt 第一句必须强调"保留产品图中的商品本体不变" |
