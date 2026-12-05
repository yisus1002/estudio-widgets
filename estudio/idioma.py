"""Idioma de la interfaz: español (el original del código) o inglés.

Los textos se escriben en español dentro de t("…"); en inglés se buscan en estudio/traducciones.
Si un texto lleva datos, van como {nombre} y se pasan a t(): t("Hola, {nombre}", nombre=x).
Los valores de catálogos que llegan en variables se muestran con tv(valor).
El idioma se decide al arrancar (ajuste guardado o, si no hay, el de Windows) y no cambia
hasta reiniciar la app. Las claves internas (datos, formas, íconos…) siguen en español: solo
cambia lo que se muestra.
"""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path

IDIOMAS = {"es": "Español", "en": "English"}
_actual: str | None = None
_tabla: dict[str, str] | None = None


def ruta_ajustes() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "EstudioWidgets" / "ajustes.json"


def _ajustes() -> dict:
    try:
        datos = json.loads(ruta_ajustes().read_text(encoding="utf-8"))
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardado() -> str | None:
    codigo = _ajustes().get("idioma")
    return codigo if codigo in IDIOMAS else None


def guardar(codigo: str) -> None:
    """Guarda el idioma elegido; se aplica la próxima vez que se abra la app."""
    if codigo not in IDIOMAS:
        raise ValueError(codigo)
    datos = _ajustes()
    datos["idioma"] = codigo
    ruta = ruta_ajustes()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def del_sistema() -> str:
    """«es» si Windows está en español (cualquier país), si no «en»."""
    try:
        return "es" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0A else "en"
    except (AttributeError, OSError):
        return "es"


def idioma() -> str:
    global _actual
    if _actual is None:
        _actual = os.environ.get("ESTUDIO_IDIOMA") if os.environ.get("ESTUDIO_IDIOMA") in IDIOMAS else None
        _actual = _actual or guardado() or del_sistema()
    return _actual


def fijar(codigo: str) -> None:
    """Cambia el idioma en esta sesión (para pruebas y capturas)."""
    global _actual
    if codigo not in IDIOMAS:
        raise ValueError(codigo)
    _actual = codigo


def tabla() -> dict[str, str]:
    global _tabla
    if _tabla is None:
        from .traducciones import EN
        _tabla = EN
    return _tabla


def t(texto: str, /, **datos) -> str:
    salida = texto if idioma() == "es" else tabla().get(texto, texto)
    return salida.format(**datos) if datos else salida


def tv(valor: str) -> str:
    """Traduce un valor de un catálogo (nombre de dato, forma, unidad, ícono…) que llega en una variable.
    Su inglés va en VALORES de estudio/traducciones/<módulo>.py; si no está, queda igual."""
    if idioma() == "es":
        return valor
    from .traducciones import VALORES
    return VALORES.get(valor, valor)


def desde_mostrado(mostrado: str, valores) -> str:
    """El valor original (español) que corresponde a un texto mostrado con tv(); para menús."""
    return next((v for v in valores if tv(v) == mostrado), mostrado)
