import cv2
import numpy as np
import tensorflow as tf
import json
import socket
import time
import datetime
import os
from pathlib import Path

# --- CONFIGURACIÓN ---
# Ajusta esto a la IP de tu PC donde corre el Servidor Java
JAVA_SERVER_HOST = '127.0.0.1' # direcc del local host (misma pc)   
# Si va a correr en otra máquina de la red, pon la IP LAN de esa máquina->
#  usar:   JAVA_SERVER_HOST = '192.168.x.y'
   
JAVA_SERVER_PORT = 7000

# Configuración de Cámara
CAMERA_ID = "cam1"
CAMERA_SOURCE = "rtsp://admin:pass@192.168.18.25:1945/"  # Usa 0 para webcam, o un string RTSP: "rtsp://usuario:pass@ip..."

# Configuración de Modelo
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "models" / "frutas_mobilenetv2.keras"
CLASSES_PATH = BASE_DIR / "models" / "classes.json"
IMG_SAVE_DIR = BASE_DIR / "detected_images"

# Umbrales
CONFIDENCE_THRESHOLD = 0.85  # Solo reportar si está 85% seguro
COOLDOWN_SECONDS = 3.0       # Esperar 3 segundos entre envíos para no saturar Java

def load_resources():
    print("Cargando modelo y clases...")
    if not MODEL_PATH.exists() or not CLASSES_PATH.exists():
        print(f"ERROR: No se encuentra el modelo en {MODEL_PATH}")
        exit(1)
        
    model = tf.keras.models.load_model(MODEL_PATH)
    with open(CLASSES_PATH, 'r') as f:
        class_names = json.load(f)
        
    print(f"Modelo cargado. Clases: {class_names}")
    return model, class_names

def send_detection_to_java(label, confidence, image_path):
    """Envía el mensaje TCP al servidor Java según el protocolo."""
    try:
        # Protocolo: ADD_DETECTION|cameraId|label|confidence|timestamp|imagePath
        timestamp = datetime.datetime.now().isoformat()
        message = f"ADD_DETECTION|{CAMERA_ID}|{label}|{confidence:.2f}|{timestamp}|{image_path}"
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(2) # Timeout corto para no bloquear el video
            s.connect((JAVA_SERVER_HOST, JAVA_SERVER_PORT))
            s.sendall((message + "\n").encode('utf-8'))
            print(f"--> Enviado a Java: {label} ({confidence:.2f})")
            
    except ConnectionRefusedError:
        print("ADVERTENCIA: No se pudo conectar al Servidor Java (¿está corriendo?)")
    except Exception as e:
        print(f"Error de socket: {e}")

def main():
    # 1. Preparación
    IMG_SAVE_DIR.mkdir(exist_ok=True)
    model, class_names = load_resources()
    
    cap = cv2.VideoCapture(CAMERA_SOURCE)
    if not cap.isOpened():
        print(f"Error al abrir cámara: {CAMERA_SOURCE}")
        return

    last_detection_time = 0
    print(f"Iniciando detección en {CAMERA_SOURCE}. Presiona 'q' para salir.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error leyendo frame")
            break

        # 2. Preprocesamiento para MobileNetV2
        # Copia para mostrar y guardar
        display_frame = frame.copy()
        
        # Redimensionar a 224x224 (lo que pide el modelo)
        input_frame = cv2.resize(frame, (224, 224))
        # Convertir a array y agregar dimensión batch: (1, 224, 224, 3)
        input_array = tf.keras.utils.img_to_array(input_frame)
        input_array = tf.expand_dims(input_array, 0)
        # Preprocesar (escalar valores a -1, 1)
        input_array = tf.keras.applications.mobilenet_v2.preprocess_input(input_array)

        # 3. Inferencia
        predictions = model.predict(input_array, verbose=0)
        score = tf.nn.softmax(predictions[0]) # Convertir a probabilidad
        
        # Obtener la clase ganadora
        class_idx = np.argmax(predictions[0])
        label = class_names[class_idx]
        confidence = float(predictions[0][class_idx]) # Usar valor crudo de softmax si ya aplicamos capa softmax en training

        # 4. Visualización y Lógica de Envío
        text = f"{label}: {confidence:.2f}"
        color = (0, 255, 0) if label != "fondo" else (0, 0, 255)
        
        cv2.putText(display_frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        cv2.imshow('Cliente de Deteccion (Python)', display_frame)

        current_time = time.time()
        
        # Si detectamos fruta (no "fondo") con confianza alta y ya pasó el cooldown
        if label != "fondo" and confidence > CONFIDENCE_THRESHOLD:
            if (current_time - last_detection_time) > COOLDOWN_SECONDS:
                
                # Guardar imagen en disco (para que Java tenga la referencia)
                filename = f"{CAMERA_ID}_{int(current_time)}.jpg"
                filepath = IMG_SAVE_DIR / filename
                cv2.imwrite(str(filepath), frame) # Guardamos frame original
                
                # Enviar a Java
                # Nota: Enviamos ruta absoluta para que Java pueda encontrarla si corre local
                send_detection_to_java(label, confidence, str(filepath.absolute()))
                
                last_detection_time = current_time

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()