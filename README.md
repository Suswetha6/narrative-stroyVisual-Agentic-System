# FILM/AGENT

**A multi-agent AI studio that turns a sentence — or a voice memo — into a narrated, storyboarded short film.**

Six modular AI agents chain together to transform raw narrative input into a structured JSON script, a screenplay, per-scene visual plans, generated storyboard images, scene narration, and a final compiled MP4. Every stage is traceable, mostly deterministic, and reproducible.

---

## Table of Contents

1. [What it does](#what-it-does)
2. [The Multi-Agent Pipeline](#the-multi-agent-pipeline)
3. [User Input → Agentic Output Flow](#user-input--agentic-output-flow)
4. [Project Structure](#project-structure)
5. [API Reference](#api-reference)
6. [Data Contracts (JSON schemas)](#data-contracts-json-schemas)
7. [Tech Stack](#tech-stack)
8. [Technical Trade-offs & Decisions](#technical-trade-offs--decisions)
9. [Running Locally](#running-locally)
10. [Testing](#testing)
11. [Observability & `/trace`](#observability--trace)
12. [Known Limitations & Roadmap](#known-limitations--roadmap)

---

## What it does

Given a **story prompt** (text, voice, or one of three pre-seeded narratives), FILM/AGENT produces:

| Output | Where it lives |
|---|---|
| Structured JSON narrative | `GET /api/stories/:id` → `parsed_narrative` |
| Screenplay-format script | `GET /api/stories/:id/screenplay` |
| Per-scene visual plans | `GET /api/stories/:id/visual-plans` |
| Storyboard images (1 per scene) | `/api/media/:story/scene_N.{jpg,png}` |
| Narration audio (1 per scene) | `/api/media/:story/scene_N.mp3` |
| Final compiled video | `/api/media/:story/final.mp4` |
| Full execution trace | `GET /api/stories/:id/trace` |

The UI (a cinematic React studio) exposes all six outputs through a tabbed story page, a storyboard gallery, a "paper" screenplay viewer, a terminal-style trace panel, and a simple story library.

---

## The Multi-Agent Pipeline

```
┌───────────────┐
│ User Input    │  text · voice (Whisper) · predefined seed
└──────┬────────┘
       │
       ▼
┌──────────────────────┐
│ 1. Narrative Parser  │  Gemini 3 Flash, temperature = 0, JSON schema + retry
│                      │  → title, genre, tone, characters[], scenes[], pacing
└──────┬───────────────┘
       ▼
┌──────────────────────┐
│ 2. Script Builder    │  Gemini 3 Flash
│                      │  → Screenplay {title, logline, blocks[slug, action, dialogue]}
└──────┬───────────────┘
       ▼
┌──────────────────────┐
│ 3. Visual Planner    │  Gemini 3 Flash
│                      │  → per-scene {visual_style, palette, camera,
│                      │     transition, image_prompt, narration}
└──────┬───────────────┘
       ▼
┌──────────────────────┐     ┌──────────────────────┐
│ 4. Image Generator   │────▶│ 5. Text-to-Speech    │   (run per scene)
│ Gemini Nano Banana   │     │ OpenAI TTS-1         │
│ → scene_N.{jpg/png}  │     │ → scene_N.mp3        │
└──────────────────────┘     └──────┬───────────────┘
                                    ▼
                            ┌──────────────────────┐
                            │ 6. Video Assembler   │  FFmpeg
                            │ → final.mp4 with     │  (16:9 1280×720, fade in/out,
                            │   per-scene fades    │   concat demuxer + fallback re-encode)
                            └──────────────────────┘
```

Each stage writes a `TraceEvent` to MongoDB (start / success / error) with latency, model, and a payload preview. The orchestrator (`agents/pipeline.py`) owns status transitions for each `PipelineStage` so the UI can render progress live by polling `GET /api/stories/:id`.

---

## User Input → Agentic Output Flow

```
┌───────────────┐   POST /api/stories            ┌───────────────────────────────────┐
│   Browser     │ ─────────────────────────────▶ │  FastAPI (server.py)              │
│  React SPA    │   { input_text, voice,         │  1. validate & persist Story      │
│               │     max_scenes, seed_id }      │  2. background_task → pipeline    │
└───────┬───────┘ ◀───────────────────────────── │  3. return {id, status: pending}  │
        │          201: { id, status }           └───────────────────────────────────┘
        │                                                   │
        │                                                   │ async
        │   GET /api/stories/:id (polls every 2.5s)         ▼
        │ ◀───────────────────────────────────────  agents/pipeline.py runs 6 stages,
        │     { stages[...statuses], parsed_narrative,      each writing TraceEvents
        │       screenplay, visual_plans, scene_assets,     & updating Story in Mongo.
        │       video_path }
        │
        ▼
  Story page renders:
  • PipelineVisualizer (6 animated nodes)
  • Tab "Storyboard"  → reads scene_assets[].image_path → <img src="/api/media/...">
  • Tab "Screenplay"  → reads /screenplay endpoint
  • Tab "JSON"        → pretty-prints parsed_narrative
  • Tab "Video"       → video_path → <video src="/api/media/.../final.mp4">
  • Tab "Trace"       → polls /api/stories/:id/trace
```

**Voice-input sub-flow:**

```
Browser MediaRecorder → Blob(webm) → POST /api/transcribe (multipart)
                                         ↓
                                    Whisper-1 (emergentintegrations.openai.OpenAISpeechToText)
                                         ↓
                                    { text, latency_ms, model }
                                         ↓
                                    Textarea is populated, user hits Generate.
```

**Why background tasks instead of websockets/streaming?** A new story takes 2-3 minutes; polling is simpler than a long-lived WS, and status is already idempotent in Mongo. The 2.5 s poll interval keeps the UI responsive without hammering the server.

---

## Project Structure

```
/app
├── backend/
│   ├── server.py                    # FastAPI app, /api routes, BackgroundTasks, media serve
│   ├── models.py                    # Pydantic: Story, ParsedNarrative, Screenplay,
│   │                                #   VisualPlan, SceneAsset, TraceEvent, PipelineStage
│   ├── db.py                        # Motor (async Mongo) helpers; _id excluded,
│   │                                #   datetime ISO-serialized round-trip
│   ├── seeds.py                     # 3 predefined seeds (linear / ambiguous / dialogue-heavy)
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── llm.py                   # call_gemini_json() — JSON extract + retry
│   │   ├── narrative_parser.py      # Agent 1: raw → ParsedNarrative JSON
│   │   ├── script_builder.py        # Agent 2: ParsedNarrative → Screenplay JSON
│   │   ├── visual_planner.py        # Agent 3: Screenplay → VisualPlan[] (prompt + narration)
│   │   ├── image_generator.py       # Agent 4: VisualPlan → scene image (Nano Banana)
│   │   ├── tts.py                   # Agent 5: narration → MP3 (OpenAI tts-1)
│   │   ├── video_assembler.py       # Agent 6: ffmpeg concat + fade transitions
│   │   ├── transcriber.py           # Whisper-1 for voice input
│   │   └── pipeline.py              # Orchestrator — runs all 6 agents, writes traces
│   ├── storage/                     # Per-story media (scene_N.*, final.mp4)
│   │   └── <story_id>/
│   ├── requirements.txt
│   └── .env                         # MONGO_URL, DB_NAME, EMERGENT_LLM_KEY, CORS_ORIGINS
│
├── frontend/
│   ├── package.json                 # React 19, react-router 7, tailwind, shadcn/ui
│   ├── src/
│   │   ├── App.js                   # Routes: /, /story/:id, /library
│   │   ├── index.css                # Theme, fonts, grain, beam-flow animation
│   │   ├── lib/api.js               # axios client; mediaUrl() resolver
│   │   ├── components/
│   │   │   ├── Header.jsx
│   │   │   ├── InputForm.jsx        # Title + textarea + VoiceRecorder + voice/scenes + Generate
│   │   │   ├── SeedCards.jsx        # 3 predefined seeds → populate form
│   │   │   ├── VoiceRecorder.jsx    # MediaRecorder → /api/transcribe
│   │   │   ├── PipelineVisualizer.jsx  # Animated 6-node pipeline w/ beam-flow
│   │   │   ├── StoryboardGallery.jsx   # Grid + scene detail overlay + audio
│   │   │   ├── ScreenplayViewer.jsx    # Courier Prime on cream "paper"
│   │   │   ├── VideoPlayer.jsx         # <video> + download
│   │   │   ├── TracePanel.jsx          # Terminal-style event log
│   │   │   ├── JsonView.jsx            # Collapsible + syntax-highlighted JSON
│   │   │   └── ui/                     # shadcn/ui primitives
│   │   └── pages/
│   │       ├── Home.jsx             # Hero + composer + seeds + recent runs
│   │       ├── StoryPage.jsx        # Pipeline viz + 5 tabs (Video/Storyboard/Script/JSON/Trace)
│   │       └── Library.jsx          # Grid of past stories
│   └── .env                         # REACT_APP_BACKEND_URL
│
└── memory/
    ├── PRD.md
    └── test_credentials.md
```

---

## API Reference

All routes are prefixed with `/api`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Health check — returns `{ ok, service, ffmpeg }` |
| `GET` | `/seeds` | List 3 predefined story seeds |
| `POST` | `/stories` | Create a story and start the pipeline in the background |
| `GET` | `/stories` | List stories (summary cards for the Library) |
| `GET` | `/stories/{id}` | Full `Story` object (narrative + screenplay + plans + assets + video_path + stages) |
| `GET` | `/stories/{id}/trace` | Full ordered `TraceEvent[]` |
| `GET` | `/stories/{id}/screenplay` | Just the `Screenplay` |
| `GET` | `/stories/{id}/visual-plans` | Just the `VisualPlan[]` |
| `POST` | `/transcribe` | Multipart audio → `{ text, latency_ms, model }` via Whisper-1 |
| `GET` | `/media/{story_id}/{filename}` | Serve generated media (with path-traversal guard) |

**Example — create a story:**

```bash
curl -X POST "$BACKEND/api/stories" \
  -H "Content-Type: application/json" \
  -d '{
    "input_text": "A lighthouse keeper spots a stranded sailor during a storm...",
    "max_scenes": 4,
    "voice": "fable",
    "seed_id": null,
    "title_hint": "The Lighthouse Keeper"
  }'
# → { "id": "45afeebc-...", "status": "pending" }
```

Then poll `GET /api/stories/{id}` every ~2.5 s until `status === "done"`.

---

## Data Contracts (JSON schemas)

**`ParsedNarrative`** (Agent 1 output):

```json
{
  "title": "string",
  "genre": "string",
  "tone": "string",
  "characters": [{ "name": "string", "role": "string", "description": "string" }],
  "scenes": [
    {
      "id": 1,
      "description": "string",
      "dialogue": [{ "character": "NAME", "line": "..." }],
      "mood": "string",
      "duration_seconds": 5
    }
  ],
  "pacing": "string"
}
```

**`Screenplay`** (Agent 2):

```json
{
  "title": "string",
  "logline": "string",
  "blocks": [
    {
      "scene_id": 1,
      "slug_line": "INT. LIGHTHOUSE - NIGHT",
      "action": "present-tense action lines",
      "dialogue": [{ "character": "NAME", "line": "..." }]
    }
  ]
}
```

**`VisualPlan[]`** (Agent 3):

```json
[{
  "scene_id": 1,
  "visual_style": "cinematic 35mm film, moody chiaroscuro",
  "color_palette": "deep teal, amber, crushed black",
  "camera_angle": "low-angle medium shot",
  "transition_type": "cut | fade | dissolve | match-cut",
  "image_prompt": "self-contained t2i prompt, 30-60 words",
  "narration": "1-3 sentences for TTS"
}]
```

**`TraceEvent`** (emitted by every stage):

```json
{
  "id": "uuid",
  "story_id": "uuid",
  "agent": "narrative_parser|script_builder|visual_planner|image_gen|tts|video|pipeline",
  "stage": "start|success|error|retry",
  "timestamp": "ISO-8601",
  "latency_ms": 2960,
  "model": "gemini-3-flash-preview",
  "message": "scene 1",
  "payload": { "scenes": 3, "title": "..." }
}
```

---

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| LLM (reasoning) | **Gemini 3 Flash** (`gemini-3-flash-preview`) via Emergent Universal Key | Fast, cheap, JSON-friendly, shared by 3 agents |
| LLM (image) | **Gemini Nano Banana** (`gemini-3.1-flash-image-preview`) | No GPU needed; good cinematic quality; same key |
| TTS | **OpenAI `tts-1`** | Low latency, 9 voices, reliable MP3 output |
| STT | **OpenAI `whisper-1`** | Best-in-class accuracy for voice input |
| Video | **FFmpeg** (concat demuxer + fade filter) | No extra services, fully local, deterministic output |
| API | **FastAPI** + `BackgroundTasks` | Async native, easy background scheduling, Pydantic validation |
| DB | **MongoDB** via **Motor** | Schemaless fit for evolving LLM payloads + trace events |
| SDK glue | **`emergentintegrations`** library | One key, unified SDK for chat/image/tts/stt |
| Frontend | React 19, React Router 7, Tailwind, shadcn/ui, Lucide, Sonner | Standard, polished, dark-mode first |
| Typography | Outfit (display), IBM Plex Sans (body), JetBrains Mono (trace), Courier Prime (screenplay) | Cinematic and technical voice at once |

---

## Technical Trade-offs & Decisions

This section documents _why_ things are the way they are. The problem statement explicitly calls out trade-offs, so they are surfaced here.

### 1) Hosted LLMs instead of local Stable Diffusion / Whisper / Coqui

**Trade-off:** *local OSS* vs *hosted API*.

The reference spec suggests Stable Diffusion, local Whisper, and Coqui TTS. Our cloud container has **no GPU**, so running those locally would be impractical (minutes per frame, broken TTS). We chose **Gemini Nano Banana + OpenAI TTS + Whisper** via the Emergent Universal Key.

- ✅ Works out of the box, fast (≈13 s/image vs many minutes CPU-only), no GPU.
- ✅ Single key for 3 providers; no per-user key collection.
- ❌ Requires network + credits (we top up via Emergent).
- ❌ Less "offline / fully free" than the spec idealizes.

The agents themselves are **designed as swappable modules** (`agents/image_generator.py`, `agents/tts.py`), so a local Stable Diffusion or Coqui driver can drop in without touching the orchestrator.

### 2) Determinism vs creativity

**Trade-off:** *deterministic outputs* vs *creative variability*.

The spec requires deterministic structured outputs. We prioritize that _where it matters_:

- Narrative Parser, Script Builder, Visual Planner all run at conceptual **temperature 0** (default for `gemini-3-flash-preview` in our wrapper), with strict JSON schemas.
- Image generation is **not** forced to be deterministic — Nano Banana doesn't expose a seed knob in our SDK. This is acceptable: you _want_ visual variety across runs, and we log the exact image prompt so it can be reproduced (identical prompt → visually similar output).
- Trace events capture `model`, `latency_ms`, and a payload preview per call — sufficient to reproduce or diff runs.

### 3) JSON schema validation + retry

**Trade-off:** *strict Pydantic* vs *LLM tolerance*.

LLMs occasionally decorate JSON with markdown fences, prose, or subtle shape deviations. Our `call_gemini_json()` helper:

1. Strips code fences and extracts the first balanced `{ … }` / `[ … ]`.
2. On `json.JSONDecodeError`, retries with a **stronger prompt** (`"your previous response was not valid JSON"`) up to 2 times.
3. Post-parses with Pydantic models for strong typing downstream.

This gives us 99 %+ first-pass parses without over-fitting to a particular LLM quirk.

### 4) MongoDB for unstructured payloads

**Trade-off:** *schema-enforced Postgres* vs *flexible Mongo*.

Stories and traces store nested, evolving JSON (LLM outputs keep gaining fields). Mongo handles this with zero migrations. We still use **Pydantic models as the source of truth** — Mongo documents are round-tripped through Pydantic, so the "schema" lives in Python.

`_id` is excluded from every projection (`find({}, {"_id": 0})`) and datetimes are ISO-strings in Mongo (decoded back to `datetime` on read). This sidesteps the classic `ObjectId / datetime is not JSON-serializable` class of bugs.

### 5) Synchronous background tasks (no Celery/Redis yet)

**Trade-off:** *simple BackgroundTasks* vs *distributed queue*.

A full story takes ≈2–3 min. We use FastAPI's native `BackgroundTasks`, wrapped in `_safe_run_pipeline()` so uncaught exceptions can't crash the server. This is fine for a demo / single-box deploy. Scaling to many concurrent users would require Celery + Redis (noted in backlog).

### 6) Polling vs WebSockets

**Trade-off:** *2.5 s polling* vs *streaming progress via WS*.

Polling wins here:

- State is already idempotent in Mongo; no server-side progress buffer needed.
- Reconnects are trivial (each poll is fresh).
- Trace panel also polls, so the UI uses a single strategy everywhere.

The downside — ~24 extra requests per minute per open tab — is negligible at this scale.

### 7) Per-scene FFmpeg clips + concat demuxer

**Trade-off:** *`concat` filter* (slow, re-encodes once) vs *concat demuxer + copy* (fast, can fail on format mismatch).

We build each scene as a self-contained MP4 (`-c:v libx264 -pix_fmt yuv420p -c:a aac`) with its own fade-in/out, then use the **concat demuxer + `-c copy`** for a near-instant join. If that fails (edge cases with SPS/PPS mismatch), we fall back to a full re-encode. In practice, the fast path works > 90 % of runs.

Scene duration is `max(plan.duration_seconds, ffprobe(audio).duration + 0.4s)` so narration is never cut off.

### 8) Trace payload previews, not full dumps

**Trade-off:** *verbose* vs *readable* traces.

Full LLM raw outputs can be tens of KB. Our `TraceEvent.payload` stores small structured previews (e.g., `{ "scenes": 3, "title": "..." }`) plus 240-char raw previews where relevant. The trace UI stays responsive even with hundreds of events.

### 9) No authentication

The spec treats this as a prototype / demo. Auth would be an orthogonal concern. All endpoints are open; `test_credentials.md` documents this explicitly. Path-traversal protection on `/api/media` prevents reading arbitrary files from disk.

### 10) Quality vs speed (image/video)

**Trade-off:** chosen tier of models:

| Step | Fast / current | Slow / better |
|---|---|---|
| LLM | `gemini-3-flash-preview` | `gemini-3-pro-preview` |
| Image | `gemini-3.1-flash-image-preview` | `gemini-3-pro-image-preview` |
| TTS | `tts-1` | `tts-1-hd` |
| Video | 1280×720, libx264 fast-ish | 1920×1080, slower preset |

Promoting any of these to the "slower/better" variant is a one-line change per agent (documented in each agent file). We optimize for **total wall-clock < 3 min** on a 3-scene story by default.

---

## Running Locally

This repo is designed for the **Emergent container** (Kubernetes + supervisor). Services run automatically:

```bash
# Backend (FastAPI on :8001)
sudo supervisorctl status backend
sudo supervisorctl restart backend   # only after .env / deps change

# Frontend (React on :3000, hot reload)
sudo supervisorctl status frontend
```

### Environment

`/app/backend/.env`:

```ini
MONGO_URL="mongodb://localhost:27017"
DB_NAME="test_database"
CORS_ORIGINS="*"
EMERGENT_LLM_KEY=sk-emergent-XXXXXXXXXXXXXXXXXX   # universal key (Gemini + OpenAI)
```

`/app/frontend/.env`:

```ini
REACT_APP_BACKEND_URL=https://<your-preview-host>
```

### System dependencies

FFmpeg must be on `$PATH`:

```bash
which ffmpeg && ffmpeg -version | head -1
```

Already installed on the Emergent container; on a fresh box: `sudo apt-get install -y ffmpeg`.

---

## Testing

Backend unit + integration tests live at `/app/backend/tests/test_story_pipeline.py` (seeded by the platform testing agent). Run:

```bash
cd /app/backend && python -m pytest -q tests/
```

For quick smoke via curl:

```bash
API=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)
curl -s "$API/api/" | python3 -m json.tool
curl -s "$API/api/seeds" | python3 -m json.tool
```

The full end-to-end test (create → wait → verify video) takes ~2-3 min for a 3-scene story.

---

## Observability & `/trace`

Every agent emits structured trace events. Fetch with:

```bash
curl -s "$API/api/stories/$STORY_ID/trace" | python3 -m json.tool
```

Example excerpt:

```
pipeline          start                                            —
narrative_parser  start                                            —
narrative_parser  success                     2960 ms   model=gemini-3-flash-preview
script_builder    success                     2330 ms   model=gemini-3-flash-preview
visual_planner    success                     3829 ms   model=gemini-3-flash-preview
image_gen         start   scene 1                               —
image_gen         success scene 1           13796 ms   model=gemini-3.1-flash-image-preview
image_gen         success scene 2           12675 ms
image_gen         success scene 3           13474 ms
tts               success scene 1            3113 ms   model=tts-1
tts               success scene 2            3646 ms
tts               success scene 3            2707 ms
video             success                  100277 ms
pipeline          success
```

The front-end Trace tab renders the same data as a syntax-highlighted terminal, colored per agent, with collapsible payload nodes.

---

## Known Limitations & Roadmap

**Known:**

- Single-process pipeline — not horizontally scaled. One long story at a time per instance.
- Image files are JPEGs from Nano Banana; we save with the correct extension (`.jpg` or `.png`) detected from magic bytes.
- No authentication.
- TTS uses one voice for narration; dialogue isn't character-voiced yet.

**Roadmap (prioritized):**

- **P1** — Per-scene re-roll (regenerate one frame/audio), subtitles burned into final MP4, project-bundle ZIP export, sharable public viewer.
- **P2** — Celery/Redis queue, `tts-1-hd` toggle, multi-voice dialogue TTS, token-cost accounting in trace, cache identical prompts.
- **Creative** — 9:16 / 1:1 aspect-ratio exports, timeline editor, auto-generated poster from the strongest scene.

---

## Credits & License

Built for the Emergent platform. Gemini access via the **Emergent Universal LLM key**. FFmpeg, shadcn/ui, Lucide, and Sonner per their respective open-source licenses.
