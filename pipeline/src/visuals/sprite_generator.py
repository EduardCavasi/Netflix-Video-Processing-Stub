from dataclasses import dataclass, field

from ..filter import Filter
from ..utils.ffmpeg_utils import generate_sprite_image
from ..model.contracts import SpriteGeneratorInput, SpriteGeneratorOutput


class SpriteGenerator(Filter[SpriteGeneratorInput, SpriteGeneratorOutput]):
    def process(self, data: SpriteGeneratorInput) -> SpriteGeneratorOutput:
        error_messages: list[str] = []
        image = generate_sprite_image(data.path)
        if image is None:
            error_messages.append("Failed to generate sprite image")
        
        ok = len(error_messages) == 0
        return SpriteGeneratorOutput(is_valid=ok, image=image, error_messages=error_messages)