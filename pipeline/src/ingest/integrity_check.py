from ..filter import Filter
from pathlib import Path
import hashlib
import logging


from ..model.domain import VideoFormat
from ..model.contracts import IntegrityCheckInput, IntegrityCheckOutput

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

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        formatter = logging.Formatter("%(filename)s - %(asctime)s - %(levelname)s - %(message)s")
        handler = logging.FileHandler("app.log", mode="a", encoding="utf-8")
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)

    def process(self, data: IntegrityCheckInput) -> IntegrityCheckOutput:
        self.logger.info(f"Processing file: {data.path}")
        error_messages : list[str] = []
        path = data.path
        if not path.is_file():
            error_messages.append(f"File {path} is not a file")
            return IntegrityCheckOutput(is_valid=False, format=VideoFormat.UNKNOWN, error_messages=error_messages)

        # Check format
        with open(path, "rb") as f:
            header = f.read(4096)
            format = _detect_format(header)
            if format not in self.expected_format:
                self.logger.error(f"File {path} is not a valid video file (expected: {self.expected_format}, got: {format})")
                error_messages.append(f"File {path} is not a valid video file (expected: {self.expected_format}, got: {format})")
        
        #Check SHA-256 hash
        #skip for stub implementation
        """
        sha256 = _sha256_file(path)
        if data.expected_sha256 is not None and sha256 != data.expected_sha256:
            error_messages.append(f"File {path} has an invalid SHA-256 hash")
        """
        
        ok = len(error_messages) == 0
        if ok == True:
            self.logger.info(f"Format check passed for file: {path}, format: {format}")
        return IntegrityCheckOutput(is_valid=ok, format=format, error_messages=error_messages)