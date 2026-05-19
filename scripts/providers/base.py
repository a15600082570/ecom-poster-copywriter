from __future__ import annotations

from abc import ABC, abstractmethod


class ImageProvider(ABC):
    """所有图片生成 provider 必须实现这个接口。"""

    name: str = "base"

    @abstractmethod
    def generate(
        self,
        prompt: str,
        reference_images: list[str] | None = None,
        size: str = "2K",
        n: int = 1,
        **kwargs,
    ) -> list[bytes]:
        """
        Args:
            prompt: 自然语言描述（中文 / 英文都可）
            reference_images: 参考图列表，元素可以是 http(s) URL 或本地文件路径
            size: "2K" / "4K" / 自定义像素 "2048x2048"
            n: 想生成几张
        Returns:
            n 张图的二进制内容（PNG / JPEG，由 provider 决定）
        """
        ...
