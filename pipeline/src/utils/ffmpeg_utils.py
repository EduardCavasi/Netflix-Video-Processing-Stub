import os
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

def extract_audio(path: Path) -> bytes | None:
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
        "wav",
        "pipe:1",
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        return None
    return bytes(process.stdout) if process.stdout else None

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

def transcode(path: Path, format: str, quality: str, tier: str, transcoded_file: Path) -> Path:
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

    crf_by_tier = {
        "low":   {"mp4": "24", "mkv": "26", "webm": "32"},
        "medium":{"mp4": "22", "mkv": "24", "webm": "30"},
        "high":  {"mp4": "20", "mkv": "22", "webm": "28"},
    }
    crf = crf_by_tier.get(tier, crf_by_tier["medium"])[format]
    preset_by_tier = {
        "low": "fast",
        "medium": "fast",
        "high": "slow",
    }
    preset = preset_by_tier.get(tier, preset_by_tier["medium"])
    resolution = resolutions[quality]
    vcodec = formats[format]["vcodec"]
    audio = formats[format]["audio"]
    bitrate = formats[format]["bitrate"][quality]
    scale = f"scale={resolution[0]}:{resolution[1]}"

    cmd: list[str] = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(path),
        "-vf", scale,
        "-c:v", vcodec,
    ]
    if format == "webm":
        cpu_used_by_tier = {"low": 8, "medium": 6, "high": 4}
        cpu_used = cpu_used_by_tier.get(tier, cpu_used_by_tier["medium"])
        cmd += [
            "-row-mt", "1",
            "-tile-columns", "2",
            "-tile-rows", "1",
            "-cpu-used", str(cpu_used),
            "-threads", "0",
            "-crf", crf,
            "-b:v", "0",
            "-deadline", "realtime"
        ]
    else:
        cmd += ["-preset", preset, "-crf", crf]
    cmd += ["-c:a", audio, str(transcoded_file)]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        print(process.stderr)
        return None
    return transcoded_file

def get_complexity(path: Path) -> dict[str, float]:
    cmd = [
        "ffprobe",
        "-show_format",
        "-show_streams",
        str(path)
    ]

    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if process.returncode != 0:
        return None
    

    width = height = fps = None
    format_bitrate = None
    duration = None

    ffprobe_text = process.stdout.decode("utf-8")
    for line in ffprobe_text.splitlines():
        line = line.strip()
        if line.startswith("width="):
            width = int(line.split("=", 1)[1])
        elif line.startswith("height="):
            height = int(line.split("=", 1)[1])
        elif line.startswith("avg_frame_rate="):
            val = line.split("=", 1)[1]
            if "/" in val and val != "0/0":
                num, den = val.split("/", 1)
                try:
                    fps = float(num) / float(den)
                except (ValueError, ZeroDivisionError):
                    fps = None
        elif line.startswith("bit_rate=") and format_bitrate is None:
            v = line.split("=", 1)[1]
            if v != "N/A" and v:
                try:
                    format_bitrate = float(v)
                except ValueError:
                    pass
        elif line.startswith("duration=") and duration is None:
            v = line.split("=", 1)[1]
            if v:
                try:
                    duration = float(v)
                except ValueError:
                    pass
    # Fallbacks if some fields missing
    if not (width and height and fps and format_bitrate):
        return {"score": 0.5, "tier": "medium"}
    pixels = width * height
    bppf = format_bitrate / (pixels * fps)
    if bppf < 0.33:
        tier = "low"
    elif bppf < 0.66:
        tier = "medium"
    else:
        tier = "high"
    return {"tier": tier}
    
def calculate_delta(video_path: Path) -> float | None:
    """
    Returns the first silence_end in seconds (leading silence length),
    or None if not found / command fails.
    """
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(video_path),
        "-af", f"silencedetect=noise={-35}dB:d={0.5}",
        "-f", "null",
        "-",
    ]
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=120,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    log = proc.stderr or ""

    m = re.search(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)", log)
    if not m:
        return None
    return float(m.group(1))

def reassemble_dub(segments: list[dict], out_path: Path, delta: float | None) -> Path | None:
    if not segments:
        return None

    offset = 0.0 if delta is None else float(delta)

    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)

    input_segments: list[dict] = [
        s for s in segments if s.get("audio_path") and Path(s["audio_path"]).is_file()
    ]
    if not input_segments:
        return None

    cmd: list[str] = ["ffmpeg", "-hide_banner", "-y"]
    for s in input_segments:
        cmd += ["-i", str(s["audio_path"])]

    delay_filters: list[str] = []
    mix_inputs: list[str] = []
    for idx, s in enumerate(input_segments):
        start_ms = max(0, int((float(s.get("start") or 0.0) + offset) * 1000))
        label = f"a{idx}"
        # For mono/stereo streams, apply delay on first two channels.
        delay_filters.append(f"[{idx}:a]adelay={start_ms}|{start_ms}[{label}]")
        mix_inputs.append(f"[{label}]")

    filter_complex = ";".join(
        delay_filters + [f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0[mix]"]
    )
    audio_codec = "pcm_s16le" if out_file.suffix.lower() == ".wav" else "aac"
    cmd += [
        "-filter_complex",
        filter_complex,
        "-map",
        "[mix]",
        "-c:a",
        audio_codec,
        str(out_file),
    ]

    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=600,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None

    if proc.returncode != 0:
        return None

    for s in input_segments:
        try:
            os.remove(s["audio_path"])
        except OSError:
            pass

    return out_file

def wav_to_aac(input_path: Path, output_path: Path) -> bool:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(input_path),
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path),
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
    if process.returncode != 0:
        return False
    return True

def add_logo(input_path: Path, logo_path: Path, output_path: Path) -> bool:
    ext = output_path.suffix.lower()
    if ext == ".webm":
        vcodec = "libvpx-vp9"
        extra = ["-b:v", "0", "-deadline", "realtime"]
    elif ext == ".mkv":
        vcodec = "hevc_nvenc"
        extra = ["-preset", "fast"]
    else:
        vcodec = "h264_nvenc"
        extra = ["-preset", "fast"]
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(input_path),
        "-i", str(logo_path),
        "-y",
        "-vcodec", vcodec,
        *extra,
        "-filter_complex", "[1:v]scale=240:-1[logo];[0:v][logo]overlay=W-w-40:40:enable='between(t,0,10)'",
        "-c:a", "copy",
        str(output_path),
    ]
    try:
        process = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=300)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False
    if process.returncode != 0:
        return False
    return True