"""Multi-Agent Story-to-Video FastAPI server."""
from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from starlette.middleware.cors import CORSMiddleware


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

# Local imports must come AFTER load_dotenv since they read env vars
from models import (  # noqa: E402
    Screenplay,
    Story,
    StoryCreateRequest,
    StorySeed,
    StorySummary,
    TraceEvent,
    VisualPlan,
)
from seeds import SEEDS, get_seed  # noqa: E402
from db import (  # noqa: E402
    get_story,
    list_stories,
    list_traces,
    save_story,
)
from agents.pipeline import run_pipeline  # noqa: E402
from agents.transcriber import transcribe_audio  # noqa: E402


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


STORAGE_ROOT = ROOT_DIR / "storage"
STORAGE_ROOT.mkdir(exist_ok=True)


app = FastAPI(title="Multi-Agent Story-to-Video API")
api_router = APIRouter(prefix="/api")


class HealthResponse(BaseModel):
    ok: bool
    service: str
    ffmpeg: bool


class StoryCreateResponse(BaseModel):
    id: str
    status: str


class TranscribeResponse(BaseModel):
    text: str
    latency_ms: int
    model: str


@api_router.get("/", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        ok=True,
        service="story-to-video",
        ffmpeg=shutil.which("ffmpeg") is not None,
    )


@api_router.get("/seeds", response_model=List[StorySeed])
async def get_seeds() -> List[StorySeed]:
    return SEEDS


@api_router.post("/stories", response_model=StoryCreateResponse)
async def create_story(
    req: StoryCreateRequest, background: BackgroundTasks
) -> StoryCreateResponse:
    seed = get_seed(req.seed_id) if req.seed_id else None
    title_hint = req.title_hint or (seed.label if seed else None)

    story = Story(
        input_text=req.input_text,
        seed_id=req.seed_id,
        voice=req.voice,
        max_scenes=req.max_scenes,
        title=title_hint or "Untitled",
        status="pending",
    )
    await save_story(story)
    background.add_task(_safe_run_pipeline, story.id)
    return StoryCreateResponse(id=story.id, status="pending")


async def _safe_run_pipeline(story_id: str) -> None:
    try:
        await run_pipeline(story_id, STORAGE_ROOT)
    except Exception:
        logger.exception("pipeline crashed for %s", story_id)


@api_router.get("/stories", response_model=List[StorySummary])
async def get_stories() -> List[StorySummary]:
    return await list_stories()


@api_router.get("/stories/{story_id}", response_model=Story)
async def get_story_detail(story_id: str) -> Story:
    story = await get_story(story_id)
    if not story:
        raise HTTPException(404, "Story not found")
    return story


@api_router.get("/stories/{story_id}/trace", response_model=List[TraceEvent])
async def get_story_trace(story_id: str) -> List[TraceEvent]:
    story = await get_story(story_id)
    if not story:
        raise HTTPException(404, "Story not found")
    return await list_traces(story_id)


@api_router.get("/stories/{story_id}/screenplay", response_model=Screenplay)
async def get_screenplay(story_id: str) -> Screenplay:
    story = await get_story(story_id)
    if not story or not story.screenplay:
        raise HTTPException(404, "Screenplay not ready")
    return story.screenplay


@api_router.get("/stories/{story_id}/visual-plans", response_model=List[VisualPlan])
async def get_visual_plans(story_id: str) -> List[VisualPlan]:
    story = await get_story(story_id)
    if not story:
        raise HTTPException(404, "Story not found")
    return story.visual_plans


@api_router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe(file: UploadFile = File(...)) -> TranscribeResponse:
    if file.size and file.size > 25 * 1024 * 1024:
        raise HTTPException(413, "Audio too large (>25MB)")
    raw = await file.read()
    try:
        text, meta = await transcribe_audio(
            audio_bytes=raw, filename=file.filename or "audio.webm"
        )
    except Exception as e:
        logger.exception("transcribe failed")
        raise HTTPException(500, f"Transcription failed: {e}")
    return TranscribeResponse(
        text=text, latency_ms=meta["latency_ms"], model=meta["model"]
    )


@api_router.get("/media/{story_id}/{filename}")
async def serve_media(story_id: str, filename: str):
    safe = STORAGE_ROOT / story_id / filename
    try:
        safe.resolve().relative_to(STORAGE_ROOT.resolve())
    except ValueError:
        raise HTTPException(400, "Invalid path")
    if not safe.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(str(safe))


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
