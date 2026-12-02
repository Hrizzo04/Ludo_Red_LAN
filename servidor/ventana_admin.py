"""Ventana de administrador del servidor (Etapa 5).

Izquierda: registro de usuarios (agregar / borrar).
Derecha: jugadores conectados, iniciar / detener partida y registro de eventos.
"""
from datetime import datetime

from PySide6.QtWidgets import (QAbstractItemView, QFormLayout, QGroupBox, QHBoxLayout,
                               QHeaderView, QLineEdit, QListWidget, QMainWindow,
                               QMessageBox, QPushButton, QTableWidget, QTableWidgetItem,
                               QTextEdit, QVBoxLayout, QWidget)

from comun.config import MAX_JUGADORES, MIN_JUGADORES, PUERTO


class VentanaAdmin(QMainWindow):
    def __init__(self, bd, servidor):
        super().__init__()
        self.bd = bd
        self.servidor = servidor
        self.setWindowTitle(f"Ludo en Red - Servidor (puerto {PUERTO})")
        self.resize(1000, 600)

        central = QWidget()
        self.setCentralWidget(central)
        fila = QHBoxLayout(central)
        fila.addWidget(self._panel_usuarios(), 1)
        fila.addWidget(self._panel_partida(), 1)

        # Las senales del servidor llegan aqui en el hilo de la interfaz
        servidor.log.connect(self.registrar)
        servidor.conectados_cambiaron.connect(self.actualizar_conectados)
        servidor.partida_cambio.connect(self.al_cambiar_partida)

        self._conectados = []
        self.cargar_usuarios()

    # ---------------------------------------------------------- usuarios
    def _panel_usuarios(self):
        caja = QGroupBox("Usuarios registrados")
        v = QVBoxLayout(caja)

        self.tabla = QTableWidget(0, 3)
        self.tabla.setHorizontalHeaderLabels(["Nombre", "Apellido", "Username (Login)"])
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        v.addWidget(self.tabla)

        form = QFormLayout()
        self.txt_nombre = QLineEdit()
        self.txt_apellido = QLineEdit()
        self.txt_login = QLineEdit()
        self.txt_clave = QLineEdit()
        self.txt_clave.setEchoMode(QLineEdit.Password)
        form.addRow("Nombre:", self.txt_nombre)
        form.addRow("Apellido:", self.txt_apellido)
        form.addRow("Username (Login):", self.txt_login)
        form.addRow("Clave:", self.txt_clave)
        v.addLayout(form)

        botones = QHBoxLayout()
        btn_agregar = QPushButton("Agregar usuario")
        btn_borrar = QPushButton("Borrar seleccionado")
        btn_agregar.clicked.connect(self.agregar_usuario)
        btn_borrar.clicked.connect(self.borrar_usuario)
        botones.addWidget(btn_agregar)
        botones.addWidget(btn_borrar)
        v.addLayout(botones)
        return caja

    def cargar_usuarios(self):
        usuarios = self.bd.listar_usuarios()
        self.tabla.setRowCount(len(usuarios))
        for i, fila in enumerate(usuarios):
            for j, valor in enumerate(fila):
                self.tabla.setItem(i, j, QTableWidgetItem(valor))

    def agregar_usuario(self):
        campos = [self.txt_nombre.text().strip(), self.txt_apellido.text().strip(),
                  self.txt_login.text().strip(), self.txt_clave.text()]
        if not all(campos):
            QMessageBox.warning(self, "Faltan datos", "Complete los cuatro campos.")
            return
        if not self.bd.agregar_usuario(*campos):
            QMessageBox.warning(self, "Username (Login) repetido", f"Ya existe el username (login) '{campos[2]}'.")
            return
        for txt in (self.txt_nombre, self.txt_apellido, self.txt_login, self.txt_clave):
            txt.clear()
        self.registrar(f"Usuario '{campos[2]}' registrado")
        self.cargar_usuarios()

    def borrar_usuario(self):
        fila = self.tabla.currentRow()
        if fila < 0:
            return
        login = self.tabla.item(fila, 2).text()
        resp = QMessageBox.question(self, "Borrar usuario", f"Borrar al usuario '{login}'?")
        if resp == QMessageBox.Yes and self.bd.borrar_usuario(login):
            self.registrar(f"Usuario '{login}' borrado")
            self.cargar_usuarios()

    # ----------------------------------------------------------- partida
    def _panel_partida(self):
        caja = QGroupBox("Partida")
        v = QVBoxLayout(caja)

        self.lista_conectados = QListWidget()
        v.addWidget(self.lista_conectados)

        botones = QHBoxLayout()
        self.btn_iniciar = QPushButton("Iniciar partida")
        self.btn_detener = QPushButton("Detener partida")
        self.btn_iniciar.setEnabled(False)
        self.btn_detener.setEnabled(False)
        self.btn_iniciar.clicked.connect(self.iniciar_partida)
        self.btn_detener.clicked.connect(self.detener_partida)
        botones.addWidget(self.btn_iniciar)
        botones.addWidget(self.btn_detener)
        v.addLayout(botones)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        v.addWidget(self.txt_log, 1)
        return caja

    def actualizar_conectados(self, conectados):
        self._conectados = conectados
        self.lista_conectados.clear()
        for login, color, ip in conectados:
            self.lista_conectados.addItem(f"{login}  -  {color}  -  {ip}")
        n = len(conectados)
        en_curso = self.servidor.partida_en_curso
        self.btn_iniciar.setEnabled(not en_curso and MIN_JUGADORES <= n <= MAX_JUGADORES)

    def iniciar_partida(self):
        self.servidor.iniciar_partida()

    def detener_partida(self):
        self.servidor.detener_partida()

    def al_cambiar_partida(self, en_curso):
        self.btn_detener.setEnabled(en_curso)
        self.actualizar_conectados(self._conectados)   # recalcula el boton Iniciar

    def registrar(self, texto):
        hora = datetime.now().strftime("%H:%M:%S")
        self.txt_log.append(f"[{hora}] {texto}")

    def closeEvent(self, evento):
        self.servidor.cerrar()
        super().closeEvent(evento)
