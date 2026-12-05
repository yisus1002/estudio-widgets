"""Pruebas de los medidores circulares y del dibujo de arcos (Roundline y Shape=Arc)."""
import math
import unittest

from estudio import medidores as md
from estudio import piezas
from estudio.lienzo import Documento
from tests.test_lienzo import medir
from tests.test_piezas import documento, problemas


def caja(pts):
    return min(pts[0::2]), min(pts[1::2]), max(pts[0::2]), max(pts[1::2])


def nuevo(**kw):
    doc = documento()
    base = md.crear(doc, 20, 30, piezas.POR_CLAVE["cpu"], **kw)
    return doc, base


class Dibujo(unittest.TestCase):
    def test_arco_de_shape_va_como_el_reloj(self):
        texto = ("[Rainmeter]\n[A]\nMeter=Shape\nShape=Arc 10,60,110,60,50,50,0,0,0 | StrokeWidth 4\n"
                 "Shape2=Arc 10,90,110,90,50,50,0,1,0 | StrokeWidth 4\n")
        e = Documento(texto).calcular(medir).buscar("A")
        arriba, abajo = (caja(p["pts"]) for p in e.dibujo)
        self.assertAlmostEqual(arriba[1], 10, delta=1)       # sentido 0: de izquierda a derecha por arriba
        self.assertAlmostEqual(abajo[3], 140, delta=1)       # sentido 1: por abajo

    def test_roundline_anillo_y_aguja(self):
        texto = ("[Rainmeter]\n[M]\nMeasure=CPU\n"
                 "[A]\nMeter=Roundline\nMeasureName=M\nW=120\nH=120\nStartAngle=0\nRotationAngle=6.2832\n"
                 "LineStart=40\nLineLength=55\nSolid=1\nLineColor=0,255,0\n"
                 "[B]\nMeter=Roundline\nMeasureName=M\nW=120\nH=120\nLineLength=55\nLineWidth=3\nX=0\nY=0\n")
        d = Documento(texto).calcular(medir)
        anillo = d.buscar("A").dibujo[0]
        self.assertTrue(anillo["cerrado"])
        x0, y0, x1, y1 = caja(anillo["pts"])
        self.assertAlmostEqual(x1, 115, delta=0.5)            # empieza a la derecha (0 rad)…
        self.assertGreater(y1, 100)                           # …y baja (sentido del reloj): 42 % ≈ 151°
        self.assertLess(x0, 20)
        aguja = d.buscar("B").dibujo[0]["pts"]
        self.assertEqual(aguja[:2], [60, 60])                 # sale del centro de la caja


class Crear(unittest.TestCase):
    def test_partes_y_ubicacion(self):
        doc, base = nuevo(etiqueta="CPU")
        self.assertEqual(base, "MedidorCPU")
        self.assertEqual(list(md.partes(doc, base)), ["", "Brillo", "Valor", "Texto", "Etiqueta"])
        self.assertEqual(problemas(doc), [])
        d = doc.calcular(medir)
        pista, texto = d.buscar(base), d.buscar(base + "Texto")
        self.assertEqual((pista.x, pista.y), (20, 30))
        self.assertAlmostEqual(texto.x + texto.w / 2, pista.x + pista.w / 2, delta=0.5)     # centrado
        self.assertEqual(texto.dibujo[0]["texto"], "42 %")
        self.assertEqual(d.buscar(base + "Etiqueta").dibujo[0]["texto"], "CPU")
        for n in ("Brillo", "Valor"):
            self.assertEqual(piezas.medida_de(doc, base + n), "MedidaCPU")
        # la pista (Arc) queda dentro de su caja
        x0, y0, x1, y1 = caja(pista.dibujo[0]["pts"])
        self.assertTrue(pista.x <= x0 and x1 <= pista.x + pista.w and pista.y <= y0 and y1 <= pista.y + pista.h)

    def test_las_partes_eligen_el_medidor(self):
        doc, base = nuevo()
        for parte in md.partes(doc, base).values():
            self.assertEqual(md.base_de(doc, parte), base)
        self.assertIsNone(md.base_de(doc, "Fondo"))
        self.assertIsNone(md.base_de(doc, None))

    def test_se_mueve_todo_junto(self):
        doc, base = nuevo()
        doc.mover(base, 15, -5)
        d = doc.calcular(medir)
        self.assertEqual((d.buscar(base + "Valor").x, d.buscar(base + "Valor").y), (35, 25))
        self.assertAlmostEqual(d.buscar(base + "Texto").x + d.buscar(base + "Texto").w / 2, 35 + md.medidor(
            doc, base).lado / 2, delta=0.5)


class Cambiar(unittest.TestCase):
    def test_escribir_quita_y_pone_partes(self):
        doc, base = nuevo()
        m = md.medidor(doc, base)
        m.brillo, m.centro, m.marcas, m.recorrido, m.radio = False, False, 24, 360, 60
        md.escribir(doc, base, m)
        self.assertEqual(list(md.partes(doc, base)), ["", "Valor"])
        o = doc.opciones(base)
        self.assertTrue(o["shape"].startswith("Ellipse"))
        self.assertEqual(len([k for k in o if k.startswith("shape")]), 25)
        self.assertEqual(md.medidor(doc, base), m)
        m.brillo = m.centro = True
        md.escribir(doc, base, m)
        self.assertEqual(list(md.partes(doc, base)), ["", "Brillo", "Valor", "Texto"])
        self.assertEqual(problemas(doc), [])
        self.assertEqual(doc.calcular(medir).buscar(base + "Texto").dibujo[0]["texto"], "42 %")

    def test_aguja_y_etiqueta(self):
        doc, base = nuevo()
        md.poner_aguja(doc, base, piezas.POR_CLAVE["ram"])
        self.assertEqual(list(md.partes(doc, base)), ["", "Brillo", "Valor", "Aguja", "Texto"])
        self.assertEqual(piezas.medida_de(doc, base + "Aguja"), "MedidaRAM")
        md.poner_etiqueta(doc, base, "CPU")
        self.assertEqual(md.etiqueta(doc, base), "CPU")
        y_con = doc.calcular(medir).buscar(base + "Texto").y
        md.poner_etiqueta(doc, base, "")
        self.assertNotIn("Etiqueta", md.partes(doc, base))
        self.assertGreater(doc.calcular(medir).buscar(base + "Texto").y, y_con)   # el número vuelve al centro
        md.poner_aguja(doc, base, None)
        self.assertNotIn("Aguja", md.partes(doc, base))
        self.assertIsNone(doc.seccion("MedidaRAM"))                                 # ya nadie la usaba
        self.assertEqual(problemas(doc), [])

    def test_cambiar_dato_y_colores(self):
        doc, base = nuevo()
        md.poner_dato(doc, base, piezas.POR_CLAVE["bateria"])
        self.assertEqual(piezas.dato_de(doc, base + "Valor", barra=True).clave, "bateria")
        self.assertIsNone(doc.seccion("MedidaCPU"))
        md.poner_color_valor(doc, base, "255,0,0")
        self.assertEqual(doc.opciones(base + "Brillo")["linecolor"], "255,0,0,50")
        self.assertEqual(md._con_alfa(doc, "#ColorAcento#", 50), "#ColorAcento#,50")
        md.escribir(doc, base, md.medidor(doc, base), pista="10,20,30")
        self.assertEqual(md.color_pista(doc, base), "10,20,30")

    def test_duplicar_borrar_y_capas(self):
        doc, base = nuevo()
        copia = md.duplicar(doc, base)
        self.assertEqual(copia, "MedidorCPU2")
        self.assertIn("[MedidorCPU2:X]", doc.opciones(copia + "Valor")["x"])
        d = doc.calcular(medir)
        self.assertEqual(d.buscar(copia + "Valor").x, d.buscar(base).x + 12)
        md.capa(doc, base, False, d)
        capas = doc.capas()
        self.assertEqual(capas[:4], [base, base + "Brillo", base + "Valor", base + "Texto"])
        md.borrar(doc, copia)
        self.assertEqual(md.partes(doc, copia), {})
        self.assertIsNotNone(doc.seccion("MedidaCPU"))           # el otro medidor la sigue usando
        md.borrar(doc, base)
        self.assertIsNone(doc.seccion("MedidaCPU"))
        self.assertEqual(problemas(doc), [])

    def test_leer_texto_raro(self):
        m = md.Medidor.leer("radio=abc grosor=500 marcas=999 recorrido=0 brillo=0 nada=3")
        self.assertEqual((m.radio, m.marcas, m.recorrido, m.brillo), (46, 120, 270, False))
        self.assertEqual(m.grosor, m.radio)
        self.assertTrue(math.isfinite(m.lado))


if __name__ == "__main__":
    unittest.main()
