"""Pruebas del protocolo. Ejecutar desde la carpeta ludo:  python -m unittest"""
import socket
import unittest

from comun import protocolo as p


class TestProtocolo(unittest.TestCase):
    def setUp(self):
        self.a, self.b = socket.socketpair()
        self.lector = p.LectorMensajes(self.b)

    def tearDown(self):
        self.a.close()
        self.b.close()

    def test_mensaje_simple(self):
        p.enviar(self.a, p.LOGIN, login="ana", clave="123")
        self.assertEqual(self.lector.recibir(), {"tipo": "LOGIN", "login": "ana", "clave": "123"})

    def test_dos_mensajes_en_un_solo_envio(self):
        self.a.sendall(p.codificar(p.TIRAR_DADO) + p.codificar(p.MOVER, ficha=2))
        self.assertEqual(self.lector.recibir()["tipo"], p.TIRAR_DADO)
        self.assertEqual(self.lector.recibir(), {"tipo": "MOVER", "ficha": 2})

    def test_mensaje_partido_en_varios_envios(self):
        datos = p.codificar(p.LOGIN, login="ñandú", clave="x")
        self.a.sendall(datos[:5])
        self.a.sendall(datos[5:])
        self.assertEqual(self.lector.recibir()["login"], "ñandú")

    def test_linea_invalida_se_ignora(self):
        self.a.sendall(b"esto no es json\n" + p.codificar(p.SALIR))
        self.assertEqual(self.lector.recibir()["tipo"], p.SALIR)

    def test_conexion_cerrada(self):
        self.a.close()
        self.assertIsNone(self.lector.recibir())


if __name__ == "__main__":
    unittest.main()
