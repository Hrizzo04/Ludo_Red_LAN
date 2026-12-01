"""Pruebas del motor de reglas, una o mas por cada regla del grupo."""
import unittest

from comun.reglas import (EN_CASA, FIN, META, MOVER, TIRAR, ErrorJugada, Partida,
                          casilla_global)


class TestReglas(unittest.TestCase):
    def setUp(self):
        self.p = Partida(["verde", "rojo"], empieza="rojo")   # orden horario

    def test_orden_de_turnos_horario(self):
        p = Partida(["azul", "verde", "rojo", "amarillo"])
        self.assertEqual(p.colores, ["rojo", "azul", "amarillo", "verde"])

    def test_primer_turno_al_azar(self):
        primeros = {Partida(["rojo", "azul", "verde"]).color_en_turno for _ in range(200)}
        self.assertEqual(primeros, {"rojo", "azul", "verde"})

    def test_despues_del_sorteo_sigue_en_horario(self):
        p = Partida(["rojo", "azul", "verde"], empieza="verde")
        p.tirar((1, 2))                         # todas en casa: pasa el turno
        self.assertEqual(p.color_en_turno, "rojo")

    def test_casillas_globales(self):
        self.assertEqual(casilla_global("azul", 7), 20)
        self.assertEqual(casilla_global("verde", 20), 7)       # da la vuelta
        self.assertIsNone(casilla_global("rojo", 52))           # en el pasillo
        self.assertIsNone(casilla_global("rojo", EN_CASA))

    # Regla 1
    def test_sin_seis_no_sale_y_pasa_el_turno(self):
        self.p.tirar((3, 4))
        self.assertEqual(self.p.color_en_turno, "verde")
        self.assertEqual(self.p.fase, TIRAR)

    def test_seis_saca_y_el_otro_dado_mueve(self):
        self.p.tirar((6, 3))
        self.assertEqual(self.p.movimientos_validos(),
                         [{"ficha": i, "valor": 6} for i in range(4)])
        self.p.mover(0, 6)
        self.assertEqual(self.p.fichas["rojo"][0], 0)
        self.p.mover(0, 3)
        self.assertEqual(self.p.fichas["rojo"][0], 3)
        self.assertEqual(self.p.color_en_turno, "verde")

    # Regla 2
    def test_cada_dado_en_una_ficha_distinta(self):
        self.p.fichas["rojo"][:2] = [10, 20]
        self.p.tirar((2, 5))
        self.p.mover(0, 2)
        self.p.mover(1, 5)
        self.assertEqual(self.p.fichas["rojo"][:2], [12, 25])

    def test_movimiento_invalido_se_rechaza(self):
        self.p.fichas["rojo"][0] = 10
        self.p.tirar((2, 5))
        with self.assertRaises(ErrorJugada):
            self.p.mover(0, 4)                  # no salio un 4
        with self.assertRaises(ErrorJugada):
            self.p.mover(1, 2)                  # esa ficha esta en casa

    # Regla 3
    def test_doble_repite_lanzamiento(self):
        self.p.fichas["rojo"][0] = 10
        self.p.tirar((2, 2))
        self.p.mover(0, 2)
        self.p.mover(0, 2)
        self.assertEqual(self.p.color_en_turno, "rojo")
        self.assertEqual(self.p.fase, TIRAR)

    def test_tercer_doble_regresa_la_ficha_mas_avanzada(self):
        self.p.fichas["rojo"][:3] = [10, 40, 53]   # 53 esta en el pasillo
        for _ in range(2):
            self.p.tirar((1, 1))
            self.p.mover(0, 1)
            self.p.mover(0, 1)
        resultado = self.p.tirar((1, 1))
        self.assertEqual(resultado["castigo"], 2)
        self.assertEqual(self.p.fichas["rojo"][2], EN_CASA)
        self.assertEqual(self.p.color_en_turno, "verde")

    # Regla 4
    def test_comer_manda_a_casa_y_da_5_pasos(self):
        self.p.fichas["verde"][0] = 30              # verde 30 = casilla 17
        self.p.fichas["rojo"][0] = 14
        self.p.tirar((3, 1))
        evento = self.p.mover(0, 3)                 # rojo cae en la casilla 17
        self.assertEqual(self.p.fichas["verde"][0], EN_CASA)
        self.assertEqual(evento["premio"], 5)
        self.assertIn(5, self.p.pendientes)
        self.p.mover(0, 5)
        self.assertEqual(self.p.fichas["rojo"][0], 22)

    def test_en_la_salida_no_se_come(self):
        self.p.fichas["verde"][0] = 13              # verde 13 = casilla 0 (salida roja)
        self.p.tirar((6, 2))
        self.p.mover(0, 6)
        self.assertEqual(self.p.fichas["verde"][0], 13)

    # Reglas 5 y 6
    def test_bloqueo_no_deja_pasar(self):
        self.p.fichas["rojo"][:2] = [20, 20]        # bloqueo rojo en la casilla 20
        self.p.fichas["verde"][0] = 30              # verde 30 = casilla 17
        self.p.turno = 1                            # turno de verde
        self.p.tirar((5, 2))
        self.assertEqual(self.p.movimientos_validos(), [{"ficha": 0, "valor": 2}])

    def test_bloqueo_tambien_frena_al_dueno(self):
        self.p.fichas["rojo"][:3] = [20, 20, 18]
        self.p.tirar((3, 1))
        movs = self.p.movimientos_validos()
        self.assertNotIn({"ficha": 2, "valor": 3}, movs)
        self.assertIn({"ficha": 2, "valor": 1}, movs)

    def test_con_doble_hay_que_romper_el_bloqueo(self):
        self.p.fichas["rojo"][:3] = [20, 20, 5]
        self.p.tirar((3, 3))
        fichas = {m["ficha"] for m in self.p.movimientos_validos()}
        self.assertEqual(fichas, {0, 1})
        self.p.mover(0, 3)
        fichas = {m["ficha"] for m in self.p.movimientos_validos()}
        self.assertEqual(fichas, {0, 1, 2})        # ya se rompio

    # Reglas 7 y 8
    def test_meta_con_numero_exacto(self):
        self.p.fichas["rojo"][0] = 53
        self.p.tirar((5, 4))
        self.assertEqual(self.p.color_en_turno, "verde")   # 5 y 4 se pasan
        self.p.turno = 0
        self.p.tirar((3, 4))
        self.p.mover(0, 3)
        self.assertEqual(self.p.fichas["rojo"][0], META)

    def test_meta_da_3_pasos(self):
        self.p.fichas["rojo"][:2] = [54, 10]
        self.p.tirar((2, 5))
        evento = self.p.mover(0, 2)
        self.assertEqual(evento["premio"], 3)
        self.p.mover(1, 3)
        self.assertEqual(self.p.fichas["rojo"][1], 13)

    def test_premio_que_no_se_puede_usar_se_pierde(self):
        self.p.fichas["rojo"][0] = 54
        self.p.tirar((2, 4))
        self.p.mover(0, 2)                          # las demas siguen en casa
        self.assertEqual(self.p.color_en_turno, "verde")

    def test_gana_con_las_4_fichas_en_meta(self):
        self.p.fichas["rojo"] = [META, META, META, 54]
        self.p.tirar((2, 3))
        self.p.mover(3, 2)
        self.assertEqual(self.p.ganador, "rojo")
        self.assertEqual(self.p.fase, FIN)

    def test_jugador_desconectado(self):
        p = Partida(["rojo", "azul", "verde"], empieza="azul")
        p.quitar_jugador("azul")
        self.assertEqual(p.color_en_turno, "verde")
        p.quitar_jugador("verde")
        self.assertEqual(p.ganador, "rojo")

    def test_estado_es_json(self):
        import json
        self.p.tirar((6, 1))
        json.dumps(self.p.estado())
        self.assertEqual(self.p.estado()["fase"], MOVER)


if __name__ == "__main__":
    unittest.main()
