from pathlib import Path
from deep_translator import GoogleTranslator
import logging
import os

from ..model.contracts import TranslatorInput, TranslatorOutput
from ..filter import Filter

class Translator(Filter[TranslatorInput, TranslatorOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: TranslatorInput) -> TranslatorOutput:
        self.logger.info(f"Processing text: {data.text}")
        error_messages: list[str] = []
        translated_text: str = ''
        try:
            translator = GoogleTranslator(source="auto", target=data.target_language)
            translated_text = translator.translate(data.text)
        except Exception as e:
            error_messages.append(f"Failed to translate text: {e}")
            self.logger.error(f"Failed to translate text: {e}")
            return TranslatorOutput(is_valid=False, translated_text="", translated_text_path=None, error_messages=error_messages)
        
        output_path: Path | None = None
        if data.save_to_file:
            if data.output_path is None:
                error_messages.append("Output path is required to save translated text to file")
                self.logger.error(f"Output path is required to save translated text to file")
                return TranslatorOutput(is_valid=False, translated_text="", translated_text_path=None, error_messages=error_messages)

            output_path = data.output_path / "text" / f"translated_{data.target_language}.txt"
            os.makedirs(output_path.parent, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(translated_text)
            if not output_path.exists():
                output_path = None
                error_messages.append("Failed to save translated text to file")
                self.logger.error(f"Failed to save translated text to file")

        ok = len(error_messages) == 0
        if ok == True:
            self.logger.info(f"Translated text: {translated_text}")

        return TranslatorOutput(is_valid=ok, translated_text=translated_text, translated_text_path=output_path, error_messages=error_messages)
