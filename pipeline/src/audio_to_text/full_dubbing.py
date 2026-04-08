from dataclasses import dataclass
import os
import re
import subprocess
from ..filter import Filter
from pathlib import Path
from .speech_to_text import SpeechToText, SpeechToTextInput, SpeechToTextOutput
from .translator import Translator, TranslatorInput, TranslatorOutput
from .ai_dubber import AiDubber, AiDubberInput, AiDubberOutput
from ..utils.ffmpeg_utils import calculate_delta, reassemble_dub

@dataclass
class FullDubbingInput:
    video_path: Path
    initial_language: str
    target_language: str
    output_path: Path
@dataclass
class FullDubbingOutput:
    is_valid: bool
    full_dubbed_audio_path: Path | None
    source_transcript: str
    segmented_source_transcript: list[dict[str, any]]
    translated_text: str
    error_messages: list[str]

class FullDubbing(Filter[FullDubbingInput, FullDubbingOutput]):
    def __init__(self):
        self.speech_to_text = SpeechToText()
        self.translator = Translator()
        self.ai_dubber = AiDubber()
    def process(self, data: FullDubbingInput) -> FullDubbingOutput:
        error_messages: list[str] = []
        full_dubbed_audio_path: Path | None = None
        source_transcript: str = ""
        translated_text: str = ""
        segment_audio_paths: list[dict[str, any]] = []
        segmented_source_transcript: list[dict[str, any]] = []
        text_segments = self.speech_to_text.process(SpeechToTextInput(path=data.video_path, language=data.initial_language)).segments
        segmented_source_transcript = text_segments
        for i, segment in enumerate(text_segments):
            source_transcript += segment["text"] + " "
            translated_segment = self.translator.process(TranslatorInput(text=segment["text"], target_language=data.target_language))
            translated_text += translated_segment.translated_text + " "
            segment_audio_paths.append(
                {
                    "start": segment["start"],
                    "end": segment["end"],
                    "audio_path": self.ai_dubber.process(
                        AiDubberInput(
                            text=translated_segment.translated_text,
                            language=data.target_language,
                            output_path=data.output_path / f"audio_{i}.mp3",
                        )
                    ).audio_path,
                }
            )
        delta = calculate_delta(data.video_path)
        print(f"Delta: {delta}")
        full_dubbed_audio_path = reassemble_dub(segment_audio_paths, data.output_path / "audio.wav", delta)
        if full_dubbed_audio_path is None:
            error_messages.append("Failed to reassemble audio")
        ok = len(error_messages) == 0
        return FullDubbingOutput(
            is_valid=ok, 
            full_dubbed_audio_path=full_dubbed_audio_path, 
            source_transcript=source_transcript, 
            segmented_source_transcript=segmented_source_transcript, 
            translated_text=translated_text, 
            error_messages=error_messages
        )
