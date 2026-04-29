"""Text-to-Speech agent — OpenAI TTS (tts-1)."""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Tuple

from emergentintegrations.llm.openai import OpenAITextToSpeech


MODEL_ID = "tts-1"
ALLOWED_VOICES = {"alloy", "ash", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"}


async def generate_scene_audio(
    *,
    story_id: str,
    scene_id: int,
    text: str,
    voice: str,
    storage_root: Path,
) -> Tuple[Path, dict]:
    """Generate narration audio for a scene; saves as MP3."""
    api_key = os.getenv("EMERGENT_LLM_KEY")
    if not api_key:
        raise RuntimeError("EMERGENT_LLM_KEY missing")

    if voice not in ALLOWED_VOICES:
        voice = "fable"

    # OpenAI TTS limit: 4096 chars
    text = (text or "").strip() or "Silence."
    if len(text) > 4000:
        text = text[:4000]

    started = time.time()
    tts = OpenAITextToSpeech(api_key=api_key)
    audio_bytes = await tts.generate_speech(
        text=text,
        model=MODEL_ID,
        voice=voice,
        response_format="mp3",
    )

    out_dir = storage_root / story_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"scene_{scene_id}.mp3"
    out_path.write_bytes(audio_bytes)

    latency_ms = int((time.time() - started) * 1000)
    return out_path, {
        "latency_ms": latency_ms,
        "model": MODEL_ID,
        "voice": voice,
        "chars": len(text),
        "bytes": len(audio_bytes),
    }
