from dataclasses import dataclass
import os
import re
import subprocess
from ..filter import Filter
from pathlib import Path
from .speech_to_text import SpeechToText, SpeechToTextInput, SpeechToTextOutput
from .translator import Translator, TranslatorInput, TranslatorOutput
from .ai_dubber import AiDubber, AiDubberInput, AiDubberOutput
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
        text_segments = self.speech_to_text.process(SpeechToTextInput(path=data.video_path, language=data.initial_language)).segments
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
        delta = self._calculate_delta(data.video_path)
        print(f"Delta: {delta}")
        full_dubbed_audio_path = self._reassemble_dub(segment_audio_paths, data.output_path / "audio.wav", delta)
        if full_dubbed_audio_path is None:
            error_messages.append("Failed to reassemble audio")
        ok = len(error_messages) == 0
        return FullDubbingOutput(is_valid=ok, full_dubbed_audio_path=full_dubbed_audio_path, source_transcript=source_transcript, translated_text=translated_text, error_messages=error_messages)

    @staticmethod
    def _calculate_delta(video_path: Path) -> float:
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
        # Matches: "silence_end: 2.37 | silence_duration: 2.37"
        m = re.search(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)", log)
        if not m:
            return None
        return float(m.group(1))


    @staticmethod
    def _reassemble_dub(segments: list[dict], out_path: Path, delta: float) -> Path | None:
        if not segments:
            return None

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
            start_ms = max(0, int((float(s.get("start", 0.0)) + delta) * 1000))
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