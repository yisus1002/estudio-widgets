"""Pruebas de «¿Qué muestra?»: cambiar el dato de un texto o una barra sin escribir %1 ni medidas."""
import unittest

from estudio import piezas as p
from estudio.lienzo import Documento
from tests.test_lienzo import medir
from tests.test_piezas import documento, problemas

# como el monitor de «Moderno»: medidas a mano, un cálculo y un texto con flecha y unidades
MONITOR = """[Rainmeter]
Update=1000

[MedidaRAM]
Measure=PhysicalMemory

[MedidaRAMTotal]
Measure=PhysicalMemory
Total=1

[MedidaRAMPct]
Measure=Calc
Formula=MedidaRAM / MedidaRAMTotal * 100

[MedidaBajada]
Measure=NetIn

[MedidaCPU]
Measure=CPU
InvertMeasure=1

[ValorRAM]
Meter=String
MeasureName=MedidaRAMPct
Text=%1
NumOfDecimals=0

[ValorRedBajada]
Meter=String
MeasureName=MedidaBajada
Text=↓ %1B/s
AutoScale=1
NumOfDecimals=1

[ValorCPU]
Meter=String
MeasureName=MedidaCPU
Text=%1 %

[Titulo]
Meter=String
Text=SISTEMA
"""


def monitor():
    return Documento(MONITOR)


def texto(doc, n):
    return doc.calcular(medir).buscar(n).dibujo[0]["texto"]


class Reconocer(unittest.TestCase):
    def test_que_dato_muestra(self):
        doc = monitor()
        self.assertEqual(p.dato_de(doc, "ValorRedBajada").clave, "bajada")
        self.assertIsNone(p.dato_de(doc, "ValorRAM"))                 # un cálculo propio del widget
        self.assertIsNone(p.dato_de(doc, "Titulo"))
        self.assertIsNone(p.medida_de(doc, "Titulo"))
        self.assertEqual(p.describir_medida(doc, "MedidaRAMPct"), "Un cálculo: MedidaRAM / MedidaRAMTotal * 100")
        self.assertEqual(p.describir_medida(doc, "MedidaRAMTotal"), "Memoria: total")
        # el CPU invertido muestra lo libre, no el uso: hay que decirlo
        self.assertIn("libre", p.describir_medida(doc, "MedidaCPU"))
        self.assertIsNone(p.dato_de(doc, "ValorCPU"))

    def test_memoria_en_porcentaje_o_en_gb(self):
        doc = documento()
        a = p.dato_como_texto(doc, p.POR_CLAVE["ram"], 0, 0)
        b = p.dato_como_texto(doc, p.POR_CLAVE["ram_gb"], 0, 30)
        self.assertEqual(p.dato_de(doc, a).clave, "ram")
        self.assertEqual(p.dato_de(doc, b).clave, "ram_gb")

    def test_partes_del_texto(self):
        self.assertEqual(p.partes("↓ %1B/s"), ("↓ ", "B/s"))
        self.assertEqual(p.partes("%1"), ("", ""))
        self.assertIsNone(p.partes("%1 de %2"))
        self.assertIsNone(p.partes("SISTEMA"))


class Cambiar(unittest.TestCase):
    def test_cambiar_a_otro_dato_reusa_y_limpia(self):
        doc = monitor()
        p.mostrar_dato(doc, "ValorRedBajada", p.POR_CLAVE["cpu"])
        o = doc.opciones("ValorRedBajada")
        self.assertEqual((o["text"], o.get("autoscale"), o.get("numofdecimals")), ("%1 %", None, "0"))
        medida = p.medida_de(doc, "ValorRedBajada")
        self.assertNotEqual(medida.lower(), "medidacpu")              # la del widget está invertida
        self.assertEqual(doc.opciones(medida)["measure"], "CPU")
        self.assertIsNone(doc.seccion("MedidaBajada"))                # ya nadie la usaba
        self.assertEqual(texto(doc, "ValorRedBajada"), "42 %")

    def test_no_borra_medidas_que_otros_usan(self):
        doc = monitor()
        p.mostrar_dato(doc, "ValorRAM", p.POR_CLAVE["hora"])
        self.assertIsNone(doc.seccion("MedidaRAMPct"))                # solo la usaba ValorRAM
        self.assertIsNotNone(doc.seccion("MedidaRAM"))                # … pero el cálculo ya no está
        p.mostrar_medida(doc, "ValorCPU", "MedidaRAM")
        self.assertIsNone(doc.seccion("MedidaCPU"))
        doc2 = monitor()
        p.mostrar_texto_fijo(doc2, "ValorRedBajada")
        self.assertEqual(doc2.opciones("ValorRedBajada")["text"], "↓ B/s")
        self.assertNotIn("measurename", doc2.opciones("ValorRedBajada"))
        self.assertNotIn("autoscale", doc2.opciones("ValorRedBajada"))

    def test_hora_sin_decimales(self):
        doc = monitor()
        p.mostrar_medida(doc, "ValorRedBajada", "MedidaRAMPct")
        self.assertEqual(doc.opciones("ValorRedBajada").get("autoscale"), "1")   # número: se respeta
        p.mostrar_dato(doc, "ValorRedBajada", p.POR_CLAVE["hora"])
        o = doc.opciones("ValorRedBajada")
        self.assertNotIn("numofdecimals", o)                            # si no, Rainmeter mostraría un número
        self.assertNotIn("autoscale", o)
        self.assertEqual(o["text"], "%1")

    def test_muestra_creible_en_bytes(self):
        doc = monitor()
        p.mostrar_dato(doc, "ValorRAM", p.POR_CLAVE["ram_gb"])
        self.assertEqual(texto(doc, "ValorRAM"), "8.2 GB")

    def test_texto_fijo_a_dato(self):
        doc = monitor()
        p.mostrar_dato(doc, "Titulo", p.POR_CLAVE["fecha"])
        self.assertTrue(p.medida_de(doc, "Titulo").startswith("MedidaFecha"))
        self.assertEqual(p.dato_de(doc, "Titulo").clave, "fecha")

    def test_antes_y_despues_del_valor(self):
        doc = monitor()
        p.poner_partes(doc, "ValorRedBajada", antes="Bajada:")
        self.assertEqual(doc.opciones("ValorRedBajada")["text"], "Bajada: %1B/s")
        p.poner_partes(doc, "ValorRedBajada", despues="bps")
        self.assertEqual(doc.opciones("ValorRedBajada")["text"], "Bajada: %1bps")
        p.poner_partes(doc, "ValorCPU", despues="% usado")
        self.assertEqual(doc.opciones("ValorCPU")["text"], "%1 % usado")
        p.poner_partes(doc, "ValorCPU", antes="CPU")                  # sin espacio antes: se agrega uno
        self.assertEqual(doc.opciones("ValorCPU")["text"], "CPU %1 % usado")
        p.poner_partes(doc, "ValorCPU", antes="")
        self.assertEqual(doc.opciones("ValorCPU")["text"], "%1 % usado")

    def test_unidades(self):
        doc = monitor()
        self.assertEqual(p.unidad(doc, "ValorRedBajada"), "Bytes (k, M, G)")
        p.poner_unidad(doc, "ValorRedBajada", "Número")
        self.assertNotIn("autoscale", doc.opciones("ValorRedBajada"))
        p.poner_unidad(doc, "ValorRAM", "Porcentaje")
        self.assertEqual(doc.opciones("ValorRAM")["percentual"], "1")

    def test_barras_y_diagnostico(self):
        doc = documento()
        barra = p.dato_como_barra(doc, p.POR_CLAVE["cpu"], 0, 0)
        p.mostrar_dato(doc, barra, p.POR_CLAVE["disco"], barra=True)
        self.assertNotIn("text", doc.opciones(barra))
        self.assertEqual(p.dato_de(doc, barra, barra=True).clave, "disco")
        self.assertIsNone(doc.seccion("MedidaCPU"))
        nuevo = p.texto(doc, 0, 40, "Hola")
        p.mostrar_dato(doc, nuevo, p.POR_CLAVE["subida"])
        self.assertEqual(problemas(doc), [])


if __name__ == "__main__":
    unittest.main()
