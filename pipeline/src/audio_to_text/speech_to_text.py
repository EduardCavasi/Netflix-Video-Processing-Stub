from ..filter import Filter
import whisper
import tempfile
import torch
import os
import logging

from ..utils.ffmpeg_utils import extract_audio
from ..model.contracts import SpeechToTextInput, SpeechToTextOutput
from ..model.domain import Segment

class SpeechToText(Filter[SpeechToTextInput, SpeechToTextOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: SpeechToTextInput) -> SpeechToTextOutput:
        self.logger.info(f"Processing file: {data.path}")
        if not data.path.is_file():
            self.logger.error(f"Input file does not exist: {data.path}")
            return SpeechToTextOutput(
                is_valid=False,
                segments=[],
                whole_text="",
                speech_to_text_path=None,
                error_messages=[f"Input file does not exist: {data.path}"],
            )

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.logger.info(f"Whisper using device: {device}")
        model = whisper.load_model("medium", device=device)
        error_messages: list[str] = []
        audio_data = extract_audio(data.path)
        if audio_data is None:
            error_messages.append("Failed to extract audio data")
            self.logger.error(f"Failed to extract audio data for file: {data.path}")
            return SpeechToTextOutput(is_valid=False, segments=[], whole_text="", speech_to_text_path=None, error_messages=error_messages)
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
            self.logger.error(f"Transcription failed: {exc}")
            return SpeechToTextOutput(is_valid=False, segments=[], whole_text="", speech_to_text_path=None, error_messages=error_messages)
        finally:
            if temp_name and os.path.exists(temp_name):
                os.remove(temp_name)
        ok = len(error_messages) == 0
        result_segments = []
        for segment in result["segments"]:
            text = (segment.get("text") or "").strip()

            result_segments.append(Segment(
                start=float(segment["start"]),
                end=float(segment["end"]),
                text=text,
            ))
        

        output_path = None
        if data.save_to_file:
            if data.output_path is None:
                error_messages.append("Output path is required to save speech to text to file")
                self.logger.error(f"Output path is required to save speech to text to file")
                return SpeechToTextOutput(is_valid=False, segments=[], whole_text="", speech_to_text_path=None, error_messages=error_messages)
            output_path = data.output_path / "text" / f"{data.path.stem}_transcript.txt"
            os.makedirs(output_path.parent, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(result["text"])
            if not output_path.exists():
                output_path = None
                error_messages.append("Failed to save speech to text to file")
                self.logger.error(f"Failed to save speech to text to file")

        ok = len(error_messages) == 0
        if ok == True:
            self.logger.info(f"Speech to text generated for file: {data.path} resulting in {len(result_segments)} segments")
        return SpeechToTextOutput(is_valid=ok, segments=result_segments, whole_text=result["text"], speech_to_text_path=output_path, error_messages=error_messages)