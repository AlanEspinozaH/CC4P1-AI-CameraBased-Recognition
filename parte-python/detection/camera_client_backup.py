import cv2
import numpy as np
import tensorflow as tf
import socket
import time
import datetime
from pathlib import Path

# --- CONFIGURACIÓN DE RED ---
JAVA_SERVER_HOST = '127.0.0.1'
JAVA_SERVER_PORT = 7000

# --- CONFIGURACIÓN DE CÁMARA ---
# INTENTA USAR 0 (WEBCAM USB) SI LA RTSP FALLA MUCHO
CAMERA_SOURCE = "rtsp://admin:pass@192.168.18.25:1945/" 
# CAMERA_SOURCE = 0 

CAMERA_ID = "cam1"
CONFIDENCE_THRESHOLD = 0.60 # Umbral más permisivo
COOLDOWN_SECONDS = 3.0
IMG_SAVE_DIR = Path(__file__).resolve().parent.parent / "detected_images"

# --- DICCIONARIO DE TRADUCCIÓN (ImageNet -> Tu Proyecto) ---
# MobileNet devuelve IDs numéricos. Estos son los oficiales de ImageNet:
# 951: 'lemon'
# 950: 'orange'
# 952: 'pineapple' (por si acaso)
# 953: 'banana'
TARGET_CLASSES = {
    951: "limon",
    950: "mandarina",
    948: "manzana", # Granny Smith
    953: "platano"
}

def send_detection_to_java(label, confidence, image_path):
    try:
        timestamp = datetime.datetime.now().isoformat()
        # Protocolo exacto: ADD_DETECTION|id|label|conf|time|path
        message = f"ADD_DETECTION|{CAMERA_ID}|{label}|{confidence:.2f}|{timestamp}|{image_path}"
        
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            s.connect((JAVA_SERVER_HOST, JAVA_SERVER_PORT))
            s.sendall((message + "\n").encode('utf-8'))
            print(f"--> [JAVA] Enviado: {label} ({confidence:.2f})")
    except Exception as e:
        print(f"Error enviando a Java: {e}")

def main():
    IMG_SAVE_DIR.mkdir(exist_ok=True)

    print("Cargando MobileNetV2 original (ImageNet)...")
    # Usamos el modelo puro, ya entrenado por Google
    model = tf.keras.applications.MobileNetV2(weights='imagenet')
    print("Modelo cargado. Listo para detectar frutas.")

    # Configuración para estabilizar RTSP (reducir buffer)
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;udp"
    
    cap = cv2.VideoCapture(CAMERA_SOURCE)
    
    # Forzar buffer pequeño para evitar lag en RTSP
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    if not cap.isOpened():
        print(f"ERROR: No conecta a {CAMERA_SOURCE}")
        return

    last_detection_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error de video (packet loss)... reintentando")
            time.sleep(0.5) # Esperar un poco si se corta
            cap.open(CAMERA_SOURCE) # Reconectar
            continue

        # 1. Copia para mostrar
        display_frame = frame.copy()
        
        # 2. Preprocesar imagen para MobileNetV2
        # Resize a 224x224
        img_resized = cv2.resize(frame, (224, 224))
        img_array = tf.keras.preprocessing.image.img_to_array(img_resized)
        img_array = tf.expand_dims(img_array, 0)
        # IMPORTANTE: Preprocesamiento específico de MobileNet
        img_array = tf.keras.applications.mobilenet_v2.preprocess_input(img_array)

        # 3. Predicción
        predictions = model.predict(img_array, verbose=0)
        
        # Decodificar predicción (Top 3)
        decoded = tf.keras.applications.mobilenet_v2.decode_predictions(predictions, top=3)[0]
        
        # decoded es una lista de tuplas: (id, label_ingles, probabilidad)
        # Ejemplo: [('n07749582', 'lemon', 0.85), ...]
        
        top_prediction = decoded[0]
        imagenet_id = np.argmax(predictions[0]) # Obtenemos el ID numérico crudo
        label_en = top_prediction[1]
        confidence = top_prediction[2]

        # 4. Lógica de Negocio
        # Verificamos si el ID detectado está en nuestra lista de frutas de interés
        detected_label = TARGET_CLASSES.get(imagenet_id)

        # Visualización en pantalla
        color = (0, 0, 255) # Rojo por defecto
        text = f"{label_en}: {confidence:.2f}"
        
        if detected_label and confidence > CONFIDENCE_THRESHOLD:
            color = (0, 255, 0) # Verde si es fruta conocida
            text = f"DETECTADO: {detected_label} ({confidence:.2f})"
            
            # ENVIAR A JAVA
            current_time = time.time()
            if (current_time - last_detection_time) > COOLDOWN_SECONDS:
                filename = f"{CAMERA_ID}_{int(current_time)}.jpg"
                filepath = IMG_SAVE_DIR / filename
                cv2.imwrite(str(filepath), frame)
                
                send_detection_to_java(detected_label, confidence, str(filepath.absolute()))
                last_detection_time = current_time

        cv2.putText(display_frame, text, (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
        
        # Mostrar ventana reducida para que no ocupe toda la pantalla
        cv2.imshow('Deteccion Robusta (ImageNet)', cv2.resize(display_frame, (800, 600)))

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

import os # Import necesario para config de ffmpeg

if __name__ == '__main__':
    main()