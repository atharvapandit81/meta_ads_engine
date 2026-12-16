"""Faceless Motion Design Video Factory powered by edge-tts / macOS say + FFmpeg."""

import asyncio
import shutil
import subprocess
from pathlib import Path
import edge_tts

from .models import MotionVideoRequest, MotionVideoResponse

BACKEND_DIR = Path(__file__).resolve().parent.parent
GENERATED_DIR = BACKEND_DIR / "data" / "generated_ads"
FALLBACK_VOICES = ("en-US-AndrewNeural", "en-US-GuyNeural", "en-US-AriaNeural")


async def _synthesize_voiceover(script: str, primary_voice: str, out_dir: Path, variant_id: str) -> Path | None:
    """Try edge-tts across voices; fall back to macOS `say` (offline) or None if unavailable."""
    voices = [primary_voice] + [v for v in FALLBACK_VOICES if v != primary_voice]
    mp3_path = out_dir / f"{variant_id}_vo.mp3"

    for voice in voices:
        try:
            communicate = edge_tts.Communicate(script, voice)
            await communicate.save(str(mp3_path))
            if mp3_path.exists() and mp3_path.stat().st_size > 1024:
                return mp3_path
        except Exception:
            continue

    # Offline fallback on macOS using built-in `say`
    if shutil.which("say"):
        aiff_path = out_dir / f"{variant_id}_vo.aiff"
        proc = await asyncio.to_thread(
            subprocess.run,
            ["say", "-v", "Samantha", "-o", str(aiff_path), script],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and aiff_path.exists() and aiff_path.stat().st_size > 1024:
            return aiff_path

    return None


async def create_faceless_motion_video(req: MotionVideoRequest) -> MotionVideoResponse:
    """Turn a QA-passed static ad PNG into a faceless motion MP4 with AI/system voiceover."""
    if not shutil.which("ffmpeg"):
        raise RuntimeError(
            "ffmpeg is not installed on this machine. Run `brew install ffmpeg` and try again."
        )

    rel_img = req.variant.image_url.lstrip("/").replace("static/", "data/", 1)
    img_path = BACKEND_DIR / rel_img
    if not img_path.exists():
        raise FileNotFoundError(f"Source PNG not found: {img_path}")

    out_dir = GENERATED_DIR / req.variant.source_ad_id
    out_dir.mkdir(parents=True, exist_ok=True)
    mp4_path = out_dir / f"{req.variant.variant_id}_motion.mp4"

    script = _build_voiceover_script(req)
    audio_path = await _synthesize_voiceover(script, req.voice, out_dir, req.variant.variant_id)

    duration = (_get_audio_duration(audio_path) + 0.6) if audio_path else 8.0
    fps = 30
    total_frames = max(90, int(duration * fps))
    dims = req.variant.qa_result.dimensions or "1080x1080"

    vf_filter = (
        f"scale=2*iw:2*ih,"
        f"zoompan=z='min(zoom+0.0008,1.12)':d={total_frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={dims}:fps={fps},"
        f"fade=t=in:st=0:d=0.35,format=yuv420p"
    )

    if audio_path:
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(img_path), "-i", str(audio_path),
            "-vf", vf_filter, "-t", f"{duration:.2f}",
            "-c:v", "libx264", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
            str(mp4_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-loop", "1", "-i", str(img_path),
            "-vf", vf_filter, "-t", f"{duration:.2f}",
            "-c:v", "libx264", "-preset", "veryfast",
            "-movflags", "+faststart",
            str(mp4_path),
        ]

    proc = await asyncio.to_thread(
        subprocess.run, cmd, capture_output=True, text=True, check=False
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed: {proc.stderr[-400:]}")

    size_kb = round(mp4_path.stat().st_size / 1024.0, 1)
    return MotionVideoResponse(
        variant_id=req.variant.variant_id,
        video_url=f"/static/generated_ads/{req.variant.source_ad_id}/{mp4_path.name}",
        voiceover_script=script if audio_path else f"[Visual-only fallback] {script}",
        duration_seconds=round(duration, 2),
        file_size_kb=size_kb,
    )


def _build_voiceover_script(req: MotionVideoRequest) -> str:
    c = req.variant.copy_used
    bullets_clean = [b.replace(" vs ", ", instead of ") for b in c.bullets[:2]]
    extra = f" {' '.join(bullets_clean)}." if bullets_clean else ""
    return f"{c.headline}. {c.subhead}{extra} {c.cta_text} today."


def _get_audio_duration(audio_path: Path) -> float:
    if not shutil.which("ffprobe"):
        return 7.5
    res = subprocess.run(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        return max(3.0, float(res.stdout.strip()))
    except ValueError:
        return 7.5
