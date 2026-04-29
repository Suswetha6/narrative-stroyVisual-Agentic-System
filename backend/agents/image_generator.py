"""Image generation agent — Gemini Nano Banana (gemini-3.1-flash-image-preview)."""
from __future__ import annotations

import base64
import os
import time
from pathlib import Path
from typing import Optional, Tuple

from emergentintegrations.llm.chat import LlmChat, UserMessage


MODEL_ID = "gemini-3.1-flash-image-preview"


async def generate_scene_image(
    *,
    story_id: str,
    scene_id: int,
    prompt: str,
    storage_root: Path,
    seed: Optional[int] = None,
) -> Tuple[Path, dict]:
    """Generate a single storyboard image and save to storage_root/<story>/scene_<id>.png."""
    api_key = os.getenv("EMERGENT_LLM_KEY")
    if not api_key:
        raise RuntimeError("EMERGENT_LLM_KEY missing")

    started = time.time()
    chat = LlmChat(
        api_key=api_key,
        session_id=f"img-{story_id}-{scene_id}",
        system_message="You are a cinematic storyboard image generator.",
    )
    chat.with_model("gemini", MODEL_ID).with_params(modalities=["image", "text"])

    full_prompt = (
        f"Generate a single cinematic storyboard frame.\n"
        f"Aspect ratio: 16:9.\n"
        f"Style: cinematic, photoreal, no text overlays, no captions.\n\n"
        f"Scene description: {prompt}"
    )

    msg = UserMessage(text=full_prompt)
    _, images = await chat.send_message_multimodal_response(msg)

    if not images:
        raise RuntimeError("Image generation returned no images")

    img = images[0]
    image_bytes = base64.b64decode(img["data"])

    # Pick a correct extension based on magic bytes / mime_type.
    mime = (img.get("mime_type") or "").lower()
    if image_bytes[:3] == b"\xff\xd8\xff" or "jpeg" in mime or "jpg" in mime:
        ext = "jpg"
    elif image_bytes[:8] == b"\x89PNG\r\n\x1a\n" or "png" in mime:
        ext = "png"
    elif image_bytes[:4] == b"RIFF" and image_bytes[8:12] == b"WEBP":
        ext = "webp"
    else:
        ext = "png"

    out_dir = storage_root / story_id
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"scene_{scene_id}.{ext}"
    out_path.write_bytes(image_bytes)

    latency_ms = int((time.time() - started) * 1000)
    return out_path, {
        "latency_ms": latency_ms,
        "model": MODEL_ID,
        "mime_type": img.get("mime_type"),
        "bytes": len(image_bytes),
    }
