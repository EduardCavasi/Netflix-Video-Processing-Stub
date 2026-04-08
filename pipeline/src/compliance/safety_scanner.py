from dataclasses import dataclass
from pathlib import Path
from ..filter import Filter
from enum import Enum

class SceneClassName(Enum):
    DIALOG = "dialog"
    ACTION = "action"
    UNKNOWN = "unknown"
@dataclass
class SceneClass:
    start_timestamp: float
    end_timestamp: float
    class_name: SceneClassName
    confidence: float

@dataclass
class SafetyScannerInput:
    path: Path
    scene_indexes: list[SceneClass]
    transcript_segments: list[dict[str, any]]

@dataclass
class SafetyScannerOutput:
    is_valid: bool
    safety_violations: list[dict[str, any]]
    error_messages: list[str]

class SafetyScanner(Filter[SafetyScannerInput, SafetyScannerOutput]):
    def process(self, data: SafetyScannerInput) -> SafetyScannerOutput:
        error_messages: list[str] = []
        safety_violations: list[dict[str, any]] = []
        medium_severity_dict = ["sex", "violence", "alcohol", "smoking", "ai"]
        high_severity_dict = ["suicide", "drug", "fuck"]
        for scene_index in data.scene_indexes:
            if scene_index.class_name == SceneClassName.ACTION:
                safety_violations.append({
                    "start": scene_index.start_timestamp,
                    "end": scene_index.end_timestamp,
                    "severity": "low",
                    "description": "Action scene detected",
                })
        for transcript_segment in data.transcript_segments:
            for medium_severity_word in medium_severity_dict:
                if medium_severity_word in transcript_segment["text"].lower():
                    safety_violations.append({
                        "start": transcript_segment["start"],
                        "end": transcript_segment["end"],
                        "severity": "medium",
                        "description": "Medium severity word detected: " + medium_severity_word,
                    })
            for high_severity_word in high_severity_dict:
                if high_severity_word in transcript_segment["text"].lower():
                    safety_violations.append({
                        "start": transcript_segment["start"],
                        "end": transcript_segment["end"],
                        "severity": "high",
                        "description": "High severity word detected: " + high_severity_word,
                    })
        
        ok = len(error_messages) == 0
        return SafetyScannerOutput(is_valid=ok, safety_violations=safety_violations, error_messages=error_messages)