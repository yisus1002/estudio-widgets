"""Pruebas de las formas a medida (esquinas cortadas, sierra, hexágonos…) y del dibujo de caminos."""
import math
import unittest

from estudio import contornos as c
from estudio import piezas, plantillas
from estudio.lienzo import Documento, puntos_de_camino
from tests.test_lienzo import medir
from tests.test_piezas import documento, problemas


def caja(pts):
    xs, ys = pts[0::2], pts[1::2]
    return min(xs), min(ys), max(xs), max(ys)


class Formas(unittest.TestCase):
    def test_galeria_dentro_de_su_caja_y_se_relee(self):
        for nombre in c.GALERIA:
            f = c.de_galeria(nombre, 200, 120, 0.5, 0.5)
            x0, y0, x1, y1 = caja(c.puntos(f))
            self.assertGreaterEqual(x0, 0.5 - 1e-6, nombre)
            self.assertGreaterEqual(y0, 0.5 - 1e-6, nombre)
            self.assertLessEqual(x1, 200.5 + 1e-6, nombre)
            self.assertLessEqual(y1, 120.5 + 1e-6, nombre)
            self.assertEqual(c.Forma.leer(f.texto()), f, nombre)
            self.assertTrue(f.camino().endswith("ClosePath 1"))

    def test_esquina_redonda_hacia_afuera_y_hacia_dentro(self):
        def medio_de_esquina(estilo):
            f = c.Forma("caja", 100, 100, [("recta", 0), (estilo, 20), ("recta", 0), ("recta", 0)],
                        [("liso", 0)] * 4)
            pasos = f.segmentos()
            i = next(k for k, p in enumerate(pasos) if p[0] == "arco")
            antes = puntos_de_camino(pasos[:i])
            arco = puntos_de_camino(pasos[:i + 1])[len(antes):]
            mitad = len(arco) // 2 // 2 * 2
            return arco[mitad], arco[mitad + 1]
        x, y = medio_de_esquina("redonda")        # centro del círculo en (80, 20): queda cerca de la esquina
        self.assertGreater(x, 90)
        self.assertLess(y, 10)
        x, y = medio_de_esquina("dentro")         # centro en (100, 0): se mete hacia el interior
        self.assertLess(x, 90)
        self.assertGreater(y, 10)

    def test_esquina_cortada_es_una_diagonal(self):
        f = c.de_galeria("Esquinas cortadas", 100, 60)
        self.assertIn("LineTo 100,14", f.camino())
        self.assertNotIn("ArcTo", f.camino())

    def test_dientes_de_sierra(self):
        f = c.Forma("caja", 160, 80, [("recta", 0)] * 4, [("liso", 0), ("liso", 0), ("sierra", 8), ("liso", 0)])
        pasos = f.segmentos()
        picos = [p for p in pasos if p[0] == "linea" and abs(p[2] - (80 - 8)) < 1e-6]
        self.assertEqual(len(picos), 10)               # 160 / (2 × 8)

    def test_texto_mal_escrito(self):
        self.assertIsNone(c.Forma.leer("nube w=1"))
        self.assertIsNone(c.Forma.leer("caja w=abc"))
        f = c.Forma.leer("caja w=50 h=40 esquinas=rara:3")
        self.assertEqual(f.esquinas[0], ("recta", 3.0))


class EnElDocumento(unittest.TestCase):
    def test_convertir_el_fondo_de_tarjeta(self):
        doc = documento()                         # Fondo = Rectangle 0.5,0.5,260,140,#RadioEsquinas# | Extend …
        inicial = doc.contorno_para("Fondo")
        self.assertEqual((inicial.w, inicial.h, inicial.x, inicial.y), (260, 140, 0.5, 0.5))
        self.assertEqual(inicial.esquinas[0], ("redonda", 16))
        doc.poner_contorno("Fondo", c.de_galeria("Esquinas cortadas", 260, 140, 0.5, 0.5))
        self.assertEqual(doc.valor_propio("Fondo", "Shape"), "Path Contorno | Extend RellenoTarjeta")
        self.assertTrue(doc.valor_propio("Fondo", "Contorno").startswith("14.5,0.5 | LineTo 246.5,0.5"))
        self.assertEqual(doc.contorno("Fondo").esquinas[0], ("cortada", 14))
        self.assertEqual(problemas(doc), [])
        e = doc.calcular(medir).buscar("Fondo")
        self.assertEqual((round(e.w), round(e.h)), (261, 141))
        # el color sigue viniendo del estilo y se puede cambiar encima
        self.assertEqual(doc.modificador("Fondo", "Fill Color"), "#ColorFondo#")
        # y se puede volver a editar
        f = doc.contorno("Fondo")
        f.lados = [("liso", 0), ("liso", 0), ("sierra", 6), ("liso", 0)]
        doc.poner_contorno("Fondo", f)
        self.assertEqual(doc.valor_propio("Fondo", "Shape"), "Path Contorno | Extend RellenoTarjeta")
        self.assertEqual(sum(1 for s in doc.secciones if s.nombre == "Fondo"), 1)

    def test_piezas_de_galeria(self):
        doc = documento()
        for nombre in c.GALERIA:
            piezas.forma_galeria(doc, 10, 10, nombre)
        self.assertEqual(problemas(doc), [])
        d = doc.calcular(medir)
        for e in d.elementos[2:]:
            self.assertEqual(e.tipo, "shape")
            self.assertLessEqual(e.w, 162)

    def test_camino_escrito_a_mano(self):
        texto = plantillas.en_blanco("X", 100, 50, tarjeta=False) + (
            "\n[Gota]\nMeter=Shape\nShape=Path Gota | Fill Color 255,0,0\n"
            "Gota=0,20 | ArcTo 40,20 | CurveTo 20,60,40,40,0,40 | ClosePath 1\nX=0\nY=0\n")
        doc = Documento(texto, [plantillas.texto_variables_inc(), plantillas.texto_estilos_inc()])
        e = doc.calcular(medir).buscar("Gota")
        # el ArcTo sin radio es medio círculo (llega hasta y = 0) y la curva baja hasta cerca de 50
        pts = [p for p in e.dibujo if p["t"] == "poli"][0]["pts"]
        x0, y0, x1, y1 = caja(pts)
        self.assertAlmostEqual(y0, 0, delta=0.5)
        self.assertGreater(y1, 45)
        self.assertTrue(all(math.isfinite(v) for v in pts))


if __name__ == "__main__":
    unittest.main()
