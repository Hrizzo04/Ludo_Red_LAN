"""Tema visual comun para el servidor y el cliente.

Se fija un tema claro (estilo Fusion) para que las ventanas se vean igual en
cualquier PC, aunque Windows este en modo oscuro. Sin esto, Qt toma los colores
del sistema y el texto puede salir blanco sobre fondos blancos.
"""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPixmap, QPolygonF
from PySide6.QtWidgets import QStyleFactory

R = QPalette.ColorRole
COLORES = {
    R.Window: "#eef1f5",          # fondo de las ventanas
    R.WindowText: "#212121",      # texto de etiquetas
    R.Base: "#ffffff",            # fondo de campos de texto y listas
    R.AlternateBase: "#f5f7fa",
    R.Text: "#212121",            # texto dentro de los campos
    R.Button: "#f5f7fa",
    R.ButtonText: "#212121",
    R.ToolTipBase: "#ffffff",
    R.ToolTipText: "#212121",
    R.Highlight: "#1e88e5",       # seleccion
    R.HighlightedText: "#ffffff",
    R.PlaceholderText: "#9aa5ae", # texto de ayuda dentro de los campos vacios
    R.BrightText: "#c62828",
    R.Link: "#1e88e5",
}


def aplicar_estilo(app):
    app.setStyle(QStyleFactory.create("Fusion"))
    paleta = QPalette()
    for rol, color in COLORES.items():
        paleta.setColor(rol, QColor(color))
    deshabilitado = QPalette.ColorGroup.Disabled
    for rol in (R.WindowText, R.Text, R.ButtonText):
        paleta.setColor(deshabilitado, rol, QColor("#9e9e9e"))
    app.setPalette(paleta)
    app.setWindowIcon(crear_icono())


def crear_icono(tam=256):
    """Icono del juego: un mini tablero con las cuatro casas y la meta central.

    El mismo dibujo esta guardado en cliente/recursos/icono.ico para los .exe.
    """
    pix = QPixmap(tam, tam)
    pix.fill(Qt.transparent)
    pintor = QPainter(pix)
    pintor.setRenderHint(QPainter.Antialiasing)
    m = tam * 0.04                                   # margen
    lado = tam - 2 * m
    marco = QPainterPath()
    marco.addRoundedRect(QRectF(m, m, lado, lado), tam * 0.18, tam * 0.18)
    pintor.setClipPath(marco)
    pintor.fillRect(QRectF(m, m, lado, lado), QColor("#ffffff"))
    mitad = lado / 2
    casas = {"#1e88e5": (0, 0), "#fdd835": (1, 0), "#e53935": (0, 1), "#43a047": (1, 1)}
    hueco = lado * 0.05                              # cruz blanca entre las casas
    for color, (cx, cy) in casas.items():
        x = m + cx * (mitad + hueco / 2)
        y = m + cy * (mitad + hueco / 2)
        pintor.fillRect(QRectF(x, y, mitad - hueco / 2, mitad - hueco / 2), QColor(color))
    # Meta central: cuatro triangulos sobre un cuadrado blanco
    c = tam / 2
    r = lado * 0.2
    rb = r + lado * 0.045                            # borde blanco alrededor de la meta
    pintor.fillRect(QRectF(c - rb, c - rb, 2 * rb, 2 * rb), QColor("#ffffff"))
    puntas = {"#fdd835": ((c - r, c - r), (c + r, c - r)), "#43a047": ((c + r, c - r), (c + r, c + r)),
              "#e53935": ((c + r, c + r), (c - r, c + r)), "#1e88e5": ((c - r, c + r), (c - r, c - r))}
    pintor.setPen(Qt.NoPen)
    for color, (a, b) in puntas.items():
        pintor.setBrush(QColor(color))
        pintor.drawPolygon(QPolygonF([QPointF(*a), QPointF(*b), QPointF(c, c)]))
    pintor.end()
    return QIcon(pix)
