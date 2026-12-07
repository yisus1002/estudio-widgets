"""Lectura y escritura de archivos de texto respetando la codificación.

Rainmeter lee bien UTF-16 LE (con BOM), que es lo único que garantiza
tildes y eñes. Los archivos que crea este programa se guardan así; los que
ya existen se reescriben con la misma codificación que tenían.
"""
from __future__ import annotations

import time
from pathlib import Path

UTF16 = "utf-16"  # Python escribe UTF-16 LE con BOM en Windows


def detectar_codificacion(datos: bytes) -> str:
    if datos.startswith(b"\xff\xfe") or datos.startswith(b"\xfe\xff"):
        return UTF16
    if datos.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    try:
        datos.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def leer_texto(ruta: Path) -> tuple[str, str]:
    """Devuelve (texto, codificacion)."""
    datos = con_reintentos(Path(ruta).read_bytes)      # Rainmeter lo bloquea un instante al cargarlo
    cod = detectar_codificacion(datos)
    return datos.decode(cod), cod


def escribir_texto(ruta: Path, texto: str, codificacion: str = UTF16) -> None:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # newline="" + \r\n explícito: Rainmeter es un programa de Windows
    texto = texto.replace("\r\n", "\n").replace("\n", "\r\n")
    def escribir():
        with open(ruta, "w", encoding=codificacion, newline="") as f:
            f.write(texto)
    con_reintentos(escribir)


def con_reintentos(accion, intentos: int = 15, pausa: float = 0.1):
    """Rainmeter bloquea el .ini un instante mientras lo carga (justo después de encender o
    recargar un skin): si Windows niega el acceso, se espera un poco y se vuelve a intentar."""
    for i in range(intentos):
        try:
            return accion()
        except PermissionError:
            if i == intentos - 1:
                raise
            time.sleep(pausa)
