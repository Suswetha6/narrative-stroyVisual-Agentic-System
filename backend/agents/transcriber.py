"""Speech-to-text agent — OpenAI Whisper-1."""
from __future__ import annotations

import io
import os
import time
from typing import Tuple

from emergentintegrations.llm.openai import OpenAISpeechToText


MODEL_ID = "whisper-1"


async def transcribe_audio(
    *, audio_bytes: bytes, filename: str = "audio.webm"
) -> Tuple[str, dict]:
    """Transcribe audio bytes to text using Whisper."""
    api_key = os.getenv("EMERGENT_LLM_KEY")
    if not api_key:
        raise RuntimeError("EMERGENT_LLM_KEY missing")

    started = time.time()
    stt = OpenAISpeechToText(api_key=api_key)

    buf = io.BytesIO(audio_bytes)
    buf.name = filename

    response = await stt.transcribe(
        file=buf,
        model=MODEL_ID,
        response_format="json",
    )

    text = getattr(response, "text", None) or str(response)
    latency_ms = int((time.time() - started) * 1000)
    return text.strip(), {
        "latency_ms": latency_ms,
        "model": MODEL_ID,
        "bytes": len(audio_bytes),
    }
