"""Catálogos en inglés: cada valor que se muestra con tv() tiene su inglés en estudio.traducciones.VALORES.

Las claves siguen en español en el código (las usan la lógica, los widgets guardados y el servidor MCP);
solo cambia lo que se ve.
"""
import re
import string
import unittest

from estudio import contornos, iconos, idioma, medidores, piezas, plantillas
from estudio.autocompletar import variables_locales
from estudio.diagnostico import analizar
from estudio.lienzo import Documento
from estudio.traducciones import VALORES
from estudio.traducciones.iconos import PALABRAS


def catalogos() -> dict[str, list[str]]:
    """Nombre del catálogo → valores que se muestran."""
    return {
        "piezas.DATOS (nombres)": [d.nombre for d in piezas.DATOS],
        "piezas.DATOS (nombres cortos)": [d.nombre.split("  (")[0] for d in piezas.DATOS],
        "piezas.DATOS (grupos)": [d.grupo for d in piezas.DATOS],
        "piezas.DATOS (Text= con palabras)": [d.texto for d in piezas.DATOS if re.search(r"[^\W\d_]{3,}", d.texto)],
        "piezas.TIPOS_MEDIDA": list(piezas.TIPOS_MEDIDA.values()),
        "piezas.UNIDADES": list(piezas.UNIDADES),
        "piezas.COMANDOS": ["Nada", *piezas.COMANDOS],
        "medidores.ARCOS": list(medidores.ARCOS),
        "contornos.GALERIA": list(contornos.GALERIA),
        "contornos.TIPOS": list(contornos.TIPOS.values()),
        "contornos.ESQUINAS": list(contornos.ESQUINAS.values()),
        "contornos.LADOS": list(contornos.LADOS.values()),
        "contornos.NOMBRES_ESQUINA": contornos.NOMBRES_ESQUINA,
        "contornos.NOMBRES_LADO": contornos.NOMBRES_LADO,
        "contornos.PUNTA": list(contornos.PUNTA.values()),
        "iconos (nombres)": [i.nombre for i in iconos.CATALOGO],
        "iconos (grupos)": [i.grupo for i in iconos.CATALOGO] + [iconos.Icono(0, "x").grupo],
        "plantillas.TIPOS": plantillas.TIPOS,
        "plantillas.TAMANOS_RELOJ": list(plantillas.TAMANOS_RELOJ),
        "plantillas.CATALOGO_ACCESOS": [a.nombre for a in plantillas.CATALOGO_ACCESOS],
        "plantillas._AYUDAS": list(plantillas._AYUDAS.values()),
    }


class CatalogosEnIngles(unittest.TestCase):
    def tearDown(self):
        idioma._actual = None

    def test_cada_valor_mostrado_tiene_ingles(self):
        faltan = [f"{nombre}: {v!r}" for nombre, valores in catalogos().items() for v in valores
                  if not VALORES.get(v, "").strip()]
        self.assertEqual(faltan, [], "valores de catálogos sin inglés en VALORES de estudio/traducciones")

    def test_valores_sin_datos_ni_llaves(self):
        # tv() no formatea: un {dato} o una llave quedaría tal cual en pantalla
        con_llaves = [k for k, v in VALORES.items() if any(c for _, c, _, _ in string.Formatter().parse(v) if c)]
        self.assertEqual(con_llaves, [])

    def test_nombres_de_datos_conservan_el_separador(self):
        # la interfaz corta el ejemplo con  nombre.split("  (")[0]
        idioma.fijar("en")
        for d in piezas.DATOS:
            corto = d.nombre.split("  (")[0]
            self.assertEqual(idioma.tv(d.nombre).split("  (")[0], idioma.tv(corto), d.nombre)

    def test_menus_vuelven_a_la_clave(self):
        idioma.fijar("en")
        for valores in (list(contornos.GALERIA), list(medidores.ARCOS), list(piezas.UNIDADES),
                        plantillas.TIPOS, list(plantillas.TAMANOS_RELOJ)):
            mostrados = [idioma.tv(v) for v in valores]
            self.assertEqual(len(set(mostrados)), len(mostrados), mostrados)    # sin dos iguales en un menú
            self.assertEqual([idioma.desde_mostrado(m, valores) for m in mostrados], valores)

    def test_palabras_de_iconos_en_ingles(self):
        nombres = {i.nombre for i in iconos.CATALOGO}
        self.assertEqual(sorted(nombres - set(PALABRAS)), [], "íconos sin palabras de búsqueda en inglés")
        self.assertEqual(sorted(set(PALABRAS) - nombres), [], "palabras de íconos que ya no existen")


class BusquedaDeIconos(unittest.TestCase):
    def tearDown(self):
        idioma._actual = None

    def test_en_ingles(self):
        idioma.fijar("en")
        self.assertEqual(iconos.buscar("music")[0].nombre, "Música")
        self.assertEqual(iconos.buscar("folder")[0].nombre, "Carpeta")
        self.assertIn("Papelera", [i.nombre for i in iconos.buscar("trash")])          # por palabra
        self.assertIn("Configuración", [i.nombre for i in iconos.buscar("gear")])
        self.assertIn("Reloj", [i.nombre for i in iconos.buscar("time")])               # por grupo y palabra
        self.assertEqual(iconos.buscar("musica")[0].nombre, "Música")                  # el español sigue valiendo
        self.assertEqual(iconos.buscar("xyzzy"), [])

    def test_en_espanol_no_usa_el_ingles(self):
        idioma.fijar("es")
        self.assertEqual(iconos.buscar("folder"), [])
        self.assertEqual(iconos.buscar("musica")[0].nombre, "Música")


class GeneradoEnIngles(unittest.TestCase):
    """Lo que se escribe en un widget nuevo sale en inglés y sigue siendo código válido."""

    def tearDown(self):
        idioma._actual = None

    def test_plantillas(self):
        idioma.fijar("en")
        variables = list(plantillas.VARIABLES_BASE)
        estilos = [l.strip()[1:-1] for l in plantillas.texto_estilos_inc().splitlines() if l.strip().startswith("[")]
        for tipo in plantillas.TIPOS:
            lineas = plantillas.plantilla_por_defecto(tipo).split("\n")
            self.assertEqual(analizar(lineas, variables + list(variables_locales(lineas)), estilos), [], tipo)
        reloj = plantillas.reloj(tamano="Large")             # el tamaño mostrado también vale
        self.assertIn("FontSize=110", reloj)
        self.assertIn("Good morning, #Nombre#", reloj)
        self.assertIn("FormatLocale=en-US", reloj)
        self.assertIn("Text=SYSTEM", plantillas.sistema())
        self.assertIn("Text=CPU", plantillas.sistema())
        self.assertIn("ToolTipText=File Explorer", plantillas.accesos(plantillas.CATALOGO_ACCESOS[:1]))
        self.assertIn("Text=NOTES", plantillas.nota())
        self.assertIn("; Main color", plantillas.texto_variables_inc())

    def test_piezas(self):
        idioma.fijar("en")
        doc = Documento(plantillas.en_blanco("Prueba", 260, 140),
                        [plantillas.texto_variables_inc(), plantillas.texto_estilos_inc()])
        n = piezas.texto(doc, 0, 0)
        self.assertEqual(doc.valor_propio(n, "Text"), "New text")
        libre = piezas.dato_como_texto(doc, piezas.POR_CLAVE["disco_libre"], 0, 40)
        self.assertEqual(doc.valor_propio(libre, "Text"), "%1B free")
        fecha = piezas.dato_como_texto(doc, piezas.POR_CLAVE["fecha"], 0, 80)
        medida = piezas.medida_de(doc, fecha)
        self.assertEqual(doc.valor_propio(medida, "FormatLocale"), "en-US")
        self.assertIs(piezas.dato_de(doc, fecha), piezas.POR_CLAVE["fecha"])         # se reconoce igual
        idioma.fijar("es")
        self.assertIs(piezas.dato_de(doc, fecha), piezas.POR_CLAVE["fecha"])         # también en español
        self.assertEqual(piezas.medida_para(doc, piezas.POR_CLAVE["fecha"]), medida)  # y no se repite
        idioma.fijar("en")
        self.assertEqual(piezas.describir_medida(doc, medida), "Date and time in the format “%A, %B %#d”")
        self.assertEqual(piezas.describir_accion(None), "Nada")                       # clave del menú


if __name__ == "__main__":
    unittest.main()
