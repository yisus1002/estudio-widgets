"""Pruebas rápidas:  .venv\\Scripts\\python -m unittest discover tests"""
import configparser
import tempfile
import unittest
from pathlib import Path

from estudio import plantillas as p
from estudio.archivos import leer_texto
from estudio.variables import ArchivoVariables, color_a_hex, hex_a_color


def analizar(ini: str) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None, strict=True, comment_prefixes=(";",))
    cp.optionxform = str
    cp.read_string(ini)  # falla si hay secciones o claves repetidas
    return cp


class Plantillas(unittest.TestCase):
    def test_reloj_variantes(self):
        for saludo in (True, False):
            for fecha in (True, False):
                for tam in p.TAMANOS_RELOJ:
                    cp = analizar(p.reloj(saludo, fecha, tam))
                    self.assertIn("TextoHora", cp)
                    self.assertEqual("TextoSaludo" in cp, saludo)
                    self.assertEqual("TextoFecha" in cp, fecha)

    def test_sistema_filas(self):
        cp = analizar(p.sistema(cpu=True, ram=False, disco=True, red=False, unidad="d"))
        self.assertIn("Barra2", cp)
        self.assertNotIn("Barra3", cp)
        self.assertEqual(cp["MedidaDisco"]["Drive"], "D:")
        analizar(p.sistema(False, False, False, False))  # sin filas también es válido

    def test_accesos(self):
        cp = analizar(p.accesos(p.CATALOGO_ACCESOS[:4] + [p.acceso_a_programa(r"C:\Apps\juego.exe")]))
        self.assertEqual(cp["Boton5"]["LeftMouseUpAction"], r'["C:\Apps\juego.exe"]')
        self.assertIn("Rectangle 0.5,0.5,284,68,34", cp["Fondo"]["Shape"])

    def test_nota_escapa_texto(self):
        cp = analizar(p.nota("Hoy", "uno\ndos #tres"))
        self.assertEqual(cp["TextoNota"]["Text"], "uno#CRLF#dos tres")


class Variables(unittest.TestCase):
    def test_editar_conserva_comentarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            tema = Path(tmp)
            ruta = p.asegurar_variables(tema)
            arch = ArchivoVariables(ruta)
            self.assertEqual(arch.obtener("ColorAcento").tipo, "color")
            self.assertEqual(arch.obtener("Fuente").tipo, "fuente")
            self.assertEqual(arch.obtener("FuenteIconos").tipo, "fuente_iconos")
            self.assertIn("Color principal", arch.obtener("ColorAcento").ayuda)
            arch.cambiar("ColorAcento", "1,2,3")
            arch.guardar()
            texto, cod = leer_texto(ruta)
            self.assertEqual(cod, "utf-16")
            self.assertIn("ColorAcento=1,2,3", texto)
            self.assertIn("; Color principal", texto)

    def test_agregar_faltantes_no_duplica(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "@Resources" / "Variables.inc"
            ruta.parent.mkdir()
            ruta.write_text("[Variables]\nColorAcento=1,1,1\n\n[Otra]\nX=1\n", encoding="utf-8")
            p.asegurar_variables(Path(tmp))
            arch = ArchivoVariables(ruta)
            self.assertEqual(arch.obtener("ColorAcento").valor, "1,1,1")
            self.assertIsNotNone(arch.obtener("Fuente"))
            texto, cod = leer_texto(ruta)
            self.assertEqual(cod, "utf-8")
            self.assertLess(texto.index("Fuente="), texto.index("[Otra]"))

    def test_colores(self):
        self.assertEqual(color_a_hex("96,165,250,200"), ("#60a5fa", "200"))
        self.assertEqual(hex_a_color("#60a5fa", "200"), "96,165,250,200")
        self.assertEqual(hex_a_color("#60a5fa", "", "FFFFFF"), "60A5FA")


if __name__ == "__main__":
    unittest.main()
