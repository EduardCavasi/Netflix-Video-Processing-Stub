from ..filter import Filter

from ..model.contracts import SafetyScannerInput, SafetyScannerOutput
from ..model.domain import SceneClassName, SafetyViolation

class SafetyScanner(Filter[SafetyScannerInput, SafetyScannerOutput]):
    def process(self, data: SafetyScannerInput) -> SafetyScannerOutput:
        error_messages: list[str] = []
        safety_violations: list[SafetyViolation] = []
        medium_severity_dict = ["sex", "violence", "alcohol", "smoking", "ai"]
        high_severity_dict = ["suicide", "drug", "fuck"]
        for scene_index in data.scene_indexes:
            if scene_index.class_name == SceneClassName.ACTION:
                safety_violations.append(SafetyViolation(
                    start=scene_index.start_timestamp,
                    end=scene_index.end_timestamp,
                    severity="low",
                    description="Action scene detected",
                ))
        for transcript_segment in data.transcript_segments:
            for medium_severity_word in medium_severity_dict:
                if medium_severity_word in transcript_segment.text.lower():
                    safety_violations.append(SafetyViolation(
                        start=transcript_segment.start,
                        end=transcript_segment.end,
                        severity="medium",
                        description="Medium severity word detected: " + medium_severity_word,
                    ))
            for high_severity_word in high_severity_dict:
                if high_severity_word in transcript_segment.text.lower():
                    safety_violations.append(SafetyViolation(
                        start=transcript_segment.start,
                        end=transcript_segment.end,
                        severity="high",
                        description="High severity word detected: " + high_severity_word,
                    ))
        
        ok = len(error_messages) == 0
        return SafetyScannerOutput(is_valid=ok, safety_violations=safety_violations, error_messages=error_messages)