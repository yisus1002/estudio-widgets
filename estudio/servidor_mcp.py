"""Servidor MCP de Estudio de Widgets: herramientas para que una IA arme widgets de Rainmeter.

Corre en el equipo (stdio), sin internet ni cuentas. Cualquier cliente MCP lo puede usar
(Claude Desktop, Claude Code, Cursor, VS Code…). Las respuestas son resúmenes cortos para
gastar pocos tokens; la lógica es la misma del lienzo, con respaldo antes de cada cambio.
"""
from __future__ import annotations

import functools

from mcp.server.mcpserver import Image, MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import __version__, asistente, contornos, medidores

INSTRUCCIONES = f"""Arma y cambia widgets de Rainmeter en este equipo.
- Empieza con listar_temas y ver_widget; los widgets se nombran «Tema\\Widget».
- Datos: {asistente.DATOS}.
- Colores: «R,G,B» o «R,G,B,Alfa» (0-255), o una variable del tema como #ColorAcento#.
- Formas: {", ".join(contornos.GALERIA)}. Arcos de medidor: {", ".join(medidores.ARCOS)}.
- Cada cambio se guarda con respaldo y se ve al instante si el widget está encendido; deshacer lo revierte.
- Usa captura solo para revisar el resultado final o si el usuario quiere verlo (gasta más tokens)."""

servidor = MCPServer("estudio-widgets", title="Estudio de Widgets", version=__version__,
                     instructions=INSTRUCCIONES)


def _herramienta(funcion):
    """Convierte los errores esperables en mensajes claros para la IA."""
    @functools.wraps(funcion)
    def envoltura(*args, **kwargs):
        try:
            return funcion(*args, **kwargs)
        except asistente.ErrorAsistente as e:
            raise ToolError(str(e)) from None
        except (OSError, ValueError, KeyError) as e:
            raise ToolError(f"No se pudo: {e}") from None
    servidor.tool(structured_output=False)(envoltura)
    _compactar(servidor._tool_manager.get_tool(funcion.__name__).parameters)
    return envoltura


def _compactar(esquema):
    """Quita del esquema lo que no aporta (títulos, «o null», «default null»): la definición de las
    herramientas viaja en cada conversación, así que cada palabra de menos son tokens de menos."""
    if isinstance(esquema, dict):
        esquema.pop("title", None)
        opciones = esquema.get("anyOf")
        if isinstance(opciones, list):
            sin_null = [o for o in opciones if o != {"type": "null"}]
            if len(sin_null) == 1 and len(sin_null) < len(opciones):
                del esquema["anyOf"]
                esquema.update(sin_null[0])
        if "default" in esquema and esquema["default"] is None:
            del esquema["default"]
        for v in list(esquema.values()):
            _compactar(v)
    elif isinstance(esquema, list):
        for v in esquema:
            _compactar(v)


@_herramienta
def listar_temas() -> str:
    """Temas y widgets instalados (cuáles están encendidos)."""
    return asistente.listar()


@_herramienta
def ver_widget(widget: str) -> str:
    """Resumen de un widget: tamaño y piezas (nombre, tipo, dato, posición). Úsalo antes de cambiar algo."""
    return asistente.resumen(asistente.abrir(widget))


@_herramienta
def crear_widget(tema: str, nombre: str, ancho: int = 300, alto: int = 170, tarjeta: bool = True) -> str:
    """Crea un widget vacío (con tarjeta de fondo y título) y lo enciende. Si el tema no existe, lo crea."""
    return asistente.crear_widget(tema, nombre, ancho, alto, tarjeta)


@_herramienta
def agregar(widget: str, tipo: str, x: int | None = None, y: int | None = None, dato: str | None = None,
            texto: str | None = None, forma: str | None = None, icono: str | None = None,
            etiqueta: str | None = None, tamano: float | None = None, ancho: float | None = None,
            alto: float | None = None) -> str:
    """Agrega una pieza. tipo: texto (texto, tamano), dato (dato, tamano; texto = lo que va antes del valor),
    barra (dato, ancho, alto), medidor (dato, etiqueta, tamano = radio), icono (icono = palabra en español,
    p. ej. «música»), forma (forma, ancho, alto). Sin x/y queda debajo de la última pieza."""
    return asistente.agregar(widget, tipo, x, y, dato, texto, forma, icono, etiqueta, tamano, ancho, alto)


@_herramienta
def cambiar(widget: str, pieza: str, x: float | None = None, y: float | None = None,
            mover_x: float | None = None, mover_y: float | None = None, color: str | None = None,
            color_fondo: str | None = None, texto: str | None = None, tamano: float | None = None,
            dato: str | None = None, ancho: float | None = None, alto: float | None = None,
            forma: str | None = None, negrita: bool | None = None, alineacion: str | None = None,
            oculto: bool | None = None, etiqueta: str | None = None, aguja: str | None = None,
            grosor: float | None = None, inicio: float | None = None, recorrido: float | None = None,
            marcas: int | None = None, brillo: bool | None = None, icono: str | None = None,
            opciones: dict[str, str] | None = None) -> str:
    """Cambia una pieza; solo lo que pases. Comunes: x, y, mover_x, mover_y, color, oculto.
    Texto: texto (%1 = el valor), tamano, negrita, alineacion (izquierda/centro/derecha), dato («ninguno» = fijo).
    Forma: forma (de la galería), ancho, alto, color = relleno, color_fondo = borde.
    Barra: dato, color, color_fondo, ancho, alto.
    Medidor: dato, color = anillo, color_fondo = pista, tamano = radio, grosor, forma = arco, inicio y recorrido
    (grados; 0 = derecha, como el reloj), marcas, brillo, etiqueta («» la quita), aguja (dato o «» para quitarla).
    opciones: otras claves de Rainmeter {"Clave": "valor"} («» la borra)."""
    return asistente.cambiar(widget, pieza, x, y, mover_x, mover_y, color, color_fondo, texto, tamano, dato,
                             ancho, alto, forma, negrita, alineacion, oculto, etiqueta, aguja, grosor, inicio,
                             recorrido, marcas, brillo, icono, opciones)


@_herramienta
def borrar(widget: str, pieza: str) -> str:
    """Elimina una pieza (un medidor se borra entero). Las medidas que quedan sin uso se borran también."""
    return asistente.borrar(widget, pieza)


@_herramienta
def deshacer(widget: str) -> str:
    """Revierte el último cambio guardado en ese widget (se puede repetir)."""
    return asistente.deshacer(widget)


@_herramienta
def colores_tema(tema: str, cambiar_a: dict[str, str] | None = None) -> str:
    """Variables de colores y letras del tema (valen para todos sus widgets). cambiar_a: {"ColorAcento": "52,211,153"}."""
    return asistente.colores_tema(tema, cambiar_a)


@_herramienta
def ver_codigo(widget: str, pieza: str | None = None) -> str:
    """El código .ini de una pieza (o de todo el widget si no se indica). Gasta más tokens: solo si hace falta."""
    return asistente.codigo(widget, pieza)


@_herramienta
def captura(widget: str) -> Image:
    """Imagen del widget tal como se ve en el escritorio, con sus valores reales."""
    return Image(data=asistente.captura(widget), format="png")


def main():
    servidor.run("stdio")


if __name__ == "__main__":
    main()
