# detection/detections_store.py
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

from common import config
from common.logging_utils import configure_logging

logger = configure_logging(__name__)

@dataclass
class DetectionEvent:
    camera_name: str
    label: str
    confidence: float
    timestamp_iso: str
    image_path: str

class DetectionsStore:
    """
    Guarda detecciones en un archivo JSONL (una por línea).
    Protegido con lock para uso concurrente.
    """

    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or config.DETECTIONS_DB_PATH)
        self._lock = threading.Lock()

    def append(self, event: DetectionEvent) -> None:
        line = json.dumps(asdict(event), ensure_ascii=False)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        logger.info(
            "Recorded detection: camera=%s label=%s conf=%.2f",
            event.camera_name,
            event.label,
            event.confidence,
        )

    def read_all(self) -> List[DetectionEvent]:
        if not self.path.exists():
            return []
        with self._lock:
            lines = self.path.read_text(encoding="utf-8").splitlines()
        events = []
        for line in lines:
            try:
                data = json.loads(line)
                events.append(DetectionEvent(**data))
            except Exception as e:
                logger.warning("Failed to parse line: %s (%s)", line, e)
        return events
