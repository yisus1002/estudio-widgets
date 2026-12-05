"""Formas a medida para tarjetas y cuadros: esquinas cortadas, bordes de sierra, ondas, hexágonos…

Rainmeter dibuja formas libres con  Shape=Path Contorno  y una opción con el camino:
    Contorno=0,0 | LineTo 200,0 | ArcTo 200,12,12,12 | … | ClosePath 1
Escribir ese camino a mano es lo difícil. Aquí se describe la forma con unos pocos datos
(una «Forma»), se guarda en el meter como  FormaEstudio=caja w=200 h=120 esquinas=… lados=…
para poder volver a editarla, y se convierte en el camino.
Rainmeter no usa FormaEstudio: solo la lee el Estudio.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

CLAVE = "FormaEstudio"

ESQUINAS = {"recta": "Recta", "redonda": "Redonda", "cortada": "Cortada", "dentro": "Hacia dentro"}
LADOS = {"liso": "Liso", "sierra": "Sierra", "ondas": "Ondas", "almenas": "Almenas", "muesca": "Muesca"}
TIPOS = {"caja": "Caja", "hexagono": "Hexágono", "paralelogramo": "Inclinada", "flecha": "Flecha",
         "triangulo": "Triángulo", "rombo": "Rombo", "estrella": "Estrella", "burbuja": "Burbuja"}
NOMBRES_ESQUINA = ["Arriba izquierda", "Arriba derecha", "Abajo derecha", "Abajo izquierda"]
NOMBRES_LADO = ["Arriba", "Derecha", "Abajo", "Izquierda"]
# qué significa «punta» en cada tipo
PUNTA = {"hexagono": "Corte de los lados", "paralelogramo": "Inclinación", "flecha": "Largo de la punta",
         "estrella": "Puntas", "burbuja": "Largo de la cola"}


def _n(v: float) -> str:
    v = round(v, 2)
    return str(int(v)) if float(v).is_integer() else f"{v:g}"


@dataclass
class Forma:
    tipo: str = "caja"
    w: float = 200
    h: float = 120
    esquinas: list = field(default_factory=lambda: [("redonda", 12.0)] * 4)  # ↖ ↗ ↘ ↙
    lados: list = field(default_factory=lambda: [("liso", 10.0)] * 4)        # arriba, derecha, abajo, izquierda
    punta: float = 0          # parámetro propio del tipo (ver PUNTA)
    radio: float = 0          # esquinas redondeadas de la burbuja
    x: float = 0              # corrimiento (p. ej. 0.5 para que un borde de 1 px quede nítido)
    y: float = 0

    # ------------------------------------------------------------ texto  ⇄  Forma
    def texto(self) -> str:
        partes = [self.tipo, f"w={_n(self.w)}", f"h={_n(self.h)}"]
        if self.tipo == "caja":
            partes.append("esquinas=" + ",".join(f"{e}:{_n(t)}" for e, t in self.esquinas))
            partes.append("lados=" + ",".join(f"{l}:{_n(t)}" for l, t in self.lados))
        if self.punta:
            partes.append(f"punta={_n(self.punta)}")
        if self.radio:
            partes.append(f"radio={_n(self.radio)}")
        if self.x or self.y:
            partes.append(f"x={_n(self.x)} y={_n(self.y)}")
        return " ".join(partes)

    @classmethod
    def leer(cls, texto: str) -> Forma | None:
        partes = texto.split()
        if not partes or partes[0] not in TIPOS:
            return None
        f = cls(tipo=partes[0])
        try:
            for p in partes[1:]:
                clave, _, valor = p.partition("=")
                if clave in ("w", "h", "punta", "radio", "x", "y"):
                    setattr(f, clave, float(valor))
                elif clave in ("esquinas", "lados"):
                    validos = ESQUINAS if clave == "esquinas" else LADOS
                    lista = []
                    for item in valor.split(","):
                        estilo, _, tam = item.partition(":")
                        lista.append((estilo if estilo in validos else "recta" if clave == "esquinas" else "liso",
                                      float(tam or 0)))
                    setattr(f, clave, (lista + getattr(cls(), clave))[:4])
        except ValueError:
            return None
        return f

    # ------------------------------------------------------------ puntos y camino
    def segmentos(self) -> list[tuple]:
        """Lista de pasos: ("inicio", x, y), ("linea", x, y), ("arco", x, y, r, horario), ("curva", x, y, cx, cy)."""
        w, h = max(2.0, self.w), max(2.0, self.h)
        if self.tipo == "caja":
            pasos = self._caja(w, h)
        elif self.tipo == "burbuja":
            pasos = self._burbuja(w, h)
        else:
            pasos = [("linea", x, y) for x, y in self._poligono(w, h)]
            pasos[0] = ("inicio",) + pasos[0][1:]
        return [(p[0], p[1] + self.x, p[2] + self.y) + tuple(
            (v + (self.x if i % 2 == 0 else self.y)) if p[0] == "curva" else v for i, v in enumerate(p[3:]))
            for p in pasos]

    def _poligono(self, w, h):
        t = self.tipo
        if t == "hexagono":
            c = min(self.punta or h / 2 * 0.58, w / 2)
            return [(c, 0), (w - c, 0), (w, h / 2), (w - c, h), (c, h), (0, h / 2)]
        if t == "paralelogramo":
            c = min(self.punta or h * 0.3, w / 2)
            return [(c, 0), (w, 0), (w - c, h), (0, h)]
        if t == "flecha":
            c = min(self.punta or h / 2, w)
            return [(0, 0), (w - c, 0), (w, h / 2), (w - c, h), (0, h)]
        if t == "triangulo":
            return [(w / 2, 0), (w, h), (0, h)]
        if t == "rombo":
            return [(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)]
        if t == "estrella":
            n = int(min(24, max(3, self.punta or 5)))
            pts = []
            for i in range(n * 2):
                ang = -math.pi / 2 + i * math.pi / n
                r = 1 if i % 2 == 0 else 0.45
                pts.append((w / 2 + r * w / 2 * math.cos(ang), h / 2 + r * h / 2 * math.sin(ang)))
            return pts
        return [(0, 0), (w, 0), (w, h), (0, h)]

    def _burbuja(self, w, h):
        cola = min(self.punta or 14, h - 10)
        cuerpo = h - cola
        r = min(self.radio or 12, w / 2, cuerpo / 2)
        x0 = min(max(r + 4, 24), w - r - 20)
        p = [("inicio", r, 0), ("linea", w - r, 0)]
        p += [("arco", w, r, r, True)] if r else []
        p += [("linea", w, cuerpo - r)]
        p += [("arco", w - r, cuerpo, r, True)] if r else []
        p += [("linea", x0 + 16, cuerpo), ("linea", x0, h), ("linea", x0, cuerpo), ("linea", r, cuerpo)]
        p += [("arco", 0, cuerpo - r, r, True)] if r else []
        p += [("linea", 0, r)]
        p += [("arco", r, 0, r, True)] if r else []
        return p

    def _caja(self, w, h):
        esq = []
        for estilo, t in self.esquinas:
            t = 0.0 if estilo == "recta" else max(0.0, min(t, w / 2, h / 2))
            esq.append((estilo if t else "recta", t))
        # esquinas en sentido horario: punto de la esquina y dirección de los lados que llegan/salen
        vertices = [(0, 0), (w, 0), (w, h), (0, h)]
        direcciones = [(1, 0), (0, 1), (-1, 0), (0, -1)]       # dirección de cada lado (arriba, der., abajo, izq.)
        (e0, t0) = esq[0]
        pasos = [("inicio", t0, 0.0)]
        for i in range(4):
            # lado i: va desde la esquina i hasta la esquina i+1
            j = (i + 1) % 4
            dx, dy = direcciones[i]
            ax, ay = vertices[i][0] + dx * esq[i][1], vertices[i][1] + dy * esq[i][1]
            bx, by = vertices[j][0] - dx * esq[j][1], vertices[j][1] - dy * esq[j][1]
            pasos += self._lado(self.lados[i], (ax, ay), (bx, by), (dx, dy))
            # esquina j: desde el final del lado i hasta el inicio del lado j
            estilo, t = esq[j]
            ndx, ndy = direcciones[j]
            fin = (vertices[j][0] + ndx * t, vertices[j][1] + ndy * t)
            if estilo == "redonda":
                pasos.append(("arco",) + fin + (t, True))
            elif estilo == "dentro":
                pasos.append(("arco",) + fin + (t, False))
            elif estilo == "cortada":
                pasos.append(("linea",) + fin)
            else:
                pasos.append(("linea",) + vertices[j])
        return pasos

    @staticmethod
    def _lado(lado, a, b, d):
        """Pasos para recorrer un lado de a a b (sin incluir a). Los dientes van hacia adentro."""
        estilo, t = lado
        largo = math.hypot(b[0] - a[0], b[1] - a[1])
        if estilo == "liso" or t <= 0 or largo < 2:
            return [("linea",) + b]
        nx, ny = -d[1], d[0]                      # normal hacia adentro (recorrido horario, y hacia abajo)
        punto = lambda s, prof: (a[0] + d[0] * s + nx * prof, a[1] + d[1] * s + ny * prof)   # noqa: E731
        if estilo == "muesca":
            r = min(t, largo / 2 - 1)
            m = largo / 2
            return [("linea",) + punto(m - r, 0), ("arco",) + punto(m + r, 0) + (r, False), ("linea",) + b]
        n = max(1, round(largo / (2 * t)))
        paso = largo / n
        pasos = []
        for k in range(n):
            s0 = k * paso
            if estilo == "sierra":
                pasos += [("linea",) + punto(s0 + paso / 2, t), ("linea",) + punto(s0 + paso, 0)]
            elif estilo == "ondas":
                pasos.append(("curva",) + punto(s0 + paso, 0) + punto(s0 + paso / 2, 2 * t))
            elif estilo == "almenas":
                pasos += [("linea",) + punto(s0 + paso / 4, 0), ("linea",) + punto(s0 + paso / 4, t),
                          ("linea",) + punto(s0 + paso * 3 / 4, t), ("linea",) + punto(s0 + paso * 3 / 4, 0),
                          ("linea",) + punto(s0 + paso, 0)]
        pasos[-1] = pasos[-1][:1] + b + pasos[-1][3:]     # que termine justo en b (sin errores de redondeo)
        return pasos

    def camino(self) -> str:
        """El valor de la opción Contorno=… para Shape=Path."""
        partes = []
        for p in self.segmentos():
            if p[0] == "inicio":
                partes.append(f"{_n(p[1])},{_n(p[2])}")
            elif p[0] == "linea":
                partes.append(f"LineTo {_n(p[1])},{_n(p[2])}")
            elif p[0] == "arco":
                # ArcTo X, Y, RadioX, RadioY, Ángulo, Sentido (0 = horario, 1 = antihorario)
                partes.append(f"ArcTo {_n(p[1])},{_n(p[2])},{_n(p[3])},{_n(p[3])},0,{0 if p[4] else 1}")
            elif p[0] == "curva":
                partes.append(f"CurveTo {_n(p[1])},{_n(p[2])},{_n(p[3])},{_n(p[4])}")
        partes.append("ClosePath 1")
        return " | ".join(partes)


# ------------------------------------------------------------------ galería
def _caja(esquinas, lados=("liso", 0)) -> Forma:
    e = esquinas if isinstance(esquinas, list) else [esquinas] * 4
    l_ = lados if isinstance(lados, list) else [lados] * 4
    return Forma("caja", esquinas=list(e), lados=list(l_))


GALERIA: dict[str, Forma] = {
    "Redondeada": _caja(("redonda", 14)),
    "Recta": _caja(("recta", 0)),
    "Esquinas cortadas": _caja(("cortada", 14)),
    "Corte en diagonal": _caja([("cortada", 22), ("recta", 0), ("cortada", 22), ("recta", 0)]),
    "Una esquina cortada": _caja([("recta", 0), ("cortada", 26), ("recta", 0), ("recta", 0)]),
    "Esquinas hacia dentro": _caja(("dentro", 14)),
    "Ticket": _caja(("redonda", 10), [("liso", 0), ("muesca", 12), ("liso", 0), ("muesca", 12)]),
    "Sierra abajo": _caja([("redonda", 10), ("redonda", 10), ("recta", 0), ("recta", 0)],
                          [("liso", 0), ("liso", 0), ("sierra", 8), ("liso", 0)]),
    "Ondas abajo": _caja([("redonda", 10), ("redonda", 10), ("recta", 0), ("recta", 0)],
                         [("liso", 0), ("liso", 0), ("ondas", 5), ("liso", 0)]),
    "Almenas arriba": _caja(("recta", 0), [("almenas", 8), ("liso", 0), ("liso", 0), ("liso", 0)]),
    "Hexágono": Forma("hexagono"),
    "Inclinada": Forma("paralelogramo"),
    "Flecha": Forma("flecha"),
    "Burbuja": Forma("burbuja"),
    "Triángulo": Forma("triangulo"),
    "Rombo": Forma("rombo"),
    "Estrella": Forma("estrella", punta=5),
}


def de_galeria(nombre: str, w: float, h: float, x: float = 0, y: float = 0) -> Forma:
    f = GALERIA[nombre]
    return replace(f, w=w, h=h, x=x, y=y, esquinas=list(f.esquinas), lados=list(f.lados))


def puntos(forma: Forma, pasos_curva: int = 8) -> list[float]:
    """Contorno como lista plana de puntos (para dibujar miniaturas)."""
    from .lienzo import puntos_de_camino
    return puntos_de_camino(forma.segmentos(), pasos_curva)
