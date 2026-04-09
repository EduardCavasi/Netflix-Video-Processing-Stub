from ..filter import Filter
from ..utils.ffmpeg_utils import generate_sprite_image
from ..model.contracts import SpriteGeneratorInput, SpriteGeneratorOutput


class SpriteGenerator(Filter[SpriteGeneratorInput, SpriteGeneratorOutput]):
    def process(self, data: SpriteGeneratorInput) -> SpriteGeneratorOutput:
        error_messages: list[str] = []
        image = generate_sprite_image(data.path)
        if image is None:
            error_messages.append("Failed to generate sprite image")

        image_path = data.output_path / f"{data.path.stem}_sprite.png"
        image.save(image_path)
        if not image_path.exists():
            image_path = None
            error_messages.append("Failed to save sprite image")

        ok = len(error_messages) == 0
        return SpriteGeneratorOutput(is_valid=ok, image_path=image_path, error_messages=error_messages)