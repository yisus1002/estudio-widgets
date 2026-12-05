"""Traducciones al inglés, una tabla por módulo (importadas a mano para que PyInstaller las incluya)."""
from . import app
from . import vista_lienzo
from . import vista_dialogos
from . import vista_iconos
from . import editor
from . import autocompletar
from . import piezas
from . import iconos
from . import contornos
from . import medidores
from . import plantillas
from . import lienzo
from . import diagnostico
from . import registro
from . import paquetes
from . import conexion_ia
from . import rainmeter
from . import asistente

EN: dict[str, str] = {}      # textos fijos: t("…")
VALORES: dict[str, str] = {}  # valores de catálogos: tv(variable)
for _modulo in (app, vista_lienzo, vista_dialogos, vista_iconos, editor, autocompletar, piezas, iconos, contornos, medidores, plantillas, lienzo, diagnostico, registro, paquetes, conexion_ia, rainmeter, asistente):
    EN.update(_modulo.EN)
    VALORES.update(getattr(_modulo, "VALORES", {}))
