from dataclasses import dataclass
from ..filter import Filter
from pathlib import Path
from gtts import gTTS
@dataclass
class AiDubberInput:
    text: str
    language: str
    output_path: Path
@dataclass
class AiDubberOutput:
    is_valid: bool
    audio_path: Path
    error_messages: list[str]

class AiDubber(Filter[AiDubberInput, AiDubberOutput]):
    def process(self, data: AiDubberInput) -> AiDubberOutput:
        error_messages: list[str] = []
        try:
            tts = gTTS(text=data.text, lang=data.language)
            tts.save(data.output_path)
        except Exception as e:
            error_messages.append(f"Failed to save audio: {e}")
        ok = len(error_messages) == 0
        return AiDubberOutput(is_valid=ok, audio_path=data.output_path, error_messages=error_messages)