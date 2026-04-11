from __future__ import annotations
from pathlib import Path
import webrtcvad
import logging

from ..filter import Filter
from ..utils.ffmpeg_utils import extract_audio, probe_duration, detect_intro_and_credits
from ..model.contracts import SceneIndexerInput, SceneIndexerOutput
from ..model.domain import SceneClass, SceneClassName


class SceneIndexer(Filter[SceneIndexerInput, SceneIndexerOutput]):

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: SceneIndexerInput) -> SceneIndexerOutput:
        self.logger.info(f"Processing file: {data.path}")
        error_messages: list[str] = []
        scene_index: list[SceneClass] = []
        path = data.path
        if not path.is_file():
            error_messages.append(f"File {path} is not a file")
            self.logger.error(f"File {path} is not a file")
            return SceneIndexerOutput(
                is_valid=False,
                intro_end=0.0,
                credits_start=0.0,
                scene_index=[],
                error_messages=error_messages,
            )

        duration = probe_duration(path)
        if duration is None:
            error_messages.append("Could not read duration via ffprobe.")
            self.logger.error(f"Could not read duration via ffprobe for file {path}")
            return SceneIndexerOutput(
                is_valid=False,
                intro_end=0.0,
                credits_start=0.0,
                scene_index=[],
                error_messages=error_messages,
            )

        intro_end, credits_start = detect_intro_and_credits(path, duration=duration)
        if intro_end is None or credits_start is None:
            self.logger.error(f"Could not detect intro and credits for file {path}")
            intro_end = max(8.0, min(30.0, duration * 0.08))
            credits_start = max(intro_end + 1.0, duration * 0.92)

        self.logger.info(f"Intro end: {intro_end}, Credits start: {credits_start}")
        scene_index = self._index_scenes(
            path=path,
            intro_end=intro_end,
            credits_start=credits_start,
            segment_seconds=30.0,
        )
        self.logger.info(f"Indexed {len(scene_index)} scenes")
        ok = len(error_messages) == 0
        return SceneIndexerOutput(
            is_valid=ok,
            intro_end=intro_end,
            credits_start=credits_start,
            scene_index=scene_index,
            error_messages=error_messages,
        )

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
        audio_data = extract_audio(path)
        if audio_data is None:
            return []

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