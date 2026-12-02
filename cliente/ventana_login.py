"""Pantalla de inicio de sesion: IP del servidor, login y clave."""
from PySide6.QtCore import QPointF, QSettings, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QAbstractSpinBox, QButtonGroup, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from cliente.fondo import FondoTablero
from comun.config import AVATARES, IP_SERVIDOR_DEFECTO, NOMBRES_AVATARES, PUERTO

# Colores fijos para que el texto se lea siempre, sin depender del tema de Windows
ESTILO = """
#tarjeta { background: #ffffff; border: 1px solid #dfe3e8; border-radius: 14px; }
#tarjeta QLabel { color: #212121; background: transparent; }
#tarjeta QLabel#subtitulo { color: #607d8b; font-size: 13px; }
#tarjeta QLabel#seccion { color: #1e88e5; font-size: 11px; font-weight: bold; }
#tarjeta QLabel#etiqueta { color: #37474f; font-size: 12px; font-weight: bold; }
#tarjeta QLineEdit, #tarjeta QSpinBox {
    background: #f7f9fb; color: #212121; border: 1px solid #cfd8dc;
    border-radius: 8px; padding: 7px 10px; font-size: 14px; }
#tarjeta QLineEdit:focus, #tarjeta QSpinBox:focus { border: 2px solid #1e88e5; background: #ffffff; }
QPushButton#conectar {
    background: #1e88e5; color: #ffffff; font-size: 15px; font-weight: bold;
    border: none; border-radius: 8px; min-height: 44px; }
QPushButton#conectar:hover { background: #1976d2; }
QPushButton#conectar:disabled { background: #90caf9; }
QPushButton#avatar {
    background: #eceff1; color: #37474f; border: 2px solid transparent;
    border-radius: 19px; font-size: 18px; min-width: 38px; max-width: 38px;
    min-height: 38px; max-height: 38px; padding: 0; }
QPushButton#avatar:hover { border: 2px solid #90caf9; }
QPushButton#avatar:checked { background: #1e88e5; color: #ffffff; border: 2px solid #1565c0; }
QPushButton#avatar:disabled { background: #f5f5f5; color: #cfd8dc; border: 2px dashed #e0e0e0; }
"""


def icono_ojo(tachado):
    """Ojo dibujado con QPainter; tachado = la clave se esta mostrando."""
    pix = QPixmap(32, 32)
    pix.fill(Qt.transparent)
    pintor = QPainter(pix)
    pintor.setRenderHint(QPainter.Antialiasing)
    gris = QColor("#455a64")
    contorno = QPainterPath()
    contorno.moveTo(3, 16)
    contorno.quadTo(16, 3, 29, 16)
    contorno.quadTo(16, 29, 3, 16)
    pintor.setPen(QPen(gris, 2.4))
    pintor.setBrush(Qt.NoBrush)
    pintor.drawPath(contorno)
    pintor.setPen(Qt.NoPen)
    pintor.setBrush(gris)
    pintor.drawEllipse(QPointF(16, 16), 4.8, 4.8)
    if tachado:
        pintor.setPen(QPen(QColor("#f7f9fb"), 5.5))   # separa la raya del ojo
        pintor.drawLine(6, 27, 26, 5)
        pintor.setPen(QPen(gris, 2.4))
        pintor.drawLine(6, 27, 26, 5)
    pintor.end()
    return QIcon(pix)


class Logo(QWidget):
    """Cuatro fichas con los colores del Ludo."""
    COLORES = ["#e53935", "#1e88e5", "#fdd835", "#43a047"]

    def __init__(self):
        super().__init__()
        self.setFixedSize(4 * 30 + 3 * 10, 34)

    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        for i, color in enumerate(self.COLORES):
            c = QColor(color)
            pintor.setPen(c.darker(140))
            pintor.setBrush(c)
            pintor.drawEllipse(i * 40 + 2, 2, 28, 28)


class VentanaLogin(FondoTablero):
    # Se emite cuando el usuario pulsa Conectar: (ip, puerto, login, clave, avatar)
    conectar_pedido = Signal(str, int, str, str, int)

    def __init__(self):
        super().__init__()
        # Recuerda la ultima IP, puerto y login usados en esta PC
        self.ajustes = QSettings("UCAB", "LudoEnRed")

        # Tarjeta centrada de ancho fijo
        fuera = QVBoxLayout(self)
        fuera.addStretch()
        fila = QHBoxLayout()
        fila.addStretch()
        tarjeta = QFrame()
        tarjeta.setObjectName("tarjeta")
        tarjeta.setFixedWidth(400)
        tarjeta.setStyleSheet(ESTILO)
        fila.addWidget(tarjeta)
        fila.addStretch()
        fuera.addLayout(fila)
        fuera.addStretch()

        v = QVBoxLayout(tarjeta)
        v.setContentsMargins(36, 30, 36, 30)
        v.setSpacing(6)

        # Encabezado
        v.addWidget(Logo(), 0, Qt.AlignCenter)
        v.addSpacing(8)
        titulo = QLabel("Ludo en Red")
        titulo.setAlignment(Qt.AlignCenter)
        titulo.setStyleSheet("font-size: 28px; font-weight: bold;")
        v.addWidget(titulo)
        subtitulo = QLabel("Inicia sesión para unirte a la partida")
        subtitulo.setObjectName("subtitulo")
        subtitulo.setAlignment(Qt.AlignCenter)
        v.addWidget(subtitulo)
        v.addSpacing(18)

        # Seccion servidor: IP y puerto en la misma fila
        v.addWidget(self._seccion("SERVIDOR"))
        grilla = QGridLayout()
        grilla.setHorizontalSpacing(10)
        grilla.setVerticalSpacing(4)
        grilla.addWidget(self._etiqueta("Dirección IP"), 0, 0)
        grilla.addWidget(self._etiqueta("Puerto"), 0, 1)
        self.txt_ip = QLineEdit(self.ajustes.value("ip", IP_SERVIDOR_DEFECTO))
        self.txt_ip.setPlaceholderText("Ej. 192.168.1.10")
        self.num_puerto = QSpinBox()
        self.num_puerto.setRange(1, 65535)
        self.num_puerto.setValue(int(self.ajustes.value("puerto", PUERTO)))
        self.num_puerto.setButtonSymbols(QAbstractSpinBox.NoButtons)
        self.num_puerto.setFixedWidth(90)
        grilla.addWidget(self.txt_ip, 1, 0)
        grilla.addWidget(self.num_puerto, 1, 1)
        v.addLayout(grilla)
        v.addSpacing(14)

        # Seccion jugador: login y clave
        v.addWidget(self._seccion("JUGADOR"))
        v.addWidget(self._etiqueta("Usuario"))
        self.txt_login = QLineEdit(self.ajustes.value("login", ""))
        self.txt_login.setPlaceholderText("Tu login")
        v.addWidget(self.txt_login)
        v.addSpacing(6)
        v.addWidget(self._etiqueta("Clave"))
        self.txt_clave = QLineEdit()
        self.txt_clave.setPlaceholderText("Tu clave")
        self.txt_clave.setEchoMode(QLineEdit.Password)
        # Boton del ojo dentro del campo de la clave, a la derecha
        self.ojo = self.txt_clave.addAction(icono_ojo(False), QLineEdit.TrailingPosition)
        self.ojo.setToolTip("Mostrar clave")
        self.ojo.triggered.connect(self._alternar_clave)
        v.addWidget(self.txt_clave)
        v.addSpacing(14)

        # Avatar: un simbolo que los demas veran dentro de tu ficha
        v.addWidget(self._seccion("AVATAR"))
        fila_avatar = QHBoxLayout()
        fila_avatar.setSpacing(4)
        self.grupo_avatar = QButtonGroup(self)
        elegido = int(self.ajustes.value("avatar", 0))
        for i, simbolo in enumerate(AVATARES):
            boton = QPushButton(simbolo)
            boton.setObjectName("avatar")
            boton.setCheckable(True)
            boton.setToolTip(NOMBRES_AVATARES[i])
            boton.setCursor(Qt.PointingHandCursor)
            boton.setChecked(i == elegido)
            self.grupo_avatar.addButton(boton, i)
            fila_avatar.addWidget(boton)
        v.addLayout(fila_avatar)
        v.addSpacing(14)

        self.btn_conectar = QPushButton("Conectar")
        self.btn_conectar.setObjectName("conectar")
        self.btn_conectar.setCursor(Qt.PointingHandCursor)
        self.btn_conectar.clicked.connect(self._pulsar_conectar)
        v.addWidget(self.btn_conectar)

        self.lbl_estado = QLabel("")
        self.lbl_estado.setAlignment(Qt.AlignCenter)
        self.lbl_estado.setWordWrap(True)
        v.addSpacing(6)
        v.addWidget(self.lbl_estado)

        # Enter en cualquier campo equivale a pulsar Conectar
        for campo in (self.txt_ip, self.txt_login, self.txt_clave):
            campo.returnPressed.connect(self._pulsar_conectar)
        # El cursor empieza en el primer campo vacio
        (self.txt_clave if self.txt_login.text() else self.txt_login).setFocus()

    def _alternar_clave(self):
        visible = self.txt_clave.echoMode() == QLineEdit.Password
        self.txt_clave.setEchoMode(QLineEdit.Normal if visible else QLineEdit.Password)
        self.ojo.setIcon(icono_ojo(visible))
        self.ojo.setToolTip("Ocultar clave" if visible else "Mostrar clave")

    def marcar_ocupados(self, ocupados):
        """Deshabilita los avatares que ya eligieron otros jugadores."""
        for boton in self.grupo_avatar.buttons():
            i = self.grupo_avatar.id(boton)
            libre = i not in ocupados
            boton.setEnabled(libre)
            boton.setToolTip(NOMBRES_AVATARES[i] if libre else f"{NOMBRES_AVATARES[i]} (ocupado)")
        elegido = self.grupo_avatar.checkedButton()
        if elegido is None or not elegido.isEnabled():
            # Si el elegido quedo ocupado, se pasa al primero libre
            for boton in self.grupo_avatar.buttons():
                if boton.isEnabled():
                    boton.setChecked(True)
                    break

    def _seccion(self, texto):
        lbl = QLabel(texto)
        lbl.setObjectName("seccion")
        return lbl

    def _etiqueta(self, texto):
        lbl = QLabel(texto)
        lbl.setObjectName("etiqueta")
        return lbl

    def _pulsar_conectar(self):
        if not self.btn_conectar.isEnabled():
            return
        ip, puerto, login = self.txt_ip.text().strip(), self.num_puerto.value(), self.txt_login.text().strip()
        self.ajustes.setValue("ip", ip)
        self.ajustes.setValue("puerto", puerto)
        avatar = max(self.grupo_avatar.checkedId(), 0)
        self.ajustes.setValue("login", login)
        self.ajustes.setValue("avatar", avatar)
        self.btn_conectar.setEnabled(False)
        self.btn_conectar.setText("Conectando...")
        self.conectar_pedido.emit(ip, puerto, login, self.txt_clave.text(), avatar)

    def reiniciar(self):
        """Deja la pantalla lista para volver a entrar (al salir de la sala)."""
        self.btn_conectar.setEnabled(True)
        self.btn_conectar.setText("Conectar")
        self.txt_clave.clear()
        self.lbl_estado.setStyleSheet("")
        self.lbl_estado.setText("")
        self.txt_clave.setFocus()

    def mostrar_estado(self, texto, error=False):
        if error:
            # Si fallo, se puede volver a intentar
            self.btn_conectar.setEnabled(True)
            self.btn_conectar.setText("Conectar")
            self.lbl_estado.setStyleSheet("color: #c62828; background: #ffebee;"
                                          " border-radius: 6px; padding: 8px;")
        else:
            self.lbl_estado.setStyleSheet("color: #546e7a;")
        self.lbl_estado.setText(texto)
