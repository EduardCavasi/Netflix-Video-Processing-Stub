from enum import Enum
from dataclasses import dataclass

class VideoFormat(Enum):
    MP4 = "mp4"
    WEBM = "webm"
    MKV = "mkv"
    UNKNOWN = "unknown"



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
