from dataclasses import dataclass, field
from pathlib import Path
from ..filter import Filter
from PIL import Image
from ..utils.ffmpeg_utils import generate_sprite_image


@dataclass
class SpriteGeneratorInput:
    path: Path
@dataclass
class SpriteGeneratorOutput:
    is_valid: bool
    image: Image
    error_messages: list[str] = field(default_factory=list)
class SpriteGenerator(Filter[SpriteGeneratorInput, SpriteGeneratorOutput]):
    def process(self, data: SpriteGeneratorInput) -> SpriteGeneratorOutput:
        error_messages: list[str] = []
        image = generate_sprite_image(data.path)
        if image is None:
            error_messages.append("Failed to generate sprite image")
        
        ok = len(error_messages) == 0
        return SpriteGeneratorOutput(is_valid=ok, image=image, error_messages=error_messages)