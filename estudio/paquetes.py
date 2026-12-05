"""Exportar un tema como paquete .rmskin (el instalador de Rainmeter) y mandar temas o widgets a la Papelera.

Un .rmskin es un .zip con esta forma:
    RMSKIN.ini                      datos del paquete ([rmskin] Name, Author, Version, Load…)
    Skins\\MiTema\\…                 la carpeta del tema
    Layouts\\MiTema\\Rainmeter.ini   (opcional) la disposición de los widgets
y al final, pegado después del zip, un pie de 16 bytes que Rainmeter exige:
    tamaño del zip (8 bytes, little endian) + un byte 0 + "RMSKIN\\0"
Sin ese pie, Rainmeter no lo acepta (es su forma de exigir que el paquete se haga bien).
"""
from __future__ import annotations

import ctypes
import io
import re
import struct
import zipfile
from ctypes import wintypes
from pathlib import Path

from .archivos import leer_texto
from .idioma import t

PIE = b"\x00RMSKIN\x00"
VERSION_MINIMA = "4.5.0"

# plugins que vienen con Rainmeter (no hace falta incluirlos)
PLUGINS_INCLUIDOS = {p.lower() for p in (
    "ActionTimer AdvancedCPU AudioLevel CoreTemp FileView FolderInfo InputText iTunesPlugin MediaKey NowPlaying "
    "PingPlugin PowerPlugin Process QuotePlugin RecycleManager ResMon RunCommand SpeedFanPlugin SysInfo "
    "UsageMonitor WebParser WifiStatus Win7AudioPlugin WindowMessagePlugin").split()}


# ------------------------------------------------------------------ análisis
def plugins_externos(carpeta_tema: Path) -> list[str]:
    """Plugins que usa el tema y que no vienen con Rainmeter (quien lo instale tendría que tenerlos)."""
    externos = set()
    for archivo in carpeta_tema.rglob("*"):
        if archivo.suffix.lower() not in (".ini", ".inc"):
            continue
        try:
            texto, _ = leer_texto(archivo)
        except OSError:
            continue
        for m in re.finditer(r"^\s*Plugin\s*=\s*(.+?)\s*$", texto, re.MULTILINE | re.IGNORECASE):
            nombre = re.sub(r"(?i)^plugins[\\/]", "", m[1].strip().strip('"'))
            nombre = re.sub(r"(?i)\.dll$", "", nombre)
            if nombre and "#" not in nombre and nombre.lower() not in PLUGINS_INCLUIDOS:
                externos.add(nombre)
    return sorted(externos, key=str.lower)


def archivos_del_tema(carpeta_tema: Path) -> list[Path]:
    return sorted((p for p in carpeta_tema.rglob("*") if p.is_file()), key=lambda p: str(p).lower())


def texto_layout(nombre_tema: str, texto_rainmeter_ini: str) -> str:
    """Disposición con los widgets del tema que están encendidos ahora (posición, capa, etc.)."""
    # se lee a mano: el Rainmeter.ini real puede traer cosas que configparser no acepta (p. ej. «[]»)
    secciones: dict[str, list[tuple[str, str]]] = {}
    actual = None
    for linea in texto_rainmeter_ini.replace("\r\n", "\n").split("\n"):
        m = re.match(r"^\s*\[(.*)\]\s*$", linea)
        if m:
            actual = m[1].strip()
            secciones.setdefault(actual, [])
            continue
        m = re.match(r"^\s*([^;=\s][^=]*?)\s*=\s*(.*?)\s*$", linea)
        if m and actual:
            secciones[actual].append((m[1], m[2]))
    lineas = ["[Rainmeter]", ""]
    prefijo = nombre_tema.lower() + "\\"
    for seccion, claves in secciones.items():
        if not (seccion.lower() == nombre_tema.lower() or seccion.lower().startswith(prefijo)):
            continue
        activo = next((v for k, v in claves if k.lower() == "active"), "0").strip()
        if activo in ("", "0"):
            continue
        lineas.append(f"[{seccion}]")
        lineas += [f"{k}={v}" for k, v in claves]
        lineas.append("")
    return "\n".join(lineas)


def texto_rmskin_ini(nombre: str, autor: str, version: str, carga: str | None = None,
                     tipo_carga: str = "Skin", archivos_variables: list[str] = ()) -> str:
    lineas = ["[rmskin]", f"Name={nombre}", f"Author={autor}", f"Version={version}"]
    if carga:
        lineas += [f"LoadType={tipo_carga}", f"Load={carga}"]
    if archivos_variables:
        lineas.append("VariableFiles=" + "|".join(archivos_variables))
    lineas += [f"MinimumRainmeter={VERSION_MINIMA}", "MinimumWindows=5.1", ""]
    return "\r\n".join(lineas)


# ------------------------------------------------------------------ exportar
def exportar(carpeta_tema: Path, destino: Path, nombre: str, autor: str, version: str,
             cargar: str | None = None, layout: str | None = None) -> Path:
    """Crea el .rmskin.
    cargar: widget a mostrar al instalar, p. ej. «MiTema\\Reloj\\Reloj.ini» (o None).
    layout: texto de una disposición (Rainmeter.ini) a incluir; si se da, se carga ella al instalar
            en vez de un solo widget."""
    tema = carpeta_tema.name
    variables = carpeta_tema / "@Resources" / "Variables.inc"
    archivos_variables = [f"{tema}\\@Resources\\Variables.inc"] if variables.is_file() else []
    if layout is not None:
        ini = texto_rmskin_ini(nombre, autor, version, tema, "Layout", archivos_variables)
    else:
        ini = texto_rmskin_ini(nombre, autor, version, cargar, "Skin", archivos_variables)

    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED, allowZip64=False) as z:
        z.writestr("RMSKIN.ini", "﻿".encode("utf-16-le") + ini.encode("utf-16-le"))
        for archivo in archivos_del_tema(carpeta_tema):
            relativo = archivo.relative_to(carpeta_tema).as_posix()
            z.write(archivo, f"Skins/{tema}/{relativo}")
        if layout is not None:
            z.writestr(f"Layouts/{tema}/Rainmeter.ini",
                       "﻿".encode("utf-16-le") + layout.replace("\n", "\r\n").encode("utf-16-le"))
    datos = memoria.getvalue()
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(datos + struct.pack("<Q", len(datos)) + PIE)
    return destino


def leer_rmskin(ruta: Path) -> tuple[str, list[str]]:
    """Comprueba que el paquete sea válido para Rainmeter. Devuelve (RMSKIN.ini, archivos)."""
    datos = Path(ruta).read_bytes()
    if len(datos) < 16 or datos[-8:] != PIE:
        raise ValueError(t("Falta el pie «RMSKIN» al final del archivo."))
    tamano = struct.unpack("<Q", datos[-16:-8])[0]
    if tamano != len(datos) - 16:
        raise ValueError(t("El tamaño anotado en el pie no coincide con el del zip."))
    with zipfile.ZipFile(io.BytesIO(datos[:tamano])) as z:
        nombres = z.namelist()
        ini = z.read("RMSKIN.ini").decode("utf-16")
    return ini, nombres


# ------------------------------------------------------------------ papelera
def rutas_de_widget(tema, widget) -> list[Path]:
    """Qué hay que borrar para eliminar un widget: su carpeta, salvo que esa carpeta sea la del tema
    o contenga otros widgets (entonces solo sus .ini)."""
    contiene_otros = any(w is not widget and widget.carpeta in w.carpeta.parents for w in tema.widgets)
    if widget.carpeta == tema.carpeta or contiene_otros:
        return [widget.carpeta / v for v in widget.variantes]
    return [widget.carpeta]


class _SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL),
                ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]


def a_papelera(rutas: list[Path]) -> None:
    """Manda archivos o carpetas a la Papelera de reciclaje (se pueden recuperar desde ahí)."""
    rutas = [str(Path(r).resolve()) for r in rutas if Path(r).exists()]
    if not rutas:
        return
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 0x4, 0x10, 0x40, 0x400
    op = _SHFILEOPSTRUCTW(None, FO_DELETE, "\0".join(rutas) + "\0\0", None,
                          FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI, False, None, None)
    resultado = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if resultado != 0 or op.fAnyOperationsAborted:
        raise OSError(t("Windows no pudo mover a la Papelera (código {codigo}). "
                        "¿Hay algún archivo abierto en otro programa?", codigo=resultado))
    restantes = [r for r in rutas if Path(r).exists()]
    if restantes:
        raise OSError(t("No se pudo mover a la Papelera: {rutas}", rutas=", ".join(restantes)))


def carpeta_escritorio() -> Path:
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf) == 0 and buf.value:
        return Path(buf.value)
    return Path.home()
