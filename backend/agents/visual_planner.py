"""Visual Planner Agent — turns screenplay into image prompts + narration text."""
from __future__ import annotations

from typing import List, Tuple

from models import ParsedNarrative, Screenplay, VisualPlan
from agents.llm import call_gemini_json


SYSTEM = (
    "You are a VISUAL PLANNER agent for a multi-agent storyboard generator. "
    "Convert each screenplay block into a JSON visual plan whose 'image_prompt' "
    "is directly usable by a text-to-image model and whose 'narration' is "
    "directly usable by a TTS engine. Output ONLY valid JSON."
)


def _user_prompt(narrative: ParsedNarrative, screenplay: Screenplay) -> str:
    nar = narrative.model_dump_json(indent=2)
    sp = screenplay.model_dump_json(indent=2)
    return f"""
Build a visual plan for each screenplay block. Output JSON schema (and ONLY JSON):

{{
  "plans": [
    {{
      "scene_id": 1,
      "visual_style": "string (e.g. 'cinematic 35mm film, moody chiaroscuro')",
      "color_palette": "string (e.g. 'deep teal, amber, crushed black')",
      "camera_angle": "string (e.g. 'low-angle medium shot')",
      "transition_type": "cut | fade | dissolve | match-cut",
      "image_prompt": "rich, model-ready text-to-image prompt, 30-60 words, no camera person, no text overlays",
      "narration": "1-3 sentences of narrator/voice-over for this scene, present tense, no sound effects in brackets"
    }}
  ]
}}

Rules:
- One plan per screenplay block, same scene_id.
- Maintain a CONSISTENT visual style and color palette across all scenes (this is one film).
- The 'image_prompt' must be self-contained: include character description, setting, mood, lighting, camera language.
- The 'narration' must read smoothly aloud and reflect the scene's emotional beat. Do not include speaker labels.

NARRATIVE:
{nar}

SCREENPLAY:
{sp}
""".strip()


async def run(
    *, story_id: str, narrative: ParsedNarrative, screenplay: Screenplay
) -> Tuple[List[VisualPlan], dict]:
    parsed, meta = await call_gemini_json(
        session_id=f"visual-{story_id}",
        system_message=SYSTEM,
        user_text=_user_prompt(narrative, screenplay),
    )
    plans_raw = parsed.get("plans") or []
    plans: List[VisualPlan] = []
    for i, p in enumerate(plans_raw, start=1):
        p["scene_id"] = i
        p.setdefault("visual_style", "cinematic 35mm film, moody chiaroscuro")
        p.setdefault("color_palette", "deep teal, amber, crushed black")
        p.setdefault("camera_angle", "medium shot")
        p.setdefault("transition_type", "cut")
        p.setdefault("image_prompt", "")
        p.setdefault("narration", "")
        plans.append(VisualPlan(**p))
    return plans, meta
