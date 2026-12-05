"""Pruebas de las piezas nuevas del lienzo, del catálogo de íconos y de las ediciones del Documento."""
import struct
import tempfile
import unittest
from pathlib import Path

from estudio import iconos, piezas, plantillas
from estudio.autocompletar import variables_locales
from estudio.diagnostico import analizar
from estudio.lienzo import Documento
from tests.test_lienzo import medir

ESTILOS = [l.strip()[1:-1] for l in plantillas.texto_estilos_inc().splitlines() if l.strip().startswith("[")]


def documento(texto=None):
    texto = texto if texto is not None else plantillas.en_blanco("Prueba", 260, 140)
    return Documento(texto, [plantillas.texto_variables_inc(), plantillas.texto_estilos_inc()])


def problemas(doc):
    lineas = doc.lineas
    return [(p.linea + 1, p.mensaje) for p in
            analizar(lineas, list(plantillas.VARIABLES_BASE) + list(variables_locales(lineas)), ESTILOS)]


class Iconos(unittest.TestCase):
    def test_catalogo_sin_repetidos(self):
        codigos = [i.codigo for i in iconos.CATALOGO]
        nombres = [i.nombre.lower() for i in iconos.CATALOGO]
        self.assertEqual(len(codigos), len(set(codigos)))
        self.assertEqual(len(nombres), len(set(nombres)))
        self.assertGreater(len(codigos), 100)

    def test_buscar_en_espanol(self):
        self.assertEqual(iconos.buscar("musica")[0].nombre, "Música")          # sin tilde
        self.assertIn("Papelera", [i.nombre for i in iconos.buscar("basura")])  # por palabra
        self.assertIn("Procesador", [i.nombre for i in iconos.buscar("CPU")])
        self.assertEqual(iconos.buscar("xyzzy"), [])
        self.assertEqual(iconos.Icono(0xE8B7, "Carpeta").texto_rainmeter, "[\\xE8B7]")

    def test_codigos_existen_en_la_fuente(self):
        ruta = iconos.fuentes_de_iconos().get(iconos.FUENTE_ICONOS)
        if ruta is None:
            self.skipTest("Segoe Fluent Icons no está instalada")
        glifos = set(iconos.glifos(ruta))
        self.assertGreater(len(glifos), 1000)
        self.assertEqual([f"{i.codigo:04X} {i.nombre}" for i in iconos.CATALOGO if i.codigo not in glifos], [])

    def test_cmap_formato_4(self):
        # una fuente mínima con solo la tabla cmap (formato 4: U+E700..E702)
        seg = 2
        cmap4 = struct.pack(">HHHHHHH", 4, 0, 0, seg * 2, 2, 0, 0)
        cmap4 += struct.pack(">HH", 0xE702, 0xFFFF) + b"\0\0" + struct.pack(">HH", 0xE700, 0xFFFF)
        cmap4 += struct.pack(">hh", 1, 1) + struct.pack(">HH", 0, 0)
        cmap4 = cmap4[:2] + struct.pack(">H", len(cmap4)) + cmap4[4:]
        cmap = struct.pack(">HHHHI", 0, 1, 3, 1, 12) + cmap4
        cabecera = struct.pack(">IHHHH", 0x00010000, 1, 16, 0, 0)
        tabla = b"cmap" + struct.pack(">III", 0, 12 + 16, len(cmap))
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "mini.ttf"
            ruta.write_bytes(cabecera + tabla + cmap)
            self.assertEqual(iconos.glifos(ruta), (0xE700, 0xE701, 0xE702))


class EnBlanco(unittest.TestCase):
    def test_sin_problemas(self):
        for tarjeta in (True, False):
            doc = documento(plantillas.en_blanco("Mio", 300, 120, tarjeta))
            self.assertEqual(problemas(doc), [], tarjeta)
            d = doc.calcular(medir)
            self.assertEqual([e.nombre for e in d.elementos], ["Fondo", "Titulo"] if tarjeta else ["Titulo"])

    def test_crear(self):
        with tempfile.TemporaryDirectory() as tmp:
            tema = Path(tmp) / "Nuevo"
            ini = plantillas.crear_widget_en_blanco(tema, "Panel", 200, 100)
            self.assertEqual(ini, tema / "Panel" / "Panel.ini")
            self.assertTrue((tema / "@Resources" / "Estilos.inc").exists())
            with self.assertRaises(FileExistsError):
                plantillas.crear_widget_en_blanco(tema, "Panel")


class Piezas(unittest.TestCase):
    def test_todos_los_datos_sin_problemas(self):
        doc = documento()
        for n, dato in enumerate(piezas.DATOS):
            piezas.dato_como_texto(doc, dato, 18, 40 + n * 20)
        for dato in piezas.DATOS_CON_BARRA:
            piezas.dato_como_barra(doc, dato, 18, 400)
        for agregar in (piezas.texto, piezas.rectangulo, piezas.circulo, piezas.linea):
            agregar(doc, 10, 10)
        piezas.icono(doc, 10, 10, 0xE8B7)
        self.assertEqual(problemas(doc), [])
        d = doc.calcular(medir)
        self.assertNotIn("", [e.tipo for e in d.elementos])
        hora = d.buscar("Hora")
        self.assertRegex(hora.dibujo[-1]["texto"], r"^\d\d:\d\d$")
        self.assertEqual(d.buscar("Encendido").dibujo[-1]["texto"], "1 d 4 h 25 min")

    def test_medidas_antes_de_los_meters_y_sin_repetir(self):
        doc = documento()
        piezas.dato_como_texto(doc, piezas.POR_CLAVE["cpu"], 0, 0)
        piezas.dato_como_barra(doc, piezas.POR_CLAVE["cpu"], 0, 30)
        piezas.dato_como_texto(doc, piezas.POR_CLAVE["ram"], 0, 60)
        piezas.dato_como_texto(doc, piezas.POR_CLAVE["ram_gb"], 0, 90)
        medidas = [s.nombre for s in doc.secciones if "measure" in s.opciones]
        self.assertEqual(medidas, ["MedidaCPU", "MedidaRAM"])
        primer_meter = doc.meters()[0].inicio
        self.assertTrue(all(doc.por_nombre[m.lower()].inicio < primer_meter for m in medidas))
        self.assertEqual(doc.valor_propio("BarraCPU", "MeasureName"), "MedidaCPU")

    def test_reutiliza_las_medidas_de_sistema(self):
        doc = documento(plantillas.sistema())
        self.assertEqual(piezas.buscar_medida(doc, piezas.POR_CLAVE["cpu"]), "MedidaCPU")
        self.assertEqual(piezas.buscar_medida(doc, piezas.POR_CLAVE["disco"]), "MedidaDisco")
        self.assertIsNone(piezas.buscar_medida(doc, piezas.POR_CLAVE["disco_libre"]))   # la otra no es invertida

    def test_icono(self):
        doc = documento()
        n = piezas.icono(doc, 5, 5, 0xE8B7)
        self.assertEqual(doc.valor_propio(n, "FontFace"), "#FuenteIconos#")
        self.assertEqual(piezas.es_icono(doc, n), 0xE8B7)
        piezas.cambiar_icono(doc, n, 0xF0E3, "Wingdings")
        self.assertEqual(doc.valor_propio(n, "Text"), "[\\xF0E3]")
        self.assertEqual(doc.valor_propio(n, "FontFace"), "Wingdings")
        self.assertIsNone(piezas.es_icono(doc, "Titulo"))
        # se dibuja como el carácter
        self.assertEqual(doc.calcular(medir).buscar(n).dibujo[-1]["texto"], "\uF0E3")

    def test_imagen(self):
        with tempfile.TemporaryDirectory() as tmp:
            tema = Path(tmp) / "Tema"
            (tema / "W").mkdir(parents=True)
            foto = Path(tmp) / "mi foto!.png"
            foto.write_bytes(b"png-1")
            doc = documento()
            n = piezas.imagen(doc, 0, 0, foto, tema, ancho=100)
            self.assertEqual(doc.valor_propio(n, "ImageName"), "#@#Imagenes\\mi foto_.png")
            self.assertTrue((tema / "@Resources" / "Imagenes" / "mi foto_.png").exists())
            # la misma imagen no se copia dos veces; una distinta con el mismo nombre, sí
            self.assertEqual(piezas.copiar_imagen(foto, tema), "#@#Imagenes\\mi foto_.png")
            foto.write_bytes(b"png-2")
            self.assertEqual(piezas.copiar_imagen(foto, tema), "#@#Imagenes\\mi foto_2.png")
            dentro = tema / "@Resources" / "Imagenes" / "mi foto_.png"
            self.assertEqual(piezas.copiar_imagen(dentro, tema), "#@#Imagenes\\mi foto_.png")
            # solo W: el alto sale de la proporción de la imagen
            doc.entorno["@"] = str(tema / "@Resources") + "\\"
            d = doc.calcular(medir, lambda ruta: (400, 200))
            self.assertEqual((d.buscar(n).w, d.buscar(n).h), (100, 50))

    def test_acciones(self):
        doc = documento()
        piezas.poner_accion(doc, "Titulo", piezas.accion_abrir("www.google.com"), "Buscar")
        self.assertEqual(doc.valor_propio("Titulo", "LeftMouseUpAction"), '["https://www.google.com"]')
        self.assertEqual(piezas.describir_accion(doc.valor_propio("Titulo", "LeftMouseUpAction")),
                         "Abrir la página https://www.google.com")
        self.assertEqual(piezas.describir_accion('["C:\\Program Files\\App\\app.exe"]'), "Abrir app.exe")
        self.assertEqual(piezas.describir_accion(piezas.COMANDOS["Abrir la Papelera"]), "Abrir la Papelera")
        self.assertEqual(piezas.describir_accion(None), "Nada")
        piezas.poner_accion(doc, "Titulo", None)
        self.assertIsNone(doc.valor_propio("Titulo", "LeftMouseUpAction"))
        self.assertIsNone(doc.valor_propio("Titulo", "ToolTipText"))


RELATIVOS = """[Rainmeter]
Update=1000

[A]
Meter=String
Text=Uno
FontSize=10
X=10
Y=10

; la segunda
[B]
Meter=String
Text=Dos
FontSize=10
X=0r
Y=5R

[C]
Meter=Shape
Shape=Rectangle 0,0,40,20,4 | Extend Relleno
Relleno=Fill Color 255,0,0 | StrokeWidth 0
X=50
Y=0R
"""


class Edicion(unittest.TestCase):
    def posiciones(self, doc):
        return {e.nombre: (round(e.x, 2), round(e.y, 2)) for e in doc.calcular(medir).elementos}

    def test_cambiar_capa_sin_mover_nada(self):
        doc = Documento(RELATIVOS)
        antes = self.posiciones(doc)
        doc.cambiar_capa("C", 0, doc.calcular(medir))       # al fondo
        self.assertEqual(doc.capas(), ["C", "A", "B"])
        self.assertEqual(self.posiciones(doc), antes)
        doc.cambiar_capa("A", 2, doc.calcular(medir))       # al frente
        self.assertEqual(doc.capas(), ["C", "B", "A"])
        self.assertEqual(self.posiciones(doc), antes)
        self.assertIn("; la segunda", doc.lineas[doc.por_nombre["b"].inicio - 1])   # el comentario va con B
        self.assertEqual(doc.valor_propio("A", "X"), "10")

    def test_duplicar_y_ocultar(self):
        doc = Documento(RELATIVOS)
        nuevo = doc.duplicar("B", doc.calcular(medir))
        self.assertEqual(nuevo, "B2")
        p = self.posiciones(doc)
        self.assertEqual(p["B2"], (p["B"][0] + 10, p["B"][1] + 10))
        self.assertEqual(doc.capas()[-1], "B2")
        doc.ocultar("B2", True)
        self.assertTrue(doc.calcular(medir).buscar("B2").oculto)
        doc.ocultar("B2", False)
        self.assertIsNone(doc.valor_propio("B2", "Hidden"))

    def test_formas(self):
        doc = Documento(RELATIVOS)
        self.assertEqual(doc.forma_simple("C"), {"forma": "rectangle", "w": 40, "h": 20, "radio": 4})
        doc.cambiar_forma("C", w=80, radio=10)
        self.assertTrue(doc.valor_propio("C", "Shape").startswith("Rectangle 0,0,80,20,10 | Extend Relleno"))
        self.assertEqual(doc.modificador("C", "Fill Color"), "255,0,0")
        doc.poner_modificador("C", "Stroke Color", "#ColorBorde#")
        doc.poner_modificador("C", "StrokeWidth", "2")
        self.assertEqual(doc.valor_propio("C", "Shape"),
                         "Rectangle 0,0,80,20,10 | Extend Relleno | Stroke Color #ColorBorde# | StrokeWidth 2")
        self.assertEqual(doc.modificador("C", "StrokeWidth"), "2")      # gana el último
        doc.poner_modificador("C", "StrokeWidth", "3")
        self.assertTrue(doc.valor_propio("C", "Shape").endswith("StrokeWidth 3"))

        doc2 = documento()
        n = piezas.circulo(doc2, 0, 0, 60)
        doc2.cambiar_forma(n, w=100, h=40)
        self.assertTrue(doc2.valor_propio(n, "Shape").startswith("Ellipse 50,20,50,20 |"))
        e = doc2.calcular(medir).buscar(n)
        self.assertEqual((e.x, e.y, round(e.w), round(e.h)), (0, 0, 100, 40))

    def test_alinear_sin_moverse(self):
        doc = documento()
        antes = doc.calcular(medir).buscar("Titulo")
        for alin in ("Center", "Right", "Left"):
            doc.cambiar_alineacion("Titulo", alin, doc.calcular(medir))
            e = doc.calcular(medir).buscar("Titulo")
            self.assertEqual((round(e.x), round(e.y)), (round(antes.x), round(antes.y)), alin)
            self.assertEqual(doc.valor_propio("Titulo", "StringAlign"), alin)


if __name__ == "__main__":
    unittest.main()
