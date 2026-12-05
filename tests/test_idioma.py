"""Idioma: cada texto marcado con t("…") tiene su inglés, con los mismos {datos}."""
import ast
import json
import os
import re
import string
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from estudio import idioma
from estudio.idioma import t

CARPETA = Path(__file__).resolve().parent.parent / "estudio"


def textos_marcados():
    """(archivo, línea, texto) de cada llamada t("literal") en el código."""
    for archivo in sorted(CARPETA.rglob("*.py")):
        if "traducciones" in archivo.parts:
            continue
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Name) and nodo.func.id == "t" and nodo.args:
                yield archivo.name, nodo.lineno, nodo.args[0]


def campos(texto):
    return {c for _, c, _, _ in string.Formatter().parse(texto) if c}


class Idioma(unittest.TestCase):
    def tearDown(self):
        idioma._actual = None

    def test_todo_texto_marcado_tiene_ingles(self):
        tabla = idioma.tabla()
        faltan, mal_hechos, distintos = [], [], []
        for archivo, linea, arg in textos_marcados():
            if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
                mal_hechos.append(f"{archivo}:{linea}")      # t(f"…") o t(variable): no se puede traducir
                continue
            if arg.value not in tabla:
                faltan.append(f"{archivo}:{linea} {arg.value!r}")
            elif campos(arg.value) != campos(tabla[arg.value]):
                distintos.append(f"{archivo}:{linea} {arg.value!r}")
        self.assertEqual(mal_hechos, [], "t() necesita un texto literal; los datos van como {nombre}")
        self.assertEqual(faltan, [], "textos sin inglés en estudio/traducciones")
        self.assertEqual(distintos, [], "el inglés no tiene los mismos {datos} que el español")

    def test_traducciones_sin_huerfanas_ni_vacias(self):
        usados = {a.value for _, _, a in textos_marcados() if isinstance(a, ast.Constant)}
        tabla = idioma.tabla()
        self.assertEqual([k for k, v in tabla.items() if not v.strip()], [])
        sobran = sorted(k for k in tabla if k not in usados and not k.startswith("@"))
        self.assertEqual(sobran, [], "traducciones que ya no usa ningún t()")

    def test_un_mismo_texto_se_traduce_igual_en_todas_las_tablas(self):
        import estudio.traducciones as tr
        for nombre in ("EN", "VALORES"):
            vistos, distintos = {}, []
            for modulo in vars(tr).values():
                for clave, ingles in getattr(modulo, nombre, {}).items() if hasattr(modulo, "__file__") else ():
                    if vistos.setdefault(clave, ingles) != ingles:
                        distintos.append(f"{nombre}: {clave!r} → {vistos[clave]!r} / {ingles!r}")
            self.assertEqual(distintos, [], "dos tablas traducen distinto el mismo texto")

    def test_t_en_cada_idioma(self):
        idioma.fijar("es")
        self.assertEqual(t("Texto sin traducción {x}", x=1), "Texto sin traducción 1")
        idioma.fijar("en")
        with mock.patch.dict(idioma.tabla(), {"Hola, {nombre}": "Hi, {nombre}"}):
            self.assertEqual(t("Hola, {nombre}", nombre="Ana"), "Hi, Ana")
        self.assertEqual(t("No está en la tabla"), "No está en la tabla")

    def test_guardar_y_leer(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"LOCALAPPDATA": tmp}):
            os.environ.pop("ESTUDIO_IDIOMA", None)
            self.assertIsNone(idioma.guardado())
            idioma.guardar("en")
            self.assertEqual(json.loads(idioma.ruta_ajustes().read_text(encoding="utf-8")), {"idioma": "en"})
            idioma._actual = None
            self.assertEqual(idioma.idioma(), "en")
            with self.assertRaises(ValueError):
                idioma.guardar("fr")


if __name__ == "__main__":
    unittest.main()
