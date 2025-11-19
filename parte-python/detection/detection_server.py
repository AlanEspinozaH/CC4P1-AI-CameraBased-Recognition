# detection/detection_server.py
import socket
import threading
from typing import Dict, Any, List

from common.protocol import send_message, recv_message
from common.logging_utils import configure_logging
from common import config
from common.config import CameraConfig
from detection.detections_store import DetectionsStore
from detection.camera_worker import CameraWorker

logger = configure_logging("detection_server")

class DetectionServer:
    """
    Servidor de testeo de objetos.
    - Maneja hilos CameraWorker por cámara.
    - Expone una API por sockets para el Cliente Vigilante.
    Protocolo:
        { "type": "GET_DETECTIONS" }
    Respuesta:
        { "type": "DETECTIONS", "items": [ { ... }, ... ] }
    """

    def __init__(self, host: str, port: int, cameras: List[CameraConfig]) -> None:
        self.host = host
        self.port = port
        self.cameras = cameras
        self.detections_store = DetectionsStore()
        self.camera_workers: List[CameraWorker] = []
        self._stop_event = threading.Event()

    def start_camera_workers(self) -> None:
        for cam in self.cameras:
            worker = CameraWorker(cam, self.detections_store, stop_event=self._stop_event)
            self.camera_workers.append(worker)
            worker.start()
        logger.info("Started %d camera workers", len(self.camera_workers))

    def stop_camera_workers(self) -> None:
        self._stop_event.set()
        for w in self.camera_workers:
            w.join(timeout=2.0)
        logger.info("All camera workers stopped")

    def start_server(self) -> None:
        logger.info("Starting DetectionServer on %s:%d", self.host, self.port)
        self.start_camera_workers()

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((self.host, self.port))
            server_sock.listen()
            logger.info("DetectionServer listening for watcher clients...")

            try:
                while True:
                    client_sock, addr = server_sock.accept()
                    logger.info("Watcher client connected from %s:%d", *addr)
                    thread = threading.Thread(
                        target=self._handle_client, args=(client_sock, addr), daemon=True
                    )
                    thread.start()
            finally:
                self.stop_camera_workers()

    def _handle_client(self, client_sock: socket.socket, addr) -> None:
        with client_sock:
            try:
                while True:
                    msg = recv_message(client_sock)
                    if msg is None:
                        logger.info("Watcher %s disconnected", addr)
                        break
                    self._handle_message(client_sock, msg)
            except ConnectionError:
                logger.info("Connection error with watcher %s", addr)

    def _handle_message(self, client_sock: socket.socket, msg: Dict[str, Any]) -> None:
        msg_type = msg.get("type")
        if msg_type == "GET_DETECTIONS":
            events = self.detections_store.read_all()
            items = [e.__dict__ for e in events]
            send_message(client_sock, {"type": "DETECTIONS", "items": items})
        else:
            logger.warning("Unknown message type: %s", msg_type)
            send_message(client_sock, {"type": "ERROR", "message": f"Unknown type {msg_type}"})

def main() -> None:
    cameras = [CameraConfig(name=f"cam{i+1}", rtsp_url=url) for i, url in enumerate(config.DEFAULT_CAMERAS)]
    if not cameras:
        logger.warning("No cameras configured in config.DEFAULT_CAMERAS")
    server = DetectionServer(config.DETECTION_SERVER_HOST, config.DETECTION_SERVER_PORT, cameras)
    server.start_server()

if __name__ == "__main__":
    main()
