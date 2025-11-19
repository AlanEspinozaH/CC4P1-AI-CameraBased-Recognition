# common/config.py
from dataclasses import dataclass
from typing import List

# Direcciones/puertos de los servidores.
# Para desplegar en otras máquinas, solo cambias estos valores.

TRAINING_SERVER_HOST = "0.0.0.0"
TRAINING_SERVER_PORT = 6000

DETECTION_SERVER_HOST = "0.0.0.0"
DETECTION_SERVER_PORT = 7000

VIDEO_SERVER_HOST = "0.0.0.0"
VIDEO_SERVER_PORT = 8000

# Cámaras RTSP del sistema (rellenar con datos reales).
DEFAULT_CAMERAS: List[str] = [
    # "rtsp://user:pass@192.168.0.50:554/stream1",
]

MODEL_DIR = "models"
DETECTIONS_DB_PATH = "detections.jsonl"

@dataclass
class CameraConfig:
    name: str
    rtsp_url: str
