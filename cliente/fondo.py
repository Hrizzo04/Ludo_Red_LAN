"""Fondo con el tablero desenfocado, para el inicio de sesion y la sala de espera.

El tablero se dibuja una sola vez, se reduce a un tamano muy chico y se vuelve a
agrandar: al agrandarlo, Qt suaviza los pixeles y queda desenfocado. Encima se
pinta un velo claro para que la tarjeta del centro resalte.
"""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

from cliente.ficha import COLORES_QT


class FondoTablero(QWidget):
    _imagen = None                       # se comparte entre todas las pantallas

    @classmethod
    def _crear_imagen(cls):
        from cliente.ventana_juego import Tablero   # aqui para evitar un import circular
        tablero = Tablero()
        tablero.resize(600, 600)
        completo = tablero.grab()
        chico = completo.scaled(48, 48, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        return chico.scaled(600, 600, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def paintEvent(self, _evento):
        if FondoTablero._imagen is None:
            FondoTablero._imagen = self._crear_imagen()
        img = FondoTablero._imagen
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.SmoothPixmapTransform)
        # Cubrir toda la ventana manteniendo la proporcion (se recorta lo que sobra)
        escala = max(self.width() / img.width(), self.height() / img.height())
        w, h = img.width() * escala, img.height() * escala
        pintor.drawPixmap(QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h),
                          img, QRectF(img.rect()))
        pintor.fillRect(self.rect(), QColor(238, 241, 245, 165))   # velo claro
