# training/training_client.py
import socket
from typing import List, Dict, Any

from common.protocol import send_message, recv_message
from common.logging_utils import configure_logging
from common import config

logger = configure_logging("training_client")

class TrainingClient:
    """
    Cliente que envía muestras de entrenamiento al TrainingServer.
    Luego puedes adaptarlo para leer imágenes reales, etc.
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port

    def send_samples(self, samples: List[Dict[str, Any]]) -> None:
        with socket.create_connection((self.host, self.port)) as sock:
            logger.info("Connected to TrainingServer at %s:%d", self.host, self.port)
            send_message(sock, {"type": "TRAIN_BATCH", "samples": samples})
            resp = recv_message(sock)
            logger.info("Server response: %s", resp)

            send_message(sock, {"type": "TRAIN_MODEL"})
            resp = recv_message(sock)
            logger.info("Training status: %s", resp)

def demo() -> None:
    client = TrainingClient(config.TRAINING_SERVER_HOST, config.TRAINING_SERVER_PORT)
    samples = [
        {"features": [0.1, 0.2, 0.3], "label": "gato"},
        {"features": [0.4, 0.5, 0.6], "label": "perro"},
    ]
    client.send_samples(samples)

if __name__ == "__main__":
    demo()
