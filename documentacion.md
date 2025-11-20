> “cuando abro RTSP camera en mi celular me sale el puerto 1945. debo usar ese o el 7000 en el archivo config.py y conifg.java ?”

* **1945** → solo va en la URL del RTSP (en Python, para leer la cámara).
* **7000** (o el que tú definas) → va en `Config.java` y en `config.py` como puerto del **DetectionServer**.

Son **dos servicios distintos**:
uno es el servidor de video (celular), otro es tu servidor distribuido (Java).

## 1. Hay **dos puertos** en juego

### 🔹 Puerto de la app RTSP del celular (1945)

* Ese **1945** es el puerto donde tu **CELULAR** está sirviendo el *stream* de video RTSP.
* Lo vas a usar **solo** en la URL del RTSP, algo así:

```text
rtsp://IP_DEL_CELULAR:1945/lo-que-diga-la-app
```

Ejemplo típico en tu `config.py` (parte Python):

```python
CAMERA_RTSP_URL = "rtsp://192.168.1.50:1945/stream"  # IP de tu celular + 1945
```

Este puerto **no tiene nada que ver** con el servidor Java.
Es solo para que OpenCV (en Python) pueda leer el video.

---

### 🔹 Puerto del DetectionServer en Java (ej. 7000)

Este es el que usas para el **sistema distribuido** (tu protocolo `ADD_DETECTION|...` y `GET_DETECTIONS`):

* En `Config.java` pones algo como:

```java
public class Config {
    public static final int DETECTION_SERVER_PORT = 7000;
    // ...
}
```

* Y en `config.py` (Python) debes usar **el mismo**:

```python
DETECTION_SERVER_HOST = "IP_DE_LA_LAPTOP"   # ej. 192.168.1.20
DETECTION_SERVER_PORT = 7000                # el mismo que Config.java
```

Ese puerto 7000 (o el que elijas) es donde escucha tu **DetectionServer** en Java para recibir líneas tipo:

```text
ADD_DETECTION|cameraId|label|confidence|timestamp|imagePath
GET_DETECTIONS
```

---

## 2. Entonces, ¿qué uso en cada archivo?

Resumiendo claro:

### En **Config.java** (Java)

* **NO** pones 1945.
* Pones el puerto de tu servidor de detecciones (ej. 7000):

```java
public static final int DETECTION_SERVER_PORT = 7000;
```

### En **config.py** (Python)

Tienes que tener **ambas cosas**:

```python
# Para conectarte al servidor Java
DETECTION_SERVER_HOST = "IP_DE_LA_LAPTOP"   # ej. "192.168.1.20"
DETECTION_SERVER_PORT = 7000                # mismo que Config.java

# Para leer el stream del celular
CAMERA_RTSP_URL = "rtsp://IP_DEL_CELULAR:1945/stream1"
CAMERA_ID = "cam1"
```

---

## 3. Flujo completo (cómo se conectan todo)

1. **Python** abre el RTSP del CELULAR: `rtsp://IP_CEL:1945/...`
2. Python hace “IA” (o dummy por ahora) y cuando detecta algo:

   * abre un socket TCP a `IP_LAPTOP:7000`
   * envía `ADD_DETECTION|...` usando tu protocolo.
3. El **DetectionServer** en Java (puerto 7000) recibe las detecciones y las guarda.
4. El **WatcherClient** en Java se conecta al mismo puerto (7000) y manda `GET_DETECTIONS` para ver lo que recibió.

---
---



Se acaba de pegar es **el WatcherClient funcionando al 100%… pero solo con el simulador interno**, todavía no hay nada de tu celular ni de Python ahí.

Mira lo que dice:

```text
Recibidas 46 detecciones. END=END
[1] cam=cam1 label=objeto_1 conf=0.95 ...
...
[46] cam=cam1 label=objeto_46 conf=0.95 ...
```

### ¿Qué significa esto?

* El `DetectionServer` está corriendo en el puerto 7000.
* Dentro del servidor tienes un **hilo simulador** que va agregando detecciones falsas:

  * `cam1`, `label=objeto_1`, `objeto_2`, … `objeto_46`
  * con una imagen inventada `images/cam1_X.jpg`.
* El `WatcherClient` se conecta, manda `GET_DETECTIONS`, y te lista **todo lo que hay en el log**.
* Por eso salen 46 detecciones con labels `objeto_1`, `objeto_2`, etc.

👉 Esto prueba que **la parte Java (servidor + watcher + protocolo)** está bien.

Lo que **todavía NO ha pasado**:

* Python **no ha enviado ninguna detección**.
* Tu cámara RTSP **no ha sido usada** en el flujo distribuido todavía.
* Todo lo que ves viene del **simulador Java**, no de IA ni de tu celular.

---

## ¿Qué sigue para que entren las detecciones desde Python / cámara?

Ahora el siguiente paso del MVP es:

1. Dejar corriendo el `DetectionServer` tal como ahora.

2. Desde Python, mandar una detección real con el protocolo:

   ```text
   ADD_DETECTION|cameraId|label|confidence|timestamp|imagePath
   ```

   Por ejemplo, crea `parte-python/send_test_event.py`:

   ```python
   import socket
   from datetime import datetime
   from common import config  # usa tu common/config.py

   def main():
       ts = datetime.utcnow().isoformat()
       line = f"ADD_DETECTION|camRTSP|persona|0.88|{ts}|images/persona_{ts}.jpg"

       with socket.create_connection(
           (config.DETECTION_SERVER_HOST, config.DETECTION_SERVER_PORT)
       ) as sock:
           sock.sendall((line + "\n").encode("utf-8"))

   if __name__ == "__main__":
       main()
   ```

3. En VS Code:

   ```powershell
   cd C:\Users\USUARIO\Documents\NetBeansProjects\PC4-CC4P1-ia-distribuida\parte-python
   python send_test_event.py
   ```

4. Vuelves a correr el `WatcherClient` (dejando el servidor encendido).

Deberías ver ahora **además de los `objeto_XX` del simulador**, una entrada extra:

```text
[...] cam=camRTSP label=persona conf=0.88 img=images/persona_...
```

Eso te confirmaría que:

* Python → Java (DetectionServer) está funcionando,
* el protocolo `ADD_DETECTION|...` está bien,
* y el Watcher recoge tanto simulador como clientes externos.

---

## Sobre el `0.0.0.0`

Aunque lo dejaste así y ahora te funciona, ten en cuenta:

* Para el **servidor** (el `ServerSocket` en Java), `0.0.0.0` está bien: significa “escucho en todas las interfaces”.
* Para el **cliente** (WatcherClient, Python), lo más correcto es conectar a:

  * `127.0.0.1` (si todo corre en tu laptop), o
  * `192.168.18.8` (si Python corre en otra máquina).

Como ahora todo está en la misma máquina y ya se conectó, no te frenes por eso; más adelante lo podemos pulir.

---

Si quieres, en el siguiente mensaje te puedo:

* Ajustar `send_test_event.py` exactamente a tu estructura de carpetas.
* O dar el esqueleto de `camera_client.py` para que empiece a leer el RTSP del celular y mandar detecciones dummy (aunque todavía no haya IA real).
