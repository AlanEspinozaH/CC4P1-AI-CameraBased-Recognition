# video/video_server.py
import socket
import threading
from typing import Dict, Any, List

from common.protocol import send_message, recv_message
from common.logging_utils import configure_logging
from common import config
from common.config import CameraConfig

logger = configure_logging("video_server")

class VideoRegistry:
    """
    Registro simple de cámaras RTSP.
    En el informe podrás explicar esto como 'Servidor de video'.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cameras: Dict[str, CameraConfig] = {}

    def register_camera(self, name: str, rtsp_url: str) -> None:
        with self._lock:
            self._cameras[name] = CameraConfig(name=name, rtsp_url=rtsp_url)

    def list_cameras(self) -> List[CameraConfig]:
        with self._lock:
            return list(self._cameras.values())

registry = VideoRegistry()

class VideoServer:
    """
    Protocolo:
        { "type": "REGISTER_CAMERA", "name": "cam1", "rtsp_url": "rtsp://..." }
        { "type": "LIST_CAMERAS" }
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def start(self) -> None:
        logger.info("Starting VideoServer on %s:%d", self.host, self.port)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((self.host, self.port))
            server_sock.listen()
            logger.info("VideoServer listening...")
            while True:
                client_sock, addr = server_sock.accept()
                logger.info("Video client connected from %s:%d", *addr)
                thread = threading.Thread(
                    target=self._handle_client, args=(client_sock, addr), daemon=True
                )
                thread.start()

    def _handle_client(self, client_sock: socket.socket, addr) -> None:
        with client_sock:
            try:
                while True:
                    msg = recv_message(client_sock)
                    if msg is None:
                        logger.info("Video client %s disconnected", addr)
                        break
                    self._handle_message(client_sock, msg)
            except ConnectionError:
                logger.info("Connection error with video client %s", addr)

    def _handle_message(self, client_sock: socket.socket, msg: Dict[str, Any]) -> None:
        msg_type = msg.get("type")
        if msg_type == "REGISTER_CAMERA":
            name = msg.get("name")
            url = msg.get("rtsp_url")
            if not name or not url:
                send_message(client_sock, {"type": "ERROR", "message": "Missing name or rtsp_url"})
                return
            registry.register_camera(name, url)
            send_message(client_sock, {"type": "ACK"})

        elif msg_type == "LIST_CAMERAS":
            cams = registry.list_cameras()
            items = [c.__dict__ for c in cams]
            send_message(client_sock, {"type": "CAMERAS", "items": items})

        else:
            send_message(client_sock, {"type": "ERROR", "message": f"Unknown type {msg_type}"})

def main() -> None:
    server = VideoServer(config.VIDEO_SERVER_HOST, config.VIDEO_SERVER_PORT)
    server.start()

if __name__ == "__main__":
    main()
