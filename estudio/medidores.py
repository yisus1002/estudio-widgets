"""Medidores circulares: un anillo que se llena con un dato (procesador, memoria, batería…).

Un medidor son varias piezas de Rainmeter que se mueven juntas:

    [MedidorCPU]          Shape: la pista (arco gris) y las marcas de alrededor. Guarda MedidorEstudio=…
    [MedidorCPUBrillo]    Roundline ancho y casi transparente debajo del valor (opcional)
    [MedidorCPUValor]     Roundline: el anillo de color que se llena con el dato
    [MedidorCPUAguja]     Roundline sin relleno: una rayita con un segundo dato (opcional)
    [MedidorCPUTexto]     el número del centro (opcional)
    [MedidorCPUEtiqueta]  un texto debajo del número, p. ej. «CPU» (opcional)

Todas se ubican con X=[MedidorCPU:X] / Y=[MedidorCPU:Y]: al mover la pista se mueve todo, sin
importar el orden de las capas. Los ángulos van en grados: 0 = derecha y avanzan como el reloj
(igual que Rainmeter, que los quiere en radianes).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, fields

from . import piezas
from .idioma import t
from .lienzo import Documento

CLAVE = "MedidorEstudio"
PARTES = ("", "Brillo", "Valor", "Aguja", "Texto", "Etiqueta")      # de atrás hacia adelante
ARCOS = {
    "Tres cuartos (abierto abajo)": (135, 270),
    "Círculo completo": (270, 360),
    "Media luna (arriba)": (180, 180),
    "Dos tercios (abierto abajo)": (150, 240),
    "Media luna (abajo)": (0, 180),
}


@dataclass
class Medidor:
    radio: float = 46          # radio del centro del anillo
    grosor: float = 9
    inicio: float = 135        # grados
    recorrido: float = 270     # grados (negativo = al revés del reloj)
    brillo: bool = True
    marcas: int = 0
    centro: bool = True        # el número en el medio

    def texto(self) -> str:
        partes = []
        for f in fields(self):
            v = getattr(self, f.name)
            partes.append(f"{f.name}={int(v) if isinstance(v, bool) else f'{v:g}'}")
        return " ".join(partes)

    @classmethod
    def leer(cls, texto: str | None) -> Medidor:
        m = cls()
        for clave, valor in re.findall(r"(\w+)=(\S+)", texto or ""):
            actual = getattr(m, clave, None)
            if actual is None:
                continue
            try:
                setattr(m, clave, bool(int(valor)) if isinstance(actual, bool) else
                        int(float(valor)) if isinstance(actual, int) else float(valor))
            except ValueError:
                pass
        m.radio, m.grosor = max(8.0, m.radio), max(1.0, min(m.grosor, m.radio))
        m.marcas = max(0, min(120, m.marcas))
        m.recorrido = max(-360.0, min(360.0, m.recorrido)) or 270.0
        return m

    @property
    def margen(self) -> float:
        return self.grosor / 2 + (12 if self.marcas else 5)

    @property
    def lado(self) -> float:
        return round(2 * (self.radio + self.margen))


def _n(v: float) -> str:
    return f"{round(v, 2):g}"


def _rad(grados: float) -> str:
    return f"{math.radians(grados):.4f}"


# ------------------------------------------------------------------ reconocer
def base_de(doc: Documento, nombre: str | None) -> str | None:
    """Si «nombre» es una pieza de un medidor, el nombre de su pista (la que se mueve)."""
    if not nombre:
        return None
    for sufijo in PARTES:
        if sufijo and not nombre.lower().endswith(sufijo.lower()):
            continue
        base = nombre[:len(nombre) - len(sufijo)] if sufijo else nombre
        s = doc.seccion(base)
        if s is not None and CLAVE.lower() in s.opciones:
            return s.nombre
    return None


def medidor(doc: Documento, base: str) -> Medidor:
    return Medidor.leer(doc.valor_propio(base, CLAVE))


def partes(doc: Documento, base: str) -> dict[str, str]:
    """{"": pista, "Valor": …} con las partes que existen."""
    return {suf: doc.seccion(base + suf).nombre for suf in PARTES if doc.seccion(base + suf) is not None}


def medida(doc: Documento, base: str, parte: str = "Valor") -> str | None:
    return piezas.medida_de(doc, base + parte) if doc.seccion(base + parte) else None


def _con_alfa(doc: Documento, color: str, alfa: int) -> str:
    """El mismo color, más transparente: «#ColorAcento#,60» o «96,165,250,60»."""
    valor = doc.expandir(color).strip()
    partes_color = [p.strip() for p in valor.split(",")]
    if len(partes_color) == 3 and color.strip().startswith("#"):
        return f"{color.strip()},{alfa}"
    if len(partes_color) in (3, 4):
        return ",".join(partes_color[:3] + [str(alfa)])
    return f"255,255,255,{alfa}"


def color_valor(doc: Documento, base: str) -> str:
    return doc.opciones(base + "Valor").get("linecolor", piezas.color_acento(doc))


def color_pista(doc: Documento, base: str) -> str:
    return doc.modificador(base, "Stroke Color") or piezas._var(doc, "ColorPista", "255,255,255,30")


# ------------------------------------------------------------------ geometría
def _pista(m: Medidor, color: str) -> list[tuple[str, str]]:
    c = m.lado / 2
    trazo = f"StrokeWidth {_n(m.grosor)} | Stroke Color {color} | Fill Color 0,0,0,0"
    if abs(m.recorrido) >= 359.5:
        formas = [("Shape", f"Ellipse {_n(c)},{_n(c)},{_n(m.radio)} | {trazo}")]
    else:
        a0, a1 = math.radians(m.inicio), math.radians(m.inicio + m.recorrido)
        x0, y0 = c + m.radio * math.cos(a0), c + m.radio * math.sin(a0)
        x1, y1 = c + m.radio * math.cos(a1), c + m.radio * math.sin(a1)
        sentido = 0 if m.recorrido > 0 else 1
        grande = 1 if abs(m.recorrido) > 180 else 0
        formas = [("Shape", f"Arc {_n(x0)},{_n(y0)},{_n(x1)},{_n(y1)},{_n(m.radio)},{_n(m.radio)},0,"
                            f"{sentido},{grande} | {trazo}")]
    if m.marcas:
        completo = abs(m.recorrido) >= 359.5
        paso = m.recorrido / (m.marcas if completo else max(1, m.marcas - 1))
        r0 = m.radio + m.grosor / 2 + 4
        for i in range(m.marcas):
            a = math.radians(m.inicio + paso * i)
            largo = 6 if (i % 5 == 0 or m.marcas <= 12) else 3
            formas.append((f"Shape{len(formas) + 1}",
                           f"Line {_n(c + r0 * math.cos(a))},{_n(c + r0 * math.sin(a))},"
                           f"{_n(c + (r0 + largo) * math.cos(a))},{_n(c + (r0 + largo) * math.sin(a))} | "
                           f"StrokeWidth 1.5 | Stroke Color {color}"))
    return formas


def _anillo(base: str, m: Medidor, adentro: float, afuera: float) -> list[tuple[str, str]]:
    return [("X", f"[{base}:X]"), ("Y", f"[{base}:Y]"), ("W", _n(m.lado)), ("H", _n(m.lado)),
            ("StartAngle", _rad(m.inicio)), ("RotationAngle", _rad(m.recorrido)),
            ("LineStart", _n(adentro)), ("LineLength", _n(afuera)), ("DynamicVariables", "1")]


def _geometria(base: str, m: Medidor, etiqueta: bool) -> dict[str, list[tuple[str, str]]]:
    c, g = m.lado / 2, m.grosor
    numero = max(8, round(m.radio * 0.42))
    sube = round(m.radio * 0.12) if etiqueta else 0
    return {
        "Brillo": _anillo(base, m, m.radio - g / 2 - 3, m.radio + g / 2 + 3),
        "Valor": _anillo(base, m, m.radio - g / 2, m.radio + g / 2),
        "Aguja": _anillo(base, m, m.radio - g / 2 - 5, m.radio + g / 2 + 5),
        "Texto": [("X", f"([{base}:X]+{_n(c)})"), ("Y", f"([{base}:Y]+{_n(c - sube)})"),
                  ("FontSize", str(numero)), ("DynamicVariables", "1")],
        "Etiqueta": [("X", f"([{base}:X]+{_n(c)})"), ("Y", f"([{base}:Y]+{_n(c + round(m.radio * 0.36))})"),
                     ("FontSize", str(max(7, round(m.radio * 0.19)))), ("DynamicVariables", "1")],
    }


def _nueva_parte(doc: Documento, base: str, parte: str, medida_valor: str | None) -> list[tuple[str, str]]:
    """Las opciones que no son de geometría, para una parte que se crea."""
    acento = piezas.color_acento(doc)
    if parte == "Brillo":
        return [("Meter", "Roundline"), ("MeasureName", medida_valor or ""), ("Solid", "1"),
                ("LineColor", _con_alfa(doc, color_valor(doc, base) if doc.seccion(base + "Valor") else acento, 50)),
                ("AntiAlias", "1")]
    if parte == "Valor":
        return [("Meter", "Roundline"), ("MeasureName", medida_valor or ""), ("Solid", "1"),
                ("LineColor", acento), ("AntiAlias", "1")]
    if parte == "Aguja":
        return [("Meter", "Roundline"), ("MeasureName", medida_valor or ""), ("LineWidth", "3"),
                ("LineColor", "255,255,255,230"), ("AntiAlias", "1")]
    if parte == "Texto":
        dato = piezas.dato_de(doc, base + "Valor") if doc.seccion(base + "Valor") else None
        return [("Meter", "String"), *piezas.estilo_texto(doc), ("MeasureName", medida_valor or ""),
                ("Text", piezas.texto_de(dato) if dato else "%1"), ("NumOfDecimals", "0"), ("FontWeight", "700"),
                ("StringAlign", "CenterCenter")]
    if parte == "Etiqueta":
        return [("Meter", "String"), *piezas.estilo_texto(doc), ("Text", t("Etiqueta")),
                ("FontColor", piezas._var(doc, "ColorTextoSuave", "255,255,255,170")),
                ("StringAlign", "CenterCenter")]
    raise ValueError(parte)


def _poner_todo(doc: Documento, nombre: str, opciones: list[tuple[str, str]]):
    for clave, valor in opciones:
        doc.poner(nombre, clave, valor)


def _poner_pista(doc: Documento, base: str, m: Medidor, color: str):
    for clave in [k for k in doc.por_nombre[base.lower()].opciones if re.fullmatch(r"shape\d+", k)]:
        doc.quitar(base, clave)
    _poner_todo(doc, base, [("W", _n(m.lado)), ("H", _n(m.lado)), *_pista(m, color), (CLAVE, m.texto())])


def escribir(doc: Documento, base: str, m: Medidor, pista: str | None = None):
    """Vuelve a calcular todas las partes con estas medidas: agrega o quita brillo y número según «m»."""
    color = pista or color_pista(doc, base)
    _poner_pista(doc, base, m, color)
    hay = partes(doc, base)
    quiero = {"Brillo": m.brillo, "Texto": m.centro,
              "Valor": True, "Aguja": "Aguja" in hay, "Etiqueta": "Etiqueta" in hay}
    medida_valor = medida(doc, base)
    geometria = _geometria(base, m, quiero["Etiqueta"])
    anterior = base
    for parte in PARTES[1:]:
        nombre = base + parte
        if quiero[parte] and parte not in hay:
            doc.insertar_despues(anterior, nombre, _nueva_parte(doc, base, parte, medida_valor) + geometria[parte])
        elif not quiero[parte] and parte in hay:
            doc.borrar(nombre)
        elif quiero[parte]:
            _poner_todo(doc, nombre, geometria[parte])
        if quiero[parte]:
            anterior = nombre


# ------------------------------------------------------------------ crear y cambiar
def _base_libre(doc: Documento, nombre: str) -> str:
    n, base = 1, nombre
    while any(doc.seccion(base + suf) for suf in PARTES):
        n += 1
        base = f"{nombre}{n}"
    return base


def crear(doc: Documento, x: int, y: int, dato: piezas.Dato, m: Medidor | None = None,
          etiqueta: str | None = None) -> str:
    """Agrega un medidor que muestra «dato». Devuelve el nombre de la pista (la pieza que se mueve)."""
    m = m or Medidor()
    base = _base_libre(doc, "Medidor" + dato.meter)
    medida_valor = piezas.medida_para(doc, dato)
    doc.agregar(base, [("Meter", "Shape"), ("X", str(x)), ("Y", str(y)), ("AntiAlias", "1"),
                       ("W", _n(m.lado)), ("H", _n(m.lado)),
                       *_pista(m, piezas._var(doc, "ColorPista", "255,255,255,30")), (CLAVE, m.texto())])
    geometria = _geometria(base, m, bool(etiqueta))
    for parte in ("Brillo", "Valor", "Texto"):
        if (parte == "Brillo" and not m.brillo) or (parte == "Texto" and not m.centro):
            continue
        doc.agregar(base + parte, _nueva_parte(doc, base, parte, medida_valor) + geometria[parte])
    if doc.seccion(base + "Texto"):
        piezas.mostrar_dato(doc, base + "Texto", dato)
    if etiqueta:
        poner_etiqueta(doc, base, etiqueta)
    return base


def poner_dato(doc: Documento, base: str, dato: piezas.Dato):
    for parte in ("Valor", "Brillo"):
        if doc.seccion(base + parte):
            piezas.mostrar_dato(doc, base + parte, dato, barra=True)
    if doc.seccion(base + "Texto"):
        piezas.mostrar_dato(doc, base + "Texto", dato)


def poner_medida(doc: Documento, base: str, nombre_medida: str):
    for parte in ("Valor", "Brillo", "Texto"):
        if doc.seccion(base + parte):
            piezas.mostrar_medida(doc, base + parte, nombre_medida, barra=parte != "Texto")


def poner_aguja(doc: Documento, base: str, dato: piezas.Dato | None):
    """La rayita con un segundo dato; None la quita."""
    anterior = medida(doc, base, "Aguja")
    if dato is None:
        if doc.seccion(base + "Aguja"):
            doc.borrar(base + "Aguja")
            piezas._quitar_si_sobra(doc, anterior)
        return
    nueva = piezas.medida_para(doc, dato)
    if doc.seccion(base + "Aguja"):
        doc.poner(base + "Aguja", "MeasureName", nueva)
        if anterior and anterior.lower() != nueva.lower():
            piezas._quitar_si_sobra(doc, anterior)
        return
    m = medidor(doc, base)
    hay = partes(doc, base)
    anterior_parte = next(base + p for p in ("Valor", "Brillo", "") if p in hay)
    doc.insertar_despues(anterior_parte, base + "Aguja", _nueva_parte(doc, base, "Aguja", nueva) +
                         _geometria(base, m, "Etiqueta" in hay)["Aguja"])


def poner_etiqueta(doc: Documento, base: str, texto: str):
    """El texto chico bajo el número (vacío = sin etiqueta)."""
    texto = texto.strip()
    m = medidor(doc, base)
    hay = partes(doc, base)
    if not texto:
        if "Etiqueta" in hay:
            doc.borrar(base + "Etiqueta")
            escribir(doc, base, m)
        return
    if "Etiqueta" not in hay:
        anterior_parte = next(base + p for p in ("Texto", "Aguja", "Valor", "Brillo", "") if p in hay)
        doc.insertar_despues(anterior_parte, base + "Etiqueta", _nueva_parte(doc, base, "Etiqueta", None) +
                             _geometria(base, m, True)["Etiqueta"])
        escribir(doc, base, m)
    doc.poner(base + "Etiqueta", "Text", texto)


def etiqueta(doc: Documento, base: str) -> str:
    return doc.opciones(base + "Etiqueta").get("text", "") if doc.seccion(base + "Etiqueta") else ""


def poner_color_valor(doc: Documento, base: str, color: str):
    doc.poner(base + "Valor", "LineColor", color)
    if doc.seccion(base + "Brillo"):
        doc.poner(base + "Brillo", "LineColor", _con_alfa(doc, color, 50))


# ------------------------------------------------------------------ como una sola pieza
def borrar(doc: Documento, base: str):
    medidas = {medida(doc, base, p) for p in ("Valor", "Brillo", "Texto", "Aguja")} - {None}
    for nombre in reversed(list(partes(doc, base).values())):
        doc.borrar(nombre)
    for m in medidas:
        piezas._quitar_si_sobra(doc, m)


def ocultar(doc: Documento, base: str, oculto: bool):
    for nombre in partes(doc, base).values():
        doc.ocultar(nombre, oculto)


def duplicar(doc: Documento, base: str, dx: float = 12, dy: float = 12) -> str:
    nuevo = _base_libre(doc, re.sub(r"\d+$", "", base) or base)
    patron = re.compile(r"\[" + re.escape(base) + r":", re.I)
    for suf, nombre in partes(doc, base).items():
        s = doc.por_nombre[nombre.lower()]
        opciones = [(c, patron.sub(f"[{nuevo}:", v)) for _k, (_f, c, v) in
                    sorted(s.opciones.items(), key=lambda kv: kv[1][0])]
        doc.agregar(nuevo + suf, opciones)
    doc.mover(nuevo, dx, dy)
    return nuevo


def capa(doc: Documento, base: str, al_frente: bool, diseno):
    nombres = list(partes(doc, base).values())
    if al_frente:
        for nombre in nombres:
            doc.cambiar_capa(nombre, len(doc.capas()) - 1, diseno)
    else:
        for nombre in reversed(nombres):
            doc.cambiar_capa(nombre, 0, diseno)
