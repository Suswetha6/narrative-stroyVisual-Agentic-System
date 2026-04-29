"""Helpers for LLM-backed agents using Emergent LLM key + Gemini."""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, Optional, Tuple

from emergentintegrations.llm.chat import LlmChat, UserMessage


GEMINI_FLASH_MODEL = "gemini-3-flash-preview"


def _strip_code_fences(text: str) -> str:
    """Strip markdown code fences from LLM output to get raw JSON."""
    text = text.strip()
    if text.startswith("```"):
        # remove leading fence (```json or ```)
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        if text.endswith("```"):
            text = text[: -3]
    return text.strip()


def _extract_json_object(text: str) -> str:
    """Best-effort extraction of the first {...} JSON object in text."""
    text = _strip_code_fences(text)
    if text.startswith("{") or text.startswith("["):
        return text
    # find first { ... } balanced
    start = text.find("{")
    if start < 0:
        start = text.find("[")
    if start < 0:
        return text
    depth = 0
    in_str = False
    esc = False
    open_c = text[start]
    close_c = "}" if open_c == "{" else "]"
    for i in range(start, len(text)):
        ch = text[i]
        if esc:
            esc = False
            continue
        if ch == "\\":
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch == open_c:
            depth += 1
        elif ch == close_c:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return text[start:]


async def call_gemini_json(
    *,
    session_id: str,
    system_message: str,
    user_text: str,
    model: str = GEMINI_FLASH_MODEL,
    max_retries: int = 2,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Call Gemini and parse the response as JSON. Retries on JSON-parse errors.

    Returns:
        (parsed_json, meta) where meta includes latency_ms, model, raw_text.
    """
    api_key = os.getenv("EMERGENT_LLM_KEY")
    if not api_key:
        raise RuntimeError("EMERGENT_LLM_KEY missing in environment")

    last_err: Optional[Exception] = None
    raw_text = ""
    started = time.time()

    for attempt in range(max_retries + 1):
        try:
            chat = LlmChat(
                api_key=api_key,
                session_id=f"{session_id}-{attempt}",
                system_message=system_message,
            ).with_model("gemini", model)

            user_msg = UserMessage(text=user_text)
            response = await chat.send_message(user_msg)
            raw_text = response if isinstance(response, str) else str(response)
            json_text = _extract_json_object(raw_text)
            parsed = json.loads(json_text)
            latency_ms = int((time.time() - started) * 1000)
            return parsed, {
                "latency_ms": latency_ms,
                "model": model,
                "attempts": attempt + 1,
                "raw_preview": raw_text[:240],
            }
        except json.JSONDecodeError as e:
            last_err = e
            # nudge model harder on retry
            user_text = (
                user_text
                + "\n\nIMPORTANT: Your previous response was not valid JSON. "
                "Return ONLY a single valid JSON object. No markdown. No prose."
            )
            continue
        except Exception as e:  # bubble up other errors after attempts
            last_err = e
            if attempt == max_retries:
                break
            continue

    raise RuntimeError(
        f"Gemini call failed after {max_retries + 1} attempts: {last_err}"
    )
