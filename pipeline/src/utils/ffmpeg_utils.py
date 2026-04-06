import subprocess
import re
from pathlib import Path

def probe_duration(path: Path) -> float | None:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=45)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if proc.returncode != 0:
        return None
    try:
        return float((proc.stdout or "").strip())
    except ValueError:
        return None

def detect_intro_and_credits(
    path: Path,
    duration: float,
    threshold: float = 0.2,
) -> tuple[float | None, float | None]:
    """
    Detect candidate intro end and credits start from ffmpeg scene cuts.
    """
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(path),
        "-filter:v",
        f"select='gt(scene,{threshold})',showinfo",
        "-f",
        "null",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None, None

    matches = re.findall(r"pts_time:([0-9]+(?:\.[0-9]+)?)", proc.stderr or "")
    cut_times = sorted({float(match) for match in matches})

    intro_candidates = [t for t in cut_times if 10.0 <= t <= min(180.0, duration * 0.25)]
    credits_candidates = [t for t in cut_times if duration * 0.70 <= t <= max(duration * 0.70, duration - 5.0)]

    intro_end = intro_candidates[0] if intro_candidates else None
    credits_start = credits_candidates[-1] if credits_candidates else None
    return intro_end, credits_start

def extract_audio(path: Path) -> bytes:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-f",
        "s16le",
        "pipe:1",
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        return None
    try:
        return bytes(process.stdout)
    except ValueError:
        return None
