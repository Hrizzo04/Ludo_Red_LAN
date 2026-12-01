"""Pantalla de conexion: IP del servidor, login y clave."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from comun.config import IP_SERVIDOR_DEFECTO, PUERTO


class VentanaLogin(QWidget):
    # Se emite cuando el usuario pulsa Conectar: (ip, puerto, login, clave)
    conectar_pedido = Signal(str, int, str, str)

    def __init__(self):
        super().__init__()
        # Tarjeta centrada de ancho fijo, para que el formulario no se estire
        fuera = QVBoxLayout(self)
        fuera.addStretch()
        fila = QHBoxLayout()
        fila.addStretch()
        tarjeta = QFrame()
        tarjeta.setObjectName("tarjeta")
        tarjeta.setFixedWidth(420)
        tarjeta.setStyleSheet("#tarjeta { background: white; border: 1px solid #d0d0d0;"
                              " border-radius: 12px; }")
        fila.addWidget(tarjeta)
        fila.addStretch()
        fuera.addLayout(fila)
        fuera.addStretch()

        v = QVBoxLayout(tarjeta)
        v.setContentsMargins(32, 28, 32, 28)
        v.setSpacing(14)

        titulo = QLabel("Ludo en Red")
        titulo.setAlignment(Qt.AlignCenter)
        titulo.setStyleSheet("font-size: 30px; font-weight: bold;")
        v.addWidget(titulo)
        subtitulo = QLabel("Inicia sesion para unirte a la partida")
        subtitulo.setAlignment(Qt.AlignCenter)
        subtitulo.setStyleSheet("color: #666;")
        v.addWidget(subtitulo)

        form = QFormLayout()
        self.txt_ip = QLineEdit(IP_SERVIDOR_DEFECTO)
        self.num_puerto = QSpinBox()
        self.num_puerto.setRange(1, 65535)
        self.num_puerto.setValue(PUERTO)
        self.txt_login = QLineEdit()
        self.txt_clave = QLineEdit()
        self.txt_clave.setEchoMode(QLineEdit.Password)
        self.txt_clave.returnPressed.connect(self._pulsar_conectar)
        form.addRow("IP del servidor:", self.txt_ip)
        form.addRow("Puerto:", self.num_puerto)
        form.addRow("Login:", self.txt_login)
        form.addRow("Clave:", self.txt_clave)
        v.addLayout(form)

        self.btn_conectar = QPushButton("Conectar")
        self.btn_conectar.setMinimumHeight(38)
        self.btn_conectar.setStyleSheet(
            "QPushButton { background: #1e88e5; color: white; font-size: 15px;"
            " font-weight: bold; border-radius: 6px; }"
            "QPushButton:hover { background: #1976d2; }")
        self.btn_conectar.clicked.connect(self._pulsar_conectar)
        v.addWidget(self.btn_conectar)

        self.lbl_estado = QLabel("")
        self.lbl_estado.setAlignment(Qt.AlignCenter)
        self.lbl_estado.setWordWrap(True)
        v.addWidget(self.lbl_estado)

    def _pulsar_conectar(self):
        self.conectar_pedido.emit(self.txt_ip.text().strip(), self.num_puerto.value(),
                                  self.txt_login.text().strip(), self.txt_clave.text())

    def mostrar_estado(self, texto, error=False):
        self.lbl_estado.setStyleSheet("color: #c62828;" if error else "")
        self.lbl_estado.setText(texto)
