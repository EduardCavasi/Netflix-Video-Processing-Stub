from pathlib import Path
import logging
import os

from ..filter import Filter
from .speech_to_text import SpeechToText, SpeechToTextInput
from .translator import Translator, TranslatorInput
from .ai_dubber import AiDubber, AiDubberInput
from ..utils.ffmpeg_utils import calculate_delta, reassemble_dub
from ..model.contracts import FullDubbingInput, FullDubbingOutput

class FullDubbing(Filter[FullDubbingInput, FullDubbingOutput]):
    def __init__(self):
        self.speech_to_text = SpeechToText()
        self.translator = Translator()
        self.ai_dubber = AiDubber()
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: FullDubbingInput) -> FullDubbingOutput:
        output_path = data.output_path / "audio"
        os.makedirs(output_path, exist_ok=True)
        self.logger.info(f"Processing video: {data.video_path}")
        error_messages: list[str] = []
        full_dubbed_audio_path: Path | None = None
        segment_audio_paths: list[dict[str, any]] = []
        segmented_source_transcript = self.speech_to_text.process(SpeechToTextInput(path=data.video_path, language=data.initial_language)).segments
        self.logger.info(f"Using speech_to_text to get segmented source transcript with {len(segmented_source_transcript)} segments")
        for i, segment in enumerate(segmented_source_transcript):
            self.logger.info(f"Processing segment {i}")
            translated_segment = self.translator.process(TranslatorInput(text=segment.text, target_language=data.target_language))
            self.logger.info(f"Using translator to translate segment {i} to {data.target_language}")
            segment_audio_paths.append(
                {
                    "start": segment.start,
                    "end": segment.end,
                    "audio_path": self.ai_dubber.process(
                        AiDubberInput(
                            text=translated_segment.translated_text,
                            language=data.target_language,
                            output_path=output_path / f"audio_{i}.mp3",
                        )
                    ).output_path,
                }
            )
            self.logger.info(f"Using ai_dubber to dub segment {i} to {data.target_language}")

        delta = calculate_delta(data.video_path)
        print(f"Delta: {delta}")
        full_dubbed_audio_path = reassemble_dub(segment_audio_paths, output_path / "audio.wav", delta)
        self.logger.info(f"Using reassemble_dub to reassemble audio with {len(segment_audio_paths)} segments")
        if full_dubbed_audio_path is None:
            error_messages.append("Failed to reassemble audio")
            self.logger.error(f"Failed to reassemble audio")
        else:
            self.logger.info(f"Reassembled audio with {len(segment_audio_paths)} segments")
        ok = len(error_messages) == 0
        return FullDubbingOutput(
            is_valid=ok, 
            full_dubbed_audio_path=full_dubbed_audio_path, 
            error_messages=error_messages
        )
