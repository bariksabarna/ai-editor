"""
Shared FFmpeg helper utilities used across pipeline stages.
Provides probe functions, audio normalization, and clip extraction helpers.
"""
import subprocess
import json
import logging
import os
from typing import Dict, Any, Optional, Tuple

logger = logging.getLogger("ai_editor")


def ffprobe(file_path: str) -> Dict[str, Any]:
    """
    Runs ffprobe on a file and returns parsed JSON stream/format metadata.
    Raises RuntimeError if ffprobe fails.
    """
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_streams", "-show_format",
        file_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        raise RuntimeError(
            f"ffprobe failed for '{file_path}': {result.stderr.decode()}"
        )
    return json.loads(result.stdout.decode())


def get_video_duration(file_path: str) -> float:
    """Returns duration in seconds via ffprobe. Returns 0.0 on failure."""
    try:
        info = ffprobe(file_path)
        return float(info.get("format", {}).get("duration", 0.0))
    except Exception as e:
        logger.warning(f"Could not read duration for '{file_path}': {e}")
        return 0.0


def get_video_dimensions(file_path: str) -> Tuple[int, int]:
    """Returns (width, height) of the first video stream. Returns (1920, 1080) on failure."""
    try:
        info = ffprobe(file_path)
        for stream in info.get("streams", []):
            if stream.get("codec_type") == "video":
                return int(stream["width"]), int(stream["height"])
    except Exception as e:
        logger.warning(f"Could not read dimensions for '{file_path}': {e}")
    return 1920, 1080


def get_video_metadata(file_path: str) -> Dict[str, Any]:
    """Returns consolidated metadata dictionary (duration, width, height)."""
    duration = get_video_duration(file_path)
    width, height = get_video_dimensions(file_path)
    return {
        "duration": duration,
        "width": width,
        "height": height
    }


def get_atempo_filter(multiplier: float) -> str:
    """
    Builds a chained atempo filter string for arbitrary speed multipliers.
    FFmpeg's atempo filter is restricted to [0.5, 2.0], so values outside
    that range require chaining (e.g. 4x = atempo=2.0,atempo=2.0).
    """
    if multiplier <= 0:
        raise ValueError(f"Speed multiplier must be positive, got {multiplier}")
    filters = []
    rem = multiplier
    while rem > 2.0:
        filters.append("atempo=2.0")
        rem /= 2.0
    filters.append(f"atempo={rem:.4f}")
    return ",".join(filters)


def extract_clip(
    input_path: str,
    start: float,
    duration: float,
    output_path: str,
    video_filter: Optional[str] = None,
    audio_filter: Optional[str] = None,
    crf: int = 21,
    audio_bitrate: str = "128k",
) -> None:
    """
    Extracts a clip from input_path between start and start+duration seconds.
    Optionally applies video and/or audio filter strings.
    Output is always re-encoded to H.264/AAC.
    Raises RuntimeError on FFmpeg failure.
    """
    if duration <= 0.05:
        logger.warning(
            f"Skipping extremely short clip ({duration:.3f}s) at {start:.3f}s in '{input_path}'"
        )
        return

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    end = start + duration

    if video_filter and audio_filter:
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
            "-i", input_path,
            "-filter_complex", f"[0:v]{video_filter}[v];[0:a]{audio_filter}[a]",
            "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-c:a", "aac", "-b:a", audio_bitrate,
            output_path,
        ]
    elif video_filter:
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
            "-i", input_path,
            "-vf", video_filter,
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-c:a", "aac", "-b:a", audio_bitrate,
            output_path,
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-ss", f"{start:.3f}", "-to", f"{end:.3f}",
            "-i", input_path,
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-c:a", "aac", "-b:a", audio_bitrate,
            output_path,
        ]

    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode != 0:
        raise RuntimeError(
            f"FFmpeg clip extraction failed [{start:.2f}-{end:.2f}]: "
            f"{result.stderr.decode()}"
        )


def concat_files(file_list: list, output_path: str) -> None:
    """
    Concatenates a list of video files using FFmpeg's concat demuxer (stream copy).
    Creates a temporary concat list file alongside the output, then removes it.
    Raises RuntimeError on FFmpeg failure.
    """
    if not file_list:
        raise ValueError("concat_files: file_list is empty")

    list_path = output_path + ".concat_list.txt"
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    try:
        with open(list_path, "w") as f:
            for path in file_list:
                f.write(f"file '{path}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", list_path,
            "-c", "copy",
            output_path,
        ]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if result.returncode != 0:
            raise RuntimeError(
                f"FFmpeg concat failed: {result.stderr.decode()}"
            )
    finally:
        if os.path.exists(list_path):
            os.remove(list_path)


def normalize_audio(input_path: str, output_path: str, target_lufs: float = -16.0) -> None:
    """
    Two-pass EBU R128 loudness normalization using ffmpeg-normalize approach.
    Pass 1: analyse and get integrated loudness stats.
    Pass 2: apply normalization filter.
    """
    pass1_cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-af", "loudnorm=print_format=json",
        "-f", "null", "/dev/null",
    ]
    result = subprocess.run(pass1_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    stderr_text = result.stderr.decode()

    try:
        json_start = stderr_text.rfind("{")
        json_end = stderr_text.rfind("}") + 1
        stats = json.loads(stderr_text[json_start:json_end])
        measured_i = float(stats.get("input_i", -99.0))
        measured_tp = float(stats.get("input_tp", -1.0))
        measured_lra = float(stats.get("input_lra", 7.0))
        measured_thresh = float(stats.get("input_thresh", -99.0))
    except Exception as e:
        logger.warning(f"Could not parse loudnorm stats: {e}. Skipping normalization.")
        return

    loudnorm_filter = (
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11:"
        f"measured_I={measured_i}:measured_TP={measured_tp}:"
        f"measured_LRA={measured_lra}:measured_thresh={measured_thresh}:"
        f"linear=true:print_format=none"
    )
    pass2_cmd = [
        "ffmpeg", "-y", "-i", input_path,
        "-af", loudnorm_filter,
        "-c:v", "copy",
        output_path,
    ]
    result2 = subprocess.run(pass2_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result2.returncode != 0:
        logger.warning(f"Audio normalization pass 2 failed: {result2.stderr.decode()}")
