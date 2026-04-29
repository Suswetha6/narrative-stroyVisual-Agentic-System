"""Narrative Parser Agent — converts raw input into structured JSON narrative."""
from __future__ import annotations

from typing import Tuple

from models import ParsedNarrative
from agents.llm import call_gemini_json


SYSTEM = (
    "You are a NARRATIVE PARSER for a film pre-production multi-agent pipeline. "
    "Your output is consumed by downstream agents and MUST be valid JSON only. "
    "Be deterministic, consistent, and faithful to the input. Do not invent "
    "characters or events that contradict the user's intent."
)


def _build_user_prompt(input_text: str, max_scenes: int, title_hint: str | None) -> str:
    title_clause = (
        f'Use this working title if it fits: "{title_hint}". ' if title_hint else ""
    )
    return f"""
Convert the following raw narrative input into a structured JSON object.

{title_clause}Output JSON schema (and ONLY JSON, no prose):
{{
  "title": "string",
  "genre": "string",
  "tone": "string (e.g. 'melancholic', 'taut sci-fi noir')",
  "characters": [
    {{ "name": "string", "role": "string (protagonist/antagonist/supporting)", "description": "1-2 sentences" }}
  ],
  "scenes": [
    {{
      "id": 1,
      "description": "1-3 sentences describing the scene action and setting",
      "dialogue": [{{ "character": "NAME", "line": "spoken line" }}],
      "mood": "single mood word",
      "duration_seconds": 5
    }}
  ],
  "pacing": "string description of pacing (e.g. 'slow burn -> fast climax')"
}}

Constraints:
- Produce between 3 and {max_scenes} scenes (favor {max_scenes}).
- Each scene's duration_seconds MUST be an integer between 4 and 8.
- If the input is dialogue-heavy, include rich dialogue arrays.
- If the input is ambiguous, make confident creative inferences and state a clear arc.
- Names in dialogue MUST be in ALL CAPS and match a character in 'characters'.
- Use temperature=0 thinking — same input must produce same structure.

RAW INPUT:
\"\"\"{input_text}\"\"\"
""".strip()


async def run(
    *, story_id: str, input_text: str, max_scenes: int, title_hint: str | None
) -> Tuple[ParsedNarrative, dict]:
    user_prompt = _build_user_prompt(input_text, max_scenes, title_hint)
    parsed, meta = await call_gemini_json(
        session_id=f"narr-{story_id}",
        system_message=SYSTEM,
        user_text=user_prompt,
    )

    # Defensive normalization
    scenes = parsed.get("scenes") or []
    for i, sc in enumerate(scenes, start=1):
        sc["id"] = i
        d = int(sc.get("duration_seconds", 5))
        sc["duration_seconds"] = max(4, min(8, d))
        sc.setdefault("dialogue", [])
        sc.setdefault("mood", "neutral")
    parsed["scenes"] = scenes[:max_scenes]
    parsed.setdefault("characters", [])
    parsed.setdefault("genre", "drama")
    parsed.setdefault("tone", "neutral")
    parsed.setdefault("pacing", "even")
    parsed.setdefault("title", "Untitled Story")

    narrative = ParsedNarrative(**parsed)
    return narrative, meta
