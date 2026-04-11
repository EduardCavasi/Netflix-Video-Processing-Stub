import os
import logging

from ..model.contracts import TranscoderInput, TranscoderOutput
from ..filter import Filter
from ..utils.ffmpeg_utils import get_complexity, transcode

class Transcoder(Filter[TranscoderInput, TranscoderOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: TranscoderInput) -> TranscoderOutput:
        self.logger.info(f"Processing file: {data.path}")
        output_path = data.output_path / "video"
        os.makedirs(output_path, exist_ok=True)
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
                transcoded_file = output_path / f"{encoder[format]}" / f"{quality}_{encoder[format]}.{format}"
                os.makedirs(transcoded_file.parent, exist_ok=True)
                transcoded_file = transcode(data.path, format, quality, tier, transcoded_file)
                if transcoded_file is None:
                    error_messages.append(f"Failed to transcode {data.path} to {format} {quality}")
                    self.logger.error(f"Failed to transcode {data.path} to {format} {quality}")
                else:
                    self.logger.info(f"Transcoded {data.path} to {format} {quality}")
                    transcoded_video_paths[format + "_" + quality] = transcoded_file
        ok = len(error_messages) == 0
        self.logger.info(f"Finished transcoding {data.path}")
        return TranscoderOutput(is_valid=ok, transcoded_video_paths=transcoded_video_paths, error_messages=error_messages)
