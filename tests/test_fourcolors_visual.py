import os
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fourcolors_visual import (  # noqa: E402
    EJEMPLO, colorear_backtracking, colorear_voraz, ejecutar, es_valida, guardar_entrada,
    parse_colores, parse_entrada, serializar_entrada,
)

COLORES = ["Rojo", "Azul", "Verde", "Amarillo"]


class ParseTest(unittest.TestCase):
    def test_formato_original(self):
        grafo = parse_entrada("1 2 3 4 | \n2 1 |\n3 1 | \n4 1 | ")
        self.assertEqual(grafo, {1: [2, 3, 4], 2: [1], 3: [1], 4: [1]})

    def test_numeros_de_varios_digitos_y_simetria(self):
        grafo = parse_entrada("10 12 |\n")
        self.assertEqual(grafo, {10: [12], 12: [10]})

    def test_registros_en_misma_linea_y_multilinea(self):
        grafo = parse_entrada("1 2 | 2 1 3 |\n3\n2 |")
        self.assertEqual(grafo, {1: [2], 2: [1, 3], 3: [2]})

    def test_colores(self):
        self.assertEqual(parse_colores("Rojo\nAzul\nVerde \nAmarillo"), COLORES)

    def test_ida_y_vuelta(self):
        grafo = parse_entrada(serializar_entrada(EJEMPLO))
        self.assertEqual({n: sorted(v) for n, v in grafo.items()}, {n: sorted(v) for n, v in EJEMPLO.items()})


class GuardarTest(unittest.TestCase):
    def test_sigue_enlace_conserva_permisos_y_no_toca_tmp(self):
        with tempfile.TemporaryDirectory() as d:
            real, enlace, ajeno = (os.path.join(d, n) for n in ("real.in", "enlace.in", "real.in.tmp"))
            with open(real, "w") as f:
                f.write("viejo")
            os.chmod(real, 0o600)
            with open(ajeno, "w") as f:
                f.write("ajeno")
            os.symlink(real, enlace)
            guardar_entrada(enlace, "nuevo")
            self.assertTrue(os.path.islink(enlace))
            with open(real) as f:
                self.assertEqual(f.read(), "nuevo")
            self.assertEqual(stat.S_IMODE(os.stat(real).st_mode), 0o600)
            with open(ajeno) as f:
                self.assertEqual(f.read(), "ajeno")
            self.assertEqual(sorted(os.listdir(d)), ["enlace.in", "real.in", "real.in.tmp"])


class AlgoritmosTest(unittest.TestCase):
    def test_voraz_igual_que_cpp(self):
        grafo = parse_entrada("1 2 3 4 |\n2 1 |\n3 1 |\n4 1 |")
        asignacion, exito = ejecutar(colorear_voraz, grafo, COLORES)
        self.assertTrue(exito)
        self.assertEqual(asignacion, {1: "Rojo", 2: "Azul", 3: "Azul", 4: "Azul"})

    def test_ejemplo_valido(self):
        for algoritmo in (colorear_voraz, colorear_backtracking):
            asignacion, exito = ejecutar(algoritmo, EJEMPLO, COLORES)
            if exito:
                self.assertTrue(es_valida(EJEMPLO, asignacion))

    def test_backtracking_resuelve_donde_voraz_falla(self):
        # Corona de 8 nodos con 2 colores: el voraz falla, el backtracking no.
        grafo = parse_entrada("1 4 6 8 |\n3 2 6 8 |\n5 2 4 8 |\n7 2 4 6 |")
        colores = ["Rojo", "Azul"]
        _, exito_voraz = ejecutar(colorear_voraz, grafo, colores)
        asignacion, exito = ejecutar(colorear_backtracking, grafo, colores)
        self.assertFalse(exito_voraz)
        self.assertTrue(exito)
        self.assertTrue(es_valida(grafo, asignacion))

    def test_backtracking_camino_largo_sin_recursion(self):
        grafo = {i: [j for j in (i - 1, i + 1) if 1 <= j <= 3000] for i in range(1, 3001)}
        asignacion, exito = ejecutar(colorear_backtracking, grafo, ["Rojo", "Azul"])
        self.assertTrue(exito)
        self.assertTrue(es_valida(grafo, asignacion))

    def test_k5_no_se_puede_con_4(self):
        grafo = {i: [j for j in range(1, 6) if j != i] for i in range(1, 6)}
        self.assertFalse(ejecutar(colorear_backtracking, grafo, COLORES)[1])
        self.assertFalse(ejecutar(colorear_voraz, grafo, COLORES)[1])


if __name__ == "__main__":
    unittest.main()
