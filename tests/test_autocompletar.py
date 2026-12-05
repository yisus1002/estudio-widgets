"""Pruebas del autocompletado. Ejecutar: python -m unittest discover tests"""
import unittest

from estudio.autocompletar import contexto, sugerencias

ARCHIVO = """[Rainmeter]
Update=1000

[Variables]
Tamano=14

[MedidaCPU]
Measure=CPU

[EstiloTexto]
FontFace=Segoe UI

[Texto]
Meter=String
FontColor=#ColorTexto#
""".split("\n")


def sugerir(linea_nueva, fila=None, externas=("ColorAcento",)):
    """Pone `linea_nueva` en la fila indicada (por defecto al final del archivo) con el cursor al final."""
    lineas = list(ARCHIVO)
    fila = len(lineas) - 1 if fila is None else fila
    lineas[fila] = linea_nueva
    ctx = contexto(lineas, fila, len(linea_nueva))
    return ctx, [s.etiqueta for s in sugerencias(ctx, lineas, list(externas), ["Arial", "Segoe UI"])]


class Contexto(unittest.TestCase):
    def test_claves_segun_tipo_de_meter(self):
        ctx, items = sugerir("Fo")
        self.assertEqual((ctx.modo, ctx.tipo_seccion), ("clave", "meter:string"))
        self.assertIn("FontSize", items)
        self.assertNotIn("FontColor", items)           # ya está escrita en la sección
        self.assertNotIn("Format", items)              # es de medidas de hora, no de textos

    def test_claves_de_medida(self):
        lineas = list(ARCHIVO)
        lineas.insert(8, "Ma")
        ctx = contexto(lineas, 8, 2)
        self.assertEqual(ctx.tipo_seccion, "measure:cpu")
        self.assertEqual([s.etiqueta for s in sugerencias(ctx, lineas)][:1], ["MaxValue"])

    def test_valores(self):
        _, items = sugerir("StringAlign=Ce")
        self.assertEqual(items[:2], ["Center", "CenterCenter"])
        _, items = sugerir("MeasureName=")
        self.assertEqual(items, ["MedidaCPU"])
        _, items = sugerir("MeterStyle=")
        self.assertEqual(items, ["EstiloTexto"])
        _, items = sugerir("FontFace=Se")
        self.assertEqual(items, ["Segoe UI"])

    def test_tipos_al_escribir_meter(self):
        lineas = ["[Nuevo]", "Meter=Sh"]
        ctx = contexto(lineas, 1, 8)
        self.assertEqual([s.etiqueta for s in sugerencias(ctx, lineas)], ["Shape"])

    def test_variables(self):
        ctx, items = sugerir("FontSize=#Ta")
        self.assertEqual(ctx.modo, "variable")
        self.assertEqual(items, ["Tamano"])
        _, items = sugerir("FontColor=#Col")
        self.assertIn("ColorAcento", items)            # viene de Variables.inc del tema
        lineas = ["[Variables]", "Tamano=14", "[X]", "FontSize=#Ta"]
        ctx = contexto(lineas, 3, 12)
        detalle = sugerencias(ctx, lineas, {"ColorAcento": "1,2,3"})[0].detalle
        self.assertIn("14", detalle)                   # muestra el valor

    def test_bangs_y_referencias(self):
        ctx, items = sugerir('LeftMouseUpAction=[!Set')
        self.assertEqual(ctx.modo, "bang")
        self.assertIn("SetOption", items)
        ctx, items = sugerir("Text=[Med")
        self.assertEqual((ctx.modo, items), ("ref", ["MedidaCPU"]))

    def test_bloques(self):
        ctx, items = sugerir("[Medida: C")
        self.assertEqual(ctx.modo, "bloque")
        self.assertIn("Medida: CPU", items)

    def test_nada_en_comentarios_y_secciones_cerradas(self):
        self.assertEqual(sugerir("; Fo")[0].modo, "nada")
        self.assertEqual(sugerir("[Texto]")[0].modo, "nada")


if __name__ == "__main__":
    unittest.main()
