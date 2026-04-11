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
        handler = logging.FileHandler("app.log", mode="a")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: RegionalBrandingInput) -> RegionalBrandingOutput:
        output_path = data.output_path / "branded" / data.path.parent.name
        os.makedirs(output_path, exist_ok=True)
        self.logger.info(f"Processing video: {data.path}")
        branded_path = output_path / f"{data.path.stem}_{data.region}_logo{data.path.suffix}"
        error_messages: list[str] = []
        module_dir = Path(__file__).resolve().parent
        logos_dir = module_dir / "logos"
        brands = {
            "ro": logos_dir / "ro_logo.png",
            "en": logos_dir / "en_logo.png",
        }
        if data.region not in brands:
            error_messages.append(f"Invalid region: {data.region}")
            self.logger.error(f"Invalid region: {data.region}")
            return RegionalBrandingOutput(is_valid=False, branded_path=None, error_messages=error_messages)
        logo_path = brands[data.region]
        if not logo_path.exists():
            self.logger.error(f"Logo file does not exist: {logo_path}")
            error_messages.append(f"Logo file does not exist: {logo_path}")
            return RegionalBrandingOutput(is_valid=False, branded_path=None, error_messages=error_messages)
        add_logo_output = add_logo(data.path, logo_path, branded_path)
        if not add_logo_output:
            error_messages.append("Failed to add logo")
            self.logger.error(f"Failed to add logo")
            return RegionalBrandingOutput(is_valid=False, branded_path=None, error_messages=error_messages)
        else:
            self.logger.info(f"Logo added to video: {data.path}")
        return RegionalBrandingOutput(is_valid=True, branded_path=branded_path, error_messages=error_messages)