# detection/camera_worker.py
from __future__ import annotations

import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

from common.logging_utils import configure_logging
from common.config import CameraConfig, MODEL_DIR
from detection.detections_store import DetectionsStore, DetectionEvent

logger = configure_logging(__name__)

try:
    import cv2  # Para leer RTSP
except Exception:
    cv2 = None
    logger.warning("OpenCV (cv2) not available. CameraWorker will not capture real frames.")

class CameraWorker(threading.Thread):
    """
    Hilo que lee frames de una cámara RTSP y aplica el modelo.
    La lógica de IA real se implementará luego en _process_frame.
    """

    def __init__(
        self,
        camera: CameraConfig,
        detections_store: DetectionsStore,
        model_path: Optional[str] = None,
        stop_event: Optional[threading.Event] = None,
    ) -> None:
        super().__init__(daemon=True)
        self.camera = camera
        self.detections_store = detections_store
        self.model_path = model_path or str(Path(MODEL_DIR) / "model_dummy.txt")
        self.stop_event = stop_event or threading.Event()

    def run(self) -> None:
        logger.info("CameraWorker for %s starting with model %s", self.camera.name, self.model_path)
        if cv2 is None:
            logger.error("cv2 not available, cannot open RTSP stream for %s", self.camera.rtsp_url)
            return

        cap = cv2.VideoCapture(self.camera.rtsp_url)
        if not cap.isOpened():
            logger.error("Failed to open RTSP stream: %s", self.camera.rtsp_url)
            return

        try:
            while not self.stop_event.is_set():
                ret, frame = cap.read()
                if not ret:
                    logger.warning("Failed to read frame from %s", self.camera.name)
                    break

                # TODO: aquí iría la detección real:
                # objetos = detect_objects(frame, self.model_path)
                # for label, conf in objetos: self._record_detection(label, conf, frame)
                # De momento, solo dejamos el hook.

                key = cv2.waitKey(1)
                if key == 27:  # ESC local
                    self.stop_event.set()
        finally:
            cap.release()
            logger.info("CameraWorker for %s stopped", self.camera.name)

    def record_dummy_detection(self, label: str = "objeto") -> None:
        """
        Método auxiliar para registrar una detección sin IA real.
        Lo podrás usar para pruebas o mientras prototipas.
        """
        timestamp_iso = datetime.utcnow().isoformat()
        image_path = f"images/{self.camera.name}_{timestamp_iso}.jpg"
        event = DetectionEvent(
            camera_name=self.camera.name,
            label=label,
            confidence=0.99,
            timestamp_iso=timestamp_iso,
            image_path=image_path,
        )
        self.detections_store.append(event)
