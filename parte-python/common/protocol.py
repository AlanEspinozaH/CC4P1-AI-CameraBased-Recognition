# common/protocol.py
import json
import struct
from typing import Any, Dict, Optional
import socket

HEADER_SIZE = 4  # 4 bytes con el tamaño del mensaje

def send_message(sock: socket.socket, message: Dict[str, Any]) -> None:
    """
    Envía un mensaje JSON por un socket TCP con framing: [len][payload].
    len = entero de 4 bytes big-endian.
    """
    data = json.dumps(message).encode("utf-8")
    header = struct.pack("!I", len(data))
    sock.sendall(header + data)

def recv_exact(sock: socket.socket, n: int) -> bytes:
    """
    Recibe exactamente n bytes o lanza ConnectionError si se cierra el socket.
    """
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("Socket cerrado mientras se recibían datos")
        buf.extend(chunk)
    return bytes(buf)

def recv_message(sock: socket.socket) -> Optional[Dict[str, Any]]:
    """
    Recibe un mensaje JSON de un socket TCP.
    Devuelve None si el peer cerró la conexión limpiamente.
    """
    header = sock.recv(HEADER_SIZE)
    if not header:
        return None
    if len(header) < HEADER_SIZE:
        header += recv_exact(sock, HEADER_SIZE - len(header))
    (length,) = struct.unpack("!I", header)
    if length == 0:
        return {}
    data = recv_exact(sock, length)
    return json.loads(data.decode("utf-8"))
