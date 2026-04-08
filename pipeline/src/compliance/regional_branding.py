from dataclasses import dataclass
from pathlib import Path
from ..filter import Filter
from ..utils.ffmpeg_utils import add_logo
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

class RegionalBranding(Filter[RegionalBrandingInput, RegionalBrandingOutput]):
    def process(self, data: RegionalBrandingInput) -> RegionalBrandingOutput:
        output_path = data.output_path / f"{data.path.stem}_{data.region}_logo{data.path.suffix}"
        error_messages: list[str] = []
        module_dir = Path(__file__).resolve().parent
        logos_dir = module_dir / "logos"
        brands = {
            "ro": logos_dir / "ro_logo.png",
            "en": logos_dir / "en_logo.png",
        }
        if data.region not in brands:
            error_messages.append(f"Invalid region: {data.region}")
            return RegionalBrandingOutput(is_valid=False, output_path=output_path, error_messages=error_messages)
        logo_path = brands[data.region]
        if not logo_path.exists():
            error_messages.append(f"Logo file does not exist: {logo_path}")
            return RegionalBrandingOutput(is_valid=False, output_path=output_path, error_messages=error_messages)
        add_logo_output = add_logo(data.path, logo_path, output_path)
        if not add_logo_output:
            error_messages.append("Failed to add logo")
            return RegionalBrandingOutput(is_valid=False, output_path=output_path, error_messages=error_messages)
        return RegionalBrandingOutput(is_valid=True, output_path=output_path, error_messages=error_messages)