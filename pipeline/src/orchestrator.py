import os
from pathlib import Path
import logging
import threading
import shutil

from .states import State
from .ingest.integrity_check import IntegrityCheck, IntegrityCheckInput
from .analysis.scene_index import SceneIndexer, SceneIndexerInput
from .visuals.sprite_generator import SpriteGenerator, SpriteGeneratorInput
from .visuals.thumbnail_generator import ThumbnailGenerator, ThumbnailGeneratorInput
from .visuals.transcoder import Transcoder, TranscoderInput
from .audio_to_text.speech_to_text import SpeechToText, SpeechToTextInput
from .audio_to_text.translator import Translator, TranslatorInput
from .audio_to_text.full_dubbing import FullDubbing, FullDubbingInput
from .compliance.safety_scanner import SafetyScanner, SafetyScannerInput
from .compliance.regional_branding import RegionalBranding, RegionalBrandingInput
from .packaging.drm_wrapper import DRMWrapper, DRMWrapperInput
from .packaging.manifest_builder import ManifestBuilder, ManifestBuilderInput

class Orchestrator:
    def __init__(self):
        self.transitions = {
            State.WAIT: [State.INGEST],
            State.INGEST: [State.ANALYSIS],
            State.ANALYSIS: [State.VISUALS_TRANSCODER_AND_SPRITE_GENERATION],
            State.VISUALS_TRANSCODER_AND_SPRITE_GENERATION: [State.VISUALS_THUMBNAIL_GENERATION],
            State.VISUALS_THUMBNAIL_GENERATION: [State.AUDIO_TO_TEXT_SPEECH_TO_TEXT],
            State.AUDIO_TO_TEXT_SPEECH_TO_TEXT: [State.AUDIO_TO_TEXT_TRANSLATION],
            State.AUDIO_TO_TEXT_TRANSLATION: [State.AUDIO_TO_TEXT_FULL_DUBBING],
            State.AUDIO_TO_TEXT_FULL_DUBBING: [State.COMPLIANCE_SAFETY_SCANNER_AND_REGIONAL_BRANDING],
            State.COMPLIANCE_SAFETY_SCANNER_AND_REGIONAL_BRANDING: [State.PACKAGING_DRM_WRAPPER],
            State.PACKAGING_DRM_WRAPPER: [State.PACKAGING_MANIFEST_BUILDER],
            State.PACKAGING_MANIFEST_BUILDER: [State.COMPLETED],
            State.COMPLETED: [State.WAIT],
            State.FAILED: [State.WAIT],
        }

        self.current_state = State.WAIT
        if os.path.exists("app.log"):
            os.remove("app.log")
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

        self.init_filters()

    def init_filters(self):
        self.integrity_check = IntegrityCheck()
        self.scene_indexer = SceneIndexer()
        self.sprite_generator = SpriteGenerator()
        self.thumbnail_generator = ThumbnailGenerator()
        self.transcoder = Transcoder()
        self.speech_to_text = SpeechToText()
        self.translator = Translator()
        self.full_dubbing = FullDubbing()
        self.safety_scanner = SafetyScanner()
        self.regional_branding = RegionalBranding()
        self.drm_wrapper = DRMWrapper()
        self.manifest_builder = ManifestBuilder()

    def transition(self):
        self.current_state = self.transitions[self.current_state][0]

    def transcoder_worker(self, input: TranscoderInput):
        self.transcoder_output = self.transcoder.process(input)
    def sprite_generator_worker(self, input: SpriteGeneratorInput):
        self.sprite_generator_output = self.sprite_generator.process(input)
    def safety_scanner_worker(self, input: SafetyScannerInput):
        self.safety_scanner_output = self.safety_scanner.process(input)
    def regional_branding_worker(self, input: RegionalBrandingInput):
        self.regional_branding_output = self.regional_branding.process(input)

    def state_machine(self, nr_retries: int = 3):
        if nr_retries <= 0:
            self.transition()
            return False
        ok = False
        match self.current_state:
            case State.WAIT:
                self.asset_id = input("Enter the asset ID: ")
                self.video_path = Path(input("Enter the video path: "))
                self.initial_language = input("Enter the initial language of the video: ")
                self.output_path = Path(input("Enter the output path: ")) / self.asset_id
                self.target_language = input("Enter the target language: ")
                shutil.rmtree(self.output_path, ignore_errors=True)
                os.makedirs(self.output_path, exist_ok=True)
                ok = True
            case State.INGEST:
                integrity_check_input = IntegrityCheckInput(path=self.video_path)
                self.integrity_check_output = self.integrity_check.process(integrity_check_input)
                if self.integrity_check_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying integrity check for asset: {self.asset_id}")
            case State.ANALYSIS:
                scene_indexer_input = SceneIndexerInput(path=self.video_path)
                self.scene_indexer_output = self.scene_indexer.process(scene_indexer_input)
                if self.scene_indexer_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying scene indexer for asset: {self.asset_id}")
            case State.VISUALS_TRANSCODER_AND_SPRITE_GENERATION:
                transcoder_input = TranscoderInput(path=self.video_path, output_path=self.output_path)
                sprite_generator_input = SpriteGeneratorInput(path=self.video_path, output_path=self.output_path)
                transcoder_thread = threading.Thread(target=self.transcoder_worker, args=(transcoder_input,))
                sprite_generator_thread = threading.Thread(target=self.sprite_generator_worker, args=(sprite_generator_input,))
                transcoder_thread.start()
                sprite_generator_thread.start()
                transcoder_thread.join()
                sprite_generator_thread.join()
                if self.transcoder_output.is_valid and self.sprite_generator_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying transcoder and sprite generator for asset: {self.asset_id}")
            case State.VISUALS_THUMBNAIL_GENERATION:
                thumbnail_generator_input = ThumbnailGeneratorInput(sprite_path=self.sprite_generator_output.image_path, output_path=self.output_path)
                self.thumbnail_generator_output = self.thumbnail_generator.process(thumbnail_generator_input)
                if self.thumbnail_generator_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying thumbnail generator for asset: {self.asset_id}")
            case State.AUDIO_TO_TEXT_SPEECH_TO_TEXT:
                speech_to_text_input = SpeechToTextInput(path=self.video_path, language=self.initial_language, save_to_file=True, output_path=self.output_path)
                self.speech_to_text_output = self.speech_to_text.process(speech_to_text_input)
                if self.speech_to_text_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying speech to text for asset: {self.asset_id}")
            case State.AUDIO_TO_TEXT_TRANSLATION:
                translator_input = TranslatorInput(text=self.speech_to_text_output.whole_text, target_language=self.target_language, save_to_file=True, output_path=self.output_path)
                self.translator_output = self.translator.process(translator_input)
                if self.translator_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying translator for asset: {self.asset_id}")
            case State.AUDIO_TO_TEXT_FULL_DUBBING:
                full_dubbing_input = FullDubbingInput(video_path=self.video_path, initial_language=self.initial_language, target_language=self.target_language, output_path=self.output_path)
                self.full_dubbing_output = self.full_dubbing.process(full_dubbing_input)
                if self.full_dubbing_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying full dubbing for asset: {self.asset_id}")
            case State.COMPLIANCE_SAFETY_SCANNER_AND_REGIONAL_BRANDING:
                safety_scanner_input = SafetyScannerInput(path=self.video_path, scene_indexes=self.scene_indexer_output.scene_index, transcript_segments=self.speech_to_text_output.segments)
                regional_branding_input = RegionalBrandingInput(
                    transcoded_video_paths=self.transcoder_output.transcoded_video_paths,
                    output_path=self.output_path,
                    region="ro",
                )
                regional_branding_thread = threading.Thread(target=self.regional_branding_worker, args=(regional_branding_input,))
                safety_scanner_thread = threading.Thread(target=self.safety_scanner_worker, args=(safety_scanner_input,))
                safety_scanner_thread.start()
                regional_branding_thread.start()
                safety_scanner_thread.join()
                regional_branding_thread.join()
                if self.safety_scanner_output.is_valid and self.regional_branding_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying safety scanner and regional branding for asset: {self.asset_id}")
            case State.PACKAGING_DRM_WRAPPER:
                drm_wrapper_input = DRMWrapperInput(
                    asset_id=self.asset_id,
                    trascoded_video_paths=self.regional_branding_output.branded_video_paths,
                    audio_paths=[self.full_dubbing_output.full_dubbed_audio_path],
                    output_path=self.output_path,
                    drm_schemes=["widevine"],
                    keys={"kid": "1234567890"},
                )
                self.drm_wrapper_output = self.drm_wrapper.process(drm_wrapper_input)
                if self.drm_wrapper_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying drm wrapper for asset: {self.asset_id}")
            case State.PACKAGING_MANIFEST_BUILDER:
                manifest_builder_input = ManifestBuilderInput(
                    asset_id=self.asset_id,
                    drm_wrapped_transcoded_video_paths=self.drm_wrapper_output.drm_wrapped_video_paths,
                    sprite_path=self.sprite_generator_output.image_path,
                    thumbnail_paths=self.thumbnail_generator_output.thumbnail_paths,
                    source_transcript_path=self.speech_to_text_output.speech_to_text_path,
                    translated_transcript_path=[self.translator_output.translated_text_path],
                    drm_wrapped_audio_paths=[self.full_dubbing_output.full_dubbed_audio_path],
                    safety_violations=self.safety_scanner_output.safety_violations,
                    scene_index=self.scene_indexer_output.scene_index,
                    drm_metadata=self.drm_wrapper_output.drm_metadata,
                    output_path=self.output_path,
                )
                self.manifest_builder_output = self.manifest_builder.process(manifest_builder_input)
                if self.manifest_builder_output.is_valid:
                    ok = True
                else:
                    ok = False
                    self.logger.warning(f"Retrying manifest builder for asset: {self.asset_id}")
            case State.COMPLETED:
                self.logger.info(f"Asset: {self.asset_id} processed successfully")
                ok = True
            case State.FAILED:
                self.logger.error(f"Asset: {self.asset_id} processing failed")
                ok = True
            case _:
                self.logger.error(f"Invalid state: {self.current_state}")
                self.current_state = State.FAILED
        if ok == True:
            self.transition()
            return True
        else:
            return self.state_machine(nr_retries - 1)

    def run(self):
        while(True):
            self.state_machine()