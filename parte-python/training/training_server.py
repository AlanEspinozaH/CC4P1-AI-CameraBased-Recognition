# training/training_server.py
import socket
import threading
from typing import Dict, Any, List, Tuple

from common.protocol import send_message, recv_message
from common.logging_utils import configure_logging
from common import config
from training.model_store import ModelStore

logger = configure_logging("training_server")

class TrainingServer:
    """
    Servidor de entrenamiento distribuido.
    Protocolo (mensajes JSON):
        { "type": "TRAIN_SAMPLE", "features": ..., "label": ... }
        { "type": "TRAIN_BATCH", "samples": [ { "features": ..., "label": ... }, ... ] }
        { "type": "TRAIN_MODEL" }
        { "type": "GET_STATUS" }
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self.model_store = ModelStore()
        self._lock = threading.Lock()
        self._pending_samples: List[Tuple[Any, Any]] = []
        self._state = "idle"

    def start(self) -> None:
        logger.info("Starting TrainingServer on %s:%d", self.host, self.port)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_sock:
            server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server_sock.bind((self.host, self.port))
            server_sock.listen()
            logger.info("TrainingServer listening...")

            while True:
                client_sock, addr = server_sock.accept()
                logger.info("New training client from %s:%d", *addr)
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
                        logger.info("Client %s disconnected", addr)
                        break
                    self._handle_message(client_sock, msg)
            except ConnectionError:
                logger.info("Connection error with %s", addr)

    def _handle_message(self, client_sock: socket.socket, msg: Dict[str, Any]) -> None:
        msg_type = msg.get("type")
        if msg_type == "TRAIN_SAMPLE":
            features = msg.get("features")
            label = msg.get("label")
            with self._lock:
                self._pending_samples.append((features, label))
            send_message(client_sock, {"type": "ACK"})

        elif msg_type == "TRAIN_BATCH":
            samples = msg.get("samples", [])
            parsed = [(s.get("features"), s.get("label")) for s in samples]
            with self._lock:
                self._pending_samples.extend(parsed)
            send_message(client_sock, {"type": "ACK"})

        elif msg_type == "TRAIN_MODEL":
            with self._lock:
                samples = list(self._pending_samples)
                self._pending_samples.clear()
            self.model_store.save_training_data(samples)
            self._state = "training"
            model_path = self.model_store.train_model()
            self._state = "trained"
            send_message(
                client_sock,
                {"type": "STATUS", "state": self._state, "model_path": model_path},
            )

        elif msg_type == "GET_STATUS":
            model_path = self.model_store.get_latest_model()
            send_message(
                client_sock,
                {"type": "STATUS", "state": self._state, "model_path": model_path},
            )

        else:
            logger.warning("Unknown message type: %s", msg_type)
            send_message(
                client_sock,
                {"type": "ERROR", "message": f"Unknown type {msg_type}"},
            )

def main() -> None:
    server = TrainingServer(config.TRAINING_SERVER_HOST, config.TRAINING_SERVER_PORT)
    server.start()

if __name__ == "__main__":
    main()
