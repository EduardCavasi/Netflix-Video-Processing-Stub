import json

from ..filter import Filter
from ..model.contracts import ManifestBuilderInput, ManifestBuilderOutput


class ManifestBuilder(Filter[ManifestBuilderInput, ManifestBuilderOutput]):
    def process(self, data: ManifestBuilderInput) -> ManifestBuilderOutput:
        error_messages: list[str] = []
        data.output_path.mkdir(parents=True, exist_ok=True)
        manifest_path = data.output_path / "manifest.json"

        manifest = {
            "asset_id": data.asset_id,
            "video_variants": {
                variant: str(path)
                for variant, path in data.drm_wrapped_transcoded_video_paths.items()
            },
            "audio_tracks": [str(p) for p in data.drm_wrapped_audio_paths],
            "sprite": str(data.sprite_path),
            "thumbnails": [str(p) for p in data.thumbnail_paths],
            "transcripts": {
                "source": str(data.source_transcript_path),
                "translations": [str(p) for p in data.translated_transcript_path],
            },
            "scene_index": [
                {
                    "start": s.start_timestamp,
                    "end": s.end_timestamp,
                    "class": s.class_name.value,
                    "confidence": s.confidence,
                }
                for s in data.scene_index
            ],
            "compliance": {
                "safety_violations": [
                    {
                        "start": v.start,
                        "end": v.end,
                        "severity": v.severity,
                        "description": v.description,
                    }
                    for v in data.safety_violations
                ],
            },
            "drm": data.drm_metadata,
        }

        try:
            with open(manifest_path, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2)
        except Exception as e:
            error_messages.append(f"Failed to write manifest: {e}")
            return ManifestBuilderOutput(is_valid=False, manifest_path=manifest_path, error_messages=error_messages)

        if not manifest_path.exists():
            error_messages.append("Manifest file was not created")
            return ManifestBuilderOutput(is_valid=False, manifest_path=manifest_path, error_messages=error_messages)

        return ManifestBuilderOutput(is_valid=True, manifest_path=manifest_path, error_messages=error_messages)
