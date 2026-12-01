"""Registro de usuarios en SQLite (Nombre, Apellido, Login, Clave).

SQLite guarda todo en un solo archivo (usuarios.db) junto al servidor:
no hay que instalar ningun motor de base de datos en el laboratorio.
Las claves se guardan como hash SHA-256 con sal, nunca en texto plano.
"""
import hashlib
import os
import sqlite3
import sys
from contextlib import closing


def ruta_por_defecto():
    """usuarios.db al lado del .exe (PyInstaller) o de este archivo."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "usuarios.db")


def _hash_clave(clave: str, sal: bytes) -> str:
    return hashlib.sha256(sal + clave.encode("utf-8")).hexdigest()


class BaseDatos:
    def __init__(self, ruta=None):
        self.ruta = ruta or ruta_por_defecto()
        self._crear_tablas()

    def _conectar(self):
        # Una conexion por operacion: seguro de usar desde varios hilos
        return closing(sqlite3.connect(self.ruta))

    def _crear_tablas(self):
        with self._conectar() as con, con:
            con.execute("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    login    TEXT PRIMARY KEY,
                    nombre   TEXT NOT NULL,
                    apellido TEXT NOT NULL,
                    sal      BLOB NOT NULL,
                    clave    TEXT NOT NULL
                )""")

    def agregar_usuario(self, nombre, apellido, login, clave) -> bool:
        """Devuelve False si el login ya existe."""
        sal = os.urandom(16)
        try:
            with self._conectar() as con, con:
                con.execute(
                    "INSERT INTO usuarios (login, nombre, apellido, sal, clave) VALUES (?, ?, ?, ?, ?)",
                    (login, nombre, apellido, sal, _hash_clave(clave, sal)))
            return True
        except sqlite3.IntegrityError:
            return False

    def borrar_usuario(self, login) -> bool:
        with self._conectar() as con, con:
            cur = con.execute("DELETE FROM usuarios WHERE login = ?", (login,))
            return cur.rowcount > 0

    def listar_usuarios(self):
        """Lista de tuplas (nombre, apellido, login)."""
        with self._conectar() as con:
            return con.execute(
                "SELECT nombre, apellido, login FROM usuarios ORDER BY login").fetchall()

    def validar(self, login, clave) -> bool:
        with self._conectar() as con:
            fila = con.execute(
                "SELECT sal, clave FROM usuarios WHERE login = ?", (login,)).fetchone()
        return fila is not None and _hash_clave(clave, fila[0]) == fila[1]
