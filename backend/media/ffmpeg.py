"""FFmpeg/ffprobe helpers for probe, convert, split, and frames."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

from api.config import get_settings
from api.schemas.video import VideoProbe


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=True, capture_output=True, text=True)


def _parse_rate(value: str | None) -> float | None:
    if not value or value in {"0/0", "N/A"}:
        return None
    if "/" in value:
        num, den = value.split("/", 1)
        try:
            denominator = float(den)
            return float(num) / denominator if denominator else None
        except ValueError:
            return None
    try:
        return float(value)
    except ValueError:
        return None


def probe(path: str | Path) -> VideoProbe:
    """Inspect a media file and return container/stream facts."""
    result = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
    )
    payload = json.loads(result.stdout or "{}")
    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)

    rotation = 0
    if video:
        tags = video.get("tags") or {}
        if "rotate" in tags:
            rotation = int(float(tags["rotate"]))
        for side in video.get("side_data_list") or []:
            if "rotation" in side:
                rotation = int(float(side["rotation"]))

    r_rate = _parse_rate((video or {}).get("r_frame_rate"))
    avg_rate = _parse_rate((video or {}).get("avg_frame_rate"))
    is_vfr = bool(r_rate and avg_rate and abs(r_rate - avg_rate) > 0.05)

    duration = fmt.get("duration") or (video or {}).get("duration")
    size = fmt.get("size")
    return VideoProbe(
        container=(fmt.get("format_name") or Path(path).suffix.lstrip(".")),
        duration_seconds=float(duration) if duration else None,
        size_bytes=int(size) if size else Path(path).stat().st_size,
        width=(video or {}).get("width"),
        height=(video or {}).get("height"),
        rotation_degrees=rotation,
        is_variable_frame_rate=is_vfr,
        has_audio=audio is not None,
        video_codec=(video or {}).get("codec_name"),
        audio_codec=(audio or {}).get("codec_name"),
        avg_frame_rate=(video or {}).get("avg_frame_rate"),
    )


def convert_to_h264_aac_mp4(
    source_path: str | Path,
    dest_path: str | Path,
    probe_result: VideoProbe,
) -> Path:
    """Convert any accepted input to H.264/AAC MP4."""
    settings = get_settings()
    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)

    filters: list[str] = []
    rotation = probe_result.rotation_degrees % 360
    if rotation == 90:
        filters.append("transpose=1")
    elif rotation == 270 or rotation == -90:
        filters.append("transpose=2")
    elif rotation == 180:
        filters.append("transpose=1,transpose=1")
    if probe_result.is_variable_frame_rate:
        filters.append("fps=30")
    filters.append("format=yuv420p")

    command = [
        "ffmpeg",
        "-y",
        "-i",
        str(source_path),
        "-map_metadata",
        "-1",
        "-vf",
        ",".join(filters),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "23",
        "-pix_fmt",
        settings.target_pixel_format,
        "-movflags",
        "+faststart",
    ]
    if probe_result.has_audio:
        command += ["-c:a", "aac", "-ac", "2", "-ar", "44100"]
    else:
        command += ["-an"]
    command.append(str(dest))
    _run(command)
    return dest


def split_video(
    source_path: str | Path,
    output_dir: str | Path,
    *,
    segment_seconds: float,
) -> list[dict[str, Any]]:
    """Split a converted MP4 into timed segments."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    pattern = str(out / "segment_%03d.mp4")
    _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(source_path),
            "-c",
            "copy",
            "-f",
            "segment",
            "-segment_time",
            str(segment_seconds),
            "-reset_timestamps",
            "1",
            pattern,
        ]
    )
    segments = []
    for index, path in enumerate(sorted(out.glob("segment_*.mp4"))):
        start = index * segment_seconds
        segments.append(
            {
                "path": str(path),
                "start_seconds": start,
                "end_seconds": start + segment_seconds,
            }
        )
    if not segments:
        segments.append({"path": str(source_path), "start_seconds": 0.0, "end_seconds": None})
    return segments


def extract_frames(
    source_path: str | Path,
    output_dir: str | Path,
    *,
    fps: float | None = None,
    timestamps: list[float] | None = None,
) -> list[dict[str, Any]]:
    """Extract still frames at a sampling rate or explicit timestamps."""
    settings = get_settings()
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    sample_fps = fps if fps is not None else settings.frame_sample_fps

    if timestamps:
        frames = []
        for index, ts in enumerate(timestamps):
            dest = out / f"frame_{index:04d}.jpg"
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    str(ts),
                    "-i",
                    str(source_path),
                    "-frames:v",
                    "1",
                    str(dest),
                ]
            )
            frames.append({"path": str(dest), "timestamp_seconds": ts})
        return frames

    for old_frame in out.glob("frame_*.jpg"):
        old_frame.unlink()

    if sample_fps <= 0:
        raise ValueError("FRAME_SAMPLE_FPS must be greater than zero")

    pattern = str(out / "frame_%04d.jpg")
    # Select the first frame in each sampling interval and record its actual time.
    selection = (
        "setpts=PTS-STARTPTS,"
        f"select='isnan(prev_selected_t)+gt(floor(t*{sample_fps}+0.000001),"
        f"floor(prev_selected_t*{sample_fps}+0.000001))',"
        "showinfo"
    )
    result = _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(source_path),
            "-map",
            "0:v:0",
            "-vf",
            selection,
            "-fps_mode",
            "vfr",
            "-q:v",
            "2",
            pattern,
        ]
    )
    actual_times = [
        float(value)
        for value in re.findall(r"\[Parsed_showinfo[^\]]*\].*?\bn:\s*\d+.*?pts_time:\s*([-+\d.eE]+)", result.stderr)
    ]
    paths = sorted(out.glob("frame_*.jpg"))
    frames = []
    for index, path in enumerate(paths):
        timestamp = actual_times[index] if len(actual_times) == len(paths) else index / sample_fps
        frames.append({"path": str(path), "timestamp_seconds": max(0.0, timestamp)})
    if not frames:
        dest = out / "frame_0001.jpg"
        _run(["ffmpeg", "-y", "-i", str(source_path), "-frames:v", "1", str(dest)])
        if dest.exists():
            frames.append({"path": str(dest), "timestamp_seconds": 0.0})

    scene_times = detect_scene_changes(source_path)
    existing = [float(item["timestamp_seconds"]) for item in frames]
    extra_index = len(frames)
    for scene_time in scene_times:
        if scene_time < 0.4:
            continue
        if any(abs(scene_time - timestamp) <= 1.0 for timestamp in existing):
            continue
        extra_index += 1
        dest = out / f"frame_{extra_index:04d}.jpg"
        _run(
            [
                "ffmpeg",
                "-y",
                "-ss",
                str(scene_time),
                "-i",
                str(source_path),
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(dest),
            ]
        )
        if dest.exists():
            frames.append({"path": str(dest), "timestamp_seconds": scene_time, "scene_change": True})
            existing.append(scene_time)

    frames.sort(key=lambda item: float(item["timestamp_seconds"]))
    for item in frames:
        timestamp = float(item["timestamp_seconds"])
        item["scene_change"] = bool(item.get("scene_change")) or any(
            abs(timestamp - scene_time) <= 1.0 for scene_time in scene_times
        )
    return frames


def detect_scene_changes(source_path: str | Path, threshold: float | None = None) -> list[float]:
    """Return timestamps where FFmpeg detects a scene change."""
    settings = get_settings()
    cutoff = settings.scene_change_threshold if threshold is None else threshold
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(source_path),
            "-an",
            "-vf",
            f"scale=320:-2,scdet=t={cutoff}",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    times = [
        float(value)
        for value in re.findall(r"lavfi\.scd\.time:\s*([0-9.]+)", result.stderr)
    ]
    unique: list[float] = []
    for timestamp in times:
        if not unique or abs(timestamp - unique[-1]) > 0.4:
            unique.append(timestamp)
    return unique
