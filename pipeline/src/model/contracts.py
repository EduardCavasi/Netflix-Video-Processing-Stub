from dataclasses import dataclass, field
from pathlib import Path
from PIL import Image

from .domain import VideoFormat, SceneClass

@dataclass
class IntegrityCheckInput:
    path: str
    expected_sha256: str | None = None

@dataclass
class IntegrityCheckOutput:
    is_valid: bool
    format: VideoFormat
    error_messages: list[str] = field(default_factory=list)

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

@dataclass
class SpriteGeneratorInput:
    path: Path

@dataclass
class SpriteGeneratorOutput:
    is_valid: bool
    image: Image
    error_messages: list[str] = field(default_factory=list)

@dataclass
class TranscoderInput:
    path: Path
    output_path: Path

@dataclass
class TranscoderOutput:
    is_valid: bool
    image_paths: dict[str, Path] = field(default_factory=dict)
    error_messages: list[str] = field(default_factory=list)

@dataclass
class TranslatorInput:
    text: str
    target_language: str

@dataclass
class TranslatorOutput:
    is_valid: bool
    translated_text: str
    error_messages: list[str]

@dataclass
class SpeechToTextInput:
    path: Path
    language: str

@dataclass
class SpeechToTextOutput:
    is_valid: bool
    segments: list[dict[str, any]]
    error_messages: list[str]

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

@dataclass
class SafetyScannerInput:
    path: Path
    scene_indexes: list[SceneClass]
    transcript_segments: list[dict[str, any]]

@dataclass
class SafetyScannerOutput:
    is_valid: bool
    safety_violations: list[dict[str, any]]
    error_messages: list[str]

@dataclass
class RegionalBrandingInput:
    path: Path
    output_path: Path
    region: str

@dataclass
class RegionalBrandingOutput:
    is_valid: bool
    output_path: Path
    error_messages: list[str]