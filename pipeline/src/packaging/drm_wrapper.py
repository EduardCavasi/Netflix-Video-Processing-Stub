import shutil
import uuid
import logging
from pathlib import Path

from ..filter import Filter
from ..model.contracts import DRMWrapperInput, DRMWrapperOutput


class DRMWrapper(Filter[DRMWrapperInput, DRMWrapperOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: DRMWrapperInput) -> DRMWrapperOutput:
        self.logger.info(f"Processing asset: {data.asset_id}")
        error_messages: list[str] = []
        drm_dir = data.output_path / "drm"
        drm_dir.mkdir(parents=True, exist_ok=True)

        if not data.trascoded_video_paths:
            error_messages.append("No transcoded video paths provided")
            self.logger.error(f"No transcoded video paths provided")
            return DRMWrapperOutput(
                is_valid=False,
                drm_wrapped_video_paths={},
                drm_wrapped_audio_paths=[],
                drm_metadata={},
                error_messages=error_messages,
            )

        drm_wrapped_video_paths: dict[str, Path] = {}
        for variant, src_path in data.trascoded_video_paths.items():
            if src_path is None:
                continue
            src_path = Path(src_path)
            if not src_path.is_file():
                error_messages.append(f"Video variant '{variant}' not found: {src_path}")
                self.logger.error(f"Video variant '{variant}' not found: {src_path}")
                continue

            dest = drm_dir / src_path.parent.name / src_path.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_path, dest)
            drm_wrapped_video_paths[variant] = dest

        drm_wrapped_audio_paths: list[Path] = []
        for src_path in data.audio_paths:
            if src_path is None:
                continue
            if not Path(src_path).is_file():
                error_messages.append(f"Audio path not found: {src_path}")
                continue
            dest = drm_dir / f"{Path(src_path).name}_encrypted{Path(src_path).suffix}"
            shutil.copy2(src_path, dest)
            drm_wrapped_audio_paths.append(dest)

        kid = str(uuid.uuid4()).replace("-", "").upper()
        drm_metadata = {
            "kid": kid,
            "schemes": ",".join(data.drm_schemes),
            "license_url": f"https://license.example.com/{data.asset_id}",
            "encryption": "stub",
        }

        ok = len(error_messages) == 0 and len(drm_wrapped_video_paths) > 0
        if ok == True:
            self.logger.info(f"DRM wrapped successfully for asset: {data.asset_id}")
        return DRMWrapperOutput(
            is_valid=ok,
            drm_wrapped_video_paths=drm_wrapped_video_paths,
            drm_wrapped_audio_paths=drm_wrapped_audio_paths,
            drm_metadata=drm_metadata,
            error_messages=error_messages,
        )
