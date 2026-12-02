"""Sala de espera: se muestra despues del login y hasta que empieza la partida.

Tiene un puesto por color. Cada vez que llega un mensaje LOBBY del servidor,
los puestos se llenan con la ficha (color + avatar) y el nombre de cada jugador.
"""
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from cliente.ficha import COLORES_QT, FichaAvatar
from cliente.fondo import FondoTablero
from comun.config import COLORES, MAX_JUGADORES, MIN_JUGADORES

ESTILO = """
#tarjeta { background: #ffffff; border: 1px solid #dfe3e8; border-radius: 14px; }
#tarjeta QLabel { color: #212121; background: transparent; }
#tarjeta QLabel#suave { color: #607d8b; font-size: 13px; }
#tarjeta QLabel#seccion { color: #1e88e5; font-size: 11px; font-weight: bold; }
QPushButton#salir {
    background: transparent; color: #546e7a; border: 1px solid #cfd8dc;
    border-radius: 8px; min-height: 36px; font-size: 13px; padding: 0 16px; }
QPushButton#salir:hover { background: #f5f7fa; color: #c62828; border-color: #ef9a9a; }
"""


class VentanaSala(FondoTablero):
    salir_pedido = Signal()              # el jugador quiere volver al inicio de sesion

    def __init__(self):
        super().__init__()
        fuera = QVBoxLayout(self)
        fuera.addStretch()
        fila = QHBoxLayout()
        fila.addStretch()
        tarjeta = QFrame()
        tarjeta.setObjectName("tarjeta")
        tarjeta.setFixedWidth(560)
        tarjeta.setStyleSheet(ESTILO)
        fila.addWidget(tarjeta)
        fila.addStretch()
        fuera.addLayout(fila)
        fuera.addStretch()

        v = QVBoxLayout(tarjeta)
        v.setContentsMargins(36, 30, 36, 30)
        v.setSpacing(8)

        titulo = QLabel("Sala de espera")
        titulo.setAlignment(Qt.AlignCenter)
        titulo.setStyleSheet("font-size: 26px; font-weight: bold;")
        v.addWidget(titulo)
        v.addSpacing(10)

        # Mi ficha grande y mi color
        self.mi_ficha = FichaAvatar(88)
        v.addWidget(self.mi_ficha, 0, Qt.AlignCenter)
        self.lbl_yo = QLabel()
        self.lbl_yo.setAlignment(Qt.AlignCenter)
        self.lbl_yo.setStyleSheet("font-size: 15px;")
        v.addWidget(self.lbl_yo)
        v.addSpacing(16)

        # Un puesto por color
        self.lbl_cuantos = QLabel()
        self.lbl_cuantos.setObjectName("seccion")
        v.addWidget(self.lbl_cuantos)
        grilla = QGridLayout()
        grilla.setHorizontalSpacing(12)
        self.puestos = {}
        for col, color in enumerate(COLORES):
            ficha = FichaAvatar(60)
            nombre = QLabel()
            nombre.setAlignment(Qt.AlignCenter)
            etiqueta = QLabel(color.capitalize())
            etiqueta.setAlignment(Qt.AlignCenter)
            etiqueta.setStyleSheet(f"color: {COLORES_QT[color].darker(130).name()};"
                                   " font-size: 12px; font-weight: bold;")
            grilla.addWidget(ficha, 0, col, Qt.AlignCenter)
            grilla.addWidget(nombre, 1, col)
            grilla.addWidget(etiqueta, 2, col)
            self.puestos[color] = (ficha, nombre)
        v.addLayout(grilla)
        v.addSpacing(16)

        self.lbl_espera = QLabel()
        self.lbl_espera.setObjectName("suave")
        self.lbl_espera.setAlignment(Qt.AlignCenter)
        self.lbl_espera.setWordWrap(True)
        v.addWidget(self.lbl_espera)
        v.addSpacing(14)

        self.btn_salir = QPushButton("Volver al inicio de sesión")
        self.btn_salir.setObjectName("salir")
        self.btn_salir.setCursor(Qt.PointingHandCursor)
        self.btn_salir.clicked.connect(self.salir_pedido.emit)
        v.addWidget(self.btn_salir, 0, Qt.AlignCenter)

        # Puntos animados en "Esperando..."
        self._puntos = 0
        self._cantidad = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animar)
        self._timer.start(500)

        self.actualizar([])

    def entrar(self, login, color, avatar):
        self.mi_ficha.mostrar(color, avatar)
        tono = COLORES_QT[color].darker(130).name()
        plural = {"rojo": "rojas", "verde": "verdes", "amarillo": "amarillas", "azul": "azules"}
        self.lbl_yo.setText(f"Hola <b>{login}</b>, juegas con las fichas "
                            f"<b style='color:{tono}'>{plural[color]}</b>")

    def actualizar(self, jugadores):
        """Llena los puestos con la lista de jugadores del mensaje LOBBY."""
        por_color = {j["color"]: j for j in jugadores}
        for color, (ficha, nombre) in self.puestos.items():
            j = por_color.get(color)
            if j:
                ficha.mostrar(color, j.get("avatar", 0))
                nombre.setText(j["login"])
                nombre.setStyleSheet("color: #212121; font-size: 13px; font-weight: bold;")
            else:
                ficha.vaciar()
                nombre.setText("Libre")
                nombre.setStyleSheet("color: #90a4ae; font-size: 13px;")
        self._cantidad = len(jugadores)
        self.lbl_cuantos.setText(f"JUGADORES CONECTADOS ({self._cantidad} de {MAX_JUGADORES})")
        self._animar()

    def _animar(self):
        self._puntos = (self._puntos + 1) % 4
        puntos = "." * self._puntos
        if self._cantidad < MIN_JUGADORES:
            texto = f"Se necesitan al menos {MIN_JUGADORES} jugadores para empezar{puntos}"
        else:
            texto = f"Esperando que el administrador inicie la partida{puntos}"
        self.lbl_espera.setText(texto)
