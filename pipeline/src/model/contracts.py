from dataclasses import dataclass, field
from pathlib import Path
from PIL import Image

from .domain import VideoFormat, SceneClass, Segment, SafetyViolation

@dataclass
class IntegrityCheckInput:
    path: Path
    expected_sha256: str | None = None

@dataclass
class IntegrityCheckOutput:
    is_valid: bool
    format: VideoFormat
    error_messages: list[str] = field(default_factory=list)

@dataclass
class SceneIndexerInput:
    path: Path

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
    output_path: Path

@dataclass
class SpriteGeneratorOutput:
    is_valid: bool
    image_path: Path | None
    error_messages: list[str] = field(default_factory=list)

@dataclass
class ThumbnailGeneratorInput:
    sprite_path: Path
    output_path: Path
    thumbnail_count: int = 3

@dataclass
class ThumbnailGeneratorOutput:
    is_valid: bool
    thumbnail_paths: list[Path] = field(default_factory=list)
    error_messages: list[str] = field(default_factory=list)

@dataclass
class TranscoderInput:
    path: Path
    output_path: Path

@dataclass
class TranscoderOutput:
    is_valid: bool
    transcoded_video_paths: dict[str, Path] = field(default_factory=dict)
    error_messages: list[str] = field(default_factory=list)

@dataclass
class TranslatorInput:
    text: str
    target_language: str
    save_to_file: bool = False
    output_path: Path | None = None

@dataclass
class TranslatorOutput:
    is_valid: bool
    translated_text: str
    translated_text_path: Path | None
    error_messages: list[str]

@dataclass
class SpeechToTextInput:
    path: Path
    language: str
    save_to_file: bool = False
    output_path: Path | None = None

@dataclass
class SpeechToTextOutput:
    is_valid: bool
    segments: list[Segment]
    whole_text: str
    speech_to_text_path: Path | None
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
    error_messages: list[str]

@dataclass
class AiDubberInput:
    text: str
    language: str
    output_path: Path
    
@dataclass
class AiDubberOutput:
    is_valid: bool
    output_path: Path
    error_messages: list[str]

@dataclass
class SafetyScannerInput:
    path: Path
    scene_indexes: list[SceneClass]
    transcript_segments: list[Segment]

@dataclass
class SafetyScannerOutput:
    is_valid: bool
    safety_violations: list[SafetyViolation]
    error_messages: list[str]

@dataclass
class RegionalBrandingInput:
    transcoded_video_paths: dict[str, Path]
    output_path: Path
    region: str

@dataclass
class RegionalBrandingOutput:
    is_valid: bool
    branded_video_paths: dict[str, Path] = field(default_factory=dict)
    error_messages: list[str] = field(default_factory=list)

@dataclass
class DRMWrapperInput:
    asset_id: str
    trascoded_video_paths: dict[str, Path]
    audio_paths: list[Path]
    output_path: Path
    drm_schemes: list[str]
    keys: dict[str, str]

@dataclass
class DRMWrapperOutput:
    is_valid: bool
    drm_wrapped_video_paths: dict[str, Path]
    drm_wrapped_audio_paths: list[Path]
    drm_metadata: dict[str, str]
    error_messages: list[str]

@dataclass
class ManifestBuilderInput:
    asset_id: str

    drm_wrapped_transcoded_video_paths: dict[str, Path]
    
    sprite_path: Path
    thumbnail_paths: list[Path]
    
    source_transcript_path: Path
    translated_transcript_path: list[Path]

    drm_wrapped_audio_paths: list[Path]

    safety_violations: list[SafetyViolation]
    scene_index: list[SceneClass]

    drm_metadata: dict[str, str]
    
    output_path: Path

@dataclass
class ManifestBuilderOutput:
    is_valid: bool
    manifest_path: Path
    error_messages: list[str]