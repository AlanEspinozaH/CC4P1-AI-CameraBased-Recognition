# training/model_store.py
import os
from pathlib import Path
from typing import Any, List, Tuple

from common import config
from common.logging_utils import configure_logging

logger = configure_logging(__name__)

class ModelStore:
    """
    Almacén de modelos sencillo (esqueleto).
    Aquí luego pondrás el código real de entrenamiento (PyTorch, TF, etc.).
    """

    def __init__(self, model_dir: str | None = None) -> None:
        self.model_dir = Path(model_dir or config.MODEL_DIR)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.current_model_path = self.model_dir / "model_dummy.txt"

    def save_training_data(self, samples: List[Tuple[Any, Any]]) -> None:
        """
        Guarda muestras de entrenamiento en un archivo de texto (dummy).
        """
        dataset_path = self.model_dir / "dataset.txt"
        with dataset_path.open("a", encoding="utf-8") as f:
            for x, y in samples:
                f.write(f"{x}\t{y}\n")
        logger.info("Saved %d training samples to %s", len(samples), dataset_path)

    def train_model(self) -> str:
        """
        Entrena el modelo (dummy: solo crea un archivo).
        Devuelve la ruta al modelo.
        """
        with self.current_model_path.open("w", encoding="utf-8") as f:
            f.write("DUMMY MODEL - replace with real training logic\n")
        logger.info("Trained dummy model at %s", self.current_model_path)
        return str(self.current_model_path)

    def get_latest_model(self) -> str | None:
        if self.current_model_path.exists():
            return str(self.current_model_path)
        return None
