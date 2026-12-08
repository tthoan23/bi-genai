"""Gọi Claude qua Anthropic SDK, trả về JSON đúng schema (structured outputs).

Xác thực: SDK tự tìm thông tin đăng nhập theo thứ tự ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN,
rồi hồ sơ tạo bằng `ant auth login`. Không ghi khoá vào mã nguồn.
Đổi model bằng biến môi trường OLIST_AI_MODEL (mặc định claude-opus-5-5).
"""
from __future__ import annotations

import json
import os

DEFAULT_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AIError(RuntimeError):
    pass


def model_name() -> str:
    return os.environ.get("OLIST_AI_MODEL", DEFAULT_MODEL)


def _client():
    import anthropic  # nạp muộn để phần kiểm thử offline không cần cài SDK

    return anthropic.Anthropic()


def call_json(system: str, user: str, schema: dict, effort: str = "medium", max_tokens: int = 16000) -> dict:
    """Một lần gọi Claude, kết quả là dict đúng `schema`.

    - Thinking của Opus 5.5 luôn bật; độ sâu điều chỉnh bằng effort.
    - fallbacks="default": nếu bộ lọc an toàn từ chối, máy chủ tự chạy lại trên model dự phòng.
    """
    import anthropic

    client = _client()
    try:
        response = client.beta.messages.create(
            model=model_name(),
            max_tokens=max_tokens,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except anthropic.AuthenticationError as e:
        raise AIError("Chưa đăng nhập Anthropic: chạy `ant auth login` hoặc đặt ANTHROPIC_API_KEY.") from e
    except anthropic.RateLimitError as e:
        raise AIError("Bị giới hạn tần suất gọi API, thử lại sau ít phút.") from e
    except anthropic.APIStatusError as e:
        raise AIError(f"Lỗi API ({e.status_code}): {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise AIError("Không kết nối được tới Anthropic API, kiểm tra mạng.") from e

    if response.stop_reason == "refusal":
        category = getattr(response.stop_details, "category", None) if response.stop_details else None
        raise AIError(f"Model từ chối trả lời (loại: {category}).")
    if response.stop_reason == "max_tokens":
        raise AIError("Câu trả lời bị cắt do vượt max_tokens.")
    text = next((b.text for b in response.content if b.type == "text"), None)
    if text is None:
        raise AIError("Model không trả về nội dung.")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise AIError("Model trả về JSON không hợp lệ.") from e
