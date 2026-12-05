"""Leer y editar la sección [Variables] de un archivo de Rainmeter sin romper el resto.

Se conserva todo: comentarios, orden, otras secciones y la codificación.
El comentario que está justo encima de cada variable se usa como ayuda en la interfaz.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .archivos import escribir_texto, leer_texto

_RE_SECCION = re.compile(r"^\s*\[(?P<nombre>[^\]]+)\]\s*$")
_RE_CLAVE = re.compile(r"^(?P<sangria>\s*)(?P<clave>[^;=\s][^=]*?)\s*=(?P<valor>.*)$")
_RE_RGB = re.compile(r"^\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*(\d{1,3})\s*)?$")
_RE_HEX = re.compile(r"^\s*([0-9a-fA-F]{6})([0-9a-fA-F]{2})?\s*$")


@dataclass
class Variable:
    clave: str
    valor: str
    ayuda: str
    linea: int  # índice de la línea en el archivo

    @property
    def tipo(self) -> str:
        nombre = self.clave.lower()
        if _RE_RGB.match(self.valor) and all(int(n) <= 255 for n in _RE_RGB.match(self.valor).groups() if n):
            return "color"
        if _RE_HEX.match(self.valor) and ("color" in nombre or "colour" in nombre):
            return "color"
        if "fuente" in nombre or "font" in nombre:
            # una fuente de íconos (Segoe Fluent Icons...) no se puede cambiar por una de texto:
            # los íconos pasarían a verse como cuadros vacíos
            return "fuente_iconos" if ("icon" in nombre or "glyph" in nombre or "symbol" in nombre) else "fuente"
        if nombre.startswith("@include"):
            return "interno"
        return "texto"


class ArchivoVariables:
    def __init__(self, ruta: Path):
        self.ruta = Path(ruta)
        texto, self.codificacion = leer_texto(self.ruta)
        self.lineas = texto.splitlines()
        self.variables = self._analizar()

    def _analizar(self) -> list[Variable]:
        resultado, en_variables, comentarios = [], False, []
        for i, linea in enumerate(self.lineas):
            m = _RE_SECCION.match(linea)
            if m:
                en_variables = m["nombre"].strip().lower() == "variables"
                comentarios = []
                continue
            if not en_variables:
                continue
            limpia = linea.strip()
            if not limpia:
                comentarios = []
            elif limpia.startswith(";"):
                comentarios.append(limpia.lstrip(";").strip())
            else:
                m = _RE_CLAVE.match(linea)
                if m:
                    var = Variable(m["clave"].strip(), m["valor"].strip(), " ".join(comentarios), i)
                    if var.tipo != "interno":
                        resultado.append(var)
                comentarios = []
        return resultado

    def obtener(self, clave: str) -> Variable | None:
        return next((v for v in self.variables if v.clave.lower() == clave.lower()), None)

    def cambiar(self, clave: str, valor: str) -> None:
        var = self.obtener(clave)
        if var is None:
            raise KeyError(clave)
        m = _RE_CLAVE.match(self.lineas[var.linea])
        self.lineas[var.linea] = f"{m['sangria']}{var.clave}={valor}"
        var.valor = valor

    def agregar_faltantes(self, valores: dict[str, str], encabezado: str) -> list[str]:
        """Añade al final de [Variables] las claves que no existan. Devuelve las añadidas."""
        faltan = {k: v for k, v in valores.items() if self.obtener(k) is None}
        if not faltan:
            return []
        fin = self._fin_seccion_variables()
        nuevas = ["", f"; {encabezado}"] + [f"{k}={v}" for k, v in faltan.items()]
        self.lineas[fin:fin] = nuevas
        self.variables = self._analizar()
        return list(faltan)

    def _fin_seccion_variables(self) -> int:
        inicio = None
        for i, linea in enumerate(self.lineas):
            m = _RE_SECCION.match(linea)
            if m and inicio is not None:
                fin = i
                while fin > inicio and not self.lineas[fin - 1].strip():
                    fin -= 1
                return fin
            if m and m["nombre"].strip().lower() == "variables":
                inicio = i + 1
        if inicio is None:
            self.lineas += ["", "[Variables]"]
            return len(self.lineas)
        fin = len(self.lineas)
        while fin > inicio and not self.lineas[fin - 1].strip():
            fin -= 1
        return fin

    def guardar(self) -> None:
        escribir_texto(self.ruta, "\n".join(self.lineas) + "\n", self.codificacion)


def archivos_de_variables(carpeta_tema: Path) -> list[Path]:
    """Archivos editables de un tema: primero los .inc de @Resources con [Variables];
    si no hay, los .ini de cada widget que tengan su propia sección [Variables]."""
    def tiene_variables(ruta: Path) -> bool:
        try:
            texto, _ = leer_texto(ruta)
        except OSError:
            return False
        return any(_RE_SECCION.match(l) and _RE_SECCION.match(l)["nombre"].strip().lower() == "variables"
                   for l in texto.splitlines())

    recursos = carpeta_tema / "@Resources"
    incs = sorted(p for p in recursos.rglob("*.inc") if tiene_variables(p)) if recursos.is_dir() else []
    if incs:
        return incs
    return sorted((p for p in carpeta_tema.rglob("*.ini")
                   if "@" not in p.relative_to(carpeta_tema).as_posix() and tiene_variables(p)),
                  key=lambda p: str(p).lower())


# ---------------------------------------------------------- utilidades de color

def color_a_hex(valor: str) -> tuple[str, str]:
    """'96,165,250,200' -> ('#60a5fa', '200').  Devuelve (hex, alfa o '')."""
    m = _RE_RGB.match(valor)
    if m:
        r, g, b, a = m.groups()
        return f"#{int(r):02x}{int(g):02x}{int(b):02x}", a or ""
    m = _RE_HEX.match(valor)
    if m:
        return f"#{m.group(1).lower()}", str(int(m.group(2), 16)) if m.group(2) else ""
    return "#ffffff", ""


def hex_a_color(hex_color: str, alfa: str = "", formato_original: str = "") -> str:
    """'#60a5fa' -> '96,165,250' (o hex si el valor original estaba en hex)."""
    h = hex_color.lstrip("#")
    if formato_original and _RE_HEX.match(formato_original) and not _RE_RGB.match(formato_original):
        return h.upper() + (f"{int(alfa):02X}" if alfa else "")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"{r},{g},{b}" + (f",{alfa}" if alfa else "")
