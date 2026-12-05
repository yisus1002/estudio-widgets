"""Motor del lienzo: entiende un widget (.ini) lo suficiente para dibujarlo y moverlo con el mouse.

No usa Tkinter: recibe funciones para medir textos e imágenes, y devuelve una lista de elementos
con su caja (x, y, ancho, alto) y lo que hay que dibujar. Así se puede probar sin ventana.

Qué entiende de Rainmeter:
- Variables (#Var#), las del tema (@Include) y las integradas (#CRLF#, #@#, #SCREENAREAWIDTH#…)
- Fórmulas entre paréntesis:  X=(#Ancho# - 48)   con funciones (Clamp, Min, Round…)
- Posiciones relativas: 10r (desde el anterior) y 10R (desde el borde del anterior)
- Variables de sección: [Fondo:W], [Medida]
- MeterStyle (estilos, también los de Estilos.inc), StringAlign, Padding, SolidColor
- Meters String, Shape (Rectangle, Ellipse, Line, Path, Extend), Image y Bar; el resto se ve como una caja
"""
from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from .contornos import CLAVE as CLAVE_FORMA, Forma

# ====================================================================== fórmulas


class ErrorFormula(ValueError):
    pass


_TOKEN = re.compile(r"\s*(?:(0x[0-9a-fA-F]+)|(\d+\.?\d*|\.\d+)|([A-Za-z_]\w*)|"
                    r"(\*\*|<=|>=|==|!=|<>|&&|\|\||[-+*/%()?:<>=,!~]))")

_FUNCIONES = {
    "abs": abs, "ceil": math.ceil, "floor": math.floor, "trunc": math.trunc, "sqrt": math.sqrt,
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos, "atan": math.atan,
    "atan2": math.atan2, "exp": math.exp, "ln": math.log, "log": math.log10,
    "min": min, "max": max, "frac": lambda x: x - math.trunc(x),
    "sgn": lambda x: (x > 0) - (x < 0),
    "clamp": lambda x, a, b: max(a, min(b, x)),
    "round": lambda x, n=0: round(x, int(n)),
    "rad": math.radians, "deg": math.degrees,
}
_CONSTANTES = {"pi": math.pi, "e": math.e}


def _tokens(texto: str) -> list[str]:
    salida, pos = [], 0
    texto = texto.strip()
    while pos < len(texto):
        m = _TOKEN.match(texto, pos)
        if not m or m.end() == pos:
            raise ErrorFormula(f"No entiendo «{texto[pos:pos + 10]}»")
        hexa, numero, nombre, op = m.groups()
        if hexa:
            salida.append(str(int(hexa, 16)))
        else:
            salida.append(numero or nombre or op)
        pos = m.end()
    return salida


class _Parser:
    def __init__(self, tokens, nombres):
        self.t, self.i, self.nombres = tokens, 0, nombres

    def ver(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def tomar(self, esperado=None):
        tok = self.ver()
        if tok is None or (esperado and tok != esperado):
            raise ErrorFormula(f"Se esperaba «{esperado}»" if esperado else "Fórmula incompleta")
        self.i += 1
        return tok

    def expr(self):
        c = self.o()
        if self.ver() == "?":
            self.tomar()
            a = self.expr()
            self.tomar(":")
            b = self.expr()
            return a if c else b
        return c

    def o(self):
        v = self.y()
        while self.ver() == "||":
            self.tomar()
            d = self.y()
            v = float(bool(v) or bool(d))
        return v

    def y(self):
        v = self.comp()
        while self.ver() == "&&":
            self.tomar()
            d = self.comp()
            v = float(bool(v) and bool(d))
        return v

    def comp(self):
        v = self.suma()
        while self.ver() in ("=", "==", "!=", "<>", "<", ">", "<=", ">="):
            op = self.tomar()
            d = self.suma()
            v = float({"=": v == d, "==": v == d, "!=": v != d, "<>": v != d, "<": v < d, ">": v > d,
                       "<=": v <= d, ">=": v >= d}[op])
        return v

    def suma(self):
        v = self.mult()
        while self.ver() in ("+", "-"):
            op = self.tomar()
            d = self.mult()
            v = v + d if op == "+" else v - d
        return v

    def mult(self):
        v = self.unario()
        while self.ver() in ("*", "/", "%"):
            op = self.tomar()
            d = self.unario()
            if op == "*":
                v *= d
            elif d == 0:
                v = 0.0
            else:
                v = v / d if op == "/" else math.fmod(v, d)
        return v

    def unario(self):
        tok = self.ver()
        if tok in ("-", "+", "!", "~"):
            self.tomar()
            v = self.unario()
            return -v if tok == "-" else v if tok == "+" else float(not v) if tok == "!" else float(~int(v))
        return self.potencia()

    def potencia(self):
        v = self.atomo()
        if self.ver() == "**":
            self.tomar()
            v = v ** self.unario()
        return v

    def atomo(self):
        tok = self.tomar()
        if tok == "(":
            v = self.expr()
            self.tomar(")")
            return v
        if re.fullmatch(r"\d+\.?\d*|\.\d+", tok):
            return float(tok)
        if re.fullmatch(r"[A-Za-z_]\w*", tok):
            bajo = tok.lower()
            if self.ver() == "(":
                if bajo not in _FUNCIONES:
                    raise ErrorFormula(f"No conozco la función {tok}")
                self.tomar("(")
                args = []
                if self.ver() != ")":
                    args.append(self.expr())
                    while self.ver() == ",":
                        self.tomar()
                        args.append(self.expr())
                self.tomar(")")
                try:
                    return float(_FUNCIONES[bajo](*args))
                except (TypeError, ValueError) as e:
                    raise ErrorFormula(str(e)) from None
            if bajo in _CONSTANTES:
                return _CONSTANTES[bajo]
            valor = self.nombres(tok)
            if valor is None:
                raise ErrorFormula(f"No conozco «{tok}»")
            return float(valor)
        raise ErrorFormula(f"No esperaba «{tok}»")


def evaluar(formula: str, nombres=lambda _n: None) -> float:
    """Evalúa una fórmula de Rainmeter. nombres(nombre) devuelve el valor de una medida (o None)."""
    p = _Parser(_tokens(formula), nombres)
    v = p.expr()
    if p.ver() is not None:
        raise ErrorFormula(f"Sobra «{p.ver()}»")
    return v


def dividir(texto: str, separador: str) -> list[str]:
    """Divide por un separador que no esté dentro de paréntesis: «Rectangle 0,0,(a,b) | Fill…»."""
    partes, nivel, actual = [], 0, []
    for c in texto:
        if c == "(":
            nivel += 1
        elif c == ")":
            nivel = max(0, nivel - 1)
        if c == separador and nivel == 0:
            partes.append("".join(actual))
            actual = []
        else:
            actual.append(c)
    partes.append("".join(actual))
    return partes


# ====================================================================== mover valores

def _fmt(n: float) -> str:
    return str(int(round(n))) if abs(n - round(n)) < 1e-9 else f"{n:.2f}".rstrip("0").rstrip(".")


def mover_valor(valor: str | None, delta: float) -> str:
    """Suma delta píxeles a una posición X o Y conservando cómo está escrita:
    «20» → «32»,  «10R» → «22R»,  «(#Ancho#-48)» → «(#Ancho#-36)»,  «#PosX#» → «(#PosX#+12)»."""
    if not delta:
        return valor if valor is not None else "0"
    v = (valor or "").strip()
    if not v:
        return _fmt(delta)
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)([rR]?)", v)
    if m:
        return _fmt(float(m[1]) + delta) + m[2]
    m = re.fullmatch(r"\((.*)\)([rR]?)", v, re.S)
    if m and _parentesis_balanceados(m[1]):
        interior, sufijo = m[1], m[2]
        t = re.fullmatch(r"(.*?\S)\s*([+-])\s*(\d+(?:\.\d+)?)\s*", interior, re.S)
        if t and "?" not in interior and t[1][-1] not in "*/%(":
            n = (float(t[3]) if t[2] == "+" else -float(t[3])) + delta
            if abs(n) < 1e-9:
                return f"({t[1]}){sufijo}"
            return f"({t[1]}{'+' if n > 0 else '-'}{_fmt(abs(n))}){sufijo}"
        return f"({interior}{'+' if delta > 0 else '-'}{_fmt(abs(delta))}){sufijo}"
    m = re.fullmatch(r"(.*?)([rR]?)", v, re.S)
    cuerpo, sufijo = m[1], m[2]
    if cuerpo.endswith("#") or not sufijo:
        return f"({cuerpo}{'+' if delta > 0 else '-'}{_fmt(abs(delta))}){sufijo}"
    return f"({v}{'+' if delta > 0 else '-'}{_fmt(abs(delta))})"


def _parentesis_balanceados(texto: str) -> bool:
    nivel = 0
    for c in texto:
        nivel += c == "("
        nivel -= c == ")"
        if nivel < 0:
            return False
    return nivel == 0


# ====================================================================== colores

def leer_color(texto: str | None) -> tuple[int, int, int, int] | None:
    """«255,255,255,170» o «60A5FA» o «60A5FAAA» → (r, g, b, alfa). None si no se entiende."""
    if not texto:
        return None
    t = texto.strip()
    m = re.fullmatch(r"(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+))?", t)
    if m:
        r, g, b = (min(255, int(x)) for x in m.groups()[:3])
        return r, g, b, min(255, int(m[4])) if m[4] else 255
    m = re.fullmatch(r"([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", t)
    if m:
        h = m[1]
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(m[2], 16) if m[2] else 255
    return None


# ====================================================================== secciones

_RE_SECCION = re.compile(r"^\s*\[([^\]]+)\]\s*$")
_RE_CLAVE = re.compile(r"^\s*([^;=\s][^=]*?)\s*=\s*(.*?)\s*$")


@dataclass
class Seccion:
    nombre: str
    inicio: int                                     # fila de [Nombre]
    ultima: int                                     # fila de la última opción (o inicio)
    opciones: dict[str, tuple[int, str, str]] = field(default_factory=dict)   # clave → (fila, Clave, valor)


def leer_secciones(lineas: list[str]) -> list[Seccion]:
    secciones: list[Seccion] = []
    for i, linea in enumerate(lineas):
        m = _RE_SECCION.match(linea)
        if m:
            secciones.append(Seccion(m[1].strip(), i, i))
            continue
        if not secciones or linea.strip().startswith(";"):
            continue
        m = _RE_CLAVE.match(linea)
        if m:
            s = secciones[-1]
            s.opciones[m[1].lower()] = (i, m[1], m[2])
            s.ultima = i
    return secciones


# ====================================================================== diseño

@dataclass
class Fuente:
    familia: str
    px: float
    negrita: bool = False
    cursiva: bool = False


@dataclass
class Elemento:
    nombre: str
    tipo: str               # string, shape, image, bar… («» si no tiene Meter=)
    x: float                # borde izquierdo real
    y: float                # borde superior real
    w: float
    h: float
    ancla_x: float = 0      # el X escrito (para «r»)
    ancla_y: float = 0
    oculto: bool = False
    fila: int = 0           # línea de [Nombre] en el archivo
    dibujo: list[dict] = field(default_factory=list)


@dataclass
class Diseno:
    elementos: list[Elemento]
    ancho: float
    alto: float
    fondo: list[dict] = field(default_factory=list)

    def buscar(self, nombre: str) -> Elemento | None:
        return next((e for e in self.elementos if e.nombre.lower() == nombre.lower()), None)


_DIAS = {"Monday": "lunes", "Tuesday": "martes", "Wednesday": "miércoles", "Thursday": "jueves",
         "Friday": "viernes", "Saturday": "sábado", "Sunday": "domingo"}
_MESES = {"January": "enero", "February": "febrero", "March": "marzo", "April": "abril", "May": "mayo",
          "June": "junio", "July": "julio", "August": "agosto", "September": "septiembre",
          "October": "octubre", "November": "noviembre", "December": "diciembre"}
VALOR_MUESTRA = 42.0


def _puntos_arco(x0, y0, x1, y1, rx, ry, horario=True, grande=False, pasos=10) -> list[float]:
    """Puntos de un arco de elipse de (x0,y0) a (x1,y1), como el ArcTo de Rainmeter (conversión de SVG)."""
    if (x0, y0) == (x1, y1):
        return []
    rx, ry = abs(rx), abs(ry)
    if not rx or not ry:
        return [x1, y1]
    xp, yp = (x0 - x1) / 2, (y0 - y1) / 2
    escala = xp * xp / (rx * rx) + yp * yp / (ry * ry)
    if escala > 1:
        rx, ry = rx * math.sqrt(escala), ry * math.sqrt(escala)
    num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    den = rx * rx * yp * yp + ry * ry * xp * xp
    coef = math.sqrt(max(0.0, num / den)) if den else 0.0
    if grande == horario:
        coef = -coef
    cxp, cyp = coef * rx * yp / ry, -coef * ry * xp / rx
    cx, cy = cxp + (x0 + x1) / 2, cyp + (y0 + y1) / 2
    t1 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    dt = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx) - t1
    if horario and dt < 0:          # en pantalla (y hacia abajo) el ángulo positivo gira en sentido horario
        dt += 2 * math.pi
    elif not horario and dt > 0:
        dt -= 2 * math.pi
    n = max(2, int(pasos * abs(dt) / (math.pi / 2)))
    pts = []
    for i in range(1, n + 1):
        a = t1 + dt * i / n
        pts += [cx + rx * math.cos(a), cy + ry * math.sin(a)]
    pts[-2:] = [x1, y1]
    return pts


def puntos_de_camino(pasos: list[tuple], pasos_curva: int = 8) -> list[float]:
    """Convierte pasos ("inicio"/"linea"/"arco"/"curva", …) en una lista plana de puntos x, y."""
    pts: list[float] = []
    for p in pasos:
        tipo = p[0]
        if tipo == "inicio" or not pts:
            pts += [p[1], p[2]]
        elif tipo == "linea":
            pts += [p[1], p[2]]
        elif tipo == "arco":
            # ("arco", x, y, r, horario)  o  ("arco", x, y, rx, horario, ry, grande)
            ry = p[5] if len(p) > 5 else p[3]
            grande = p[6] if len(p) > 6 else False
            pts += _puntos_arco(pts[-2], pts[-1], p[1], p[2], p[3], ry, p[4], grande, pasos_curva)
        elif tipo == "curva":
            x0, y0 = pts[-2], pts[-1]
            ctrl = p[3:]
            for i in range(1, pasos_curva + 1):
                t = i / pasos_curva
                if len(ctrl) >= 4:          # cúbica
                    (c1x, c1y, c2x, c2y) = ctrl[:4]
                    u = 1 - t
                    pts += [u ** 3 * x0 + 3 * u * u * t * c1x + 3 * u * t * t * c2x + t ** 3 * p[1],
                            u ** 3 * y0 + 3 * u * u * t * c1y + 3 * u * t * t * c2y + t ** 3 * p[2]]
                else:                       # cuadrática
                    cx, cy = ctrl[:2]
                    u = 1 - t
                    pts += [u * u * x0 + 2 * u * t * cx + t * t * p[1], u * u * y0 + 2 * u * t * cy + t * t * p[2]]
    return pts


def _trasladar(p: dict, dx: float, dy: float) -> dict:
    p = dict(p)
    for k in ("x0", "x1", "cx"):
        if k in p:
            p[k] += dx
    for k in ("y0", "y1", "cy"):
        if k in p:
            p[k] += dy
    if "pts" in p:
        p["pts"] = [v + (dx if i % 2 == 0 else dy) for i, v in enumerate(p["pts"])]
    return p


class Documento:
    """Un widget abierto en el lienzo: sus líneas, las de los archivos que incluye y las variables."""

    def __init__(self, texto: str, incluidos: list[str] = (), entorno: dict[str, str] | None = None,
                 carpeta: Path | None = None):
        self.lineas = texto.replace("\r\n", "\n").split("\n")
        self.incluidos = [t.replace("\r\n", "\n").split("\n") for t in incluidos]
        self.entorno = {k.lower(): v for k, v in (entorno or {}).items()}
        self.carpeta = carpeta          # carpeta del widget (para imágenes relativas)
        self._analizar()

    # ------------------------------------------------------------ lectura
    def texto(self) -> str:
        return "\n".join(self.lineas)

    def _analizar(self):
        self.secciones = leer_secciones(self.lineas)
        self.por_nombre = {}
        for s in self.secciones:
            self.por_nombre.setdefault(s.nombre.lower(), s)
        self.externas = {}
        for lineas in self.incluidos:
            for s in leer_secciones(lineas):
                self.externas.setdefault(s.nombre.lower(), s)
        variables, nombres = {}, {}
        fuentes = [s for lineas in self.incluidos for s in leer_secciones(lineas) if s.nombre.lower() == "variables"]
        if "variables" in self.por_nombre:
            fuentes.append(self.por_nombre["variables"])
        for s in fuentes:
            for k, (_f, original, v) in s.opciones.items():
                if not k.startswith("@include"):
                    variables[k] = v
                    nombres[k] = original
        self.variables = variables                  # nombre en minúsculas → valor
        self.nombres_variables = nombres            # nombre en minúsculas → como está escrito

    def seccion(self, nombre: str) -> Seccion | None:
        return self.por_nombre.get(nombre.lower()) or self.externas.get(nombre.lower())

    def meters(self) -> list[Seccion]:
        return [s for s in self.secciones if "meter" in s.opciones]

    def valor_propio(self, nombre: str, clave: str) -> str | None:
        s = self.por_nombre.get(nombre.lower())
        if s and clave.lower() in s.opciones:
            return s.opciones[clave.lower()][2]
        return None

    def opciones(self, nombre: str) -> dict[str, str]:
        """Opciones de una sección con las de sus estilos (MeterStyle) debajo."""
        s = self.seccion(nombre)
        if s is None:
            return {}
        resultado: dict[str, str] = {}
        estilos = s.opciones.get("meterstyle")
        if estilos:
            for e in dividir(self.expandir(estilos[2], s.nombre), "|"):
                est = self.seccion(e.strip())
                if est:
                    resultado.update({k: v for k, (_f, _c, v) in est.opciones.items() if k != "meterstyle"})
        resultado.update({k: v for k, (_f, _c, v) in s.opciones.items()})
        return resultado

    def origen(self, nombre: str, clave: str) -> str | None:
        """De dónde sale una opción: el nombre de la sección (la propia o un estilo)."""
        s = self.seccion(nombre)
        if s is None:
            return None
        if clave.lower() in s.opciones:
            return s.nombre
        estilos = s.opciones.get("meterstyle")
        encontrado = None
        for e in dividir(self.expandir(estilos[2], s.nombre), "|") if estilos else []:
            est = self.seccion(e.strip())
            if est and clave.lower() in est.opciones:
                encontrado = est.nombre
        return encontrado

    def expandir(self, texto: str, seccion: str = "") -> str:
        """Reemplaza #Variables#. Las que no existen se dejan tal cual."""
        def reemplazo(m):
            nombre = m[1].lower()
            if nombre == "crlf":
                return "\n"
            if nombre == "currentsection":
                return seccion
            if nombre in self.entorno:
                return self.entorno[nombre]
            if nombre in self.variables:
                return self.variables[nombre]
            return m[0]

        for _ in range(8):
            nuevo = re.sub(r"#([^#\s*][^#\s]*)#", reemplazo, texto)
            if nuevo == texto:
                break
            texto = nuevo
        return re.sub(r"#\*([^#\s]+)\*#", r"#\1#", texto)

    # ------------------------------------------------------------ medidas (valores de muestra)
    def _medida(self, nombre: str) -> Seccion | None:
        s = self.seccion(nombre)
        return s if s and "measure" in s.opciones else None

    def valor_medida(self, nombre: str) -> float | None:
        return VALOR_MUESTRA if self._medida(nombre) else None

    def texto_medida(self, nombre: str, decimales: int = 0, escala: int = 0) -> str:
        s = self._medida(nombre)
        if s is None:
            return ""
        o = self.opciones(s.nombre)
        tipo = self.expandir(o.get("measure", ""), s.nombre).strip().lower()
        if tipo == "time":
            formato = self.expandir(o.get("format", "%H:%M:%S"), s.nombre)
            try:
                texto = time.strftime(formato)
            except ValueError:
                texto = "12:00"
            if o.get("formatlocale", "").lower().startswith("es"):
                for en, es in {**_DIAS, **_MESES}.items():
                    texto = texto.replace(en, es)
            return texto
        if tipo == "string":
            return self.expandir(o.get("string", ""), s.nombre)
        if tipo == "uptime":
            formato = self.expandir(o.get("format", "%4!i!d %3!i!:%2!02i!"), s.nombre)
            muestra = {"4": 1, "3": 4, "2": 25, "1": 0}
            return re.sub(r"%(\d)(?:!([^!]*)!)?",
                          lambda m: (f"{muestra.get(m[1], 0):02d}" if m[2] and "02" in m[2]
                                     else str(muestra.get(m[1], 0))), formato)
        valor = VALOR_MUESTRA
        if tipo in ("netin", "netout", "nettotal"):
            valor = 123456.0
        if escala:          # en bytes: una muestra creíble (8.2 GB de memoria, 120 GB de disco)
            valor = {"physicalmemory": 8.8e9, "swapmemory": 8.8e9, "virtualmemory": 8.8e9,
                     "freediskspace": 1.29e11}.get(tipo, valor)
            base = 1000 if escala in (2, 4) else 1024
            for sufijo in ("", " k", " M", " G", " T"):
                if valor < base or sufijo == " T":
                    return f"{valor:.{decimales}f}{sufijo}"
                valor /= base
        return f"{valor:.{decimales}f}"

    # ------------------------------------------------------------ números
    def _sustituir_secciones(self, texto: str, geom: dict[str, Elemento], numerico: bool) -> str:
        def reemplazo(m):
            interior = m[1]
            if interior.startswith("\\x") or interior.startswith("\\"):
                return m[0]
            if interior.startswith("#"):
                return self.variables.get(interior[1:].lower(), "0")
            interior = interior.lstrip("&")
            if ":" in interior:
                nombre, prop = interior.split(":", 1)
                e = geom.get(nombre.strip().lower())
                prop = prop.split(",")[0].strip().upper()
                if e is None:
                    return "0"
                return _fmt({"X": e.x, "Y": e.y, "W": e.w, "H": e.h}.get(prop, 0))
            if self._medida(interior):
                return _fmt(VALOR_MUESTRA) if numerico else self.texto_medida(interior)
            return m[0]
        return re.sub(r"\[([^\[\]]+)\]", reemplazo, texto)

    def numero(self, texto: str | None, seccion: str, geom: dict[str, Elemento], defecto: float = 0.0) -> float:
        if texto is None:
            return defecto
        t = self._sustituir_secciones(self.expandir(texto, seccion), geom, True).strip()
        if t.startswith("("):
            try:
                return evaluar(t, self.valor_medida)
            except ErrorFormula:
                return defecto
        m = re.match(r"[-+]?(\d+\.?\d*|\.\d+)", t)
        return float(m[0]) if m else defecto

    def _posicion(self, texto: str | None, seccion: str, geom) -> tuple[float, str]:
        if texto is None:
            return 0.0, ""
        t = self.expandir(texto, seccion).strip()
        sufijo = ""
        if t[-1:] in ("r", "R") and (len(t) == 1 or t[-2] in ")0123456789."):
            sufijo, t = t[-1], t[:-1]
        return self.numero(t, seccion, geom), sufijo

    # ------------------------------------------------------------ diseño
    def calcular(self, medir_texto, medir_imagen=None) -> Diseno:
        """medir_texto(texto, Fuente, ancho_max) -> (w, h);  medir_imagen(ruta) -> (w, h) | None."""
        geom: dict[str, Elemento] = {}
        elementos: list[Elemento] = []
        for _pasada in range(2):          # la 2.ª usa medidas de meters que van después ([Texto:H])
            elementos, anterior, nuevas = [], None, {}
            for s in self.meters():
                e = self._elemento(s, anterior, geom, medir_texto, medir_imagen)
                elementos.append(e)
                nuevas[s.nombre.lower()] = e
                anterior = e
            geom = nuevas
        r = self.opciones("Rainmeter") if self.seccion("Rainmeter") else {}
        visibles = [e for e in elementos if not e.oculto]
        ancho = self.numero(r.get("skinwidth"), "Rainmeter", geom, 0) or max(
            [e.x + e.w for e in visibles] + [1])
        alto = self.numero(r.get("skinheight"), "Rainmeter", geom, 0) or max(
            [e.y + e.h for e in visibles] + [1])
        fondo = []
        if r.get("backgroundmode", "").strip() == "2":
            c = leer_color(self.expandir(r.get("solidcolor", ""), "Rainmeter"))
            if c:
                fondo.append({"t": "rect", "x0": 0, "y0": 0, "x1": ancho, "y1": alto, "r": 0,
                              "relleno": c, "borde": None, "grosor": 0})
        return Diseno(elementos, max(1.0, ancho), max(1.0, alto), fondo)

    def _elemento(self, s: Seccion, anterior: Elemento | None, geom, medir_texto, medir_imagen) -> Elemento:
        o = self.opciones(s.nombre)
        ex = lambda v: self.expandir(v, s.nombre)          # noqa: E731
        num = lambda clave, d=0.0: self.numero(o.get(clave), s.nombre, geom, d)   # noqa: E731
        tipo = ex(o.get("meter", "")).strip().lower()
        oculto = ex(o.get("hidden", "0")).strip() == "1"

        # padding: izquierda, arriba, derecha, abajo
        pad = [0.0, 0.0, 0.0, 0.0]
        if o.get("padding"):
            valores = [self.numero(p, s.nombre, geom) for p in dividir(ex(o["padding"]), ",")]
            pad = (valores + [0, 0, 0, 0])[:4]

        dibujo, cw, ch = [], 0.0, 0.0
        w_fijo = num("w") if "w" in o else None
        h_fijo = num("h") if "h" in o else None
        alineado = ("left", "top")

        if tipo == "string":
            dibujo, cw, ch, alineado = self._texto(o, s.nombre, ex, w_fijo, medir_texto)
        elif tipo == "shape":
            dibujo, cw, ch = self._formas(o, s.nombre, ex, geom)
        elif tipo == "image":
            dibujo, cw, ch = self._imagen(o, ex, w_fijo, h_fijo, medir_imagen)
        elif tipo == "bar":
            cw, ch = w_fijo or 0, h_fijo or 0
            color = leer_color(ex(o.get("barcolor", "0,255,0"))) or (0, 255, 0, 255)
            vertical = ex(o.get("barorientation", "vertical")).strip().lower() != "horizontal"
            f = VALOR_MUESTRA / 100
            caja = ({"x0": 0, "y0": ch * (1 - f), "x1": cw, "y1": ch} if vertical
                    else {"x0": 0, "y0": 0, "x1": cw * f, "y1": ch})
            dibujo = [{"t": "rect", **caja, "r": 0, "relleno": color, "borde": None, "grosor": 0}]
        elif tipo == "roundline":
            cw, ch = w_fijo or 0, h_fijo or 0
            dibujo = self._roundline(o, s.nombre, ex, num, cw, ch)
        else:
            cw, ch = w_fijo or 60, h_fijo or 24
            dibujo = [{"t": "marca", "x0": 0, "y0": 0, "x1": cw, "y1": ch, "texto": tipo or "?"}]

        w = (w_fijo if w_fijo is not None else cw + pad[0] + pad[2])
        h = (h_fijo if h_fijo is not None else ch + pad[1] + pad[3])

        xv, xs = self._posicion(o.get("x"), s.nombre, geom)
        yv, ys = self._posicion(o.get("y"), s.nombre, geom)
        if anterior is not None and xs == "r":
            ax = anterior.ancla_x + xv
        elif anterior is not None and xs == "R":
            ax = anterior.x + anterior.w + xv
        else:
            ax = xv
        if anterior is not None and ys == "r":
            ay = anterior.ancla_y + yv
        elif anterior is not None and ys == "R":
            ay = anterior.y + anterior.h + yv
        else:
            ay = yv

        izq = ax - w if alineado[0] == "right" else ax - w / 2 if alineado[0] == "center" else ax
        arr = ay - h if alineado[1] == "bottom" else ay - h / 2 if alineado[1] == "center" else ay

        primitivas = []
        fondo = leer_color(ex(o.get("solidcolor", ""))) if o.get("solidcolor") else None
        if fondo and fondo[3] > 0:
            primitivas.append({"t": "rect", "x0": izq, "y0": arr, "x1": izq + w, "y1": arr + h, "r": 0,
                               "relleno": fondo, "borde": None, "grosor": 0})
        if tipo == "string":
            for p in dibujo:     # el texto ocupa la caja interior (sin padding)
                p.update({"x0": izq + pad[0], "y0": arr + pad[1], "w": max(0.0, w - pad[0] - pad[2]),
                          "h": max(0.0, h - pad[1] - pad[3])})
            primitivas += dibujo
        else:
            primitivas += [_trasladar(p, izq + pad[0], arr + pad[1]) for p in dibujo]
        return Elemento(s.nombre, tipo, izq, arr, w, h, ax, ay, oculto, s.inicio, primitivas)

    # --------------------------------------------------------------- Roundline
    def fraccion_medida(self, nombre: str) -> float:
        """El valor de ejemplo de una medida entre 0 y 1 (según su MinValue / MaxValue)."""
        s = self._medida(nombre)
        if s is None:
            return 0.0
        o = self.opciones(s.nombre)
        if "maxvalue" not in o:             # procesador, memoria, disco…: un porcentaje
            return VALOR_MUESTRA / 100
        minimo = self.numero(o.get("minvalue"), s.nombre, {}, 0.0)
        maximo = self.numero(o.get("maxvalue"), s.nombre, {}, 100.0)
        if maximo <= minimo:
            return VALOR_MUESTRA / 100
        return min(1.0, max(0.0, (VALOR_MUESTRA - minimo) / (maximo - minimo)))

    def _roundline(self, o, nombre, ex, num, cw, ch):
        """Anillo (Solid=1) o aguja (Solid=0) desde el centro de la caja; 0 rad = derecha, sentido horario."""
        cx, cy = cw / 2, ch / 2
        inicio = num("startangle", 0.0)
        giro = num("rotationangle", 2 * math.pi)
        largo = num("linelength", min(cw, ch) / 2)
        comienzo = max(0.0, num("linestart", 0.0))
        color = leer_color(ex(o.get("linecolor", "0,0,0,255"))) or (0, 0, 0, 255)
        medida = ex(o.get("measurename", "")).strip()
        f = self.fraccion_medida(medida) if medida else 0.0
        if ex(o.get("solid", "0")).strip() != "1":
            # la aguja de ejemplo va algo más allá que el anillo, para que no lo tape
            a = inicio + giro * min(1.0, f + 0.2)
            return [{"t": "poli", "pts": [cx + comienzo * math.cos(a), cy + comienzo * math.sin(a),
                                          cx + largo * math.cos(a), cy + largo * math.sin(a)],
                     "cerrado": False, "relleno": None, "borde": color, "grosor": max(1.0, num("linewidth", 1.0))}]
        barrido = giro * f
        if not barrido:
            return []
        n = max(2, int(abs(barrido) / (math.pi / 48)) + 1)
        angulos = [inicio + barrido * i / n for i in range(n + 1)]
        afuera = [v for a in angulos for v in (cx + largo * math.cos(a), cy + largo * math.sin(a))]
        if comienzo > 0:
            adentro = [v for a in reversed(angulos) for v in (cx + comienzo * math.cos(a), cy + comienzo * math.sin(a))]
        else:
            adentro = [cx, cy]
        return [{"t": "poli", "pts": afuera + adentro, "cerrado": True, "relleno": color, "borde": None, "grosor": 0}]

    # --------------------------------------------------------------- String
    def _texto(self, o, nombre, ex, w_fijo, medir_texto):
        medidas = [o.get("measurename")] + [o.get(f"measurename{i}") for i in range(2, 10)]
        medidas = [ex(m).strip() for m in medidas if m]
        decimales = int(self.numero(o.get("numofdecimals"), nombre, {}, 0))
        escala = int(self.numero(o.get("autoscale"), nombre, {}, 0))
        texto = ex(o["text"]) if "text" in o else ("%1" if medidas else "")
        for i, m in enumerate(medidas, start=1):
            texto = texto.replace(f"%{i}", self.texto_medida(m, decimales, escala))
        texto = self._sustituir_secciones(texto, {}, False)
        texto = re.sub(r"\[\\x([0-9a-fA-F]{1,6})\]", lambda m: chr(int(m[1], 16)), texto)
        caso = ex(o.get("stringcase", "")).strip().lower()
        texto = texto.upper() if caso == "upper" else texto.lower() if caso == "lower" else \
            texto.title() if caso == "proper" else texto

        peso = self.numero(o.get("fontweight"), nombre, {}, 400)
        estilo = ex(o.get("stringstyle", "")).strip().lower()
        tam = self.numero(o.get("fontsize"), nombre, {}, 10)
        fuente = Fuente(ex(o.get("fontface", "Arial")).strip() or "Arial", tam * 4 / 3,
                        peso >= 600 or "bold" in estilo, "italic" in estilo)
        color = leer_color(ex(o.get("fontcolor", "0,0,0,255"))) or (0, 0, 0, 255)
        envolver = ex(o.get("clipstring", "0")).strip() == "2" and w_fijo
        w, h = medir_texto(texto, fuente, w_fijo if envolver else None)

        alin = ex(o.get("stringalign", "left")).strip().lower()
        horizontal = "right" if alin.startswith("right") else "center" if alin.startswith("center") else "left"
        vertical = "bottom" if alin.endswith("bottom") else \
            "center" if alin.endswith("center") and len(alin) > 6 else "top"
        sombra = None
        efecto = ex(o.get("stringeffect", "")).strip().lower()
        if efecto in ("shadow", "border"):
            sombra = leer_color(ex(o.get("fonteffectcolor", "0,0,0,255"))) or (0, 0, 0, 255)
        dibujo = [{"t": "texto", "texto": texto, "fuente": fuente, "color": color, "alinear": horizontal,
                   "ancho_max": w_fijo if envolver else None, "sombra": sombra}]
        return dibujo, w, h, (horizontal, vertical)

    # --------------------------------------------------------------- Shape
    def _formas(self, o, nombre, ex, geom):
        claves = sorted((k for k in o if re.fullmatch(r"shape\d*", k)),
                        key=lambda k: int(k[5:] or 1))
        dibujo, derecha, abajo = [], 0.0, 0.0
        n = lambda t: self.numero(t, nombre, geom)    # noqa: E731

        def modificadores(partes, nivel=0):
            for p in partes:
                p = p.strip()
                if p.lower().startswith("extend"):
                    for extra in p[6:].split(","):
                        v = o.get(extra.strip().lower())
                        if v and nivel < 4:
                            yield from modificadores(dividir(ex(v), "|"), nivel + 1)
                elif p:
                    yield p

        for clave in claves:
            partes = dividir(ex(o[clave]), "|")
            cabeza = partes[0].strip()
            m = re.match(r"(\w+)\s*(.*)$", cabeza, re.S)
            if not m:
                continue
            forma, resto = m[1].lower(), m[2]
            relleno, borde, grosor, dx, dy = (255, 255, 255, 255), (0, 0, 0, 255), 1.0, 0.0, 0.0
            for mod in modificadores(partes[1:]):
                bajo = mod.lower()
                if bajo.startswith("fill color"):
                    relleno = leer_color(mod[10:]) or relleno
                elif bajo.startswith("fill"):
                    relleno = self._color_degradado(o, mod) or (128, 128, 128, 255)
                elif bajo.startswith("strokewidth"):
                    grosor = n(mod[11:])
                elif bajo.startswith("stroke color"):
                    borde = leer_color(mod[12:]) or borde
                elif re.match(r"stroke\s", bajo):
                    borde = self._color_degradado(o, mod) or borde
                elif bajo.startswith("offset"):
                    vals = dividir(mod[6:], ",")
                    dx, dy = n(vals[0]), n(vals[1]) if len(vals) > 1 else 0.0
            if grosor <= 0:
                borde = None
            prim, caja = None, None
            if forma == "path":
                definicion = o.get(resto.strip().lower())
                if not definicion:
                    continue
                pasos = []
                for i, seg in enumerate(dividir(ex(definicion), "|")):
                    seg = seg.strip()
                    if i == 0:
                        nums = [n(v) for v in dividir(seg, ",")]
                        if len(nums) >= 2:
                            pasos.append(("inicio", nums[0], nums[1]))
                        continue
                    mm = re.match(r"(\w+)\s*(.*)$", seg, re.S)
                    if not mm:
                        continue
                    orden = mm[1].lower()
                    nums = [n(v) for v in dividir(mm[2], ",")] if mm[2].strip() else []
                    if len(nums) < 2:
                        continue
                    if orden == "lineto":
                        pasos.append(("linea", nums[0], nums[1]))
                    elif orden == "arcto":
                        if len(nums) >= 4:
                            rx, ry = nums[2], nums[3]
                        else:                   # sin radio: medio círculo
                            prev = pasos[-1] if pasos else ("inicio", 0, 0)
                            rx = ry = math.hypot(nums[0] - prev[1], nums[1] - prev[2]) / 2
                        sentido = nums[5] if len(nums) > 5 else 0
                        grande = bool(nums[6]) if len(nums) > 6 else False
                        pasos.append(("arco", nums[0], nums[1], rx, sentido == 0, ry, grande))
                    elif orden == "curveto":
                        pasos.append(("curva", *nums[:6]))
                pts = puntos_de_camino(pasos)
                if len(pts) >= 4:
                    prim = {"t": "poli", "pts": pts, "cerrado": True, "relleno": relleno, "borde": borde,
                            "grosor": grosor}
            else:
                v = [n(x) for x in dividir(resto, ",")] if resto.strip() else []
                if forma == "rectangle" and len(v) >= 4:
                    prim = {"t": "rect", "x0": v[0], "y0": v[1], "x1": v[0] + v[2], "y1": v[1] + v[3],
                            "r": v[4] if len(v) > 4 else 0, "relleno": relleno, "borde": borde, "grosor": grosor}
                elif forma == "ellipse" and len(v) >= 3:
                    prim = {"t": "elipse", "cx": v[0], "cy": v[1], "rx": v[2], "ry": v[3] if len(v) > 3 else v[2],
                            "relleno": relleno, "borde": borde, "grosor": grosor}
                elif forma == "arc" and len(v) >= 4:
                    # Arc x1,y1,x2,y2[,rx,ry,ángulo,sentido(0 = horario),tamaño(1 = grande)]
                    rx = v[4] if len(v) > 4 else math.hypot(v[2] - v[0], v[3] - v[1]) / 2
                    ry = v[5] if len(v) > 5 else rx
                    horario = (v[7] if len(v) > 7 else 0) == 0
                    pts = [v[0], v[1]] + _puntos_arco(v[0], v[1], v[2], v[3], rx, ry, horario,
                                                      (v[8] if len(v) > 8 else 0) == 1, 12)
                    prim = {"t": "poli", "pts": pts, "cerrado": False, "relleno": None,
                            "borde": borde or (0, 0, 0, 255), "grosor": max(grosor, 1)}
                elif forma in ("line", "curve") and len(v) >= 4:
                    prim = {"t": "poli", "pts": v[:4], "cerrado": False, "relleno": None,
                            "borde": borde or (0, 0, 0, 255), "grosor": max(grosor, 1)}
            if prim is None:
                continue
            prim = _trasladar(prim, dx, dy)
            if prim["t"] == "rect":
                caja = (prim["x0"], prim["y0"], prim["x1"], prim["y1"])
            elif prim["t"] == "elipse":
                caja = (prim["cx"] - prim["rx"], prim["cy"] - prim["ry"], prim["cx"] + prim["rx"], prim["cy"] + prim["ry"])
            else:
                xs, ys = prim["pts"][0::2], prim["pts"][1::2]
                caja = (min(xs), min(ys), max(xs), max(ys))
            margen = (prim["grosor"] / 2) if prim.get("borde") else 0
            derecha = max(derecha, caja[2] + margen)
            abajo = max(abajo, caja[3] + margen)
            dibujo.append(prim)
        return dibujo, derecha, abajo

    def _color_degradado(self, o, mod) -> tuple | None:
        m = re.match(r"\w+\s+\w+\s+(\w+)", mod)
        if not m:
            return None
        definicion = o.get(m[1].lower())
        if not definicion:
            return None
        for parte in dividir(definicion, "|")[1:]:
            c = leer_color(parte.split(";")[0])
            if c:
                return c
        return None

    # --------------------------------------------------------------- Image
    def _imagen(self, o, ex, w_fijo, h_fijo, medir_imagen):
        nombre = ex(o.get("imagename", "")).strip().strip('"')
        ruta = None
        if nombre:
            p = Path(nombre)
            if not p.is_absolute():
                base = ex(o.get("imagepath", "")).strip().strip('"')
                p = Path(base) / p if base else (self.carpeta / p if self.carpeta else p)
            if not p.suffix:
                p = p.with_suffix(".png")
            ruta = p
        tam = medir_imagen(ruta) if (ruta and medir_imagen) else None
        w = w_fijo or (tam[0] if tam else 40)
        h = h_fijo or (tam[1] if tam else 40)
        if tam and tam[0] and tam[1] and (w_fijo is None) != (h_fijo is None):
            # solo W o solo H: Rainmeter calcula el otro lado manteniendo la proporción
            if w_fijo is not None:
                h = tam[1] * w_fijo / tam[0]
            else:
                w = tam[0] * h_fijo / tam[1]
        if tam:
            return [{"t": "imagen", "x0": 0, "y0": 0, "x1": w, "y1": h, "ruta": str(ruta)}], w, h
        return [{"t": "marca", "x0": 0, "y0": 0, "x1": w, "y1": h, "texto": "imagen"}], w, h

    # ------------------------------------------------------------ edición
    def poner(self, nombre: str, clave: str, valor: str):
        """Escribe Clave=valor en la sección (la crea dentro de la sección si no existía)."""
        s = self.por_nombre.get(nombre.lower())
        if s is None:
            raise KeyError(nombre)
        actual = s.opciones.get(clave.lower())
        if actual:
            fila, original, _v = actual
            sangria = re.match(r"\s*", self.lineas[fila])[0]
            self.lineas[fila] = f"{sangria}{original}={valor}"
        else:
            self.lineas.insert(s.ultima + 1, f"{clave}={valor}")
        self._analizar()

    def quitar(self, nombre: str, clave: str):
        s = self.por_nombre.get(nombre.lower())
        if s and clave.lower() in s.opciones:
            del self.lineas[s.opciones[clave.lower()][0]]
            self._analizar()

    def mover(self, nombre: str, dx: float, dy: float):
        """Mueve un meter dx, dy píxeles reescribiendo X / Y (aunque vengan de un estilo)."""
        o = self.opciones(nombre)
        if round(dx):
            self.poner(nombre, "X", mover_valor(o.get("x"), round(dx)))
        if round(dy):
            self.poner(nombre, "Y", mover_valor(o.get("y"), round(dy)))

    def nombre_libre(self, base: str) -> str:
        n, nombre = 1, base
        while self.seccion(nombre):
            n += 1
            nombre = f"{base}{n}"
        return nombre

    def agregar(self, base: str, opciones: list[tuple[str, str]], antes_de_meters: bool = False) -> str:
        """Agrega una sección al final (queda adelante de todo) o, para medidas, antes del primer meter."""
        nombre = self.nombre_libre(base)
        bloque = [f"[{nombre}]"] + [f"{k}={v}" for k, v in opciones]
        meters = self.meters()
        if antes_de_meters and meters:
            inicio = self._bloque(meters[0].nombre)[0]
            self.lineas[inicio:inicio] = bloque + [""]
        else:
            while self.lineas and not self.lineas[-1].strip():
                self.lineas.pop()
            self.lineas += [""] + bloque + [""]
        self._analizar()
        return nombre

    def insertar_despues(self, referencia: str, nombre: str, opciones: list[tuple[str, str]]) -> str:
        """Agrega la sección «nombre» justo después de «referencia» (queda encima de ella al dibujar)."""
        nombre = self.nombre_libre(nombre)
        fin = self._bloque(referencia)[1]
        bloque = [f"[{nombre}]"] + [f"{k}={v}" for k, v in opciones] + [""]
        if fin > 0 and self.lineas[fin - 1].strip():
            bloque.insert(0, "")
        self.lineas[fin:fin] = bloque
        self._analizar()
        return nombre

    def _bloque(self, nombre: str) -> tuple[int, int]:
        """Filas [inicio, fin) de una sección: con el comentario pegado encima y las líneas vacías de después."""
        s = self.por_nombre[nombre.lower()]
        fin = s.ultima + 1
        while fin < len(self.lineas) and not self.lineas[fin].strip():
            fin += 1
        inicio = s.inicio
        # el comentario pegado justo encima (p. ej. «; 1. Explorador») también es de este meter
        while inicio > 0 and self.lineas[inicio - 1].strip().startswith(";") and \
                (inicio < 2 or not self.lineas[inicio - 2].strip()):
            inicio -= 1
        return inicio, fin

    def borrar(self, nombre: str):
        if nombre.lower() not in self.por_nombre:
            return
        inicio, fin = self._bloque(nombre)
        del self.lineas[inicio:fin]
        self._analizar()

    # ------------------------------------------------------------ capas, copias, visibilidad
    def _es_relativa(self, nombre: str, clave: str) -> bool:
        v = self.expandir(self.opciones(nombre).get(clave, ""), nombre).strip()
        return bool(v) and v[-1] in "rR" and (len(v) == 1 or v[-2] in ")0123456789.")

    def fijar_posicion(self, nombre: str, diseno: Diseno):
        """Si X o Y dependen de la pieza anterior («10R», «0r»), las escribe como número fijo,
        para que la pieza no salte al cambiar el orden."""
        e = diseno.buscar(nombre)
        if e is None or nombre.lower() not in self.por_nombre:
            return
        if self._es_relativa(nombre, "x"):
            self.poner(nombre, "X", _fmt(round(e.ancla_x)))
        if self._es_relativa(nombre, "y"):
            self.poner(nombre, "Y", _fmt(round(e.ancla_y)))

    def capas(self) -> list[str]:
        """Meters en orden de dibujo: el primero queda atrás, el último adelante."""
        return [s.nombre for s in self.meters()]

    def cambiar_capa(self, nombre: str, destino: int, diseno: Diseno):
        """Lleva el meter a la posición «destino» del orden de dibujo (0 = atrás del todo)."""
        orden = self.capas()
        bajo = [n.lower() for n in orden]
        if nombre.lower() not in bajo or nombre.lower() not in self.por_nombre:
            return
        i = bajo.index(nombre.lower())
        destino = max(0, min(len(orden) - 1, destino))
        if i == destino:
            return
        nombre = orden[i]
        nuevo = orden[:i] + orden[i + 1:]
        nuevo.insert(destino, nombre)
        afectados = {nombre}
        if i + 1 < len(orden):
            afectados.add(orden[i + 1])                 # el que iba detrás cambia de «anterior»
        if destino + 1 < len(nuevo):
            afectados.add(nuevo[destino + 1])           # y el que quedará detrás
        for n in afectados:
            self.fijar_posicion(n, diseno)
        inicio, fin = self._bloque(nombre)
        bloque = self.lineas[inicio:fin]
        if bloque and bloque[-1].strip():
            bloque.append("")
        del self.lineas[inicio:fin]
        self._analizar()
        if destino + 1 < len(nuevo):
            donde = self._bloque(nuevo[destino + 1])[0]
        else:
            donde = self._bloque(nuevo[destino - 1])[1]
            if donde > 0 and self.lineas[donde - 1].strip():
                bloque.insert(0, "")
        self.lineas[donde:donde] = bloque
        self._analizar()

    def duplicar(self, nombre: str, diseno: Diseno, dx: float = 10, dy: float = 10) -> str | None:
        """Copia el meter (queda adelante de todo), corrido dx, dy píxeles."""
        s = self.por_nombre.get(nombre.lower())
        e = diseno.buscar(nombre)
        if s is None or e is None:
            return None
        opciones = [(c, v) for _k, (_f, c, v) in sorted(s.opciones.items(), key=lambda kv: kv[1][0])]
        base = re.sub(r"\d+$", "", s.nombre) or s.nombre
        nuevo = self.agregar(base, opciones)
        if self._es_relativa(nuevo, "x"):
            self.poner(nuevo, "X", _fmt(round(e.ancla_x)))
        if self._es_relativa(nuevo, "y"):
            self.poner(nuevo, "Y", _fmt(round(e.ancla_y)))
        self.mover(nuevo, dx, dy)
        return nuevo

    def ocultar(self, nombre: str, oculto: bool):
        if oculto:
            self.poner(nombre, "Hidden", "1")
        elif self.origen(nombre, "hidden") and self.origen(nombre, "hidden").lower() != nombre.lower():
            self.poner(nombre, "Hidden", "0")           # el estilo lo oculta: hay que decir que no
        else:
            self.quitar(nombre, "Hidden")

    # ------------------------------------------------------------ texto
    def cambiar_alineacion(self, nombre: str, horizontal: str, diseno: Diseno):
        """horizontal: Left, Center o Right. Corre X para que el texto no se mueva de donde se ve."""
        e = diseno.buscar(nombre)
        if e is None:
            return
        actual = self.expandir(self.opciones(nombre).get("stringalign", "Left"), nombre).strip()
        vertical = re.sub(r"(?i)^(left|center|right)", "", actual)
        nueva_x = e.x if horizontal == "Left" else e.x + e.w / 2 if horizontal == "Center" else e.x + e.w
        if round(nueva_x - e.ancla_x):
            self.mover(nombre, nueva_x - e.ancla_x, 0)
        self.poner(nombre, "StringAlign", horizontal + vertical)

    # ------------------------------------------------------------ formas
    def _shape_propio(self, nombre: str) -> tuple[str, list[str]] | None:
        """(Clave, partes separadas por «|») del primer Shape escrito en el propio meter."""
        s = self.por_nombre.get(nombre.lower())
        if s is None:
            return None
        claves = sorted((k for k in s.opciones if re.fullmatch(r"shape\d*", k)), key=lambda k: int(k[5:] or 1))
        if not claves:
            return None
        _f, clave, valor = s.opciones[claves[0]]
        return clave, [p.strip() for p in dividir(valor, "|")]

    def forma_simple(self, nombre: str) -> dict | None:
        """Medidas de un Rectangle / Ellipse / Line del meter, en píxeles: {forma, w, h, radio}."""
        sp = self._shape_propio(nombre)
        if not sp:
            return None
        m = re.match(r"(?i)(rectangle|ellipse|line)\s+(.*)$", sp[1][0], re.S)
        if not m:
            return None
        forma = m[1].lower()
        v = [self.numero(a, nombre, {}) for a in dividir(m[2], ",")]
        if forma == "rectangle" and len(v) >= 4:
            return {"forma": forma, "w": v[2], "h": v[3], "radio": v[4] if len(v) > 4 else 0.0}
        if forma == "ellipse" and len(v) >= 3:
            return {"forma": forma, "w": v[2] * 2, "h": (v[3] if len(v) > 3 else v[2]) * 2, "radio": 0.0}
        if forma == "line" and len(v) >= 4:
            return {"forma": forma, "w": v[2] - v[0], "h": v[3] - v[1], "radio": 0.0}
        return None

    def cambiar_forma(self, nombre: str, w: float | None = None, h: float | None = None,
                      radio: float | None = None):
        """Cambia ancho, alto o radio de esquinas sin mover el borde izquierdo / superior."""
        sp = self._shape_propio(nombre)
        actual = self.forma_simple(nombre)
        if not sp or not actual:
            return
        clave, partes = sp
        m = re.match(r"(?i)(\w+)\s+(.*)$", partes[0], re.S)
        args = [a.strip() for a in dividir(m[2], ",")]
        num = [self.numero(a, nombre, {}) for a in args]
        forma = actual["forma"]
        if forma == "rectangle":
            if w is not None:
                args[2] = _fmt(max(1, w))
            if h is not None:
                args[3] = _fmt(max(1, h))
            if radio is not None:
                if len(args) > 4:
                    args[4] = _fmt(max(0, radio))
                elif radio:
                    args.append(_fmt(max(0, radio)))
        elif forma == "ellipse":
            rx = num[2]
            ry = num[3] if len(num) > 3 else rx
            nrx = max(0.5, w / 2) if w is not None else rx
            nry = max(0.5, h / 2) if h is not None else ry
            args[0] = _fmt(num[0] - rx + nrx)
            args[1] = _fmt(num[1] - ry + nry)
            args[2] = _fmt(nrx)
            if len(args) > 3 or nry != nrx:
                args[3:4] = [_fmt(nry)]
        elif forma == "line":
            if w is not None:
                args[2] = _fmt(num[0] + w)
            if h is not None:
                args[3] = _fmt(num[1] + h)
        partes[0] = f"{m[1]} {','.join(args)}"
        self.poner(nombre, clave, " | ".join(partes))

    # ------------------------------------------------------------ formas a medida (contornos.py)
    def contorno(self, nombre: str) -> Forma | None:
        """La forma a medida del meter (FormaEstudio=…), si la tiene y su Shape es un Path."""
        valor = self.valor_propio(nombre, CLAVE_FORMA)
        sp = self._shape_propio(nombre)
        if not valor or not sp or not sp[1][0].lower().startswith("path"):
            return None
        return Forma.leer(valor)

    def contorno_para(self, nombre: str) -> Forma | None:
        """Forma a medida actual o, si es un Rectangle / Ellipse simple, la equivalente para empezar a editarla."""
        actual = self.contorno(nombre)
        if actual:
            return actual
        sp = self._shape_propio(nombre)
        simple = self.forma_simple(nombre)
        if not sp or not simple or simple["forma"] == "line":
            return None
        m = re.match(r"(?i)\w+\s+(.*)$", sp[1][0], re.S)
        args = [self.numero(a, nombre, {}) for a in dividir(m[1], ",")]
        if simple["forma"] == "ellipse":
            x, y = args[0] - simple["w"] / 2, args[1] - simple["h"] / 2
            r = min(simple["w"], simple["h"]) / 2
            return Forma("caja", simple["w"], simple["h"], [("redonda", r)] * 4, [("liso", 0)] * 4, x=x, y=y)
        r = simple["radio"]
        return Forma("caja", simple["w"], simple["h"], [("redonda" if r else "recta", r)] * 4, [("liso", 0)] * 4,
                     x=args[0], y=args[1])

    def poner_contorno(self, nombre: str, forma: Forma):
        """Escribe la forma: Shape=Path Contorno | (modificadores de antes), Contorno=… y FormaEstudio=…"""
        sp = self._shape_propio(nombre)
        if not sp:
            return
        clave, partes = sp
        m = re.match(r"(?i)path\s+(\S+)", partes[0])
        camino = m[1] if m else None
        if camino is None:
            camino, n = "Contorno", 1
            s = self.por_nombre[nombre.lower()]
            while camino.lower() in s.opciones:
                n += 1
                camino = f"Contorno{n}"
        partes[0] = f"Path {camino}"
        self.poner(nombre, clave, " | ".join(partes))
        self.poner(nombre, camino, forma.camino())
        self.poner(nombre, CLAVE_FORMA, forma.texto())

    def _modificadores(self, nombre: str) -> list[str]:
        """Modificadores del Shape propio, con los de «Extend» puestos en su lugar."""
        sp = self._shape_propio(nombre)
        if not sp:
            return []
        o = self.opciones(nombre)
        resultado = []

        def agregar(partes, nivel=0):
            for p in partes:
                if p.lower().startswith("extend"):
                    for extra in p[6:].split(","):
                        v = o.get(extra.strip().lower())
                        if v and nivel < 4:
                            agregar([x.strip() for x in dividir(v, "|")], nivel + 1)
                elif p:
                    resultado.append(p)
        agregar(sp[1][1:])
        return resultado

    _PATRON_MOD = {"fill color": r"fill\s+color\s", "strokewidth": r"strokewidth\s", "stroke color": r"stroke\s+color\s"}

    def modificador(self, nombre: str, tipo: str) -> str | None:
        """Valor efectivo de «Fill Color», «StrokeWidth» o «Stroke Color» (el último gana)."""
        patron = self._PATRON_MOD[tipo.lower()]
        valor = None
        for p in self._modificadores(nombre):
            m = re.match(patron, p + " ", re.IGNORECASE)
            if m:
                valor = (p + " ")[m.end():].strip()
        return valor

    def poner_modificador(self, nombre: str, tipo: str, valor: str):
        """Escribe el modificador en el Shape propio: lo reemplaza si está, o lo agrega al final
        (después de un «Extend», así que manda sobre el estilo)."""
        sp = self._shape_propio(nombre)
        if not sp:
            return
        clave, partes = sp
        patron = self._PATRON_MOD[tipo.lower()]
        for i in range(len(partes) - 1, 0, -1):
            m = re.match(patron, partes[i] + " ", re.IGNORECASE)
            if m:
                partes[i] = f"{partes[i][:m.end() - 1].rstrip()} {valor}"
                break
        else:
            partes.append(f"{tipo} {valor}")
        self.poner(nombre, clave, " | ".join(partes))

    # ------------------------------------------------------------ colores de formas
    def color_de_forma(self, nombre: str) -> tuple[str, str] | None:
        """(opción, color) del primer «Fill Color …» que se puede cambiar en el propio meter."""
        s = self.por_nombre.get(nombre.lower())
        if s is None:
            return None
        claves = sorted((k for k in s.opciones if re.fullmatch(r"shape\d*", k)), key=lambda k: int(k[5:] or 1))
        extendidas = []
        for k in claves:
            valor = s.opciones[k][2]
            m = re.search(r"\|\s*Fill\s+Color\s+([^|]+)", valor, re.IGNORECASE)
            if m:
                return s.opciones[k][1], m[1].strip()
            for e in re.findall(r"\|\s*Extend\s+([^|]+)", valor, re.IGNORECASE):
                extendidas += [x.strip().lower() for x in e.split(",")]
        for k in extendidas:
            if k in s.opciones:
                m = re.search(r"Fill\s+Color\s+([^|]+)", s.opciones[k][2], re.IGNORECASE)
                if m:
                    return s.opciones[k][1], m[1].strip()
        return None

    def cambiar_color_forma(self, nombre: str, color: str) -> bool:
        encontrado = self.color_de_forma(nombre)
        if not encontrado:
            return False
        clave, _actual = encontrado
        valor = self.valor_propio(nombre, clave)
        nuevo = re.sub(r"(Fill\s+Color\s+)([^|]+?)(\s*(\||$))", lambda m: f"{m[1]}{color}{m[3]}", valor, count=1,
                       flags=re.IGNORECASE)
        self.poner(nombre, clave, nuevo)
        return True


# ====================================================================== @Include

def resolver_incluidos(lineas: list[str], ruta: Path, carpeta_tema: Path | None, skins: Path) -> list[Path]:
    """Rutas de los archivos que incluye un widget (@Include=#@#Variables.inc…)."""
    reemplazos = {"#@#": (carpeta_tema / "@Resources") if carpeta_tema else None, "#CURRENTPATH#": ruta.parent,
                  "#ROOTCONFIGPATH#": carpeta_tema, "#SKINSPATH#": skins}
    rutas = []
    for linea in lineas:
        m = re.match(r"^\s*@Include\d*\s*=\s*(.+?)\s*$", linea, re.IGNORECASE)
        if not m:
            continue
        r = m[1].strip('"')
        for var, valor in reemplazos.items():
            if valor is not None:
                r = re.sub(re.escape(var), lambda _m, v=valor: str(v) + "\\", r, flags=re.IGNORECASE)
        if "#" in r:
            continue
        p = Path(r) if Path(r).is_absolute() else ruta.parent / r
        if p.is_file():
            rutas.append(p)
    return rutas
