from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

import webrtcvad

from ..filter import Filter

class SceneClassName(Enum):
    DIALOG = "dialog"
    ACTION = "action"
    UNKNOWN = "unknown"
    
@dataclass
class SceneClass:
    start_timestamp: float
    end_timestamp: float
    class_name: SceneClassName
    confidence: float

@dataclass
class SceneIndexerInput:
    path: str
@dataclass
class SceneIndexerOutput:
    is_valid: bool
    intro_end: float
    credits_start: float
    scene_index: list[SceneClass] = field(default_factory=list)
    error_messages: list[str] = field(default_factory=list)

class SceneIndexer(Filter[SceneIndexerInput, SceneIndexerOutput]):

    def process(self, data: SceneIndexerInput) -> SceneIndexerOutput:
        error_messages: list[str] = []
        scene_index: list[SceneClass] = []
        path = Path(data.path)
        if not path.is_file():
            error_messages.append(f"File {path} is not a file")
            return SceneIndexerOutput(
                is_valid=False,
                intro_end=0.0,
                credits_start=0.0,
                scene_index=[],
                error_messages=error_messages,
            )

        duration = self._probe_duration(path)
        if duration is None:
            error_messages.append("Could not read duration via ffprobe.")
            return SceneIndexerOutput(
                is_valid=False,
                intro_end=0.0,
                credits_start=0.0,
                scene_index=[],
                error_messages=error_messages,
            )

        intro_end, credits_start = self._detect_intro_and_credits(path, duration=duration)
        if intro_end is None or credits_start is None:
            intro_end = max(8.0, min(30.0, duration * 0.08))
            credits_start = max(intro_end + 1.0, duration * 0.92)

        scene_index = self._index_scenes(
            path=path,
            intro_end=intro_end,
            credits_start=credits_start,
            segment_seconds=30.0,
        )

        ok = len(error_messages) == 0
        return SceneIndexerOutput(
            is_valid=ok,
            intro_end=intro_end,
            credits_start=credits_start,
            scene_index=scene_index,
            error_messages=error_messages,
        )


    @staticmethod
    def _probe_duration(path: Path) -> float | None:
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

    @staticmethod
    def _detect_intro_and_credits(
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

    @staticmethod
    def _index_scenes(
        path: Path,
        intro_end: float,
        credits_start: float,
        segment_seconds: float = 30.0,
    ) -> list[SceneClass]:
        """
        Uses webrtcvad speech ratio to label 30s segments:
        - higher speech ratio => DIALOG
        - lower speech ratio => ACTION
        """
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
            return []
        if process.returncode != 0:
            return []

        audio_data = process.stdout
        sample_rate = 16000
        frame_ms = 30
        bytes_per_sample = 2
        frame_size = int(sample_rate * (frame_ms / 1000.0) * bytes_per_sample)
        if frame_size <= 0 or not audio_data:
            return []

        # Keep only full VAD frames.
        total_bytes = len(audio_data) - (len(audio_data) % frame_size)
        audio_data = audio_data[:total_bytes]
        frames = [audio_data[i : i + frame_size] for i in range(0, len(audio_data), frame_size)]
        if not frames:
            return []

        vad = webrtcvad.Vad(2)
        speech_flags = [vad.is_speech(frame, sample_rate) for frame in frames]

        scene_index: list[SceneClass] = []
        start_s = max(0.0, intro_end)
        end_limit = max(start_s, credits_start)
        frames_per_segment = int((segment_seconds * 1000) / frame_ms)
        current_start = start_s
        speech_threshold = 0.45

        while current_start < end_limit:
            current_end = min(current_start + segment_seconds, end_limit)

            start_frame = int((current_start * 1000) / frame_ms)
            end_frame = int((current_end * 1000) / frame_ms)
            if end_frame <= start_frame:
                break
            flags = speech_flags[start_frame:end_frame]
            if not flags:
                break

            speech_ratio = sum(1 for x in flags if x) / len(flags)
            if speech_ratio >= speech_threshold:
                class_name = SceneClassName.DIALOG
                confidence = min(0.99, 0.5 + (speech_ratio - speech_threshold))
            else:
                class_name = SceneClassName.ACTION
                confidence = min(0.99, 0.5 + (speech_threshold - speech_ratio))

            scene_index.append(
                SceneClass(
                    start_timestamp=round(current_start, 3),
                    end_timestamp=round(current_end, 3),
                    class_name=class_name,
                    confidence=round(confidence, 3),
                )
            )
            current_start = current_end

        # If timeline window was empty, still return one fallback segment.
        if not scene_index and end_limit > start_s:
            scene_index.append(
                SceneClass(
                    start_timestamp=round(start_s, 3),
                    end_timestamp=round(end_limit, 3),
                    class_name=SceneClassName.UNKNOWN,
                    confidence=0.3,
                )
            )
        return scene_index