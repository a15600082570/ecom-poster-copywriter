"""Seedream 4.0 provider，走火山引擎 ARK 的 OpenAI 兼容 endpoint。

文档：https://api-doc.vncps.com/api-reference/image-generation
官方 endpoint：https://ark.cn-beijing.volces.com/api/v3
"""
from __future__ import annotations

import base64
import os
import sys
import time
from pathlib import Path

import requests

from .base import ImageProvider


class SeedreamProvider(ImageProvider):
    name = "seedream"

    def __init__(self, cfg: dict):
        self.model = cfg.get("model", "doubao-seedream-5-0-260128")
        self.base_url = cfg.get("base_url", "https://ark.cn-beijing.volces.com/api/v3").rstrip("/")
        self.watermark = bool(cfg.get("watermark", False))
        self.default_size = cfg.get("default_size", "2K")
        self.timeout = int(cfg.get("timeout", 180))
        self.api_key = os.environ.get("ARK_API_KEY") or cfg.get("api_key", "")
        if not self.api_key:
            sys.stderr.write("[warn] ARK_API_KEY 未设置，Seedream 调用会失败\n")

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    @staticmethod
    def _to_input(img: str) -> str:
        """Seedream 接受 URL 或 base64 data URI。本地路径转 base64。"""
        if img.startswith("http://") or img.startswith("https://"):
            return img
        if img.startswith("data:"):
            return img
        p = Path(os.path.expanduser(img))
        ext = p.suffix.lower().lstrip(".") or "jpeg"
        if ext == "jpg":
            ext = "jpeg"
        b = p.read_bytes()
        return f"data:image/{ext};base64,{base64.b64encode(b).decode()}"

    def generate(
        self,
        prompt: str,
        reference_images: list[str] | None = None,
        size: str = "",
        n: int = 1,
        **kwargs,
    ) -> list[bytes]:
        url = f"{self.base_url}/images/generations"
        size = size or self.default_size

        results: list[bytes] = []
        for i in range(n):
            body: dict = {
                "model": self.model,
                "prompt": prompt,
                "size": size,
                "response_format": "url",
                "watermark": self.watermark,
                "sequential_image_generation": "disabled",
                "stream": False,
            }
            if reference_images:
                # Seedream：单图 -> string；多图 -> list
                inputs = [self._to_input(x) for x in reference_images]
                body["image"] = inputs[0] if len(inputs) == 1 else inputs

            data = self._post_with_retry(url, body)
            for item in data.get("data", []):
                img_url = item.get("url")
                if not img_url:
                    continue
                r = requests.get(img_url, timeout=60)
                r.raise_for_status()
                results.append(r.content)
            if n > 1:
                # Seedream 单次请求只返回 1 张（disabled 模式），多张就并发或多次
                time.sleep(0.3)
        return results

    def _post_with_retry(self, url: str, body: dict, max_retry: int = 3) -> dict:
        last_err = None
        for i in range(max_retry):
            try:
                r = requests.post(url, headers=self._headers(), json=body, timeout=self.timeout)
                if r.status_code == 429 or 500 <= r.status_code < 600:
                    raise requests.HTTPError(f"{r.status_code}: {r.text[:200]}")
                r.raise_for_status()
                return r.json()
            except Exception as e:
                last_err = e
                wait = 2 ** i
                sys.stderr.write(f"[seedream retry {i+1}/{max_retry}] {e}，{wait}s 后重试\n")
                time.sleep(wait)
        raise SystemExit(f"Seedream 调用失败：{last_err}")
