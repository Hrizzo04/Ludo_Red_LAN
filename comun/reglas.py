"""Motor de reglas del Ludo (Etapa 4).

Modulo PURO: no usa red ni interfaz grafica, para poder probarlo solo.
El servidor es el unico que lo usa; el cliente nunca decide reglas.

REGLAS DEL GRUPO
 0. Al empezar, se escoge al azar que jugador sale primero.
 1. Se sale de la casa con un 6.
 2. Se juega con dos dados de 6 caras; cada dado se usa por separado
    (ej. 3 y 5: una ficha avanza 3 y otra, o la misma, avanza 5).
    Si sale un 6, ese dado saca una ficha y el otro se juega normal.
 3. Si sale doble se repite el lanzamiento. Al tercer doble seguido, la
    ficha mas cercana a la meta regresa a la casa y pasa el turno.
 4. Comer una ficha rival la manda a su casa y da 5 pasos de premio para
    la ficha que el jugador elija. Las casillas de salida son seguras.
 5. Dos fichas del mismo color en una casilla forman un bloqueo: nadie
    (ni siquiera el dueno) puede pasar ni caer ahi.
 6. Si sale doble y el jugador tiene un bloqueo, debe romperlo primero.
 7. Para entrar a la meta hace falta el numero exacto.
 8. Meter una ficha en la meta da 3 pasos de premio.
 Gana quien mete primero sus 4 fichas.

MODELO
- Recorrido comun de 52 casillas, en sentido horario. Cada color sale desde
  una casilla distinta: SALIDAS = {"rojo": 0, "azul": 13, "amarillo": 26, "verde": 39}
- Cada ficha guarda su AVANCE desde su propia salida:
    -1      = en casa
    0..50   = recorrido comun   (casilla real = (salida + avance) % 52)
    51..55  = pasillo de su color (ahi no se come ni hay bloqueos)
    56      = meta
- Un turno: TIRAR -> MOVER (se gastan los valores pendientes uno a uno)
  -> si fue doble, el mismo jugador vuelve a TIRAR; si no, pasa el turno.
  Si ningun valor pendiente se puede usar, se pierde.
"""
import random

CASILLAS_RECORRIDO = 52
ULTIMA_COMUN = 50
META = 56
EN_CASA = -1

ORDEN_TURNO = ["rojo", "azul", "amarillo", "verde"]       # sentido horario
SALIDAS = {"rojo": 0, "azul": 13, "amarillo": 26, "verde": 39}
CASILLAS_SEGURAS = set(SALIDAS.values())

VALOR_PARA_SALIR = 6
PREMIO_COMER = 5
PREMIO_META = 3
MAX_DOBLES = 3

# Fases del turno
TIRAR = "TIRAR"
MOVER = "MOVER"
FIN = "FIN"


class ErrorJugada(Exception):
    """Jugada no permitida (fuera de turno, movimiento invalido, etc.)."""


def casilla_global(color, avance):
    """Casilla del recorrido comun (0..51), o None si la ficha no esta en el."""
    if 0 <= avance <= ULTIMA_COMUN:
        return (SALIDAS[color] + avance) % CASILLAS_RECORRIDO
    return None


class Partida:
    def __init__(self, colores, rng=None, empieza=None):
        """`empieza` fija el primer jugador (para pruebas); si no, es al azar."""
        self.colores = [c for c in ORDEN_TURNO if c in colores]
        if not 2 <= len(self.colores) <= 4:
            raise ValueError("Se necesitan de 2 a 4 jugadores")
        self.rng = rng or random.SystemRandom()
        self.fichas = {c: [EN_CASA] * 4 for c in self.colores}
        # regla 0: el primer turno se sortea; luego sigue en sentido horario
        if empieza is None:
            empieza = self.rng.choice(self.colores)
        self.turno = self.colores.index(empieza)   # indice en self.colores
        self.fase = TIRAR
        self.dados = None                    # ultimo lanzamiento [d1, d2]
        self.pendientes = []                 # valores que faltan por usar
        self.dobles_seguidos = 0
        self.debe_romper_bloqueo = False
        self.ganador = None

    @property
    def color_en_turno(self):
        return self.colores[self.turno]

    # ------------------------------------------------ consultas del tablero
    def _ocupantes(self, casilla):
        """Fichas (color, indice) que estan en una casilla del recorrido comun."""
        return [(c, i) for c in self.colores for i, a in enumerate(self.fichas[c])
                if casilla_global(c, a) == casilla]

    def _es_bloqueo(self, casilla):
        colores = [c for c, _ in self._ocupantes(casilla)]
        return any(colores.count(c) >= 2 for c in set(colores))

    def bloqueos_de(self, color):
        """Casillas donde `color` tiene un bloqueo."""
        casillas = [casilla_global(color, a) for a in self.fichas[color]]
        return {k for k in casillas if k is not None and casillas.count(k) >= 2}

    def _destino(self, color, ficha, valor):
        """Avance al que llegaria la ficha con `valor`, o None si no puede moverse."""
        a = self.fichas[color][ficha]
        if a == META:
            return None
        if a == EN_CASA:                     # regla 1: salir con un 6
            if valor != VALOR_PARA_SALIR or self._es_bloqueo(SALIDAS[color]):
                return None
            return 0
        nuevo = a + valor
        if nuevo > META:                     # regla 7: numero exacto
            return None
        # regla 5: no se puede pasar ni caer en un bloqueo del recorrido comun
        for paso in range(a + 1, min(nuevo, ULTIMA_COMUN) + 1):
            if self._es_bloqueo(casilla_global(color, paso)):
                return None
        return nuevo

    def movimientos_validos(self):
        """Lista de {"ficha", "valor"} que el jugador en turno puede hacer ahora."""
        if self.fase != MOVER:
            return []
        color = self.color_en_turno
        movs = [{"ficha": i, "valor": v}
                for v in sorted(set(self.pendientes))
                for i in range(4)
                if self._destino(color, i, v) is not None]
        if self.debe_romper_bloqueo:         # regla 6
            bloqueos = self.bloqueos_de(color)
            rompen = [m for m in movs
                      if casilla_global(color, self.fichas[color][m["ficha"]]) in bloqueos]
            if rompen:
                return rompen
        return movs

    # ------------------------------------------------------------ acciones
    def tirar(self, dados=None):
        """Lanza los dos dados. `dados` permite fijar el resultado en las pruebas."""
        if self.fase != TIRAR:
            raise ErrorJugada("No es momento de tirar los dados")
        color = self.color_en_turno
        d1, d2 = dados if dados else (self.rng.randint(1, 6), self.rng.randint(1, 6))
        self.dados = [d1, d2]
        dobles = d1 == d2
        resultado = {"color": color, "dados": [d1, d2], "dobles": dobles,
                     "tercer_doble": False, "castigo": None}

        if dobles:
            self.dobles_seguidos += 1
            if self.dobles_seguidos >= MAX_DOBLES:      # regla 3: tercer doble
                ficha = self._ficha_mas_avanzada(color)
                if ficha is not None:
                    self.fichas[color][ficha] = EN_CASA
                resultado["tercer_doble"] = True
                resultado["castigo"] = ficha
                self._pasar_turno()
                return resultado
        else:
            self.dobles_seguidos = 0

        self.pendientes = [d1, d2]
        self.debe_romper_bloqueo = dobles and bool(self.bloqueos_de(color))
        self.fase = MOVER
        self._cerrar_si_no_hay_movimientos()
        return resultado

    def mover(self, ficha, valor):
        """Mueve una ficha del jugador en turno usando uno de los valores pendientes."""
        if self.fase != MOVER:
            raise ErrorJugada("No es momento de mover")
        if {"ficha": ficha, "valor": valor} not in self.movimientos_validos():
            raise ErrorJugada("Movimiento no permitido")

        color = self.color_en_turno
        desde = self.fichas[color][ficha]
        if casilla_global(color, desde) in self.bloqueos_de(color):
            self.debe_romper_bloqueo = False            # el bloqueo se rompio
        hasta = self._destino(color, ficha, valor)
        self.fichas[color][ficha] = hasta
        self.pendientes.remove(valor)
        evento = {"color": color, "ficha": ficha, "valor": valor,
                  "desde": desde, "hasta": hasta, "comidas": [], "premio": 0}

        # regla 4: comer fichas rivales (no en casillas seguras)
        casilla = casilla_global(color, hasta)
        if casilla is not None and casilla not in CASILLAS_SEGURAS:
            for otro, i in self._ocupantes(casilla):
                if otro != color:
                    self.fichas[otro][i] = EN_CASA
                    evento["comidas"].append({"color": otro, "ficha": i})
            if evento["comidas"]:
                self.pendientes.append(PREMIO_COMER)
                evento["premio"] += PREMIO_COMER

        if hasta == META:                               # regla 8
            if all(a == META for a in self.fichas[color]):
                self.ganador = color
                self.fase = FIN
                self.pendientes = []
                return evento
            self.pendientes.append(PREMIO_META)
            evento["premio"] += PREMIO_META

        self._cerrar_si_no_hay_movimientos()
        return evento

    def quitar_jugador(self, color):
        """Saca de la partida a un jugador que se desconecto (Etapa 7)."""
        if color not in self.colores or self.fase == FIN:
            return
        era_su_turno = self.color_en_turno == color
        indice = self.colores.index(color)
        self.colores.remove(color)
        del self.fichas[color]
        if len(self.colores) == 1:                      # gana el ultimo que queda
            self.ganador = self.colores[0]
            self.fase = FIN
            return
        if indice < self.turno:
            self.turno -= 1
        self.turno %= len(self.colores)
        if era_su_turno:
            self._empezar_turno()

    # ------------------------------------------------------------ internos
    def _ficha_mas_avanzada(self, color):
        en_juego = [(a, i) for i, a in enumerate(self.fichas[color]) if 0 <= a < META]
        return max(en_juego)[1] if en_juego else None

    def _cerrar_si_no_hay_movimientos(self):
        if self.fase == MOVER and not self.movimientos_validos():
            self.pendientes = []
            if self.dados[0] == self.dados[1]:
                self.fase = TIRAR                       # regla 3: repite
                self.debe_romper_bloqueo = False
            else:
                self._pasar_turno()

    def _pasar_turno(self):
        self.turno = (self.turno + 1) % len(self.colores)
        self._empezar_turno()

    def _empezar_turno(self):
        self.fase = TIRAR
        self.pendientes = []
        self.dobles_seguidos = 0
        self.debe_romper_bloqueo = False

    def estado(self):
        """Todo lo que el cliente necesita para dibujar la partida (mensaje ESTADO)."""
        return {
            "fichas": self.fichas,
            "orden": self.colores,
            "turno": self.color_en_turno if self.fase != FIN else None,
            "fase": self.fase,
            "dados": self.dados,
            "pendientes": self.pendientes,
            "movibles": self.movimientos_validos(),
            "bloqueos": {c: sorted(self.bloqueos_de(c)) for c in self.colores},
            "ganador": self.ganador,
        }
