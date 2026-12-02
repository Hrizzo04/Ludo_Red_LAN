"""Pantalla de juego: tablero a la izquierda, estado y botones a la derecha.

La pantalla NO decide nada: dibuja el ultimo ESTADO que mando el servidor y
envia lo que el jugador quiere hacer (tirar los dados, mover una ficha).
Para mover: se elige el valor (un dado o un premio) y se hace clic en una ficha
resaltada.
"""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QButtonGroup, QGroupBox, QHBoxLayout, QLabel, QListWidget,
                               QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget)

from cliente.ficha import COLORES_QT
from comun import protocolo as p
from comun.config import AVATARES
from comun.reglas import EN_CASA, META, SALIDAS


def _recorrido():
    """Las 52 casillas del recorrido comun como (columna, fila), en sentido horario.

    La casilla 0 es la salida roja (6, 13); cada tramo es (inicio, direccion, largo).
    """
    tramos = [((6, 13), (0, -1), 5), ((5, 8), (-1, 0), 6), ((0, 7), (0, -1), 2),
              ((1, 6), (1, 0), 5), ((6, 5), (0, -1), 6), ((7, 0), (1, 0), 2),
              ((8, 1), (0, 1), 5), ((9, 6), (1, 0), 6), ((14, 7), (0, 1), 2),
              ((13, 8), (-1, 0), 5), ((8, 9), (0, 1), 6), ((7, 14), (-1, 0), 2)]
    casillas = []
    for (col, fila), (dc, df), largo in tramos:
        for k in range(largo):
            casillas.append((col + dc * k, fila + df * k))
    return casillas


RECORRIDO = _recorrido()
PASILLOS = {
    "rojo": [(7, 13 - k) for k in range(5)],
    "azul": [(1 + k, 7) for k in range(5)],
    "amarillo": [(7, 1 + k) for k in range(5)],
    "verde": [(13 - k, 7) for k in range(5)],
}
# Centro (en casillas) donde se dibujan las fichas que llegaron a la meta
META_CENTRO = {"rojo": (7.5, 8.55), "azul": (6.45, 7.5),
               "amarillo": (7.5, 6.45), "verde": (8.55, 7.5)}


class Dado(QWidget):
    """Un dado dibujado con sus puntos."""
    PUNTOS = {1: [(1, 1)], 2: [(0, 0), (2, 2)], 3: [(0, 0), (1, 1), (2, 2)],
              4: [(0, 0), (2, 0), (0, 2), (2, 2)],
              5: [(0, 0), (2, 0), (1, 1), (0, 2), (2, 2)],
              6: [(0, 0), (2, 0), (0, 1), (2, 1), (0, 2), (2, 2)]}

    def __init__(self):
        super().__init__()
        self.valor = None
        self.setFixedSize(64, 64)

    def mostrar(self, valor):
        self.valor = valor
        self.update()

    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        r = QRectF(3, 3, 58, 58)
        pintor.setPen(QPen(QColor("#424242"), 2))
        pintor.setBrush(Qt.white if self.valor else QColor("#eeeeee"))
        pintor.drawRoundedRect(r, 10, 10)
        if not self.valor:
            return
        pintor.setPen(Qt.NoPen)
        pintor.setBrush(QColor("#212121"))
        for x, y in self.PUNTOS[self.valor]:
            pintor.drawEllipse(QPointF(16 + x * 16, 16 + y * 16), 5.5, 5.5)


class Tablero(QWidget):
    """Tablero de 15 x 15 casillas con las fichas del ultimo ESTADO."""
    ficha_elegida = Signal(int)          # clic en una de MIS fichas resaltadas

    CASAS = {"azul": (0, 0), "amarillo": (9, 0), "rojo": (0, 9), "verde": (9, 9)}
    # Casilla de salida de cada color: (columna, fila, direccion x, direccion y)
    FLECHAS = {"azul": (1, 6, 1, 0), "amarillo": (8, 1, 0, 1),
               "verde": (13, 8, -1, 0), "rojo": (6, 13, 0, -1)}

    def __init__(self):
        super().__init__()
        self.setMinimumSize(450, 450)
        self.fichas = {}                 # color -> [avance x 4]
        self.mi_color = None
        self.resaltadas = set()          # indices de mis fichas que se pueden mover
        self._zonas = []                 # (QRectF, ficha) para detectar clics

    def mostrar(self, fichas, mi_color, resaltadas):
        self.fichas = fichas or {}
        self.mi_color = mi_color
        self.resaltadas = set(resaltadas)
        self.update()

    # ------------------------------------------------- posicion de una ficha
    def _centro(self, color, ficha, avance):
        """Centro de la ficha en unidades de casilla."""
        if avance == EN_CASA:
            col, fila = self.CASAS[color]
            dx, dy = [(1.5, 1.5), (3.5, 1.5), (1.5, 3.5), (3.5, 3.5)][ficha]
            return col + dx + 0.5, fila + dy + 0.5
        if avance == META:
            return META_CENTRO[color]
        if avance > 50:
            col, fila = PASILLOS[color][avance - 51]
        else:
            col, fila = RECORRIDO[(SALIDAS[color] + avance) % 52]
        return col + 0.5, fila + 0.5

    # -------------------------------------------------------------- dibujo
    def paintEvent(self, _evento):
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        lado = min(self.width(), self.height())
        c = lado / 15                                   # tamano de una casilla
        ox = (self.width() - lado) / 2
        oy = (self.height() - lado) / 2
        self._dibujar_tablero(pintor, c, ox, oy, lado)
        self._dibujar_fichas(pintor, c, ox, oy)

    def _dibujar_tablero(self, pintor, c, ox, oy, lado):
        borde = QPen(QColor("#9e9e9e"))

        def casilla(col, fila, color):
            r = QRectF(ox + col * c, oy + fila * c, c, c)
            pintor.fillRect(r, color)
            pintor.setPen(borde)
            pintor.setBrush(Qt.NoBrush)     # solo el borde, sin tapar el color
            pintor.drawRect(r)
            return r

        pintor.fillRect(QRectF(ox, oy, lado, lado), Qt.white)

        # Casas de 6 x 6 con los 4 puestos de las fichas
        for color, (col, fila) in self.CASAS.items():
            pintor.fillRect(QRectF(ox + col * c, oy + fila * c, 6 * c, 6 * c), COLORES_QT[color])
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(Qt.white)
            for dx, dy in ((1.5, 1.5), (3.5, 1.5), (1.5, 3.5), (3.5, 3.5)):
                pintor.drawEllipse(QRectF(ox + (col + dx) * c, oy + (fila + dy) * c, c, c))

        # Recorrido comun
        for col, fila in RECORRIDO:
            casilla(col, fila, Qt.white)

        # Pasillos de llegada de cada color
        for color, celdas in PASILLOS.items():
            for col, fila in celdas:
                casilla(col, fila, COLORES_QT[color])

        # Casillas de salida: del color del jugador, con una flecha blanca
        for color, (col, fila, dx, dy) in self.FLECHAS.items():
            r = casilla(col, fila, COLORES_QT[color])
            cx, cy, m = r.center().x(), r.center().y(), c * 0.3
            punta = QPointF(cx + dx * m, cy + dy * m)
            base1 = QPointF(cx - dx * m - dy * m, cy - dy * m - dx * m)
            base2 = QPointF(cx - dx * m + dy * m, cy - dy * m + dx * m)
            pintor.setPen(Qt.NoPen)
            pintor.setBrush(Qt.white)
            pintor.drawPolygon(QPolygonF([punta, base1, base2]))

        # Meta central: cuatro triangulos
        centro = QPointF(ox + 7.5 * c, oy + 7.5 * c)
        si, sd = QPointF(ox + 6 * c, oy + 6 * c), QPointF(ox + 9 * c, oy + 6 * c)
        ii, id_ = QPointF(ox + 6 * c, oy + 9 * c), QPointF(ox + 9 * c, oy + 9 * c)
        pintor.setPen(borde)
        for color, (a, b) in {"amarillo": (si, sd), "verde": (sd, id_),
                              "rojo": (id_, ii), "azul": (ii, si)}.items():
            pintor.setBrush(COLORES_QT[color])
            pintor.drawPolygon(QPolygonF([a, b, centro]))

    def _dibujar_fichas(self, pintor, c, ox, oy):
        # Agrupar las fichas que comparten casilla para dibujarlas lado a lado
        grupos = {}
        for color, avances in self.fichas.items():
            for i, avance in enumerate(avances):
                pos = self._centro(color, i, avance)
                grupos.setdefault(pos, []).append((color, i))

        self._zonas = []
        fuente = QFont()
        fuente.setBold(True)
        fuente.setPixelSize(max(8, int(c * 0.36)))
        pintor.setFont(fuente)
        desplazamientos = {1: [(0, 0)], 2: [(-0.2, 0), (0.2, 0)],
                           3: [(-0.2, -0.2), (0.2, -0.2), (0, 0.2)],
                           4: [(-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)]}
        for (x, y), fichas in grupos.items():
            radio = c * (0.36 if len(fichas) == 1 else 0.26)
            for (color, i), (dx, dy) in zip(fichas, desplazamientos[min(len(fichas), 4)]):
                centro = QPointF(ox + (x + dx) * c, oy + (y + dy) * c)
                mia_movible = color == self.mi_color and i in self.resaltadas
                if mia_movible:                         # aro dorado = se puede mover
                    pintor.setPen(Qt.NoPen)
                    pintor.setBrush(QColor("#ffb300"))
                    pintor.drawEllipse(centro, radio + c * 0.12, radio + c * 0.12)
                    self._zonas.append((QRectF(centro.x() - radio, centro.y() - radio,
                                               2 * radio, 2 * radio), i))
                pintor.setPen(QPen(COLORES_QT[color].darker(170), 2))
                pintor.setBrush(COLORES_QT[color])
                pintor.drawEllipse(centro, radio, radio)
                pintor.setPen(Qt.black if color == "amarillo" else Qt.white)
                pintor.drawText(QRectF(centro.x() - radio, centro.y() - radio, 2 * radio, 2 * radio),
                                Qt.AlignCenter, str(i + 1))

    def mousePressEvent(self, evento):
        for zona, ficha in self._zonas:
            if zona.adjusted(-4, -4, 4, 4).contains(evento.position()):
                self.ficha_elegida.emit(ficha)
                return


class VentanaJuego(QWidget):
    volver_sala = Signal()               # al cerrar el aviso de fin de partida

    def __init__(self, cliente):
        super().__init__()
        self.cliente = cliente
        self.login = None
        self.color = None
        self.estado = None               # ultimo ESTADO recibido
        self.valor_elegido = None
        self.esperando = False           # ya se envio una jugada; esperar respuesta

        fila = QHBoxLayout(self)
        self.tablero = Tablero()
        self.tablero.ficha_elegida.connect(self.al_elegir_ficha)
        fila.addWidget(self.tablero, 3)

        panel = QVBoxLayout()
        self.lbl_yo = QLabel()
        self.lbl_yo.setStyleSheet("font-size: 16px; font-weight: bold;")
        panel.addWidget(self.lbl_yo)

        self.lbl_turno = QLabel("Esperando que el administrador inicie la partida...")
        self.lbl_turno.setWordWrap(True)
        self.lbl_turno.setStyleSheet("font-size: 15px;")
        panel.addWidget(self.lbl_turno)

        caja_dados = QGroupBox("Dados")
        vd = QVBoxLayout(caja_dados)
        fila_dados = QHBoxLayout()
        self.dados = [Dado(), Dado()]
        fila_dados.addStretch()
        for d in self.dados:
            fila_dados.addWidget(d)
        fila_dados.addStretch()
        vd.addLayout(fila_dados)
        self.btn_dado = QPushButton("Tirar dados")
        self.btn_dado.setEnabled(False)          # solo se activa en tu turno
        self.btn_dado.setMinimumHeight(36)
        self.btn_dado.clicked.connect(self.al_tirar)
        vd.addWidget(self.btn_dado)
        self.lbl_valores = QLabel("")
        vd.addWidget(self.lbl_valores)
        self.fila_valores = QHBoxLayout()
        vd.addLayout(self.fila_valores)
        self.grupo_valores = QButtonGroup(self)
        self.grupo_valores.setExclusive(True)
        panel.addWidget(caja_dados)

        caja = QGroupBox("Jugadores")
        vj = QVBoxLayout(caja)
        self.lista_jugadores = QListWidget()
        self.lista_jugadores.setMaximumHeight(110)
        vj.addWidget(self.lista_jugadores)
        panel.addWidget(caja)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        panel.addWidget(self.txt_log, 1)
        fila.addLayout(panel, 2)

    def entrar(self, login, color, avatar=0):
        self.login, self.color = login, color
        self.lbl_yo.setText(f"{AVATARES[avatar]}  {login} ({color})")
        self.lbl_yo.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {COLORES_QT[color].darker(130).name()};")

    # ------------------------------------------------------- acciones mias
    def al_tirar(self):
        self.esperando = True
        self.btn_dado.setEnabled(False)
        self.cliente.enviar(p.TIRAR_DADO)

    def al_elegir_valor(self, valor):
        self.valor_elegido = valor
        self._refrescar()

    def al_elegir_ficha(self, ficha):
        if self.valor_elegido is None or self.esperando:
            return
        self.esperando = True
        self.cliente.enviar(p.MOVER, ficha=ficha, valor=self.valor_elegido)
        self._refrescar()

    # ------------------------------------------------- mensajes del servidor
    def procesar(self, msg):
        """Actualiza la pantalla segun el mensaje recibido del servidor."""
        tipo = msg["tipo"]
        if tipo == p.LOBBY:
            if self.estado is None:
                self.lista_jugadores.clear()
                for j in msg["jugadores"]:
                    simbolo = AVATARES[j.get("avatar", 0)]
                    self.lista_jugadores.addItem(f"{simbolo}  {j['login']}  -  {j['color']}")
        elif tipo == p.INICIO_PARTIDA:
            self.txt_log.clear()
            self._log("La partida comenzo")
        elif tipo == p.ESTADO:
            self.estado = msg
            self.esperando = False
            self._log(msg.get("mensaje", ""))
            self._refrescar()
        elif tipo == p.MOVIMIENTO_INVALIDO:
            self.esperando = False
            self._log(f"Jugada rechazada: {msg.get('motivo')}", "#c62828")
            self._refrescar()
        elif tipo == p.FIN_PARTIDA:
            self._terminar(f"Gana {msg['login']} ({msg['ganador']})", msg["ganador"] == self.color)
        elif tipo == p.PARTIDA_DETENIDA:
            self._terminar("El administrador detuvo la partida", False)
        else:
            self._log(f"Mensaje: {msg}")

    def _terminar(self, texto, gane):
        if self.estado:
            self.estado = dict(self.estado, turno=None, fase="FIN", movibles=[])
        self._refrescar()
        self.lbl_turno.setText(texto)
        self._log(texto, "#2e7d32" if gane else None)
        aviso = QMessageBox(self)
        aviso.setWindowTitle("Fin de la partida")
        aviso.setText("¡Ganaste!" if gane else texto)
        aviso.finished.connect(lambda _resultado: self.volver_sala.emit())
        aviso.open()                         # no bloquea la recepcion de mensajes

    # --------------------------------------------------------------- dibujo
    def _refrescar(self):
        e = self.estado
        if e is None:
            return
        mi_turno = e["turno"] == self.color and not self.esperando
        nombres = e.get("jugadores", {})

        # Turno
        if e["turno"] is None:
            if e.get("ganador"):
                g = e["ganador"]
                self.lbl_turno.setText(f"Gana <b>{nombres.get(g, g)}</b> ({g})")
        elif e["turno"] == self.color:
            self.lbl_turno.setText("<b style='color:#2e7d32'>¡Es tu turno!</b> " +
                                   ("Tira los dados." if e["fase"] == "TIRAR"
                                    else "Elige un valor y luego una ficha resaltada."))
        else:
            self.lbl_turno.setText(f"Turno de <b>{nombres.get(e['turno'], '')}</b> ({e['turno']})")

        # Dados
        for dado, valor in zip(self.dados, e["dados"] or [None, None]):
            dado.mostrar(valor)
        self.btn_dado.setEnabled(mi_turno and e["fase"] == "TIRAR")

        # Valores pendientes (dados y premios) como botones
        valores_utiles = {m["valor"] for m in e["movibles"]}
        if self.valor_elegido not in valores_utiles:
            self.valor_elegido = min(valores_utiles) if valores_utiles else None
        while self.fila_valores.count():
            boton = self.fila_valores.takeAt(0).widget()
            self.grupo_valores.removeButton(boton)
            boton.hide()                     # que no quede encimado hasta borrarse
            boton.deleteLater()
        if mi_turno and e["fase"] == "MOVER":
            self.lbl_valores.setText("Valores por usar:")
            for valor in sorted(set(e["pendientes"])):
                boton = QPushButton(str(valor))
                boton.setCheckable(True)
                boton.setMinimumHeight(34)
                boton.setStyleSheet("QPushButton { font-size: 16px; font-weight: bold; }"
                                    "QPushButton:checked { background: #ffb300; }")
                boton.setEnabled(valor in valores_utiles)
                boton.setChecked(valor == self.valor_elegido)
                boton.clicked.connect(lambda _=False, v=valor: self.al_elegir_valor(v))
                self.grupo_valores.addButton(boton)
                self.fila_valores.addWidget(boton)
        else:
            self.lbl_valores.setText("")

        # Tablero: resaltar mis fichas que se pueden mover con el valor elegido
        resaltadas = []
        if mi_turno and e["fase"] == "MOVER":
            resaltadas = [m["ficha"] for m in e["movibles"] if m["valor"] == self.valor_elegido]
        self.tablero.mostrar(e["fichas"], self.color, resaltadas)

        # Jugadores en orden de turno, con cuantas fichas tienen en la meta
        self.lista_jugadores.clear()
        avatares = e.get("avatares", {})
        for color in e.get("orden", []):
            en_meta = sum(1 for a in e["fichas"][color] if a == META)
            marca = "▶ " if color == e["turno"] else "    "
            simbolo = AVATARES[avatares.get(color, 0)]
            self.lista_jugadores.addItem(
                f"{marca}{simbolo}  {nombres.get(color, '')}  -  {color}  -  {en_meta}/4 en meta")

    def _log(self, texto, color=None):
        if not texto:
            return
        if color:
            self.txt_log.append(f"<span style='color:{color}'>{texto}</span>")
        else:
            self.txt_log.append(texto)
