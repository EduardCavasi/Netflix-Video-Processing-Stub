from dataclasses import dataclass
from ..filter import Filter
from deep_translator import GoogleTranslator
@dataclass
class TranslatorInput:
    text: str
    target_language: str
@dataclass
class TranslatorOutput:
    is_valid: bool
    translated_text: str
    error_messages: list[str]

class Translator(Filter[TranslatorInput, TranslatorOutput]):
    def process(self, data: TranslatorInput) -> TranslatorOutput:
        error_messages: list[str] = []
        translated_text: str = ''
        try:
            translator = GoogleTranslator(source="auto", target=data.target_language)
            translated_text = translator.translate(data.text)
        except Exception as e:
            error_messages.append(f"Failed to translate text: {e}")
        ok = len(error_messages) == 0
        return TranslatorOutput(is_valid=ok, translated_text=translated_text, error_messages=error_messages)
