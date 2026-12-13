"""Gọi Gemini (Google AI Studio) qua thư viện google-genai, trả về JSON đúng schema (structured output).

Xác thực: tạo API key tại https://aistudio.google.com/apikey rồi đặt biến môi trường GEMINI_API_KEY
(hoặc GOOGLE_API_KEY; nếu đặt cả hai, thư viện dùng GOOGLE_API_KEY). Không ghi khoá vào mã nguồn.
Đổi model bằng biến môi trường OLIST_AI_MODEL (mặc định gemini-3.5-flash-lite: rẻ, có free tier).
Muốn chất lượng cao hơn: OLIST_AI_MODEL=gemini-4-hydrogen.
"""
from __future__ import annotations

import json
import os
import time

DEFAULT_MODEL = "gemini-3.5-flash-lite"
PROVIDER = "Google AI Studio (Gemini API)"

# effort của code cũ -> thinking_level của Gemini. "low/medium/high" có ở mọi model Gemini 3.5 trở lên.
_THINKING_LEVEL = {"low": "LOW", "medium": "MEDIUM", "high": "HIGH"}
_RETRY_CODES = {429, 500, 503}
_MAX_RETRIES = 3

# Số token của lần gọi gần nhất (để in chi phí ước tính); cập nhật sau mỗi call_json.
last_usage: dict = {}


class AIError(RuntimeError):
    pass


def model_name() -> str:
    return os.environ.get("OLIST_AI_MODEL", DEFAULT_MODEL)


def _client():
    from google import genai  # nạp muộn để phần kiểm thử offline không cần cài SDK

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        raise AIError("Chưa có API key: tạo khoá ở https://aistudio.google.com/apikey rồi đặt "
                      "$env:GEMINI_API_KEY = \"...\" trong cửa sổ PowerShell.")
    return genai.Client()


def _config(system: str, schema: dict, effort: str, max_tokens: int):
    from google.genai import types

    return types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json",
        response_json_schema=schema,
        thinking_config=types.ThinkingConfig(thinking_level=_THINKING_LEVEL.get(effort, "MEDIUM")),
        max_output_tokens=max_tokens,  # tính cả token suy nghĩ của model
    )


def call_json(system: str, user: str, schema: dict, effort: str = "medium", max_tokens: int = 16000) -> dict:
    """Một lần gọi Gemini, kết quả là dict đúng `schema`.

    - effort (low/medium/high) điều chỉnh độ sâu suy nghĩ nội bộ của model (thinking_level).
    - Lỗi tạm thời (429 hết hạn mức theo phút, 500, 503) được thử lại tối đa 3 lần, chờ tăng dần.
    """
    from google.genai import errors

    client = _client()
    config = _config(system, schema, effort, max_tokens)
    for attempt in range(_MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(model=model_name(), contents=user, config=config)
            break
        except errors.APIError as e:
            if e.code in _RETRY_CODES and attempt < _MAX_RETRIES:
                time.sleep(5 * (attempt + 1))
                continue
            if e.code in (401, 403):
                raise AIError("API key không hợp lệ hoặc chưa được cấp quyền: kiểm tra GEMINI_API_KEY.") from e
            if e.code == 429:
                raise AIError("Hết hạn mức gọi API (free tier giới hạn số lần mỗi phút/ngày), thử lại sau.") from e
            if e.code == 404:
                raise AIError(f"Không có model '{model_name()}': kiểm tra OLIST_AI_MODEL.") from e
            raise AIError(f"Lỗi Gemini API ({e.code}): {e.message}") from e
        except OSError as e:  # lỗi mạng, DNS, timeout
            raise AIError("Không kết nối được tới Gemini API, kiểm tra mạng.") from e

    _record_usage(response)
    feedback = getattr(response, "prompt_feedback", None)
    if feedback is not None and getattr(feedback, "block_reason", None):
        raise AIError(f"Gemini chặn yêu cầu (lý do: {feedback.block_reason}).")
    if not response.candidates:
        raise AIError("Model không trả về nội dung.")
    reason = str(response.candidates[0].finish_reason or "")
    if reason.endswith("MAX_TOKENS"):
        raise AIError("Câu trả lời bị cắt do vượt max_output_tokens.")
    if not reason.endswith("STOP"):
        raise AIError(f"Model dừng bất thường (finish_reason: {reason}).")
    text = response.text
    if not text:
        raise AIError("Model không trả về nội dung.")
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise AIError("Model trả về JSON không hợp lệ.") from e


def _record_usage(response) -> None:
    usage = getattr(response, "usage_metadata", None)
    last_usage.clear()
    if usage is not None:
        last_usage.update(
            input=usage.prompt_token_count or 0,
            output=usage.candidates_token_count or 0,
            thinking=usage.thoughts_token_count or 0,
        )
