"""Pruebas del motor del lienzo (sin ventana: se usa un medidor de texto de mentira)."""
import unittest

from estudio import plantillas
from estudio.lienzo import Documento, ErrorFormula, evaluar, leer_color, mover_valor


def medir(texto, fuente, ancho_max=None):
    """Cada carácter mide medio px de letra; cada línea, 1.2 px de letra."""
    lineas = texto.split("\n")
    w = max(len(l) for l in lineas) * fuente.px * 0.5
    if ancho_max:
        filas = sum(max(1, -(-len(l) * fuente.px * 0.5 // ancho_max)) for l in lineas)
        return ancho_max, filas * fuente.px * 1.2
    return w, len(lineas) * fuente.px * 1.2


def disenar(texto, incluidos=(), entorno=None):
    doc = Documento(texto, list(incluidos), entorno)
    return doc, doc.calcular(medir)


class Formulas(unittest.TestCase):
    def test_operaciones(self):
        self.assertEqual(evaluar("(280 - 48)"), 232)
        self.assertEqual(evaluar("2 + 3 * 4 ** 2"), 50)
        self.assertEqual(evaluar("(10 % 4) + -1"), 1)
        self.assertEqual(evaluar("Clamp(500, 6, 240)"), 240)
        self.assertEqual(evaluar("Pulso < 50 ? 1 : 2", lambda n: 42), 1)
        self.assertEqual(evaluar("(1 = 1) && (2 > 3) || 1"), 1)
        self.assertEqual(evaluar("Round(2.567, 1)"), 2.6)
        self.assertEqual(evaluar("5 / 0"), 0)

    def test_errores(self):
        for mala in ("(1 +", "Nada + 1", "Foo(1)", "1 2"):
            with self.assertRaises(ErrorFormula, msg=mala):
                evaluar(mala)


class MoverValor(unittest.TestCase):
    def test_formas_de_escribir(self):
        casos = [
            (None, 12, "12"), ("", -5, "-5"), ("20", 12, "32"), ("10R", -4, "6R"), ("-8r", 8, "0r"),
            ("0.5", 1, "1.5"), ("(#Ancho#-48)", 12, "(#Ancho#-36)"), ("(#Ancho#-48)", 48, "(#Ancho#)"),
            ("(#Ancho# - 40)", 50, "(#Ancho#+10)"), ("(10 + 5)", -2, "(10+3)"), ("#PosX#", 7, "(#PosX#+7)"),
            ("#PosX#R", -3, "(#PosX#-3)R"), ("(a ? 1 : 2)", 4, "(a ? 1 : 2+4)"), ("(a*2)", 3, "(a*2+3)"),
            ("((a+b)/2)", 5, "((a+b)/2+5)"), ("20", 0, "20"),
        ]
        for original, delta, esperado in casos:
            self.assertEqual(mover_valor(original, delta), esperado, original)

    def test_el_resultado_se_puede_evaluar(self):
        self.assertEqual(evaluar(mover_valor("(280-48)", 12)), 244)
        self.assertEqual(evaluar(mover_valor("((a+b)/2)", 5).replace("a", "2").replace("b", "4")), 8)


class Colores(unittest.TestCase):
    def test_leer(self):
        self.assertEqual(leer_color("255, 255,255,170"), (255, 255, 255, 170))
        self.assertEqual(leer_color("60A5FA"), (96, 165, 250, 255))
        self.assertEqual(leer_color("60A5FA80"), (96, 165, 250, 128))
        self.assertIsNone(leer_color("#ColorAcento#"))


class Diseno(unittest.TestCase):
    def test_posiciones_relativas_y_alineacion(self):
        doc, d = disenar("""
[A]
Meter=Shape
Shape=Rectangle 0,0,100,50 | StrokeWidth 0
X=10
Y=20
[B]
Meter=Shape
Shape=Rectangle 0,0,30,30 | StrokeWidth 0
X=5R
Y=0r
[C]
Meter=String
Text=Hola
FontSize=12
StringAlign=Right
X=(#Ancho# - 10)
Y=10R
""", entorno={"Ancho": "200"})
        a, b, c = d.elementos
        self.assertEqual((a.x, a.y, a.w, a.h), (10, 20, 100, 50))
        self.assertEqual((b.x, b.y), (115, 20))
        self.assertEqual((c.w, c.h), (32, 19.2))           # 4 letras * 16 px * 0.5
        self.assertEqual((c.ancla_x, c.x), (190, 158))      # alineado a la derecha
        self.assertEqual(c.y, 60)                           # 10 px debajo de B
        self.assertEqual((d.ancho, d.alto), (190, 79.2))

    def test_estilos_y_variables_de_includes(self):
        variables = "[Variables]\nFuente=Segoe UI\nColorTexto=255,255,255\nColorAcento=96,165,250\n"
        estilos = "[EstiloTexto]\nFontFace=#Fuente#\nFontColor=#ColorTexto#\nX=18\n"
        doc, d = disenar("[Variables]\n@Include=x\n[T]\nMeter=String\nMeterStyle=EstiloTexto\nText=Hola",
                         [variables, estilos])
        t = d.elementos[0]
        texto = t.dibujo[0]
        self.assertEqual(texto["fuente"].familia, "Segoe UI")
        self.assertEqual(texto["color"], (255, 255, 255, 255))
        self.assertEqual(t.x, 18)
        self.assertEqual(doc.origen("T", "X"), "EstiloTexto")

    def test_formas(self):
        doc, d = disenar("""
[Variables]
Ancho=280
[Fondo]
Meter=Shape
Shape=Path Panel | StrokeWidth 1 | Stroke Color 255,255,255,28 | Fill Color 18,18,26,150
Panel=0,0 | LineTo (#Ancho#-18),0 | LineTo #Ancho#,18 | LineTo #Ancho#,100 | ClosePath 1
[Punto]
Meter=Shape
Shape=Ellipse 4,4,4 | Extend Relleno
Relleno=Fill Color 96,165,250 | StrokeWidth 0
X=(#Ancho#-48)
[Barra]
Meter=Shape
Shape=Rectangle 0,0,(Clamp(240 * [Medida] / 100, 6, 240)),6,3 | Fill Color 1,2,3 | StrokeWidth 0
Y=50
[Medida]
Measure=CPU
""")
        fondo, punto, barra = d.elementos
        self.assertEqual((fondo.w, fondo.h), (280.5, 100.5))      # + medio trazo
        self.assertEqual(fondo.dibujo[0]["relleno"], (18, 18, 26, 150))
        self.assertEqual((punto.x, punto.w), (232, 8))
        self.assertEqual(punto.dibujo[0]["relleno"], (96, 165, 250, 255))
        self.assertIsNone(punto.dibujo[0]["borde"])
        self.assertAlmostEqual(barra.w, 240 * 42 / 100)             # valor de muestra 42

    def test_texto_con_medidas(self):
        doc, d = disenar("""
[CPU]
Measure=CPU
[Red]
Measure=NetIn
[V]
Meter=String
MeasureName=CPU
Text=%1%
[R]
Meter=String
MeasureName=Red
Text=↓ %1B/s
AutoScale=1
NumOfDecimals=1
[I]
Meter=String
Text=[\\xE8B7]
StringCase=Upper
""")
        textos = [e.dibujo[0]["texto"] for e in d.elementos]
        self.assertEqual(textos, ["42%", "↓ 120.6 kB/s", ""])

    def test_referencias_a_meters_posteriores(self):
        # la Nota: el fondo mide lo que mide el texto que va después
        doc, d = disenar(plantillas.nota("Hoy", "uno\ndos"), [plantillas.texto_variables_inc(),
                                                             plantillas.texto_estilos_inc()])
        fondo, titulo, texto = d.elementos
        # Rectangle 0.5,0.5,…,(Y + H + 18) con trazo de 1 px: medio píxel arriba y medio abajo
        self.assertAlmostEqual(fondo.h, texto.y + texto.h + 18 + 1)

    def test_plantillas_se_dibujan(self):
        incluidos = [plantillas.texto_variables_inc(), plantillas.texto_estilos_inc()]
        for tipo in plantillas.TIPOS:
            doc, d = disenar(plantillas.plantilla_por_defecto(tipo), incluidos)
            self.assertTrue(d.elementos, tipo)
            for e in d.elementos:
                self.assertTrue(e.dibujo, f"{tipo}: {e.nombre} no dibuja nada")
                self.assertGreater(e.w, 0, f"{tipo}: {e.nombre}")


class Edicion(unittest.TestCase):
    TEXTO = "[Variables]\nAncho=200\n\n; titulo\n[T]\nMeter=String\nMeterStyle=E\nText=Hola\n\n[E]\nX=18\nY=4\n"

    def test_mover_respeta_la_escritura(self):
        doc = Documento("[A]\nMeter=String\nX=(#Ancho#-48)\nY=10R\n")
        doc.mover("A", 12.4, -3)
        self.assertIn("X=(#Ancho#-36)", doc.lineas)
        self.assertIn("Y=7R", doc.lineas)

    def test_mover_un_meter_con_posicion_de_estilo(self):
        doc = Documento(self.TEXTO)
        doc.mover("T", 2, 0)
        s = doc.por_nombre["t"]
        self.assertEqual(s.opciones["x"][2], "20")           # se escribe en el meter, no en el estilo
        self.assertEqual(doc.por_nombre["e"].opciones["x"][2], "18")
        self.assertNotIn("y", s.opciones)

    def test_poner_quitar_agregar_borrar(self):
        doc = Documento(self.TEXTO)
        doc.poner("T", "text", "Chao")
        self.assertIn("Text=Chao", doc.lineas)               # conserva cómo estaba escrita la clave
        nombre = doc.agregar("T", [("Meter", "String"), ("Text", "Nuevo")])
        self.assertEqual(nombre, "T2")
        self.assertEqual(doc.lineas[-4:], ["[T2]", "Meter=String", "Text=Nuevo", ""])
        doc.borrar("T")
        self.assertNotIn("; titulo", doc.lineas)
        self.assertNotIn("[T]", doc.lineas)
        self.assertIn("[E]", doc.lineas)
        doc.quitar("E", "Y")
        self.assertNotIn("Y=4", doc.lineas)

    def test_color_de_formas(self):
        doc = Documento("[A]\nMeter=Shape\nShape=Rectangle 0,0,10,10 | Fill Color #ColorAcento# | StrokeWidth 0\n"
                        "[B]\nMeter=Shape\nShape=Ellipse 4,4,4 | Extend Relleno\nRelleno=Fill Color 1,2,3 | StrokeWidth 0\n"
                        "[C]\nMeter=Shape\nMeterStyle=Tarjeta\nShape=Rectangle 0,0,5,5 | Extend RellenoTarjeta\n")
        self.assertEqual(doc.color_de_forma("A"), ("Shape", "#ColorAcento#"))
        self.assertEqual(doc.color_de_forma("B"), ("Relleno", "1,2,3"))
        self.assertIsNone(doc.color_de_forma("C"))            # viene de un estilo
        doc.cambiar_color_forma("A", "10,20,30,200")
        self.assertIn("Shape=Rectangle 0,0,10,10 | Fill Color 10,20,30,200 | StrokeWidth 0", doc.lineas)
        doc.cambiar_color_forma("B", "#ColorTexto#")
        self.assertIn("Relleno=Fill Color #ColorTexto# | StrokeWidth 0", doc.lineas)


if __name__ == "__main__":
    unittest.main()
