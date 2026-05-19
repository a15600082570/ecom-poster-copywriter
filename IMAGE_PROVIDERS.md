# 图片 Provider 接入与切换

所有图片生成 provider 实现统一接口，便于后续切换。当前默认 Seedream 4.0。

---

## 统一接口（`scripts/providers/base.py`）

```python
class ImageProvider(ABC):
    name: str

    def generate(
        self,
        prompt: str,
        reference_images: list[str] | None = None,  # 本地路径或 URL
        size: str = "2048x2048",                    # 像素值或 "2K" / "4K"
        n: int = 1,                                 # 生成数量
        **kwargs,
    ) -> list[bytes]:
        """返回 n 张图片的二进制内容"""
```

调用方（`generate_image.py`）通过 `config.yaml` 的 `image.provider` 字段动态加载实现。

---

## 已实现

### Seedream（默认）

- **默认模型**：`doubao-seedream-5-0-260128`（最新版，精准解析复杂指令）
- **官方 endpoint**：`https://ark.cn-beijing.volces.com/api/v3/images/generations`
- **环境变量**：`ARK_API_KEY`
- **能力**：文生图、图生图、**最多 10 张参考图融合**、组图生成
- **尺寸**：`2K` / `4K` / 自定义像素，支持 21:9 ~ 9:16
- **配置示例**：
  ```yaml
  image:
    provider: seedream
    seedream:
      model: doubao-seedream-5-0-260128
      base_url: https://ark.cn-beijing.volces.com/api/v3
      watermark: false
      default_size: "2K"
  ```

### 可选模型（同接口，换 model 字段即可）
| Model | 说明 |
|---|---|
| `doubao-seedream-5-0-260128` | **最新版**，复杂 prompt 理解力最强（默认） |
| `doubao-seedream-4-5-251128` | 增强版 |
| `doubao-seedream-4-0-250828` | 基础版，速度快 |

---

## 如何新增一个 Provider

以接入 **Nano Banana**（Gemini 2.5 Flash Image）为例：

### 1. 新建 `scripts/providers/nano_banana.py`

```python
from .base import ImageProvider
import os, base64, requests

class NanoBananaProvider(ImageProvider):
    name = "nano-banana"

    def __init__(self, cfg: dict):
        self.api_key = os.environ["GEMINI_API_KEY"]
        self.model = cfg.get("model", "gemini-2.5-flash-image-preview")

    def generate(self, prompt, reference_images=None, size="1024x1024", n=1, **kwargs):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        parts = [{"text": prompt}]
        for img in (reference_images or []):
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": _read_b64(img),
                }
            })
        body = {"contents": [{"parts": parts}]}
        results = []
        for _ in range(n):
            r = requests.post(url, params={"key": self.api_key}, json=body, timeout=120)
            r.raise_for_status()
            # 提取 inline_data 中的图片字节...
            results.append(_extract_image_bytes(r.json()))
        return results
```

### 2. 在 `scripts/providers/__init__.py` 注册

```python
from .seedream import SeedreamProvider
from .nano_banana import NanoBananaProvider

REGISTRY = {
    "seedream": SeedreamProvider,
    "nano-banana": NanoBananaProvider,
}
```

### 3. 在 `~/ecom-poster-copywriter/config.yaml` 切换

```yaml
image:
  provider: nano-banana
  nano-banana:
    model: gemini-2.5-flash-image-preview
```

设置 `GEMINI_API_KEY` 后就能直接用。

---

## Provider 适配性对比

| 能力 | Seedream 4.0 | Nano Banana | Flux | 即梦 Jimeng |
|---|---|---|---|---|
| 多图融合 | ✅ 最多 10 张 | ✅ 多张 | 需 ControlNet | ✅ |
| 商品保真 | 强 | 中等 | 强（IP-Adapter） | 强 |
| 中文 prompt | 优秀 | 一般 | 一般 | 优秀 |
| 输出分辨率 | 2K / 4K | 1K | 可配置 | 2K |
| 生成速度 | 秒级 | 秒级 | 中等 | 秒级 |
| 国内访问 | ✅ 直连 | 需代理 | 需代理 | ✅ 直连 |
| 商用合规 | ✅ | ⚠️ 看条款 | ⚠️ Schnell 可商用 | ✅ |

**电商场景推荐**：保留商品本体 + 替换场景 → Seedream（多图融合）或即梦；
追求极致写实 → Flux + IP-Adapter；
追求灵活创意 → Nano Banana。

---

## 调试小技巧

- 第一次接入新 provider，建议先关掉风格库召回，只跑"产品图 + 简单 prompt"，确认 API 通；
- 用 `--dry-run` 参数（脚本支持）打印最终 prompt 不实际调用，省钱；
- 如果想统一缓存：把生成结果按 `hash(prompt + ref_imgs)` 存到 `~/ecom-poster-copywriter/cache/`。
