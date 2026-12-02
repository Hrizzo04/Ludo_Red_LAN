"""Punto de entrada del servidor."""
import sys

from PySide6.QtWidgets import QApplication, QMessageBox

from servidor.base_datos import BaseDatos
from servidor.red import ServidorTCP
from servidor.ventana_admin import VentanaAdmin
from comun.estilo import aplicar_estilo


def main():
    app = QApplication(sys.argv)
    aplicar_estilo(app)       # tema claro fijo, aunque Windows este en modo oscuro
    bd = BaseDatos()
    servidor = ServidorTCP(bd)
    ventana = VentanaAdmin(bd, servidor)   # conecta las senales antes de arrancar
    try:
        servidor.iniciar()
    except OSError as e:
        QMessageBox.critical(None, "Error", f"No se pudo abrir el puerto: {e}")
        return 1
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
