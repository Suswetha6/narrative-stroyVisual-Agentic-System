"""Pipeline orchestrator — runs all agents in sequence with full traceability."""
from __future__ import annotations

import asyncio
import logging
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from models import (
    PipelineStage,
    SceneAsset,
    Story,
    TraceEvent,
)
from db import add_trace, save_story
from agents import (
    narrative_parser,
    script_builder,
    visual_planner,
    image_generator,
    tts as tts_agent,
    video_assembler,
)


logger = logging.getLogger(__name__)


def _stage(story: Story, name: str) -> PipelineStage:
    for s in story.stages:
        if s.name == name:
            return s
    raise KeyError(name)


async def _trace(
    story_id: str,
    agent: str,
    stage: str,
    *,
    message: str = "",
    payload: Dict[str, Any] | None = None,
    latency_ms: int | None = None,
    model: str | None = None,
) -> None:
    await add_trace(TraceEvent(
        story_id=story_id,
        agent=agent,
        stage=stage,
        message=message,
        payload=payload,
        latency_ms=latency_ms,
        model=model,
    ))


async def _mark_stage(
    story: Story, name: str, status: str, error: str | None = None
) -> None:
    st = _stage(story, name)
    st.status = status  # type: ignore[assignment]
    now = datetime.now(timezone.utc)
    if status == "running":
        st.started_at = now
    if status in ("done", "error"):
        st.finished_at = now
    if error:
        st.error = error
    await save_story(story)


async def run_pipeline(story_id: str, storage_root: Path) -> None:
    """Run the full multi-agent pipeline for a single story."""
    from db import get_story  # avoid cycles

    story = await get_story(story_id)
    if not story:
        logger.error("Pipeline: story %s not found", story_id)
        return

    story.status = "running"
    await save_story(story)
    await _trace(story_id, "pipeline", "start", message="pipeline starting")

    try:
        # ---------- 1. Narrative Parser ----------
        await _mark_stage(story, "narrative_parser", "running")
        await _trace(story_id, "narrative_parser", "start")
        t0 = time.time()
        narrative, meta = await narrative_parser.run(
            story_id=story_id,
            input_text=story.input_text,
            max_scenes=story.max_scenes,
            title_hint=story.title if story.title != "Untitled" else None,
        )
        story.parsed_narrative = narrative
        story.title = narrative.title or story.title
        await save_story(story)
        await _trace(
            story_id, "narrative_parser", "success",
            latency_ms=int((time.time() - t0) * 1000),
            model=meta.get("model"),
            payload={"scenes": len(narrative.scenes), "title": narrative.title},
        )
        await _mark_stage(story, "narrative_parser", "done")

        # ---------- 2. Script Builder ----------
        await _mark_stage(story, "script_builder", "running")
        await _trace(story_id, "script_builder", "start")
        t0 = time.time()
        screenplay, meta = await script_builder.run(
            story_id=story_id, narrative=narrative
        )
        story.screenplay = screenplay
        await save_story(story)
        await _trace(
            story_id, "script_builder", "success",
            latency_ms=int((time.time() - t0) * 1000),
            model=meta.get("model"),
            payload={"blocks": len(screenplay.blocks)},
        )
        await _mark_stage(story, "script_builder", "done")

        # ---------- 3. Visual Planner ----------
        await _mark_stage(story, "visual_planner", "running")
        await _trace(story_id, "visual_planner", "start")
        t0 = time.time()
        plans, meta = await visual_planner.run(
            story_id=story_id, narrative=narrative, screenplay=screenplay
        )
        story.visual_plans = plans
        await save_story(story)
        await _trace(
            story_id, "visual_planner", "success",
            latency_ms=int((time.time() - t0) * 1000),
            model=meta.get("model"),
            payload={"plans": len(plans)},
        )
        await _mark_stage(story, "visual_planner", "done")

        # ---------- 4. Image Generation (per scene) ----------
        await _mark_stage(story, "image_gen", "running")
        scene_assets: List[SceneAsset] = []
        for plan, narr_scene in zip(plans, narrative.scenes):
            await _trace(
                story_id, "image_gen", "start",
                message=f"scene {plan.scene_id}",
                payload={"prompt_preview": plan.image_prompt[:160]},
            )
            t0 = time.time()
            try:
                img_path, img_meta = await image_generator.generate_scene_image(
                    story_id=story_id,
                    scene_id=plan.scene_id,
                    prompt=plan.image_prompt,
                    storage_root=storage_root,
                )
                rel = f"/api/media/{story_id}/{img_path.name}"
                asset = SceneAsset(
                    scene_id=plan.scene_id,
                    image_path=rel,
                    duration_seconds=narr_scene.duration_seconds,
                    image_prompt=plan.image_prompt,
                )
                scene_assets.append(asset)
                await _trace(
                    story_id, "image_gen", "success",
                    message=f"scene {plan.scene_id}",
                    latency_ms=int((time.time() - t0) * 1000),
                    model=img_meta.get("model"),
                    payload={"path": rel, "bytes": img_meta.get("bytes")},
                )
            except Exception as e:
                await _trace(
                    story_id, "image_gen", "error",
                    message=f"scene {plan.scene_id}: {e}",
                )
                # Still record the asset so audio/video can proceed without image (use placeholder)
                scene_assets.append(SceneAsset(
                    scene_id=plan.scene_id,
                    image_path=None,
                    duration_seconds=narr_scene.duration_seconds,
                    image_prompt=plan.image_prompt,
                ))
        story.scene_assets = scene_assets
        await save_story(story)
        await _mark_stage(story, "image_gen", "done")

        # ---------- 5. TTS (per scene narration) ----------
        await _mark_stage(story, "tts", "running")
        for plan, asset in zip(plans, scene_assets):
            await _trace(
                story_id, "tts", "start",
                message=f"scene {plan.scene_id}",
            )
            t0 = time.time()
            try:
                audio_path, a_meta = await tts_agent.generate_scene_audio(
                    story_id=story_id,
                    scene_id=plan.scene_id,
                    text=plan.narration,
                    voice=story.voice,
                    storage_root=storage_root,
                )
                asset.audio_path = f"/api/media/{story_id}/{audio_path.name}"
                await _trace(
                    story_id, "tts", "success",
                    message=f"scene {plan.scene_id}",
                    latency_ms=int((time.time() - t0) * 1000),
                    model=a_meta.get("model"),
                    payload={"voice": a_meta.get("voice"), "bytes": a_meta.get("bytes")},
                )
            except Exception as e:
                await _trace(
                    story_id, "tts", "error",
                    message=f"scene {plan.scene_id}: {e}",
                )
        story.scene_assets = scene_assets
        await save_story(story)
        await _mark_stage(story, "tts", "done")

        # ---------- 6. Video Assembly ----------
        await _mark_stage(story, "video", "running")
        await _trace(story_id, "video", "start")
        # Only include scenes that have BOTH image and audio
        triples = []
        for asset in scene_assets:
            if asset.image_path and asset.audio_path:
                img_full = storage_root / story_id / Path(asset.image_path).name
                aud_full = storage_root / story_id / Path(asset.audio_path).name
                if img_full.exists() and aud_full.exists():
                    triples.append((img_full, aud_full, float(asset.duration_seconds)))
        if not triples:
            await _trace(story_id, "video", "error", message="No complete scenes for video")
            await _mark_stage(story, "video", "error", error="No complete scenes")
        else:
            t0 = time.time()
            try:
                final_path, v_meta = await video_assembler.assemble_video(
                    story_id=story_id,
                    scene_files=triples,
                    storage_root=storage_root,
                )
                story.video_path = f"/api/media/{story_id}/{final_path.name}"
                await save_story(story)
                await _trace(
                    story_id, "video", "success",
                    latency_ms=int((time.time() - t0) * 1000),
                    payload={"path": story.video_path, "size_bytes": v_meta.get("size_bytes")},
                )
                await _mark_stage(story, "video", "done")
            except Exception as e:
                await _trace(
                    story_id, "video", "error", message=str(e)
                )
                await _mark_stage(story, "video", "error", error=str(e))

        # Final status
        any_error = any(s.status == "error" for s in story.stages)
        story.status = "done" if not any_error else "error"
        if any_error and not story.error:
            story.error = "Some stages failed; see trace."
        await save_story(story)
        await _trace(
            story_id, "pipeline", "success" if not any_error else "error",
            message="pipeline complete",
        )

    except Exception as e:
        tb = traceback.format_exc()
        logger.exception("Pipeline error: %s", e)
        story.status = "error"
        story.error = str(e)
        await save_story(story)
        await _trace(
            story_id, "pipeline", "error",
            message=str(e), payload={"traceback": tb[-1500:]},
        )
