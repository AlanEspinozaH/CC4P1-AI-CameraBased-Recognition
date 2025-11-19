# watcher/watcher_client.py
import socket
from typing import List, Dict, Any

from common.protocol import send_message, recv_message
from common.logging_utils import configure_logging
from common import config

logger = configure_logging("watcher_client")

class WatcherClient:
    """
    Cliente vigilante de objetos.
    Consulta al DetectionServer y muestra las detecciones registradas.
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def fetch_detections(self) -> List[Dict[str, Any]]:
        with socket.create_connection((self.host, self.port)) as sock:
            send_message(sock, {"type": "GET_DETECTIONS"})
            resp = recv_message(sock)
            if not resp or resp.get("type") != "DETECTIONS":
                logger.error("Unexpected response: %s", resp)
                return []
            return resp.get("items", [])

    def print_detections(self) -> None:
        items = self.fetch_detections()
        if not items:
            print("No detections recorded yet.")
            return
        for i, det in enumerate(items, start=1):
            print(
                f"[{i}] camera={det['camera_name']} label={det['label']} "
                f"conf={det['confidence']:.2f} time={det['timestamp_iso']} "
                f"image={det['image_path']}"
            )

def demo() -> None:
    client = WatcherClient(config.DETECTION_SERVER_HOST, config.DETECTION_SERVER_PORT)
    client.print_detections()

if __name__ == "__main__":
    demo()
