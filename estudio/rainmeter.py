"""Todo lo que habla con Rainmeter: rutas, estado de los widgets y comandos (bangs)."""
from __future__ import annotations

import configparser
import os
import queue
import subprocess
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .archivos import leer_texto

CREATE_NO_WINDOW = 0x08000000


# ----------------------------------------------------------------- rutas

def buscar_ejecutable() -> Path | None:
    candidatos = [
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Rainmeter" / "Rainmeter.exe",
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Rainmeter" / "Rainmeter.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Rainmeter" / "Rainmeter.exe",
    ]
    return next((c for c in candidatos if c.is_file()), None)


def ruta_configuracion() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Rainmeter" / "Rainmeter.ini"


def _leer_ini(ruta: Path) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None, strict=False, comment_prefixes=(";",))
    cp.optionxform = str  # respetar mayúsculas
    if ruta.is_file():
        texto, _ = leer_texto(ruta)
        try:
            cp.read_string(texto)
        except configparser.Error:
            pass
    return cp


def ruta_skins() -> Path:
    cp = _leer_ini(ruta_configuracion())
    valor = cp.get("Rainmeter", "SkinPath", fallback="").strip()
    if valor:
        return Path(valor)
    return Path.home() / "Documents" / "Rainmeter" / "Skins"


# --------------------------------------------------------------- modelo

@dataclass
class Widget:
    config: str            # p. ej. "Moderno\\Reloj"  (así lo llama Rainmeter)
    carpeta: Path
    variantes: list[str]   # archivos .ini de la carpeta, en orden alfabético
    activo: int = 0        # 0 = apagado; n = variante n (1-based), como Rainmeter

    @property
    def nombre(self) -> str:
        return self.config.split("\\", 1)[1] if "\\" in self.config else self.config

    @property
    def variante_activa(self) -> str | None:
        if 1 <= self.activo <= len(self.variantes):
            return self.variantes[self.activo - 1]
        return None


@dataclass
class Tema:
    nombre: str
    carpeta: Path
    widgets: list[Widget] = field(default_factory=list)

    @property
    def recursos(self) -> Path:
        return self.carpeta / "@Resources"


def estados_activos() -> dict[str, int]:
    cp = _leer_ini(ruta_configuracion())
    estados = {}
    for seccion in cp.sections():
        if seccion == "Rainmeter":
            continue
        try:
            estados[seccion.lower()] = int(cp.get(seccion, "Active", fallback="0") or 0)
        except ValueError:
            estados[seccion.lower()] = 0
    return estados


def ajustes_widget(config: str) -> dict[str, str]:
    """Ajustes del widget en el escritorio (AlwaysOnTop, AlphaValue, Draggable…), claves en minúsculas."""
    cp = _leer_ini(ruta_configuracion())
    for seccion in cp.sections():
        if seccion.lower() == config.lower():
            return {k.lower(): v for k, v in cp.items(seccion)}
    return {}


def listar_temas() -> list[Tema]:
    raiz = ruta_skins()
    if not raiz.is_dir():
        return []
    estados = estados_activos()
    temas = []
    for carpeta in sorted(p for p in raiz.iterdir() if p.is_dir() and not p.name.startswith("@")):
        tema = Tema(carpeta.name, carpeta)
        for actual, dirs, archivos in os.walk(carpeta):
            dirs[:] = sorted(d for d in dirs if not d.startswith("@"))
            inis = sorted((a for a in archivos if a.lower().endswith(".ini")), key=str.lower)
            if not inis:
                continue
            config = str(Path(actual).relative_to(raiz))
            tema.widgets.append(Widget(config, Path(actual), inis, estados.get(config.lower(), 0)))
        if tema.widgets:
            temas.append(tema)
    return temas


# -------------------------------------------------------------- comandos

class Rainmeter:
    """Envía bangs a Rainmeter en un hilo aparte, en orden, sin congelar la interfaz."""

    def __init__(self, ejecutable: Path | None = None):
        self.ejecutable = ejecutable or buscar_ejecutable()
        self._cola: queue.Queue = queue.Queue()
        threading.Thread(target=self._trabajar, daemon=True).start()

    @property
    def instalado(self) -> bool:
        return self.ejecutable is not None

    def _trabajar(self):
        while True:
            args, listo = self._cola.get()
            try:
                subprocess.run([str(self.ejecutable), *args], creationflags=CREATE_NO_WINDOW, timeout=30)
            except Exception:
                pass
            if listo:
                listo()

    def bang(self, *args: str, listo=None):
        if self.instalado:
            self._cola.put((args, listo))

    # atajos con nombre en español
    def activar(self, config: str, archivo: str, listo=None):
        self.bang("!ActivateConfig", config, archivo, listo=listo)

    def aplicar(self, config: str, archivo: str, listo=None):
        """Muestra el widget con ese archivo: si ya está encendido así, lo recarga (!ActivateConfig no lo
        hace: solo avisa «is already active»); si no, lo enciende."""
        variantes = sorted((p.name for p in (ruta_skins() / config).glob("*.ini")), key=str.lower)
        activo = estados_activos().get(config.lower(), 0)
        if 1 <= activo <= len(variantes) and variantes[activo - 1].lower() == archivo.lower():
            self.refrescar(config, listo=listo)
        else:
            self.activar(config, archivo, listo=listo)

    def desactivar(self, config: str, listo=None):
        self.bang("!DeactivateConfig", config, listo=listo)

    def refrescar(self, config: str, listo=None):
        self.bang("!Refresh", config, listo=listo)

    def refrescar_todo(self, listo=None):
        self.bang("!RefreshApp", listo=listo)

    def mover(self, config: str, x: int, y: int, listo=None):
        self.bang("!Move", str(x), str(y), config, listo=listo)
