from .base import ImageProvider
from .seedream import SeedreamProvider


REGISTRY: dict[str, type[ImageProvider]] = {
    "seedream": SeedreamProvider,
    # 后续新增：
    # "nano-banana": NanoBananaProvider,
    # "flux": FluxProvider,
    # "jimeng": JimengProvider,
}


def get_provider(name: str, cfg: dict) -> ImageProvider:
    cls = REGISTRY.get(name)
    if cls is None:
        raise SystemExit(
            f"未知 provider: {name}。已注册：{list(REGISTRY)}。"
            f"参考 IMAGE_PROVIDERS.md 添加新实现。"
        )
    return cls(cfg.get("image", {}).get(name, {}))
