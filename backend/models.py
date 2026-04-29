"""Pydantic data models for the Story-to-Video pipeline."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


# -------- Inputs --------

class StoryCreateRequest(BaseModel):
    """Request to start a new story generation."""
    input_text: str = Field(..., min_length=10, max_length=5000)
    title_hint: Optional[str] = None
    seed_id: Optional[str] = None  # tag to remember which seed (if any)
    voice: str = Field(default="fable")  # OpenAI TTS voice
    max_scenes: int = Field(default=4, ge=2, le=6)


# -------- Narrative schema (output of Narrative Parser Agent) --------

class Character(BaseModel):
    name: str
    role: str
    description: str


class DialogueLine(BaseModel):
    character: str
    line: str


class NarrativeScene(BaseModel):
    id: int
    description: str
    dialogue: List[DialogueLine] = Field(default_factory=list)
    mood: str
    duration_seconds: int = Field(ge=2, le=15)


class ParsedNarrative(BaseModel):
    title: str
    genre: str
    tone: str
    characters: List[Character]
    scenes: List[NarrativeScene]
    pacing: str


# -------- Screenplay schema (output of Script Builder Agent) --------

class ScreenplayBlock(BaseModel):
    scene_id: int
    slug_line: str  # e.g., "INT. SPACE STATION - NIGHT"
    action: str
    dialogue: List[DialogueLine] = Field(default_factory=list)


class Screenplay(BaseModel):
    title: str
    logline: str
    blocks: List[ScreenplayBlock]


# -------- Visual Plan schema (output of Visual Planner Agent) --------

class VisualPlan(BaseModel):
    scene_id: int
    visual_style: str
    color_palette: str
    camera_angle: str
    transition_type: str
    image_prompt: str
    narration: str  # text used for TTS


class VisualPlanList(BaseModel):
    plans: List[VisualPlan]


# -------- Generated assets (per scene) --------

class SceneAsset(BaseModel):
    scene_id: int
    image_path: Optional[str] = None  # /api/media/...
    audio_path: Optional[str] = None
    duration_seconds: int = 5
    image_prompt: Optional[str] = None
    seed: Optional[int] = None


# -------- Trace logs (full traceability) --------

class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    story_id: str
    agent: str  # narrative_parser | script_builder | visual_planner | image_gen | tts | video | transcriber | pipeline
    stage: str  # start | success | error | retry
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: Optional[int] = None
    model: Optional[str] = None
    tokens_in: Optional[int] = None
    tokens_out: Optional[int] = None
    message: str = ""
    payload: Optional[Dict[str, Any]] = None  # JSON snippet


# -------- Story state --------

PipelineStatus = Literal["pending", "running", "done", "error"]
StageName = Literal[
    "narrative_parser",
    "script_builder",
    "visual_planner",
    "image_gen",
    "tts",
    "video",
]


class PipelineStage(BaseModel):
    name: StageName
    status: PipelineStatus = "pending"
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    error: Optional[str] = None


class Story(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = "Untitled"
    input_text: str
    seed_id: Optional[str] = None
    voice: str = "fable"
    max_scenes: int = 4

    status: PipelineStatus = "pending"
    error: Optional[str] = None

    stages: List[PipelineStage] = Field(default_factory=lambda: [
        PipelineStage(name="narrative_parser"),
        PipelineStage(name="script_builder"),
        PipelineStage(name="visual_planner"),
        PipelineStage(name="image_gen"),
        PipelineStage(name="tts"),
        PipelineStage(name="video"),
    ])

    parsed_narrative: Optional[ParsedNarrative] = None
    screenplay: Optional[Screenplay] = None
    visual_plans: List[VisualPlan] = Field(default_factory=list)
    scene_assets: List[SceneAsset] = Field(default_factory=list)
    video_path: Optional[str] = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StorySummary(BaseModel):
    id: str
    title: str
    status: PipelineStatus
    created_at: datetime
    thumbnail: Optional[str] = None
    seed_id: Optional[str] = None


class StorySeed(BaseModel):
    id: str
    label: str
    category: str  # linear | ambiguous | dialogue-heavy
    text: str
