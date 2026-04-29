"""Video assembly using FFmpeg.

Combines per-scene image+audio into a final MP4 with simple fade transitions.
"""
from __future__ import annotations

import asyncio
import shutil
import time
from pathlib import Path
from typing import List, Tuple


async def _run(cmd: List[str]) -> Tuple[int, str, str]:
    """Run a subprocess and return (rc, stdout, stderr)."""
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    out, err = await proc.communicate()
    return proc.returncode, out.decode(errors="ignore"), err.decode(errors="ignore")


async def _build_scene_clip(
    *, image_path: Path, audio_path: Path, out_path: Path, duration: float
) -> None:
    """Build a single MP4 clip from image + audio with a brief fade in/out."""
    fade_dur = min(0.5, max(0.15, duration / 6))
    fade_out_start = max(0.0, duration - fade_dur)
    vf = (
        f"scale=1280:720:force_original_aspect_ratio=decrease,"
        f"pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black,"
        f"fade=t=in:st=0:d={fade_dur:.2f},"
        f"fade=t=out:st={fade_out_start:.2f}:d={fade_dur:.2f},"
        f"format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(image_path),
        "-i", str(audio_path),
        "-t", f"{duration:.2f}",
        "-vf", vf,
        "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        str(out_path),
    ]
    rc, _out, err = await _run(cmd)
    if rc != 0:
        raise RuntimeError(f"ffmpeg scene build failed: {err[-400:]}")


async def assemble_video(
    *,
    story_id: str,
    scene_files: List[Tuple[Path, Path, float]],  # [(image, audio, duration), ...]
    storage_root: Path,
) -> Tuple[Path, dict]:
    """Assemble the final MP4 from a list of (image, audio, duration) tuples."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed on PATH")
    if not scene_files:
        raise RuntimeError("No scene files provided to video assembler")

    started = time.time()
    out_dir = storage_root / story_id
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "_clips"
    work.mkdir(exist_ok=True)

    clip_paths: List[Path] = []
    for i, (img, aud, dur) in enumerate(scene_files, start=1):
        clip = work / f"clip_{i}.mp4"
        # Probe audio duration so we don't cut off narration
        rc, out, _ = await _run([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(aud),
        ])
        try:
            audio_dur = float(out.strip()) if rc == 0 else dur
        except ValueError:
            audio_dur = dur
        # Clip duration = max(scene plan, audio length) + small tail
        target = max(float(dur), audio_dur + 0.4)
        await _build_scene_clip(
            image_path=img, audio_path=aud, out_path=clip, duration=target
        )
        clip_paths.append(clip)

    list_file = work / "concat.txt"
    list_file.write_text(
        "\n".join(f"file '{c.as_posix()}'" for c in clip_paths) + "\n",
        encoding="utf-8",
    )

    final_path = out_dir / "final.mp4"
    rc, _o, err = await _run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        str(final_path),
    ])
    if rc != 0:
        # fallback: re-encode concat
        rc2, _o2, err2 = await _run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
            str(final_path),
        ])
        if rc2 != 0:
            raise RuntimeError(f"ffmpeg concat failed: {err2[-400:] or err[-400:]}")

    # cleanup intermediates
    for p in clip_paths:
        try:
            p.unlink()
        except OSError:
            pass
    try:
        list_file.unlink()
        work.rmdir()
    except OSError:
        pass

    latency_ms = int((time.time() - started) * 1000)
    return final_path, {
        "latency_ms": latency_ms,
        "scenes": len(scene_files),
        "size_bytes": final_path.stat().st_size if final_path.exists() else 0,
    }
