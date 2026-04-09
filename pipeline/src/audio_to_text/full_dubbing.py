from pathlib import Path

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
    def process(self, data: FullDubbingInput) -> FullDubbingOutput:
        error_messages: list[str] = []
        full_dubbed_audio_path: Path | None = None
        segment_audio_paths: list[dict[str, any]] = []
        segmented_source_transcript = self.speech_to_text.process(SpeechToTextInput(path=data.video_path, language=data.initial_language)).segments
        for i, segment in enumerate(segmented_source_transcript):
            translated_segment = self.translator.process(TranslatorInput(text=segment.text, target_language=data.target_language))
            segment_audio_paths.append(
                {
                    "start": segment.start,
                    "end": segment.end,
                    "audio_path": self.ai_dubber.process(
                        AiDubberInput(
                            text=translated_segment.translated_text,
                            language=data.target_language,
                            output_path=data.output_path / f"audio_{i}.mp3",
                        )
                    ).output_path,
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
            error_messages=error_messages
        )
