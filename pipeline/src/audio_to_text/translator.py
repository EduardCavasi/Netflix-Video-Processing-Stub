from pathlib import Path
from ..filter import Filter
from deep_translator import GoogleTranslator

from ..model.contracts import TranslatorInput, TranslatorOutput

class Translator(Filter[TranslatorInput, TranslatorOutput]):
    def process(self, data: TranslatorInput) -> TranslatorOutput:
        error_messages: list[str] = []
        translated_text: str = ''
        try:
            translator = GoogleTranslator(source="auto", target=data.target_language)
            translated_text = translator.translate(data.text)
        except Exception as e:
            error_messages.append(f"Failed to translate text: {e}")
            return TranslatorOutput(is_valid=False, translated_text="", translated_text_path=None, error_messages=error_messages)
        
        output_path: Path | None = None
        if data.save_to_file:
            if data.output_path is None:
                error_messages.append("Output path is required to save translated text to file")
                return TranslatorOutput(is_valid=False, translated_text="", translated_text_path=None, error_messages=error_messages)

            output_path = data.output_path / f"translated_{data.target_language}.txt"
            with open(output_path, "w") as f:
                f.write(translated_text)
            if not output_path.exists():
                output_path = None
                error_messages.append("Failed to save translated text to file")

        ok = len(error_messages) == 0
        return TranslatorOutput(is_valid=ok, translated_text=translated_text, translated_text_path=output_path, error_messages=error_messages)
