import matplotlib.pyplot as plt
import numpy as np
import os
import tensorflow as tf
import json
from pathlib import Path

# --- CONFIGURACIÓN ---
# Ajusta esto según tu estructura real
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "dataset"  # Donde pusiste las carpetas limon, mandarina, nada
MODEL_DIR = BASE_DIR / "models"
MODEL_SAVE_PATH = MODEL_DIR / "frutas_mobilenetv2.keras"
CLASSES_SAVE_PATH = MODEL_DIR / "classes.json"

BATCH_SIZE = 8   # Bajo porque el dataset es pequeño
IMG_SIZE = (224, 224) # Tamaño estándar para MobileNetV2
EPOCHS = 10      # Cantidad de pasadas por el dataset

def main():
    print(f"--- Iniciando Configuración ---")
    print(f"Dataset: {DATA_DIR}")
    
    if not DATA_DIR.exists():
        print(f"ERROR: No encuentro la carpeta {DATA_DIR}")
        return

    # 1. CARGAR DATASET
    # Usamos esta utilidad que lee las carpetas automáticamente
    print("Cargando imágenes...")
    train_ds = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR,
        validation_split=0.2, # Usamos 20% para validar que aprende bien
        subset="training",
        seed=123,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE
    )

    val_ds = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR,
        validation_split=0.2,
        subset="validation",
        seed=123,
        image_size=IMG_SIZE,
        batch_size=BATCH_SIZE
    )

    class_names = train_ds.class_names
    print(f"Clases detectadas: {class_names}")

    # Optimización de carga de datos
    AUTOTUNE = tf.data.AUTOTUNE
    train_ds = train_ds.cache().shuffle(1000).prefetch(buffer_size=AUTOTUNE)
    val_ds = val_ds.cache().prefetch(buffer_size=AUTOTUNE)

    # 2. PREPARAR MODELO (TRANSFER LEARNING)
    
    # Aumentación de datos: Clave para datasets pequeños
    data_augmentation = tf.keras.Sequential([
        tf.keras.layers.RandomFlip('horizontal'),
        tf.keras.layers.RandomRotation(0.2),
        tf.keras.layers.RandomZoom(0.2),
    ])

    # Preprocesamiento específico de MobileNetV2 (escala los píxeles a -1, 1)
    preprocess_input = tf.keras.applications.mobilenet_v2.preprocess_input

    # Modelo Base pre-entrenado (sin la capa de clasificación final)
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=IMG_SIZE + (3,),
        include_top=False, 
        weights='imagenet'
    )
    
    # Congelamos el modelo base para no dañar lo que ya sabe
    base_model.trainable = False

    # Armamos la arquitectura final
    inputs = tf.keras.Input(shape=IMG_SIZE + (3,))
    x = data_augmentation(inputs)
    x = preprocess_input(x)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.2)(x) # Ayuda a evitar overfitting
    outputs = tf.keras.layers.Dense(len(class_names), activation='softmax')(x)

    model = tf.keras.Model(inputs, outputs)

    # 3. COMPILAR Y ENTRENAR
    base_learning_rate = 0.0001
    model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=base_learning_rate),
                  loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=False),
                  metrics=['accuracy'])

    print("--- Iniciando Entrenamiento ---")
    history = model.fit(
        train_ds,
        epochs=EPOCHS,
        validation_data=val_ds
    )

    # 4. GUARDAR RESULTADOS
    MODEL_DIR.mkdir(exist_ok=True)
    
    # Guardamos el modelo
    model.save(MODEL_SAVE_PATH)
    print(f"Modelo guardado en: {MODEL_SAVE_PATH}")

    # Guardamos los nombres de las clases (IMPORTANTE para que el detector sepa qué es 0, 1, 2)
    with open(CLASSES_SAVE_PATH, 'w') as f:
        json.dump(class_names, f)
    print(f"Clases guardadas en: {CLASSES_SAVE_PATH}")

    # (Opcional) Graficar resultados si estás en entorno gráfico
    # plot_history(history) 

def plot_history(history):
    acc = history.history['accuracy']
    val_acc = history.history['val_accuracy']
    loss = history.history['loss']
    val_loss = history.history['val_loss']
    epochs_range = range(len(acc))

    plt.figure(figsize=(8, 8))
    plt.subplot(1, 2, 1)
    plt.plot(epochs_range, acc, label='Training Accuracy')
    plt.plot(epochs_range, val_acc, label='Validation Accuracy')
    plt.legend(loc='lower right')
    plt.title('Training and Validation Accuracy')

    plt.subplot(1, 2, 2)
    plt.plot(epochs_range, loss, label='Training Loss')
    plt.plot(epochs_range, val_loss, label='Validation Loss')
    plt.legend(loc='upper right')
    plt.title('Training and Validation Loss')
    plt.show()

if __name__ == '__main__':
    main()