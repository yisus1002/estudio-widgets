"""Pruebas de la estructura modular de un tema (como «Moderno»)."""
import tempfile
import unittest
from pathlib import Path

from estudio import plantillas as p
from estudio.archivos import leer_texto
from estudio.autocompletar import variables_locales
from estudio.diagnostico import analizar
from estudio.variables import ArchivoVariables


def secciones(texto):
    return [l.strip()[1:-1] for l in texto.splitlines() if l.strip().startswith("[") and l.strip().endswith("]")]


class Estructura(unittest.TestCase):
    def test_crear_tema_completo(self):
        with tempfile.TemporaryDirectory() as tmp:
            tema = Path(tmp) / "Nuevo"
            creados = p.crear_tema(tema, p.TIPOS)
            r = tema / "@Resources"
            for ruta in (r / "Variables.inc", r / "Estilos.inc", r / "Imagenes", r / "Fonts", r / "LEEME.txt"):
                self.assertTrue(ruta.exists(), ruta)
            self.assertEqual([c.relative_to(tema).as_posix() for c in creados],
                             [f"{t}/{t}.ini" for t in p.TIPOS])
            # cada widget incluye las dos piezas compartidas
            for ini in creados:
                texto, cod = leer_texto(ini)
                self.assertEqual(cod, "utf-16")
                self.assertIn("@Include=#@#Variables.inc", texto)
                self.assertIn("@Include2=#@#Estilos.inc", texto)

    def test_widgets_generados_sin_problemas(self):
        """Con las variables y estilos del tema, el detector de errores no encuentra nada en ninguna plantilla."""
        variables = list(p.VARIABLES_BASE)
        estilos = secciones(p.texto_estilos_inc())
        codigos = {t: p.plantilla_por_defecto(t) for t in p.TIPOS}
        codigos["Sistema mínimo"] = p.sistema(False, False, False, False)
        for nombre, codigo in codigos.items():
            lineas = codigo.split("\n")
            locales = list(variables_locales(lineas))
            problemas = analizar(lineas, variables + locales, estilos)
            self.assertEqual([(x.linea + 1, x.mensaje) for x in problemas], [], nombre)
        estilos_inc = p.texto_estilos_inc().split("\n")
        self.assertEqual(analizar(estilos_inc, variables, es_include=True), [])

    def test_include_de_estilos_va_al_final_de_variables(self):
        # lo que va después de @Include2 pasaría a ser parte del último estilo incluido
        lineas = p.accesos(p.CATALOGO_ACCESOS[:1]).splitlines()
        i = lineas.index("@Include2=#@#Estilos.inc")
        siguiente = next(l for l in lineas[i + 1:] if l.strip() and not l.startswith(";"))
        self.assertTrue(siguiente.startswith("["), siguiente)
        self.assertIn("RellenoHover=", "\n".join(lineas[:i]))

    def test_copiar_colores_de_otro_tema(self):
        with tempfile.TemporaryDirectory() as tmp:
            origen = Path(tmp) / "Origen"
            arch = ArchivoVariables(p.asegurar_variables(origen))
            arch.cambiar("ColorAcento", "1,2,3")
            arch.cambiar("Fuente", "Bahnschrift")
            arch.guardar()
            p.crear_tema(Path(tmp) / "Copia", ["Nota"], colores_de=origen)
            copia = ArchivoVariables(Path(tmp) / "Copia" / "@Resources" / "Variables.inc")
            self.assertEqual(copia.obtener("ColorAcento").valor, "1,2,3")
            self.assertEqual(copia.obtener("Fuente").valor, "Bahnschrift")

    def test_estilos_existentes_no_se_pisan(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "@Resources" / "Estilos.inc"
            ruta.parent.mkdir()
            ruta.write_text("[EstiloTexto]\nFontFace=Mi Letra\n", encoding="utf-8")
            p.asegurar_estilos(Path(tmp))
            texto, cod = leer_texto(ruta)
            self.assertEqual(cod, "utf-8")
            self.assertIn("FontFace=Mi Letra", texto)
            self.assertEqual(secciones(texto).count("EstiloTexto"), 1)
            self.assertIn("EstiloTitulo", secciones(texto))


if __name__ == "__main__":
    unittest.main()
