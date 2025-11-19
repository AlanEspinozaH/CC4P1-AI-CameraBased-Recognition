# IA Distribuida  
## Sistema de detección distribuida (Java + Python)

Este repositorio contiene una solución de **sistema distribuido** para detección de eventos (por ejemplo, detecciones de cámara) usando:

- **Java (Maven)** para el servidor central de detecciones y el cliente de monitoreo (watcher).
- **Python** para la captura de cámara y el envío de detecciones.

La idea general es que la **parte Python** detecta eventos (reales o simulados) y los envía por red a la **parte Java**, donde son registrados y consultados por uno o varios clientes.

---

## 1. Objetivos del proyecto

### Objetivo general

Diseñar e implementar un **sistema distribuido básico**, donde múltiples componentes escritos en distintos lenguajes se comuniquen por red para gestionar eventos de detección.

### Objetivos específicos

1. Implementar un **servidor de detecciones** en Java que:
   - Reciba eventos de detección desde clientes remotos.
   - Los registre en una estructura de datos central (log).
   - Permita que clientes watcher consulten las detecciones.

2. Implementar un **cliente de captura** en Python que:
   - Obtenga frames de una cámara IP (o los simule).
   - Procese dichos frames (detección simple o IA).
   - Envíe los eventos detectados al servidor Java.

3. Implementar un **cliente watcher** en Java que:
   - Se conecte al servidor de detecciones.
   - Consulte y visualice los eventos almacenados (consola o GUI).

4. Demostrar conceptos de:
   - **Comunicación en red** (sockets TCP).
   - **Diseño distribuido** (múltiples procesos en distintas máquinas/idiomas).
   - Separación de responsabilidades y trabajo en equipo.

---

## 2. Arquitectura del sistema

### 2.1 Componentes principales

1. **DetectionServer (Java)**  
   - Proceso servidor que:
     - Escucha en un puerto TCP (por defecto: `7000`).
     - Recibe comandos desde clientes (Python o Java).
     - Registra eventos en `DetectionLog`.
   - Clase principal: `detection.DetectionServer`.

2. **Camera / Detection Client (Python)**  
   - Proceso cliente que corre en el lado Python:
     - Se conecta al servidor Java.
     - Envía eventos de detección usando el protocolo acordado.
   - Archivo principal esperado: `camera_client.py` (nombre sugerido).
   - Configuración en `parte-python/config.py`.

3. **WatcherClient (Java)**  
   - Proceso cliente de monitoreo:
     - Se conecta al `DetectionServer`.
     - Consulta el log de detecciones.
     - Las muestra en consola o en una interfaz gráfica.
   - Clase principal: `watcher.WatcherClient`.

### 2.2 Diagrama lógico (texto)

```text
+-------------------+            +----------------------+
|  Camera Client    |  TCP       |    DetectionServer   |
|  (Python)         +----------->+  (Java, Maven)       |
| - Captura video   |  eventos   | - Recibe eventos     |
| - Detecta objetos |            | - Guarda en DetectionLog
+-------------------+            +----------------------+
                                          ^
                                          |
                                          | consultas
                                  +----------------------+
                                  |   WatcherClient      |
                                  |   (Java)             |
                                  | - Consulta log       |
                                  | - Muestra detecciones|
                                  +----------------------+
```
## 3. Tecnologías utilizadas

* **Java 17+** (probado con JDK 24).
* **Maven** para la gestión del proyecto Java.
* **Sockets TCP** para comunicación en red.
* **Python 3.10+** para la parte de cámara/IA.
* (Opcional) **OpenCV**, **modelos de IA** u otras librerías en Python.

---

## 4. Estructura de carpetas

```text
PC4-CC4P1-ia-distribuida/
├── parte-java/
│   ├── pom.xml
│   └── src/
│       └── main/
│           └── java/
│               ├── common/
│               │   └── Config.java
│               ├── detection/
│               │   ├── DetectionEvent.java
│               │   ├── DetectionLog.java
│               │   └── DetectionServer.java
│               └── watcher/
│                   └── WatcherClient.java
└── parte-python/
    ├── config.py
    ├── camera_client.py        (sugerido)
    ├── send_test_event.py      (sugerido, para pruebas)
    └── requirements.txt        (opcional pero recomendado)
```

---

## 5. Diseño de las clases Java

### 5.1 `common.Config`

Clase central de configuración Java. Contiene parámetros como:

```java
public class Config {
    public static final String SERVER_HOST = "0.0.0.0"; // o "localhost"
    public static final int SERVER_PORT = 7000;
}
```

* `SERVER_HOST`: IP donde el servidor escucha.
* `SERVER_PORT`: puerto TCP (debe coincidir con la parte Python).

### 5.2 `detection.DetectionEvent`

Representa un evento de detección:

* `cameraId` – identificador de la cámara.
* `label` – etiqueta del objeto detectado.
* `confidence` – nivel de confianza.
* `timestamp` – momento de la detección.
* (Opcional) `imagePath` – ruta a imagen asociada.

### 5.3 `detection.DetectionLog`

Responsable de almacenar y gestionar la lista de eventos:

* Agregar nuevas detecciones.
* Listar todas las detecciones.
* (Extensible) filtros por cámara, rango de tiempo, etc.

### 5.4 `detection.DetectionServer`

Clase principal del servidor:

* Abre un `ServerSocket` en `Config.SERVER_PORT`.
* Acepta conexiones de clientes (Python / Java).
* Por cada cliente, procesa comandos y actualiza el `DetectionLog`.
* Puede incluir un **simulador de detecciones** para pruebas (como el que ya imprime “Simulador agregó detección #X”).

### 5.5 `watcher.WatcherClient`

Cliente Java que se conecta al servidor:

* Usa `Socket` para conectarse a `Config.SERVER_HOST:SERVER_PORT`.
* Envía comandos de consulta (por ejemplo `GET_DETECTIONS`).
* Muestra las detecciones en consola o interfaz gráfica (Swing/JavaFX).

---

## 6. Diseño de la parte Python

### 6.1 `config.py`

Archivo de configuración central de Python (ejemplo):

```python
# Dirección del servidor Java
DETECTION_SERVER_HOST = "127.0.0.1"
DETECTION_SERVER_PORT = 7000

# Dirección de la cámara (si se usa cámara real)
CAMERA_RTSP = "rtsp://usuario:password@IP_DE_LA_CAMARA:554/stream1"
```

### 6.2 `camera_client.py` (sugerido)

Responsabilidades:

1. Abrir la cámara (real o simulada).
2. Procesar los frames (detección simple o modelo de IA).
3. Construir un evento de detección con:

   * cameraId
   * label
   * confidence
   * timestamp
   * (opcional) imagePath
4. Conectarse por `socket` al servidor Java y enviar el evento según el protocolo.

### 6.3 `send_test_event.py` (opcional)

Script simple para probar la comunicación:

* Crea un socket hacia el servidor Java.
* Envía un evento de prueba (hardcodeado).
* Permite validar que el servidor Java recibe y registra el evento aunque la cámara real no esté lista.

---

## 7. Protocolo de comunicación (versión de referencia)

> **Nota:** El protocolo concreto puede variar según la implementación final.
> Aquí se documenta una versión simple basada en texto para coordinar la parte Java y Python.

### 7.1 Formato general

* Comunicación sobre TCP.
* Mensajes terminados con salto de línea `\n`.
* Campos separados por `|`.

### 7.2 Comandos principales

1. **Agregar detección**

   ```text
   ADD_DETECTION|<cameraId>|<label>|<confidence>|<timestamp>|<imagePath>\n
   ```

   Ejemplo:

   ```text
   ADD_DETECTION|cam01|persona|0.92|2025-11-19T10:23:45|/tmp/cam01_20251119_102345.jpg\n
   ```

2. **Obtener detecciones**

   ```text
   GET_DETECTIONS\n
   ```

   El servidor responde con una lista en texto o en JSON (según implementación).

---

## 8. Ejecución del sistema

### 8.1 Prerrequisitos

* **Java JDK 17+** (probado con JDK 24).
* **Maven** instalado.
* **Python 3.10+**.
* (Opcional pero recomendable) Entorno virtual de Python.

### 8.2 Configuración previa

1. En `parte-java/src/main/java/common/Config.java`:

   * Asegurarse de que `SERVER_HOST` y `SERVER_PORT` tienen los valores deseados (por ejemplo, `0.0.0.0` y `7000`).

2. En `parte-python/config.py`:

   * `DETECTION_SERVER_HOST` = IP del servidor Java (por ejemplo `127.0.0.1` si todo corre en la misma máquina).
   * `DETECTION_SERVER_PORT` = mismo puerto que en Java (`7000`).
   * `CAMERA_RTSP` = URL de cámara real (si se usa) o dejar un valor dummy si se simula.

3. (Opcional) Instalar dependencias Python:

   ```bash
   cd parte-python
   python -m venv venv
   source venv/bin/activate       # en Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

### 8.3 Ejecutar el servidor Java

Desde NetBeans:

* Seleccionar el proyecto `parte-java`.
* Run con la clase principal `detection.DetectionServer`.

O desde consola:

```bash
cd parte-java
mvn clean package
mvn exec:java -Dexec.mainClass="detection.DetectionServer"
```

Deberías ver algo como:

```text
DetectionServer escuchando en puerto 7000
Simulador agregó detección #1
...
```

### 8.4 Ejecutar el cliente Python

```bash
cd parte-python
# activar venv si existe
python camera_client.py
```

* Debe conectarse al servidor Java y enviar detecciones.

### 8.5 Ejecutar el WatcherClient Java

Desde NetBeans o consola:

```bash
cd parte-java
mvn exec:java -Dexec.mainClass="watcher.WatcherClient"
```

* Debería listar las detecciones recibidas por el servidor.

---
## Mejoras futuras

* Autenticación básica entre clientes y servidor.
* Cifrado de la comunicación (TLS).
* Panel web para visualizar detecciones en tiempo real.
* Balanceo de carga entre múltiples `DetectionServer`.
* Almacenamiento en base de datos (PostgreSQL, MongoDB, etc.).