"""Protocolo de aplicacion del Ludo en red.

Cada mensaje es un objeto JSON en UNA sola linea, terminado en '\\n'.
Todos llevan el campo "tipo"; el resto de campos depende del tipo.

    {"tipo": "LOGIN", "login": "ana", "clave": "1234"}\\n

TCP entrega un flujo continuo de bytes, no mensajes separados: un recv()
puede traer medio mensaje o varios juntos. Por eso LectorMensajes acumula
lo recibido en un buffer y lo corta en cada '\\n'.
"""
import json
import socket

CODIFICACION = "utf-8"
SEPARADOR = b"\n"

# ---- Cliente -> Servidor ----
LOGIN = "LOGIN"                   # {login, clave, avatar: 0..7}
TIRAR_DADO = "TIRAR_DADO"         # {}
MOVER = "MOVER"                   # {ficha: 0..3, valor: el dado o premio que usa}
SALIR = "SALIR"                   # {}

# ---- Servidor -> Cliente ----
LOGIN_OK = "LOGIN_OK"             # {login, color, avatar}
LOGIN_FAIL = "LOGIN_FAIL"         # {motivo, ocupados: avatares ya elegidos}
LOBBY = "LOBBY"                   # {jugadores: [{login, color, avatar}, ...]}
INICIO_PARTIDA = "INICIO_PARTIDA" # {jugadores}
ESTADO = "ESTADO"                 # {fichas, turno, dados, movibles, jugadores, avatares, mensaje}
MOVIMIENTO_INVALIDO = "MOVIMIENTO_INVALIDO"  # {motivo}
FIN_PARTIDA = "FIN_PARTIDA"       # {ganador}
PARTIDA_DETENIDA = "PARTIDA_DETENIDA"        # {}
ERROR = "ERROR"                   # {motivo}


def codificar(tipo: str, **datos) -> bytes:
    """Convierte un mensaje a bytes listos para enviar por el socket."""
    mensaje = {"tipo": tipo, **datos}
    return json.dumps(mensaje, ensure_ascii=False).encode(CODIFICACION) + SEPARADOR


def enviar(sock: socket.socket, tipo: str, **datos) -> None:
    """Envia un mensaje completo. sendall() reintenta hasta mandar todos los bytes."""
    sock.sendall(codificar(tipo, **datos))


class LectorMensajes:
    """Lee mensajes completos de un socket TCP, uno por llamada."""

    def __init__(self, sock: socket.socket):
        self.sock = sock
        self.buffer = b""

    def recibir(self):
        """Devuelve el siguiente mensaje como dict, o None si la conexion se cerro.

        Las lineas que no son JSON valido se descartan.
        """
        while True:
            # Mientras no haya un mensaje completo en el buffer, seguir leyendo
            while SEPARADOR not in self.buffer:
                datos = self.sock.recv(4096)
                if not datos:          # recv() vacio = el otro extremo cerro
                    return None
                self.buffer += datos

            linea, self.buffer = self.buffer.split(SEPARADOR, 1)
            try:
                mensaje = json.loads(linea.decode(CODIFICACION))
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue               # mensaje mal formado: se ignora
            if isinstance(mensaje, dict) and "tipo" in mensaje:
                return mensaje
