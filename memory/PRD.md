# Product Requirements Document — FILM/AGENT

_Multi-Agent AI Story-to-Video Pipeline_

## Problem Statement

Design and implement a multi-agent AI system that converts narrative input
(text or voice) into a visual story: a structured JSON narrative, a
screenplay, per-scene visual plans, a storyboard of generated images, and a
final video with narration. Built with a free, modular, reproducible,
fully-traceable architecture.

## User Personas

1. **Indie filmmakers / writers** — want to quickly prototype a film from a
   story sketch.
2. **AI engineers** — want to inspect how a multi-agent pipeline reasons;
   care about traces, JSON schemas, determinism.
3. **Educators / hobbyists** — want a clear demonstration of agentic
   orchestration with observable stages.

## Core Requirements (static)

- Six modular AI agents chained end-to-end:
  1. Narrative Parser (LLM, structured JSON, temperature = 0)
  2. Script Builder (LLM, screenplay format)
  3. Visual Planner (LLM, style + prompts)
  4. Image Generator (one image per scene)
  5. Text-to-Speech (narration per scene)
  6. Video Assembler (FFmpeg)
- Inputs: free-form text, voice (Whisper), or one of 3 predefined seeds.
- Full traceability: each agent emits start/success/error events with
  latency, model, and payload preview (`/api/stories/:id/trace`).
- Reproducibility: same input → same structured narrative (temp 0,
  JSON validation + retry logic).
- Serve final video, storyboard images, and audio as media.

## Tech Stack (chosen)

- **Backend:** FastAPI + MongoDB + Motor
- **LLMs:** Gemini 3 Flash (`gemini-3-flash-preview`) for all 3 reasoning
  agents, via Emergent Universal Key
- **Image:** Gemini Nano Banana (`gemini-3.1-flash-image-preview`)
- **TTS:** OpenAI `tts-1` (Emergent Universal Key)
- **STT:** OpenAI Whisper-1 (Emergent Universal Key)
- **Video:** FFmpeg (concat + fade transitions)
- **Frontend:** React 19 + React Router 7 + Tailwind + shadcn/ui +
  Lucide icons + Sonner toasts
- **Typography:** Outfit (display), IBM Plex Sans (body), JetBrains Mono
  (terminal), Courier Prime (screenplay)

## What's Been Implemented (2026-02-29)

- `/api/` health, `/api/seeds` (3 seeds: linear, ambiguous, dialogue-heavy)
- `POST /api/stories` kicks off the background pipeline
- `GET /api/stories/:id` returns full Story object with 6 stage statuses
- `GET /api/stories/:id/trace` chronological trace events
- `GET /api/stories/:id/screenplay`, `.../visual-plans` for sub-outputs
- `GET /api/stories` list, `/api/media/:story/:file` static media serve
  with path-traversal protection
- `POST /api/transcribe` for voice input
- Frontend:
  - Home with cinematic hero + composer + seed cards + recent runs
  - Story page with animated 6-node pipeline visualizer, 5 tabs
    (Video, Storyboard, Screenplay, JSON Narrative, Trace)
  - Library page with thumbnails + status
  - Voice recorder → Whisper transcription
- Storage layout: `/app/backend/storage/{story_id}/{scene_n.*|final.mp4}`
- MongoDB collections: `stories`, `traces` (datetime ISO serialized,
  `_id` excluded)
- Testing: 17/17 backend pytest pass, all FE flows verified via
  `testing_agent_v3` (iteration_1)

## Backlog

### P1 (next iteration)

- Add per-scene audio/image regeneration (re-roll a failed frame).
- Subtitles burned into final video from `narration` fields.
- Download full project bundle (zip of JSON + images + audio + video).
- Add a "sharing" URL / public viewer route.

### P2

- GPU-backed Stable Diffusion fallback option.
- Higher-quality `tts-1-hd` toggle.
- Multi-voice dialogue TTS (character-specific voices).
- Cost tracking in trace events (tokens in/out actual counts).
- Cache / deduplicate image prompts.

### P2 — creative

- Timeline editor to re-order or trim scenes before re-assembly.
- Multiple aspect ratios (9:16 vertical, 1:1 square exports).
- Auto-generated marketing poster from strongest scene.

## Known Limitations

- Pipeline is fully synchronous per story (~2-3 min for 3 scenes) — fine
  for single-user demo; needs a queue (Celery/Redis) for scale.
- Image generation returns JPEG; we now save with `.jpg` extension when
  appropriate.
- Trace events include preview/payload only (not full LLM raw output) to
  keep the trace UI responsive.
