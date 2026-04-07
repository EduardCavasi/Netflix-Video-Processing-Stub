from dataclasses import dataclass, field
from pathlib import Path
from ..filter import Filter
from ..utils.ffmpeg_utils import get_complexity, transcode
import os
@dataclass
class TranscoderInput:
    path: Path
    output_path: Path
@dataclass
class TranscoderOutput:
    is_valid: bool
    image_paths: dict[str, Path] = field(default_factory=dict)
    error_messages: list[str] = field(default_factory=list)
class Transcoder(Filter[TranscoderInput, TranscoderOutput]):
    def process(self, data: TranscoderInput) -> TranscoderOutput:
        error_messages: list[str] = []
        encoder = {
            "mp4": "h264",
            "mkv": "hevc",
            "webm": "vp9"
        }
        tier = get_complexity(data.path)["tier"]
        image_paths = {}
        for format in ["mp4", "mkv", "webm"]:
            for quality in ["4k", "1080p", "720p"]:
                transcoded_file = data.output_path / f"{encoder[format]}" / f"{quality}_{encoder[format]}.{format}"
                os.makedirs(transcoded_file.parent, exist_ok=True)
                transcoded_file = transcode(data.path, format, quality, tier, transcoded_file)
                if transcoded_file is None:
                    error_messages.append(f"Failed to transcode {data.path} to {format} {quality}")
                else:
                    image_paths[format + "_" + quality] = transcoded_file
        ok = len(error_messages) == 0
        return TranscoderOutput(is_valid=ok, image_paths=image_paths, error_messages=error_messages)
