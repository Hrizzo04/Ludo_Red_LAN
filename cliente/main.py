"""Punto de entrada del cliente: login y luego la pantalla de juego."""
import sys

from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox, QStackedWidget

from cliente.red import ClienteTCP
from cliente.ventana_juego import VentanaJuego
from cliente.ventana_login import VentanaLogin
from comun import protocolo as p


class VentanaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ludo en Red - Cliente")
        self.resize(1000, 650)

        self.cliente = ClienteTCP()
        self.login = VentanaLogin()
        self.juego = VentanaJuego(self.cliente)
        self.paginas = QStackedWidget()
        self.paginas.addWidget(self.login)
        self.paginas.addWidget(self.juego)
        self.setCentralWidget(self.paginas)

        self.login.conectar_pedido.connect(self.conectar)
        self.cliente.mensaje_recibido.connect(self.al_recibir)
        self.cliente.desconectado.connect(self.al_desconectar)

    def conectar(self, ip, puerto, login, clave):
        if not login or not clave:
            self.login.mostrar_estado("Escriba su login y clave", error=True)
            return
        self.login.mostrar_estado(f"Conectando con {ip}:{puerto}...")
        try:
            self.cliente.conectar(ip, puerto)
            self.cliente.enviar(p.LOGIN, login=login, clave=clave)
        except OSError as e:
            self.cliente.cerrar()
            self.login.mostrar_estado(f"No se pudo conectar: {e}", error=True)

    def al_recibir(self, msg):
        tipo = msg["tipo"]
        if tipo == p.LOGIN_OK:
            self.juego.entrar(msg["login"], msg["color"])
            self.paginas.setCurrentWidget(self.juego)
        elif tipo == p.LOGIN_FAIL:
            self.cliente.cerrar()
            self.login.mostrar_estado(msg.get("motivo", "Acceso denegado"), error=True)
        else:
            self.juego.procesar(msg)

    def al_desconectar(self, motivo):
        self.cliente.cerrar()
        QMessageBox.warning(self, "Desconectado", motivo)
        self.paginas.setCurrentWidget(self.login)
        self.login.mostrar_estado(motivo, error=True)

    def closeEvent(self, evento):
        self.cliente.cerrar()
        super().closeEvent(evento)


def main():
    app = QApplication(sys.argv)
    ventana = VentanaPrincipal()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
