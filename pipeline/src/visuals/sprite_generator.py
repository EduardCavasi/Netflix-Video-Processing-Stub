import logging
import os

from ..filter import Filter
from ..utils.ffmpeg_utils import generate_sprite_image
from ..model.contracts import SpriteGeneratorInput, SpriteGeneratorOutput


class SpriteGenerator(Filter[SpriteGeneratorInput, SpriteGeneratorOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: SpriteGeneratorInput) -> SpriteGeneratorOutput:
        self.logger.info(f"Processing file: {data.path}")
        error_messages: list[str] = []
        image = generate_sprite_image(data.path)
        if image is None:
            error_messages.append("Failed to generate sprite image")
            self.logger.error(f"Failed to generate sprite image for file {data.path}")
        output_path = data.output_path / "images"
        os.makedirs(output_path, exist_ok=True)
        image_path = output_path / f"{data.path.stem}_sprite.png"
        image.save(image_path)
        if not image_path.exists():
            image_path = None
            error_messages.append("Failed to save sprite image")
            self.logger.error(f"Failed to save sprite image for file {data.path}")
        
        ok = len(error_messages) == 0
        if ok == True:
            self.logger.info(f"Sprite image generated for file: {data.path}")
        return SpriteGeneratorOutput(is_valid=ok, image_path=image_path, error_messages=error_messages)