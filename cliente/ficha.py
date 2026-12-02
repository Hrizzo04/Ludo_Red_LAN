"""Colores de los jugadores y una ficha redonda con el avatar del jugador."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from comun.config import AVATARES

COLORES_QT = {
    "rojo": QColor("#e53935"),
    "verde": QColor("#43a047"),
    "amarillo": QColor("#fdd835"),
    "azul": QColor("#1e88e5"),
}


def color_texto(color):
    """Negro sobre amarillo (se lee mejor); blanco sobre los demas colores."""
    return QColor("#212121") if color == "amarillo" else QColor("#ffffff")


class FichaAvatar(QWidget):
    """Circulo del color del jugador con su avatar. Vacio = puesto libre."""

    def __init__(self, tam=56):
        super().__init__()
        self.tam = tam
        self.setFixedSize(tam, tam)
        self.color = None
        self.avatar = None

    def mostrar(self, color, avatar):
        self.color, self.avatar = color, avatar
        self.update()

    def vaciar(self):
        self.color = self.avatar = None
        self.update()

    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        r = QRectF(3, 3, self.tam - 6, self.tam - 6)
        if self.color is None:                       # puesto libre: circulo punteado
            pintor.setPen(QPen(QColor("#b0bec5"), 2, Qt.DashLine))
            pintor.setBrush(Qt.NoBrush)
            pintor.drawEllipse(r)
            return
        base = COLORES_QT[self.color]
        pintor.setPen(QPen(base.darker(150), 2))
        pintor.setBrush(base)
        pintor.drawEllipse(r)
        fuente = QFont()
        fuente.setPixelSize(int(self.tam * 0.48))
        pintor.setFont(fuente)
        pintor.setPen(color_texto(self.color))
        pintor.drawText(r, Qt.AlignCenter, AVATARES[self.avatar or 0])
