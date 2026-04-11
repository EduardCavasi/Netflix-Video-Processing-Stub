import logging
from gtts import gTTS

from ..filter import Filter
from ..model.contracts import AiDubberInput, AiDubberOutput

class AiDubber(Filter[AiDubberInput, AiDubberOutput]):
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: AiDubberInput) -> AiDubberOutput:
        self.logger.info(f"Processing text: {data.text}")
        error_messages: list[str] = []
        try:
            tts = gTTS(text=data.text, lang=data.language)
            tts.save(data.output_path)
        except Exception as e:
            error_messages.append(f"Failed to save audio: {e}")
            self.logger.error(f"Failed to save audio: {e}")

        ok = len(error_messages) == 0
        if ok == True:
            self.logger.info(f"Audio saved for text: {data.text}")
        return AiDubberOutput(is_valid=ok, output_path=data.output_path, error_messages=error_messages)