import subprocess
import re
from pathlib import Path
from PIL import Image
import io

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

def generate_sprite_image(path: Path) -> Image:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(path),
        "-vf", "fps=1,scale=320:-1,tile=5x5",
        "-f", "image2pipe",
        "-",
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        return None
    try:
        return Image.open(io.BytesIO(process.stdout))
    except ValueError:
        return None

def transcode(path: Path, format: str, quality: str, transcoded_file: Path) -> Path:
    resolutions = {
        "4k": (3840, 2160),
        "1080p": (1920, 1080),
        "720p": (720, 480)
    }

    formats = {
        "mp4": {"vcodec": "h264_nvenc", "audio": "aac", "bitrate": {"4k": "25M", "1080p": "12M", "720p": "4M"}},
        "mkv": {"vcodec": "hevc_nvenc", "audio": "aac", "bitrate": {"4k": "15M", "1080p": "82M", "720p": "2M"}},
        "webm": {"vcodec": "libvpx-vp9", "audio": "libopus", "bitrate": {"4k": "15M", "1080p": "8M", "720p": "2M"}}
    }
    
    resolution = resolutions[quality]
    vcodec = formats[format]["vcodec"]
    audio = formats[format]["audio"]
    bitrate = formats[format]["bitrate"][quality]
    scale = f"scale={resolution[0]}:{resolution[1]}"

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(path),
        "-vf", scale,
        "-c:v", vcodec,
        "-preset", "slow",
        "-c:a", audio,
        "-crf", "23",
        str(transcoded_file),
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        print(process.stderr)
        return None
    return transcoded_file
