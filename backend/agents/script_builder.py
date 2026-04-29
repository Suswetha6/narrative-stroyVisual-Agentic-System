"""Script Builder Agent — expands the parsed narrative into screenplay format."""
from __future__ import annotations

from typing import Tuple

from models import ParsedNarrative, Screenplay
from agents.llm import call_gemini_json


SYSTEM = (
    "You are a SCRIPT BUILDER agent. You convert a structured JSON narrative into a "
    "screenplay-format JSON usable by a director. Output ONLY valid JSON. Maintain "
    "consistent character names, screenplay slug-line conventions (INT./EXT. - "
    "LOCATION - TIME), tight action lines, and properly attributed dialogue."
)


def _user_prompt(narrative: ParsedNarrative) -> str:
    nar_json = narrative.model_dump_json(indent=2)
    return f"""
Expand this structured narrative into a screenplay JSON.

Output JSON schema (and ONLY JSON):
{{
  "title": "string",
  "logline": "1 sentence logline",
  "blocks": [
    {{
      "scene_id": 1,
      "slug_line": "INT. LOCATION - TIME (e.g. INT. LIGHTHOUSE - NIGHT)",
      "action": "2-4 short cinematic action sentences in present tense",
      "dialogue": [{{ "character": "NAME", "line": "..." }}]
    }}
  ]
}}

Rules:
- One block per narrative scene, same scene_id.
- Action lines must be in present tense, third person, vivid but lean.
- Dialogue character names in ALL CAPS.
- Do not invent new scenes; preserve order.

NARRATIVE JSON:
{nar_json}
""".strip()


async def run(
    *, story_id: str, narrative: ParsedNarrative
) -> Tuple[Screenplay, dict]:
    parsed, meta = await call_gemini_json(
        session_id=f"script-{story_id}",
        system_message=SYSTEM,
        user_text=_user_prompt(narrative),
    )
    parsed.setdefault("title", narrative.title)
    parsed.setdefault("logline", "")
    parsed.setdefault("blocks", [])
    # Ensure scene_ids align
    for i, b in enumerate(parsed["blocks"], start=1):
        b["scene_id"] = i
        b.setdefault("dialogue", [])
        b.setdefault("slug_line", "INT. SCENE - DAY")
        b.setdefault("action", "")
    return Screenplay(**parsed), meta
