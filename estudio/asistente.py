"""Acciones de alto nivel para que una IA arme widgets (las usa el servidor MCP).

Cada acción abre el .ini, hace el cambio con la misma lógica del lienzo (piezas, medidores,
contornos), guarda con respaldo y recarga el widget en Rainmeter si está encendido. Las respuestas
son cortas a propósito: un resumen de unas líneas en vez del archivo, para gastar pocos tokens.
"""
from __future__ import annotations

import ctypes
import re
import struct
import subprocess
import zlib
from dataclasses import dataclass
from pathlib import Path

from . import contornos, iconos, medidores, piezas, plantillas, respaldos
from .archivos import con_reintentos, escribir_texto, leer_texto
from .lienzo import Diseno, Documento, resolver_incluidos
from .rainmeter import buscar_ejecutable, estados_activos, listar_temas, ruta_skins
from .variables import ArchivoVariables, archivos_de_variables

CREATE_NO_WINDOW = 0x08000000
DATOS = ", ".join(d.clave for d in piezas.DATOS)


class ErrorAsistente(Exception):
    """Un error explicado para la IA (nombre mal escrito, pieza que no existe…)."""


def medir_aprox(texto: str, fuente, ancho_max=None) -> tuple[float, float]:
    """Medida aproximada de un texto, sin abrir ventanas (alcanza para ubicar piezas)."""
    lineas = texto.split("\n") or [""]
    factor = 0.58 if fuente.negrita else 0.53
    w = max(len(l) for l in lineas) * fuente.px * factor
    if ancho_max:
        filas = sum(max(1, -(-len(l) * fuente.px * factor // ancho_max)) for l in lineas)
        return ancho_max, filas * fuente.px * 1.25
    return w, len(lineas) * fuente.px * 1.25


# ------------------------------------------------------------------ Rainmeter
def _bang(*args: str):
    exe = buscar_ejecutable()
    if exe:
        try:
            subprocess.run([str(exe), *args], creationflags=CREATE_NO_WINDOW, timeout=20)
        except (OSError, subprocess.TimeoutExpired):
            pass


@dataclass
class Abierto:
    doc: Documento
    ruta: Path
    codificacion: str
    config: str
    skins: Path

    def diseno(self) -> Diseno:
        return self.doc.calcular(medir_aprox)


def _ubicar(widget: str, skins: Path) -> Path:
    """«Tema\\Widget», «Tema/Widget» o «Tema\\Widget\\Archivo.ini» → ruta del .ini."""
    partes = [p for p in re.split(r"[\\/]+", widget.strip()) if p]
    if not partes:
        raise ErrorAsistente("Falta el widget: escribe «Tema\\Widget» (usa listar_temas).")
    if partes[-1].lower().endswith(".ini"):
        ruta = skins.joinpath(*partes)
        if ruta.is_file():
            return ruta
        raise ErrorAsistente(f"No existe {widget}.")
    carpeta = skins.joinpath(*partes)
    if not carpeta.is_dir():
        raise ErrorAsistente(f"No existe el widget «{widget}». Usa listar_temas para ver los nombres.")
    inis = sorted((p for p in carpeta.glob("*.ini")), key=lambda p: p.name.lower())
    if not inis:
        raise ErrorAsistente(f"«{widget}» no tiene archivos .ini.")
    config = str(carpeta.relative_to(skins))
    activo = estados_activos().get(config.lower(), 0)
    return inis[activo - 1] if 1 <= activo <= len(inis) else inis[0]


def abrir(widget: str, skins: Path | None = None) -> Abierto:
    skins = skins or ruta_skins()
    ruta = _ubicar(widget, skins)
    texto, cod = leer_texto(ruta)
    relativo = ruta.relative_to(skins)
    carpeta_tema = skins / relativo.parts[0]
    lineas = texto.replace("\r\n", "\n").split("\n")
    incluidos = []
    for p in resolver_incluidos(lineas, ruta, carpeta_tema, skins):
        try:
            incluidos.append(leer_texto(p)[0])
        except OSError:
            pass
    entorno = {"@": f"{carpeta_tema / '@Resources'}\\", "CURRENTPATH": f"{ruta.parent}\\",
               "ROOTCONFIGPATH": f"{carpeta_tema}\\", "SKINSPATH": f"{skins}\\",
               "CURRENTCONFIG": str(relativo.parent), "CURRENTFILE": ruta.name}
    doc = Documento(texto, incluidos, entorno, carpeta=ruta.parent)
    return Abierto(doc, ruta, cod, str(relativo.parent), skins)


def guardar(a: Abierto, recargar=_bang) -> None:
    con_reintentos(lambda: respaldos.respaldar(a.ruta, a.skins))
    escribir_texto(a.ruta, a.doc.texto(), a.codificacion)
    if recargar and _encendido(a):
        recargar("!Refresh", a.config)


def _encendido(a: Abierto) -> bool:
    variantes = sorted((p.name for p in a.ruta.parent.glob("*.ini")), key=str.lower)
    activo = estados_activos().get(a.config.lower(), 0)
    return 1 <= activo <= len(variantes) and variantes[activo - 1].lower() == a.ruta.name.lower()


# ------------------------------------------------------------------ describir
def _describir(a: Abierto, d: Diseno, nombre: str) -> str:
    doc, e = a.doc, d.buscar(nombre)
    pos = f"{e.x:.0f},{e.y:.0f} · {e.w:.0f}×{e.h:.0f}"
    oculto = " · oculto" if e.oculto else ""
    base = medidores.base_de(doc, nombre)
    if base:
        dato = piezas.dato_de(doc, base + "Valor", barra=True)
        m = medidores.medidor(doc, base)
        extras = [f"radio {m.radio:g}", f"arco {m.inicio:g}°+{m.recorrido:g}°"]
        if medidores.etiqueta(doc, base):
            extras.append(f"etiqueta «{medidores.etiqueta(doc, base)}»")
        if medidores.medida(doc, base, "Aguja"):
            extras.append(f"aguja {medidores.medida(doc, base, 'Aguja')}")
        que = dato.clave if dato else medidores.medida(doc, base) or "sin dato"
        return f"- {nombre} · medidor [{que}] · {pos} · {', '.join(extras)}{oculto}"
    if e.tipo == "string":
        if piezas.es_icono(doc, nombre) is not None:
            return f"- {nombre} · ícono · {pos}{oculto}"
        visto = e.dibujo[0].get("texto", "") if e.dibujo else ""
        dato = piezas.dato_de(doc, nombre)
        medida = piezas.medida_de(doc, nombre)
        que = f" [{dato.clave}]" if dato else f" [{medida}]" if medida else ""
        return f"- {nombre} · texto «{visto[:40]}»{que} · {pos}{oculto}"
    if e.tipo == "shape":
        f = doc.contorno(nombre)
        simple = doc.forma_simple(nombre)
        cabeza = (doc.opciones(nombre).get("shape", "").split() or ["?"])[0].lower()
        forma = f.tipo if f else simple["forma"] if simple else cabeza
        return f"- {nombre} · forma ({forma}) · {pos}{oculto}"
    if e.tipo == "bar":
        dato = piezas.dato_de(doc, nombre, barra=True)
        return f"- {nombre} · barra [{dato.clave if dato else piezas.medida_de(doc, nombre)}] · {pos}{oculto}"
    return f"- {nombre} · {e.tipo or 'sin tipo'} · {pos}{oculto}"


def resumen(a: Abierto) -> str:
    d = a.diseno()
    lineas = [f"{a.config}  ({d.ancho:.0f}×{d.alto:.0f} px, {'encendido' if _encendido(a) else 'apagado'})",
              "Piezas, de atrás hacia adelante (los valores de los datos son de ejemplo):"]
    for e in d.elementos:
        base = medidores.base_de(a.doc, e.nombre)
        if base and base.lower() != e.nombre.lower():
            continue                       # las partes de un medidor van dentro de su línea
        lineas.append(_describir(a, d, e.nombre))
    return "\n".join(lineas)


# ------------------------------------------------------------------ acciones
def listar(skins: Path | None = None) -> str:
    estados = estados_activos()
    lineas = []
    for tema in listar_temas() if skins is None else _temas_en(skins):
        widgets = [f"{w.config}{' (encendido)' if estados.get(w.config.lower(), 0) else ''}" for w in tema.widgets]
        lineas.append(f"{tema.nombre}: " + ", ".join(widgets))
    return "\n".join(lineas) or "No hay temas en la carpeta de skins."


def _temas_en(skins: Path):
    from .rainmeter import Tema, Widget
    temas = []
    for carpeta in sorted(p for p in skins.iterdir() if p.is_dir() and not p.name.startswith("@")):
        tema = Tema(carpeta.name, carpeta)
        for sub in sorted(p for p in carpeta.rglob("*") if p.is_dir() and not p.name.startswith("@")):
            inis = sorted(x.name for x in sub.glob("*.ini"))
            if inis:
                tema.widgets.append(Widget(str(sub.relative_to(skins)), sub, inis, 0))
        if tema.widgets:
            temas.append(tema)
    return temas


def _dato(clave: str | None) -> piezas.Dato:
    if not clave:
        raise ErrorAsistente(f"Falta «dato». Opciones: {DATOS}.")
    d = piezas.POR_CLAVE.get(clave.strip().lower())
    if d is None:
        raise ErrorAsistente(f"Dato «{clave}» desconocido. Opciones: {DATOS}.")
    return d


def _pieza(a: Abierto, nombre: str) -> str:
    s = a.doc.seccion(nombre)
    if s is None or "meter" not in s.opciones:
        nombres = ", ".join(_principales(a))
        raise ErrorAsistente(f"No hay una pieza «{nombre}». Piezas: {nombres}.")
    return medidores.base_de(a.doc, s.nombre) or s.nombre


def _principales(a: Abierto) -> list[str]:
    """Los meters sin contar las partes internas de los medidores."""
    return [s.nombre for s in a.doc.meters()
            if (medidores.base_de(a.doc, s.nombre) or s.nombre).lower() == s.nombre.lower()]


def _abajo(a: Abierto) -> tuple[int, int]:
    """Debajo de la última pieza (sin contar el fondo)."""
    d = a.diseno()
    otras = [e for e in d.elementos if not e.oculto and e.nombre.lower() != "fondo"]
    if not otras:
        return 18, 18
    return 18, round(max(e.y + e.h for e in otras) + 8)


def agregar(widget: str, tipo: str, x: int | None = None, y: int | None = None, dato: str | None = None,
            texto: str | None = None, forma: str | None = None, icono: str | None = None,
            etiqueta: str | None = None, tamano: float | None = None, ancho: float | None = None,
            alto: float | None = None, skins: Path | None = None, recargar=_bang) -> str:
    a = abrir(widget, skins)
    doc = a.doc
    if x is None or y is None:
        px, py = _abajo(a)
        x = px if x is None else x
        y = py if y is None else y
    tipo = (tipo or "").strip().lower()
    if tipo == "texto":
        nombre = piezas.texto(doc, x, y, texto or "Texto", int(tamano or 16))
    elif tipo == "dato":
        nombre = piezas.dato_como_texto(doc, _dato(dato), x, y, int(tamano or 14))
        if texto:
            piezas.poner_partes(doc, nombre, antes=texto)
    elif tipo == "barra":
        nombre = piezas.dato_como_barra(doc, _dato(dato), x, y, int(ancho or 180), int(alto or 6))
    elif tipo == "medidor":
        m = medidores.Medidor()
        if tamano:
            m.radio = max(8.0, float(tamano))
        nombre = medidores.crear(doc, x, y, _dato(dato), m, etiqueta)
    elif tipo == "icono":
        encontrados = iconos.buscar(icono or "")
        if not encontrados:
            raise ErrorAsistente(f"No encontré un ícono para «{icono}». Prueba otra palabra (casa, música, cpu…).")
        nombre = piezas.icono(doc, x, y, encontrados[0].codigo, tamano=int(tamano or 20))
    elif tipo == "forma":
        nombre_forma = (forma or "Redondeada").strip()
        simples = {"rectangulo": piezas.rectangulo, "circulo": piezas.circulo, "linea": piezas.linea}
        clave = nombre_forma.lower().replace("á", "a").replace("í", "i")
        if clave in simples:
            nombre = simples[clave](doc, x, y)
        else:
            galeria = {k.lower(): k for k in contornos.GALERIA}
            if nombre_forma.lower() not in galeria:
                raise ErrorAsistente("Forma desconocida. Opciones: rectangulo, circulo, linea, "
                                     + ", ".join(contornos.GALERIA) + ".")
            nombre = piezas.forma_galeria(doc, x, y, galeria[nombre_forma.lower()], int(ancho or 160),
                                          int(alto or 90))
    else:
        raise ErrorAsistente("tipo debe ser: texto, dato, barra, medidor, icono o forma.")
    guardar(a, recargar)
    d = a.diseno()
    return f"✔ Agregado.\n{_describir(a, d, nombre)}"


ALINEACIONES = {"izquierda": "Left", "centro": "Center", "derecha": "Right",
                "left": "Left", "center": "Center", "right": "Right"}


def cambiar(widget: str, pieza: str, x: float | None = None, y: float | None = None,
            mover_x: float | None = None, mover_y: float | None = None, color: str | None = None,
            color_fondo: str | None = None, texto: str | None = None, tamano: float | None = None,
            dato: str | None = None, ancho: float | None = None, alto: float | None = None,
            forma: str | None = None, negrita: bool | None = None, alineacion: str | None = None,
            oculto: bool | None = None, etiqueta: str | None = None, aguja: str | None = None,
            grosor: float | None = None, inicio: float | None = None, recorrido: float | None = None,
            marcas: int | None = None, brillo: bool | None = None, icono: str | None = None,
            opciones: dict[str, str] | None = None, skins: Path | None = None, recargar=_bang) -> str:
    a = abrir(widget, skins)
    doc = a.doc
    n = _pieza(a, pieza)
    hecho: list[str] = []
    base = medidores.base_de(doc, n)
    tipo = a.diseno().buscar(n).tipo

    if x is not None:
        doc.poner(n, "X", f"{x:g}")
        hecho.append("x")
    if y is not None:
        doc.poner(n, "Y", f"{y:g}")
        hecho.append("y")
    if mover_x or mover_y:
        doc.mover(n, mover_x or 0, mover_y or 0)
        hecho.append("posición")
    if oculto is not None:
        medidores.ocultar(doc, n, oculto) if base else doc.ocultar(n, oculto)
        hecho.append("oculto" if oculto else "visible")

    if base:
        m = medidores.medidor(doc, base)
        geom = False
        for attr, valor in (("radio", tamano), ("grosor", grosor), ("inicio", inicio),
                            ("recorrido", recorrido), ("marcas", marcas), ("brillo", brillo)):
            if valor is not None:
                setattr(m, attr, int(valor) if attr == "marcas" else bool(valor) if attr == "brillo" else float(valor))
                geom = True
                hecho.append(attr)
        if forma and forma in medidores.ARCOS:
            m.inicio, m.recorrido = medidores.ARCOS[forma]
            geom = True
            hecho.append("arco")
        if geom or color_fondo:
            medidores.escribir(doc, base, medidores.Medidor.leer(m.texto()), pista=color_fondo)
            if color_fondo:
                hecho.append("color de la pista")
        if dato:
            medidores.poner_dato(doc, base, _dato(dato))
            hecho.append("dato")
        if color:
            medidores.poner_color_valor(doc, base, color)
            hecho.append("color")
        if etiqueta is not None:
            medidores.poner_etiqueta(doc, base, etiqueta)
            hecho.append("etiqueta")
        if aguja is not None:
            medidores.poner_aguja(doc, base, _dato(aguja) if aguja.strip() else None)
            hecho.append("aguja")
    elif tipo == "string":
        if icono:
            encontrados = iconos.buscar(icono)
            if not encontrados:
                raise ErrorAsistente(f"No encontré un ícono para «{icono}».")
            piezas.cambiar_icono(doc, n, encontrados[0].codigo, iconos.FUENTE_ICONOS)
            hecho.append("ícono")
        if dato:
            if dato.strip().lower() in ("ninguno", "fijo", "nada"):
                piezas.mostrar_texto_fijo(doc, n)
            else:
                piezas.mostrar_dato(doc, n, _dato(dato))
            hecho.append("dato")
        if texto is not None:
            doc.poner(n, "Text", texto)
            hecho.append("texto")
        if color:
            doc.poner(n, "FontColor", color)
            hecho.append("color")
        if tamano:
            doc.poner(n, "FontSize", f"{tamano:g}")
            hecho.append("tamaño")
        if negrita is not None:
            piezas.fijar(doc, n, "FontWeight", "700" if negrita else "400", "400")
            hecho.append("negrita")
        if alineacion:
            lado = ALINEACIONES.get(alineacion.strip().lower())
            if lado is None:
                raise ErrorAsistente("alineacion: izquierda, centro o derecha.")
            doc.cambiar_alineacion(n, lado, a.diseno())   # deja el texto donde estaba…
            if x is not None:                              # …salvo que se pidió una X: esa manda
                doc.poner(n, "X", f"{x:g}")                # (con derecha/centro, X es el borde/centro)
            hecho.append("alineación")
    elif tipo == "shape":
        if forma:
            galeria = {k.lower(): k for k in contornos.GALERIA}
            if forma.lower() not in galeria:
                raise ErrorAsistente("Formas: " + ", ".join(contornos.GALERIA) + ".")
            actual = doc.contorno_para(n)
            if actual is None:
                raise ErrorAsistente(f"«{n}» no admite formas a medida (no es un rectángulo ni una elipse).")
            doc.poner_contorno(n, contornos.de_galeria(galeria[forma.lower()], actual.w, actual.h,
                                                       actual.x, actual.y))
            hecho.append("forma")
        if ancho or alto:
            f = doc.contorno(n)
            if f is not None:
                f.w, f.h = float(ancho or f.w), float(alto or f.h)
                doc.poner_contorno(n, f)
            else:
                doc.cambiar_forma(n, w=ancho, h=alto)
            hecho.append("tamaño")
        if color:
            if not doc.cambiar_color_forma(n, color):
                doc.poner_modificador(n, "Fill Color", color)
            hecho.append("color")
        if color_fondo:
            doc.poner_modificador(n, "Stroke Color", color_fondo)
            hecho.append("color del borde")
    elif tipo == "bar":
        if dato:
            piezas.mostrar_dato(doc, n, _dato(dato), barra=True)
            hecho.append("dato")
        if color:
            doc.poner(n, "BarColor", color)
            hecho.append("color")
        if color_fondo:
            doc.poner(n, "SolidColor", color_fondo)
            hecho.append("color de fondo")
        for clave, valor in (("W", ancho), ("H", alto)):
            if valor:
                doc.poner(n, clave, f"{valor:g}")
                hecho.append("tamaño")
    elif tipo == "image":
        for clave, valor in (("W", ancho), ("H", alto)):
            if valor:
                doc.poner(n, clave, f"{valor:g}")
                hecho.append("tamaño")

    for clave, valor in (opciones or {}).items():
        if not re.fullmatch(r"[A-Za-z][\w ]*", clave or ""):
            raise ErrorAsistente(f"Opción «{clave}» no válida.")
        if str(valor).strip():
            doc.poner(n, clave, str(valor))
        else:
            doc.quitar(n, clave)
        hecho.append(clave)

    if not hecho:
        return f"Nada que cambiar en «{n}» con esos datos.\n" + _describir(a, a.diseno(), n)
    guardar(a, recargar)
    return f"✔ Cambiado ({', '.join(dict.fromkeys(hecho))}).\n{_describir(a, a.diseno(), n)}"


def borrar(widget: str, pieza: str, skins: Path | None = None, recargar=_bang) -> str:
    a = abrir(widget, skins)
    n = _pieza(a, pieza)
    if medidores.base_de(a.doc, n):
        medidores.borrar(a.doc, n)
    else:
        anterior = piezas.medida_de(a.doc, n)
        a.doc.borrar(n)
        piezas._quitar_si_sobra(a.doc, anterior)
    guardar(a, recargar)
    return f"✔ «{n}» eliminado."


def deshacer(widget: str, skins: Path | None = None, recargar=_bang) -> str:
    """Vuelve el archivo a como estaba antes del último cambio guardado."""
    a = abrir(widget, skins)
    copias = respaldos.listar(a.ruta, a.skins)
    if not copias:
        raise ErrorAsistente("No hay cambios para deshacer en este widget.")
    texto, cod = leer_texto(copias[0])
    escribir_texto(a.ruta, texto, cod)
    copias[0].unlink(missing_ok=True)
    if recargar and _encendido(a):
        recargar("!Refresh", a.config)
    return "✔ Deshecho el último cambio.\n" + resumen(abrir(widget, skins))


def crear_widget(tema: str, nombre: str, ancho: int = 300, alto: int = 170, tarjeta: bool = True,
                 skins: Path | None = None, recargar=_bang) -> str:
    skins = skins or ruta_skins()
    for parte in (tema, nombre):
        if not re.fullmatch(r"[\w\- ]+", parte or ""):
            raise ErrorAsistente("tema y nombre: solo letras, números, espacios, - y _.")
    carpeta = skins / tema
    nuevo_tema = not carpeta.exists()
    if nuevo_tema:
        moderno = skins / "Moderno"
        plantillas.crear_tema(carpeta, [], moderno if moderno.is_dir() else None)
    try:
        ini = plantillas.crear_widget_en_blanco(carpeta, nombre, int(ancho), int(alto), tarjeta)
    except FileExistsError as e:
        raise ErrorAsistente(str(e)) from None
    if recargar:
        recargar("!RefreshApp")
        recargar("!ActivateConfig", f"{tema}\\{nombre}", ini.name)
    return (f"✔ Widget creado{' (tema nuevo)' if nuevo_tema else ''} y encendido.\n"
            + resumen(abrir(f"{tema}\\{nombre}", skins)))


def colores_tema(tema: str, cambiar_a: dict[str, str] | None = None, skins: Path | None = None,
                 recargar=_bang) -> str:
    """Lee (y cambia) las variables de colores y letras del tema: valen para todos sus widgets."""
    skins = skins or ruta_skins()
    carpeta = skins / tema
    if not carpeta.is_dir():
        raise ErrorAsistente(f"No existe el tema «{tema}».")
    archivos = [ArchivoVariables(p) for p in archivos_de_variables(carpeta)]
    if not archivos:
        raise ErrorAsistente(f"El tema «{tema}» no tiene variables de colores.")
    cambiados = []
    for clave, valor in (cambiar_a or {}).items():
        dueno = next((f for f in archivos if f.obtener(clave)), None)
        if dueno is None:
            raise ErrorAsistente(f"El tema no tiene la variable «{clave}».")
        dueno.cambiar(clave, str(valor))
        cambiados.append(clave)
    for f in archivos:
        if any(f.obtener(c) for c in cambiados):
            respaldos.respaldar(f.ruta, skins)
            f.guardar()
    if cambiados and recargar:              # recarga los widgets encendidos del tema
        for config, activo in estados_activos().items():
            if activo and config.split("\\")[0] == tema.lower():
                recargar("!Refresh", config)
    lineas = [f"{v.clave}={v.valor}" for f in archivos for v in f.variables]
    return (f"✔ Cambiado: {', '.join(cambiados)}.\n" if cambiados else "") + "\n".join(lineas)


def codigo(widget: str, pieza: str | None = None, skins: Path | None = None) -> str:
    a = abrir(widget, skins)
    if not pieza:
        return a.doc.texto()
    nombres = list(medidores.partes(a.doc, _pieza(a, pieza)).values()) or [_pieza(a, pieza)]
    bloques = []
    for nombre in nombres:
        inicio, fin = a.doc._bloque(nombre)
        bloques.append("\n".join(a.doc.lineas[inicio:fin]).strip())
    return "\n\n".join(bloques)


# ------------------------------------------------------------------ captura
def _png(ancho: int, alto: int, bgra: bytes) -> bytes:
    filas = bytearray()
    for y in range(alto):
        filas.append(0)
        fila = bgra[y * ancho * 4:(y + 1) * ancho * 4]
        rgba = bytearray(len(fila))
        rgba[0::4], rgba[1::4], rgba[2::4] = fila[2::4], fila[1::4], fila[0::4]
        rgba[3::4] = b"\xff" * ancho
        filas += rgba

    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 6, 0, 0, 0)) +
            trozo(b"IDAT", zlib.compress(bytes(filas), 6)) + trozo(b"IEND", b""))


def captura(widget: str, skins: Path | None = None) -> bytes:
    """PNG del widget tal como se ve en el escritorio, aunque haya ventanas encima."""
    from ctypes import wintypes
    a = abrir(widget, skins)
    if not _encendido(a):
        raise ErrorAsistente(f"«{a.config}» está apagado: enciéndelo en Rainmeter para capturarlo.")
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    objetivo = str(a.ruta).lower()
    ventanas = []
    llamada = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def revisar(h, _l):
        titulo = ctypes.create_unicode_buffer(1024)
        u.GetWindowTextW(h, titulo, 1024)
        if titulo.value.lower() == objetivo:
            ventanas.append(h)
        return True
    u.EnumWindows(llamada(revisar), 0)
    if not ventanas:
        raise ErrorAsistente("No encontré la ventana del widget en el escritorio.")
    h = ventanas[0]
    # Medir con el mismo modo de DPI de la ventana: si Rainmeter no maneja la escala de Windows
    # (125 %, 150 %…), su contenido mide lo que dice el skin y no los píxeles agrandados.
    try:
        u.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
        u.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        u.SetThreadDpiAwarenessContext(u.GetWindowDpiAwarenessContext(h))
    except AttributeError:
        pass
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    ancho, alto = r.right - r.left, r.bottom - r.top
    if ancho <= 0 or alto <= 0:
        raise ErrorAsistente("La ventana del widget no tiene tamaño.")
    pantalla = u.GetDC(0)
    dc = g.CreateCompatibleDC(pantalla)
    bmp = g.CreateCompatibleBitmap(pantalla, ancho, alto)
    g.SelectObject(dc, bmp)
    u.PrintWindow(h, dc, 2)

    class Cabecera(ctypes.Structure):
        _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                    ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                    ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                    ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                    ("biClrImportant", wintypes.DWORD)]
    cab = Cabecera(ctypes.sizeof(Cabecera), ancho, -alto, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(ancho * alto * 4)
    g.GetDIBits(dc, bmp, 0, alto, buf, ctypes.byref(cab), 0)
    g.DeleteObject(bmp)
    g.DeleteDC(dc)
    u.ReleaseDC(0, pantalla)
    return _png(ancho, alto, buf.raw)
