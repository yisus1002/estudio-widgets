"""Pruebas del editor (colores, ayuda) y de los respaldos."""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from estudio import respaldos
from estudio.editor import ayuda_para, tokens


def etiquetas(linea):
    return {(e, linea[i:f]) for e, i, f in tokens(linea)}


class Colores(unittest.TestCase):
    def test_tipos_de_linea(self):
        self.assertEqual(etiquetas("; nota"), {("comentario", "; nota")})
        self.assertEqual(etiquetas("[MedidaCPU]"), {("seccion", "[MedidaCPU]")})
        self.assertEqual(etiquetas("Meter=String"), {("clave", "Meter"), ("tipo", "String")})
        self.assertEqual(etiquetas("FontColor=#ColorTexto#"), {("clave", "FontColor"), ("variable", "#ColorTexto#")})
        self.assertIn(("bang", "[!SetOption"), etiquetas('IfTrueAction=[!SetOption X Text "a"]'))
        self.assertEqual(etiquetas("texto suelto"), set())


class Ayuda(unittest.TestCase):
    def test_ayuda(self):
        self.assertIn("Tamaño de la letra", ayuda_para("FontSize=14"))
        self.assertIn("Condición", ayuda_para("IfCondition2=(A > 1)"))   # sin el número final
        self.assertIn("procesador", ayuda_para("Measure=CPU"))           # ayuda del tipo
        self.assertIn("Ajustes generales", ayuda_para("[Rainmeter]"))
        self.assertIn("Comentario", ayuda_para("; hola"))
        self.assertEqual(ayuda_para("ClaveInventada=1"), "")


class Respaldos(unittest.TestCase):
    def test_respaldar_y_listar(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {"LOCALAPPDATA": str(Path(tmp) / "local")}):
            base = Path(tmp) / "Skins"
            archivo = base / "Tema" / "Reloj" / "Reloj.ini"
            archivo.parent.mkdir(parents=True)
            archivo.write_text("v1", encoding="utf-8")
            copia1 = respaldos.respaldar(archivo, base)
            archivo.write_text("v2", encoding="utf-8")
            copia2 = respaldos.respaldar(archivo, base)
            self.assertNotEqual(copia1, copia2)
            self.assertNotIn(str(base), str(copia1))           # fuera de la carpeta de skins
            lista = respaldos.listar(archivo, base)
            self.assertEqual([p.read_text() for p in lista], ["v2", "v1"])  # más reciente primero
            with mock.patch.object(respaldos, "MAXIMO_POR_ARCHIVO", 2):
                time.sleep(0.01)
                respaldos.respaldar(archivo, base)
                self.assertEqual(len(respaldos.listar(archivo, base)), 2)


if __name__ == "__main__":
    unittest.main()
