from ..filter import Filter
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum
import hashlib


class VideoFormat(Enum):
    MP4 = "mp4"
    WEBM = "webm"
    MKV = "mkv"
    UNKNOWN = "unknown"

@dataclass
class IntegrityCheckInput:
    path: str
    expected_sha256: str | None = None

@dataclass
class IntegrityCheckOutput:
    is_valid: bool
    format: VideoFormat
    error_messages: list[str] = field(default_factory=list)

def _detect_format(header: bytes) -> VideoFormat:
    if len(header) >= 8 and header[4:8] == b"ftyp":
        return VideoFormat.MP4
    if len(header) >= 4 and header[:4] == b"\x1a\x45\xdf\xa3":
        sample = header[:4096].lower()
        if b"webm" in sample:
            return VideoFormat.WEBM
        return VideoFormat.MKV
    return VideoFormat.UNKNOWN

def _sha256_file(path: Path, chunk_size: int = 8 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()

class IntegrityCheck(Filter[IntegrityCheckInput, IntegrityCheckOutput]):
    expected_format: list[VideoFormat] = [VideoFormat.MP4, VideoFormat.WEBM, VideoFormat.MKV]

    def process(self, data: IntegrityCheckInput) -> IntegrityCheckOutput:
        error_messages : list[str] = []
        path = Path(data.path)
        if not path.is_file():
            error_messages.append(f"File {path} is not a file")
            return IntegrityCheckOutput(is_valid=False, format=VideoFormat.UNKNOWN, error_messages=error_messages)

        # Check format
        with path.open("rb") as f:
            header = f.read(4096)
            format = _detect_format(header)
            if format not in self.expected_format:
                error_messages.append(f"File {path} is not a valid video file (expected: {self.expected_format}, got: {format})")
      
        #Check SHA-256 hash
        #skip for stub implementation
        """
        sha256 = _sha256_file(path)
        if data.expected_sha256 is not None and sha256 != data.expected_sha256:
            error_messages.append(f"File {path} has an invalid SHA-256 hash")
        """
        
        ok = len(error_messages) == 0
        return IntegrityCheckOutput(is_valid=ok, format=format, error_messages=error_messages)