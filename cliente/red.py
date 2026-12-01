"""Conexion del cliente con el servidor.

Un hilo receptor escucha el socket todo el tiempo y avisa a la interfaz
con senales de Qt (seguras entre hilos). La interfaz nunca lee el socket.
"""
import socket
import threading

from PySide6.QtCore import QObject, Signal

from comun import protocolo as p


class ClienteTCP(QObject):
    mensaje_recibido = Signal(dict)
    desconectado = Signal(str)

    def __init__(self):
        super().__init__()
        self.sock = None

    def conectar(self, ip, puerto):
        """Abre la conexion TCP (three-way handshake). Lanza OSError si falla."""
        self.sock = socket.create_connection((ip, puerto), timeout=5)
        self.sock.settimeout(None)           # despues de conectar, sin limite
        threading.Thread(target=self._escuchar, args=(self.sock,), daemon=True).start()

    def _escuchar(self, sock):
        lector = p.LectorMensajes(sock)
        try:
            while True:
                msg = lector.recibir()
                if msg is None or sock is not self.sock:   # cerrada por nosotros
                    break
                self.mensaje_recibido.emit(msg)
            if sock is self.sock:            # la cerro el servidor o se cayo la red
                self.desconectado.emit("Se perdio la conexion con el servidor")
        except OSError:                      # error de red al leer
            if sock is self.sock:
                self.desconectado.emit("Se perdio la conexion con el servidor")
        except RuntimeError:
            pass                             # la ventana ya se cerro

    def enviar(self, tipo, **datos):
        if self.sock:
            p.enviar(self.sock, tipo, **datos)

    def cerrar(self):
        sock, self.sock = self.sock, None
        if sock:
            try:
                p.enviar(sock, p.SALIR)
            except OSError:
                pass
            sock.close()
