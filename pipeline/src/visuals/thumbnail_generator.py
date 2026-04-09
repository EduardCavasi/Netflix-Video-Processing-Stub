import random
from pathlib import Path
from PIL import Image

from ..filter import Filter
from ..model.contracts import ThumbnailGeneratorInput, ThumbnailGeneratorOutput

SPRITE_COLS = 5
SPRITE_ROWS = 5

class ThumbnailGenerator(Filter[ThumbnailGeneratorInput, ThumbnailGeneratorOutput]):
    def process(self, data: ThumbnailGeneratorInput) -> ThumbnailGeneratorOutput:
        error_messages: list[str] = []

        if not data.sprite_path.is_file():
            error_messages.append(f"Sprite file does not exist: {data.sprite_path}")
            return ThumbnailGeneratorOutput(is_valid=False, thumbnail_paths=[], error_messages=error_messages)

        try:
            sprite = Image.open(data.sprite_path)
        except Exception as e:
            error_messages.append(f"Failed to open sprite image: {e}")
            return ThumbnailGeneratorOutput(is_valid=False, thumbnail_paths=[], error_messages=error_messages)

        tile_w = sprite.width // SPRITE_COLS
        tile_h = sprite.height // SPRITE_ROWS
        total_tiles = SPRITE_COLS * SPRITE_ROWS
        stem = data.sprite_path.stem.replace("_sprite", "")

        tile_indexes = random.sample(range(total_tiles), min(data.thumbnail_count, total_tiles))
        thumbnail_paths: list[Path] = []

        for i, tile_index in enumerate(tile_indexes):
            col = tile_index % SPRITE_COLS
            row = tile_index // SPRITE_COLS
            thumbnail = sprite.crop((col * tile_w, row * tile_h, (col + 1) * tile_w, (row + 1) * tile_h))
            thumbnail_path = data.output_path / f"{stem}_thumbnail_{i}.png"
            try:
                thumbnail.save(thumbnail_path)
                thumbnail_paths.append(thumbnail_path)
            except Exception as e:
                error_messages.append(f"Failed to save thumbnail {i}: {e}")

        ok = len(error_messages) == 0 and len(thumbnail_paths) > 0
        return ThumbnailGeneratorOutput(is_valid=ok, thumbnail_paths=thumbnail_paths, error_messages=error_messages)
