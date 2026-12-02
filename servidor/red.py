"""Servidor TCP: acepta clientes y procesa sus mensajes.

- Un hilo acepta conexiones nuevas (accept).
- Cada cliente conectado tiene su propio hilo que lee sus mensajes.
- Los datos compartidos (sesiones, partida) se protegen con self.lock.
- La ventana se entera de lo que pasa por SENALES de Qt, que son seguras
  entre hilos (la interfaz solo se toca desde el hilo principal).
"""
import copy
import socket
import threading
from dataclasses import dataclass, field

from PySide6.QtCore import QObject, Signal

from comun import protocolo as p
from comun.config import AVATARES, COLORES, MAX_JUGADORES, MIN_JUGADORES, PUERTO
from comun.reglas import FIN, ErrorJugada, Partida


@dataclass
class Sesion:
    login: str
    color: str
    conn: socket.socket
    ip: str
    avatar: int = 0                      # indice en comun.config.AVATARES
    lock_envio: threading.Lock = field(default_factory=threading.Lock)

    def enviar(self, tipo, **datos):
        # Evita que dos hilos escriban en el mismo socket a la vez
        with self.lock_envio:
            p.enviar(self.conn, tipo, **datos)


class ServidorTCP(QObject):
    log = Signal(str)                    # texto para el registro de eventos
    conectados_cambiaron = Signal(list)  # [(login, color, ip), ...]
    partida_cambio = Signal(bool)        # True = hay partida en curso

    def __init__(self, bd, puerto=PUERTO):
        super().__init__()
        self.bd = bd
        self.puerto = puerto
        self.sesiones = {}               # login -> Sesion
        self.lock = threading.Lock()
        self.partida_en_curso = False
        self.partida = None              # comun.reglas.Partida mientras se juega
        self.nombres = {}                # color -> login de la partida actual
        self.avatares = {}               # color -> avatar de la partida actual
        self.lock_partida = threading.Lock()
        self._sock = None

    # ------------------------------------------------------------ arranque
    def iniciar(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("0.0.0.0", self.puerto))   # todas las interfaces
        self._sock.listen()
        threading.Thread(target=self._aceptar, daemon=True).start()
        self.log.emit(f"Servidor escuchando en el puerto TCP {self.puerto}")

    def cerrar(self):
        if self._sock:
            self._sock.close()

    def _aceptar(self):
        while True:
            try:
                conn, (ip, _puerto) = self._sock.accept()
            except OSError:              # socket cerrado al salir
                break
            self.log.emit(f"Conexión entrante desde {ip}")
            threading.Thread(target=self._atender, args=(conn, ip), daemon=True).start()

    # ------------------------------------------------- un hilo por cliente
    def _atender(self, conn, ip):
        lector = p.LectorMensajes(conn)
        login = None
        try:
            while True:
                msg = lector.recibir()
                if msg is None:
                    break                # el cliente cerro la conexion
                if msg["tipo"] == p.SALIR:
                    break
                if login is None:
                    if msg["tipo"] == p.LOGIN:
                        login = self._procesar_login(conn, ip, msg)
                    else:
                        p.enviar(conn, p.ERROR, motivo="Primero debe iniciar sesión")
                else:
                    self._procesar_mensaje(login, msg)
        except OSError:
            pass                         # conexion perdida
        finally:
            conn.close()
            if login:
                with self.lock:
                    sesion = self.sesiones.pop(login, None)
                self.log.emit(f"{login} se desconectó")
                self._difundir_lobby()
                if sesion:
                    self._sacar_de_la_partida(login, sesion.color)

    def _procesar_login(self, conn, ip, msg):
        """Valida al usuario. Devuelve su login si entra, o None."""
        login = str(msg.get("login", "")).strip()
        clave = str(msg.get("clave", ""))
        avatar = msg.get("avatar", 0)
        if not isinstance(avatar, int) or not 0 <= avatar < len(AVATARES):
            avatar = 0                   # valor invalido: avatar por defecto
        with self.lock:
            # Avatares que ya tienen los jugadores conectados: avatar -> login
            ocupados = {s.avatar: s.login for s in self.sesiones.values()}
            if self.partida_en_curso:
                motivo = "La partida ya comenzó"
            elif login in self.sesiones:
                motivo = "Ese usuario ya está conectado"
            elif len(self.sesiones) >= MAX_JUGADORES:
                motivo = f"La sala está llena ({MAX_JUGADORES} jugadores)"
            elif not self.bd.validar(login, clave):
                motivo = "Login o clave incorrectos"
            elif avatar in ocupados:
                motivo = (f"El avatar {AVATARES[avatar]} ya lo eligió {ocupados[avatar]}. "
                          "Elige otro.")
            else:
                usados = {s.color for s in self.sesiones.values()}
                color = next(c for c in COLORES if c not in usados)
                sesion = Sesion(login, color, conn, ip, avatar)
                self.sesiones[login] = sesion
                motivo = None

        if motivo:
            # Se envian los avatares ocupados para que el cliente los deshabilite
            p.enviar(conn, p.LOGIN_FAIL, motivo=motivo, ocupados=sorted(ocupados))
            self.log.emit(f"Login rechazado ({ip}, '{login}'): {motivo}")
            return None

        sesion.enviar(p.LOGIN_OK, login=login, color=color, avatar=avatar)
        self.log.emit(f"{login} inició sesión desde {ip} con el color {color}")
        self._difundir_lobby()
        return login

    def _procesar_mensaje(self, login, msg):
        """Atiende TIRAR_DADO y MOVER. El motor de reglas decide si son validos."""
        tipo = msg["tipo"]
        with self.lock:
            sesion = self.sesiones.get(login)
        if sesion is None:
            return
        if tipo not in (p.TIRAR_DADO, p.MOVER):
            sesion.enviar(p.ERROR, motivo=f"Mensaje desconocido: {tipo}")
            return

        ganador = None
        with self.lock_partida:
            partida = self.partida
            if partida is None:
                error = "No hay una partida en curso"
            elif partida.fase == FIN or partida.color_en_turno != sesion.color:
                error = "No es tu turno"
            else:
                try:
                    if tipo == p.TIRAR_DADO:
                        texto = self._texto_tirada(login, partida.tirar(), partida)
                    else:
                        evento = partida.mover(int(msg.get("ficha")), int(msg.get("valor")))
                        texto = self._texto_movimiento(login, evento)
                    error = None
                    if partida.fase == FIN:
                        ganador = partida.ganador
                except (ErrorJugada, TypeError, ValueError) as e:
                    error = str(e) or "Jugada no valida"

        if error:
            sesion.enviar(p.MOVIMIENTO_INVALIDO, motivo=error)
            return
        self._difundir_estado(texto)
        if ganador:
            self._terminar_partida(ganador)

    # ------------------------------------------------- textos para el log
    def _texto_tirada(self, login, r, partida):
        d1, d2 = r["dados"]
        texto = f"{login} sacó {d1} y {d2}"
        if r["tercer_doble"]:
            if r["castigo"] is None:
                return texto + ": tercer doble, pierde el turno"
            return texto + f": tercer doble, su ficha {r['castigo'] + 1} vuelve a casa y pierde el turno"
        if r["dobles"]:
            texto += " (doble: vuelve a tirar)"
        if partida.fase != "MOVER":
            texto += " y no puede mover"
        return texto

    def _texto_movimiento(self, login, ev):
        n = ev["ficha"] + 1
        if ev["desde"] == -1:
            texto = f"{login} saca su ficha {n}"
        else:
            casillas = "casilla" if ev["valor"] == 1 else "casillas"
            texto = f"{login} mueve su ficha {n} {ev['valor']} {casillas}"
        for comida in ev["comidas"]:
            texto += f" y se come a {self.nombres.get(comida['color'], comida['color'])}"
        if ev["hasta"] == 56:
            texto += " y llega a la meta"
        if ev["premio"]:
            texto += f" (premio: {ev['premio']} pasos)"
        return texto

    # ---------------------------------------------------------- difusion
    def difundir(self, tipo, **datos):
        """Envia el mismo mensaje a todos los clientes conectados."""
        with self.lock:
            sesiones = list(self.sesiones.values())
        for s in sesiones:
            try:
                s.enviar(tipo, **datos)
            except OSError:
                pass                     # su hilo detectara la desconexion

    def jugadores(self):
        with self.lock:
            return [{"login": s.login, "color": s.color, "avatar": s.avatar}
                    for s in self.sesiones.values()]

    def _difundir_lobby(self):
        jugadores = self.jugadores()
        self.difundir(p.LOBBY, jugadores=jugadores)
        with self.lock:
            lista = [(s.login, s.color, s.ip) for s in self.sesiones.values()]
        self.conectados_cambiaron.emit(lista)

    def _difundir_estado(self, texto):
        """Envia a todos el estado completo de la partida y un texto de lo que paso."""
        with self.lock_partida:
            if self.partida is None:
                return
            estado = copy.deepcopy(self.partida.estado())   # copia: se envia fuera del lock
            nombres = dict(self.nombres)
            avatares = dict(self.avatares)
        self.difundir(p.ESTADO, **estado, jugadores=nombres, avatares=avatares, mensaje=texto)
        self.log.emit(texto)

    def _sacar_de_la_partida(self, login, color):
        with self.lock_partida:
            if self.partida is None or color not in self.partida.colores:
                return
            self.partida.quitar_jugador(color)
            ganador = self.partida.ganador
        self._difundir_estado(f"{login} abandonó la partida")
        if ganador:
            self._terminar_partida(ganador)

    def _terminar_partida(self, ganador):
        login = self.nombres.get(ganador, ganador)
        with self.lock_partida:
            self.partida = None
            self.partida_en_curso = False
        self.difundir(p.FIN_PARTIDA, ganador=ganador, login=login)
        self.log.emit(f"Fin de la partida: gana {login} ({ganador})")
        self.partida_cambio.emit(False)
        self._difundir_lobby()

    # ------------------------------------------- acciones del administrador
    def iniciar_partida(self):
        with self.lock:
            sesiones = list(self.sesiones.values())
        n = len(sesiones)
        if not MIN_JUGADORES <= n <= MAX_JUGADORES:
            self.log.emit(f"No se puede iniciar: hay {n} jugador(es)")
            return False
        with self.lock_partida:
            # El motor sortea quien empieza (regla 0)
            self.partida = Partida([s.color for s in sesiones])
            self.nombres = {s.color: s.login for s in sesiones}
            self.avatares = {s.color: s.avatar for s in sesiones}
            self.partida_en_curso = True
            primero = self.partida.color_en_turno
        self.difundir(p.INICIO_PARTIDA, jugadores=self.jugadores())
        self.log.emit(f"Partida iniciada con {n} jugadores")
        self.partida_cambio.emit(True)
        self._difundir_estado(f"Sorteo: empieza {self.nombres[primero]} ({primero})")
        return True

    def detener_partida(self):
        with self.lock_partida:
            self.partida = None
            self.partida_en_curso = False
        self.difundir(p.PARTIDA_DETENIDA)
        self.log.emit("Partida detenida por el administrador")
        self.partida_cambio.emit(False)
        self._difundir_lobby()
