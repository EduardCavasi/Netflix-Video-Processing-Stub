import logging
from pathlib import Path
import os

from ..filter import Filter
from ..utils.ffmpeg_utils import add_logo
from ..model.contracts import RegionalBrandingInput, RegionalBrandingOutput


class RegionalBranding(Filter[RegionalBrandingInput, RegionalBrandingOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: RegionalBrandingInput) -> RegionalBrandingOutput:
        error_messages: list[str] = []
        if not data.transcoded_video_paths:
            error_messages.append("No transcoded video paths provided for branding")
            self.logger.error("No transcoded video paths provided for branding")
            return RegionalBrandingOutput(is_valid=False, error_messages=error_messages)

        module_dir = Path(__file__).resolve().parent
        logos_dir = module_dir / "logos"
        brands = {
            "ro": logos_dir / "ro_logo.png",
            "en": logos_dir / "en_logo.png",
        }
        if data.region not in brands:
            error_messages.append(f"Invalid region: {data.region}")
            self.logger.error(f"Invalid region: {data.region}")
            return RegionalBrandingOutput(is_valid=False, error_messages=error_messages)
        logo_path = brands[data.region]
        if not logo_path.exists():
            self.logger.error(f"Logo file does not exist: {logo_path}")
            error_messages.append(f"Logo file does not exist: {logo_path}")
            return RegionalBrandingOutput(is_valid=False, error_messages=error_messages)

        video_root = data.output_path / "video"
        branded_root = data.output_path / "branded"
        branded_video_paths: dict[str, Path] = {}

        for variant in sorted(data.transcoded_video_paths.keys()):
            src_path = Path(data.transcoded_video_paths[variant])
            self.logger.info(f"Processing video: {src_path}")
            if not src_path.is_file():
                error_messages.append(f"Variant '{variant}' missing or not a file: {src_path}")
                self.logger.error(f"Variant '{variant}' missing or not a file: {src_path}")
                continue
            try:
                rel = src_path.relative_to(video_root)
            except ValueError:
                rel = Path(src_path.parent.name) / src_path.name
            out_dir = branded_root / rel.parent
            os.makedirs(out_dir, exist_ok=True)
            branded_path = out_dir / f"{src_path.stem}_{data.region}_logo{src_path.suffix}"
            if not add_logo(src_path, logo_path, branded_path):
                error_messages.append(f"Failed to add logo for variant '{variant}': {src_path}")
                self.logger.error(f"Failed to add logo for variant '{variant}'")
                continue
            self.logger.info(f"Logo added to video: {src_path}")
            branded_video_paths[variant] = branded_path

        ok = len(branded_video_paths) == len(data.transcoded_video_paths)
        return RegionalBrandingOutput(
            is_valid=ok,
            branded_video_paths=branded_video_paths,
            error_messages=error_messages,
        )
