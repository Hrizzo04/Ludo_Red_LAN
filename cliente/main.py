"""Punto de entrada del cliente: login y luego la pantalla de juego."""
import socket
import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget

from cliente.red import ClienteTCP
from cliente.ventana_juego import VentanaJuego
from cliente.ventana_login import VentanaLogin
from cliente.ventana_sala import VentanaSala
from comun import protocolo as p
from comun.estilo import aplicar_estilo


class VentanaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ludo en Red - Cliente")
        self.resize(1000, 650)

        self.cliente = ClienteTCP()
        self.en_partida = False
        self.login = VentanaLogin()
        self.sala = VentanaSala()
        self.juego = VentanaJuego(self.cliente)
        # Tres pantallas: inicio de sesion -> sala de espera -> juego
        self.paginas = QStackedWidget()
        self.paginas.addWidget(self.login)
        self.paginas.addWidget(self.sala)
        self.paginas.addWidget(self.juego)
        self.setCentralWidget(self.paginas)

        self.login.conectar_pedido.connect(self.conectar)
        self.cliente.mensaje_recibido.connect(self.al_recibir)
        self.cliente.desconectado.connect(self.al_desconectar)
        self.juego.volver_sala.connect(self.al_volver_sala)
        self.sala.salir_pedido.connect(self.al_salir_sala)

    def conectar(self, ip, puerto, login, clave, avatar=0):
        if not login or not clave:
            self.login.mostrar_estado("Escriba su login y clave", error=True)
            return
        self.login.mostrar_estado(f"Conectando con {ip}:{puerto}...")
        try:
            self.cliente.conectar(ip, puerto)
            self.cliente.enviar(p.LOGIN, login=login, clave=clave, avatar=avatar)
        except OSError as e:
            self.cliente.cerrar()
            self.login.mostrar_estado(self._explicar_error(e, ip, puerto), error=True)

    @staticmethod
    def _explicar_error(e, ip, puerto):
        """Convierte el error de red en un mensaje que diga que revisar."""
        if isinstance(e, ConnectionRefusedError):
            return (f"El equipo {ip} respondió, pero no hay un servidor en el puerto {puerto}. "
                    "Revisa que el servidor esté abierto.")
        if isinstance(e, socket.timeout):
            return (f"No se encontró el servidor en {ip}. Revisa la IP, el cable "
                    "y que el firewall del servidor permita el puerto.")
        if isinstance(e, socket.gaierror):
            return f"La dirección '{ip}' no es válida."
        return f"No se pudo conectar con {ip}:{puerto} ({e.strerror or e})."

    def al_recibir(self, msg):
        tipo = msg["tipo"]
        if tipo == p.LOGIN_OK:
            avatar = msg.get("avatar", 0)
            self.juego.entrar(msg["login"], msg["color"], avatar)
            self.sala.entrar(msg["login"], msg["color"], avatar)
            self.paginas.setCurrentWidget(self.sala)
        elif tipo == p.LOGIN_FAIL:
            self.cliente.cerrar()
            self.login.marcar_ocupados(msg.get("ocupados", []))
            self.login.mostrar_estado(msg.get("motivo", "Acceso denegado"), error=True)
        else:
            if tipo == p.LOBBY:
                self.sala.actualizar(msg["jugadores"])
            elif tipo == p.INICIO_PARTIDA:
                self.en_partida = True
                self.paginas.setCurrentWidget(self.juego)
            elif tipo in (p.FIN_PARTIDA, p.PARTIDA_DETENIDA):
                self.en_partida = False
            self.juego.procesar(msg)

    def al_salir_sala(self):
        # Cierra la sesion (envia SALIR): el servidor libera el color y el avatar
        self.cliente.cerrar()
        self.login.reiniciar()
        self.paginas.setCurrentWidget(self.login)

    def al_volver_sala(self):
        # Al cerrar el aviso de fin de partida se vuelve a la sala, salvo que
        # el administrador ya haya iniciado otra partida
        if not self.en_partida and self.cliente.sock is not None:
            self.paginas.setCurrentWidget(self.sala)

    def al_desconectar(self, motivo):
        self.cliente.cerrar()
        self.en_partida = False
        QMessageBox.warning(self, "Desconectado", motivo)
        self.paginas.setCurrentWidget(self.login)
        self.login.mostrar_estado(motivo, error=True)

    def closeEvent(self, evento):
        self.cliente.cerrar()
        super().closeEvent(evento)


def main():
    app = QApplication(sys.argv)
    aplicar_estilo(app)       # tema claro fijo, aunque Windows este en modo oscuro
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
