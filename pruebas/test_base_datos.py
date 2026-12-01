import os
import tempfile
import unittest

from servidor.base_datos import BaseDatos


class TestBaseDatos(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.bd = BaseDatos(os.path.join(self.dir.name, "prueba.db"))

    def tearDown(self):
        self.dir.cleanup()

    def test_agregar_y_validar(self):
        self.assertTrue(self.bd.agregar_usuario("Ana", "Perez", "ana", "1234"))
        self.assertTrue(self.bd.validar("ana", "1234"))
        self.assertFalse(self.bd.validar("ana", "otra"))
        self.assertFalse(self.bd.validar("nadie", "1234"))

    def test_login_repetido(self):
        self.bd.agregar_usuario("Ana", "Perez", "ana", "1234")
        self.assertFalse(self.bd.agregar_usuario("Otra", "Ana", "ana", "x"))

    def test_borrar(self):
        self.bd.agregar_usuario("Ana", "Perez", "ana", "1234")
        self.assertTrue(self.bd.borrar_usuario("ana"))
        self.assertEqual(self.bd.listar_usuarios(), [])


if __name__ == "__main__":
    unittest.main()
