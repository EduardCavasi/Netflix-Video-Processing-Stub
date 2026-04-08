from dataclasses import dataclass
from ..filter import Filter
from pathlib import Path
import whisper
import tempfile
import torch
import os

from ..utils.ffmpeg_utils import extract_audio
@dataclass
class SpeechToTextInput:
    path: Path
    language: str
@dataclass
class SpeechToTextOutput:
    is_valid: bool
    segments: list[dict[str, any]]
    error_messages: list[str]

class SpeechToText(Filter[SpeechToTextInput, SpeechToTextOutput]):
    def process(self, data: SpeechToTextInput) -> SpeechToTextOutput:
        if not data.path.is_file():
            return SpeechToTextOutput(
                is_valid=False,
                segments=[],
                error_messages=[f"Input file does not exist: {data.path}"],
            )

        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"Whisper using device: {device}")
        model = whisper.load_model("medium", device=device)
        error_messages: list[str] = []
        audio_data = extract_audio(data.path)
        if audio_data is None:
            error_messages.append("Failed to extract audio data")
            return SpeechToTextOutput(is_valid=False, segments=[], error_messages=error_messages)
        temp_name = ""
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                temp_file.write(audio_data)
                temp_file.flush()
                temp_name = temp_file.name
            result = model.transcribe(
                temp_name,
                language=data.language,
            )
        except Exception as exc:
            error_messages.append(f"Transcription failed: {exc}")
            return SpeechToTextOutput(is_valid=False, segments=[], error_messages=error_messages)
        finally:
            if temp_name and os.path.exists(temp_name):
                os.remove(temp_name)
        ok = len(error_messages) == 0
        result_segments = []
        for segment in result["segments"]:
            text = (segment.get("text") or "").strip()

            result_segments.append(
                {
                    "text": text,
                    "start": float(segment["start"]),
                    "end": float(segment["end"]),
                }
            )
        print(result_segments)
        return SpeechToTextOutput(is_valid=ok, segments=result_segments, error_messages=error_messages)