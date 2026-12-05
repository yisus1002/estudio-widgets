"""Leer los errores que Rainmeter escribe en su registro (Rainmeter.log) y explicarlos en español.

Rainmeter solo escribe el archivo si en Rainmeter.ini está «Logging=1».
Formato de cada línea:   ERRO (14:59:58.427) Tema\\Widget\\Widget.ini: Measure=CPUU is not valid in [MedidaX]
(algunos errores, como los de fórmulas, llegan sin el nombre del widget:  «ERRO (…) : Formula: …»)
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .archivos import leer_texto
from .diagnostico import AVISO, ERROR, Problema
from .idioma import t

_RE_LINEA = re.compile(r"^(ERRO|WARN|NOTE|DBUG) \(([\d:.]+)\) (.*?): (.*)$")
TAMANO_MAXIMO = 2 * 1024 * 1024   # si el registro crece más que esto, se vacía


@dataclass
class Entrada:
    nivel: str      # ERRO | WARN | NOTE | DBUG
    hora: str
    archivo: str    # "Tema\\Widget\\Widget.ini" o "" si Rainmeter no lo indica
    mensaje: str


def ruta_registro() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Rainmeter" / "Rainmeter.log"


def registro_activo() -> bool:
    ini = Path(os.environ.get("APPDATA", "")) / "Rainmeter" / "Rainmeter.ini"
    try:
        texto, _ = leer_texto(ini)
    except OSError:
        return False
    return bool(re.search(r"^\s*Logging\s*=\s*1\s*$", texto, re.MULTILINE | re.IGNORECASE))


def activar(rm, listo=None):
    """Enciende «Log to file» en Rainmeter (equivale a la opción del menú de Rainmeter)."""
    ini = Path(os.environ.get("APPDATA", "")) / "Rainmeter" / "Rainmeter.ini"
    rm.bang("!WriteKeyValue", "Rainmeter", "Logging", "1", str(ini))
    rm.refrescar_todo(listo=listo)


def posicion() -> int:
    """Tamaño actual del registro: se lee solo lo que se escriba después."""
    ruta = ruta_registro()
    try:
        tam = ruta.stat().st_size
    except OSError:
        return 0
    if tam > TAMANO_MAXIMO:
        try:
            ruta.write_bytes(b"\xef\xbb\xbf")
            return 3
        except OSError:
            pass
    return tam


def leer_desde(pos: int) -> list[Entrada]:
    try:
        with open(ruta_registro(), "rb") as f:
            f.seek(pos)
            datos = f.read()
    except OSError:
        return []
    texto = datos.decode("utf-8", errors="replace").lstrip("﻿")
    entradas = []
    for linea in texto.splitlines():
        m = _RE_LINEA.match(linea.strip())
        if m:
            entradas.append(Entrada(m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()))
    return entradas


# ------------------------------------------------------------------ traducción
_TRADUCCIONES = [
    (re.compile(r"^(\w+)=(.*) is not valid in \[(.+)\]$"),
     lambda m: t("Rainmeter no acepta «{opcion}={valor}» en [{seccion}].", opcion=m[1], valor=m[2], seccion=m[3])),
    (re.compile(r'^Formula: "(.+)" is unknown: (.+)$'),
     lambda m: t("Fórmula con «{nombre}», que Rainmeter no conoce: {formula}. Si es una medida, en un meter va "
                 "entre corchetes [{nombre}] con DynamicVariables=1.", nombre=m[1], formula=m[2])),
    (re.compile(r"^Formula: (.+)$"), lambda m: t("Error en una fórmula: {detalle}", detalle=m[1])),
    (re.compile(r'^Unable to (?:open|include) (?:file )?"?(.+?)"?$', re.IGNORECASE),
     lambda m: t("No se pudo abrir o incluir el archivo «{archivo}». Revisa la ruta.", archivo=m[1])),
    (re.compile(r"^\[(.+)\]: Invalid MeasureName: (.+)$", re.IGNORECASE),
     lambda m: t("[{seccion}]: MeasureName apunta a «{medida}», que no existe.", seccion=m[1], medida=m[2])),
    (re.compile(r"^Meter style \"?(.+?)\"? does not exist", re.IGNORECASE),
     lambda m: t("El estilo «{estilo}» no existe.", estilo=m[1])),
    (re.compile(r"^\[(.+)\]: Unable to load (?:image|file):? (.+)$", re.IGNORECASE),
     lambda m: t("[{seccion}]: no se pudo cargar la imagen «{imagen}».", seccion=m[1], imagen=m[2])),
    (re.compile(r"^Plugin: \"?(.+?)\"? not found", re.IGNORECASE),
     lambda m: t("No está instalado el plugin «{plugin}».", plugin=m[1])),
]


def traducir(mensaje: str) -> str:
    for patron, texto in _TRADUCCIONES:
        m = patron.match(mensaje)
        if m:
            return texto(m)
    return t("Rainmeter dice: {mensaje}", mensaje=mensaje)


# ------------------------------------------------------------------ problemas
def problemas_de(entradas: list[Entrada], archivo_relativo: str, lineas: list[str]) -> list[Problema]:
    """Convierte las entradas del registro que corresponden a este archivo en problemas del editor.
    archivo_relativo: ruta respecto a la carpeta de skins, p. ej. «Moderno\\Sistema\\Sistema.ini»."""
    objetivo = archivo_relativo.lower().replace("/", "\\")
    resultado, vistos = [], set()
    for e in entradas:
        if e.nivel not in ("ERRO", "WARN"):
            continue
        propio = e.archivo.lower() == objetivo
        if not propio and e.archivo:
            continue
        fila = _ubicar(e.mensaje, lineas)
        if not propio and fila is None:
            continue           # error sin widget indicado que no se reconoce en este archivo
        clave = (fila, e.mensaje)
        if clave in vistos:
            continue
        vistos.add(clave)
        f = fila or 0
        resultado.append(Problema(f, 0, len(lineas[f]) if f < len(lineas) else 0,
                                  ERROR if e.nivel == "ERRO" else AVISO, traducir(e.mensaje), "rainmeter"))
    return resultado


def _ubicar(mensaje: str, lineas: list[str]) -> int | None:
    """Intenta encontrar la línea del archivo a la que se refiere un mensaje del registro."""
    m = re.match(r"^(\w+)=(.*) is not valid in \[(.+)\]$", mensaje)
    if m:
        dentro = _fila_de_seccion(lineas, m[3])
        if dentro is not None:
            for i in range(dentro + 1, len(lineas)):
                if lineas[i].strip().startswith("["):
                    break
                if re.match(rf"^\s*{re.escape(m[1])}\s*=", lineas[i], re.IGNORECASE):
                    return i
            return dentro
    m = re.match(r'^Formula: "(.+)" is unknown: (.+)$', mensaje)
    if m:
        expresion = m[2].strip()
        for i, l in enumerate(lineas):
            if expresion in l:
                return i
        # sin la expresión exacta (Rainmeter ya reemplazó las #variables#): buscar el nombre dentro de
        # paréntesis, saltando Formula= e IfCondition=, donde usar el nombre de una medida sí es válido
        for i, l in enumerate(lineas):
            if l.strip().startswith(";") or re.match(r"^\s*(Formula|IfCondition\d*)\s*=", l, re.IGNORECASE):
                continue
            if re.search(rf"\(.*\b{re.escape(m[1])}\b", l):
                return i
        return None
    m = re.search(r"\[([^\]]+)\]", mensaje)
    if m:
        return _fila_de_seccion(lineas, m[1])
    return None


def _fila_de_seccion(lineas: list[str], nombre: str) -> int | None:
    for i, l in enumerate(lineas):
        if l.strip().lower() == f"[{nombre.lower()}]":
            return i
    return None
