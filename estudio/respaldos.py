"""Copias de seguridad automáticas antes de guardar un archivo desde el editor.

Se guardan fuera de la carpeta de skins (para que Rainmeter no las vea), en
%LOCALAPPDATA%\\EstudioWidgets\\respaldos\\<ruta del archivo>\\AAAA-MM-DD_HH-MM-SS.<ext>
"""
from __future__ import annotations

import os
import shutil
from datetime import datetime
from pathlib import Path

MAXIMO_POR_ARCHIVO = 20


def carpeta_raiz() -> Path:
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "EstudioWidgets" / "respaldos"


def _carpeta_de(archivo: Path, base: Path) -> Path:
    try:
        relativa = Path(archivo).resolve().relative_to(Path(base).resolve())
    except ValueError:
        relativa = Path(Path(archivo).name)
    return carpeta_raiz() / relativa


def respaldar(archivo: Path, base: Path) -> Path | None:
    """Copia el archivo tal como está ahora en disco. Devuelve la ruta de la copia."""
    archivo = Path(archivo)
    if not archivo.is_file():
        return None
    carpeta = _carpeta_de(archivo, base)
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{datetime.now():%Y-%m-%d_%H-%M-%S}{archivo.suffix}"
    n = 1
    while destino.exists():
        destino = carpeta / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{n}{archivo.suffix}"
        n += 1
    shutil.copy2(archivo, destino)
    for viejo in listar(archivo, base)[MAXIMO_POR_ARCHIVO:]:
        viejo.unlink(missing_ok=True)
    return destino


def listar(archivo: Path, base: Path) -> list[Path]:
    """Respaldos de un archivo, del más reciente al más antiguo."""
    carpeta = _carpeta_de(archivo, base)
    if not carpeta.is_dir():
        return []
    return sorted((p for p in carpeta.iterdir() if p.is_file()), key=lambda p: p.name, reverse=True)
