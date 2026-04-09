from ..filter import Filter
from ..utils.ffmpeg_utils import get_complexity, transcode
import os

from ..model.contracts import TranscoderInput, TranscoderOutput


class Transcoder(Filter[TranscoderInput, TranscoderOutput]):
    def process(self, data: TranscoderInput) -> TranscoderOutput:
        error_messages: list[str] = []
        encoder = {
            "mp4": "h264",
            "mkv": "hevc",
            "webm": "vp9"
        }
        tier = get_complexity(data.path)["tier"]
        transcoded_video_paths = {}
        for format in ["mp4", "mkv", "webm"]:
            for quality in ["4k", "1080p", "720p"]:
                transcoded_file = data.output_path / f"{encoder[format]}" / f"{quality}_{encoder[format]}.{format}"
                os.makedirs(transcoded_file.parent, exist_ok=True)
                transcoded_file = transcode(data.path, format, quality, tier, transcoded_file)
                if transcoded_file is None:
                    error_messages.append(f"Failed to transcode {data.path} to {format} {quality}")
                else:
                    transcoded_video_paths[format + "_" + quality] = transcoded_file
        ok = len(error_messages) == 0
        return TranscoderOutput(is_valid=ok, transcoded_video_paths=transcoded_video_paths, error_messages=error_messages)
