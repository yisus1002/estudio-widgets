"""Dibuja el ícono de la app (estudio/recursos/icono.ico) sin librerías externas.

Un cuadro azul con tres «widgets» blancos: una tarjeta con barra, un cuadro y un círculo.
Cada tamaño se dibuja aparte con bordes suavizados y se guarda como PNG dentro del .ico.
"""
import math
import struct
import zlib
from pathlib import Path

DESTINO = Path(__file__).resolve().parent.parent / "estudio" / "recursos" / "icono.ico"
TAMANOS = (16, 24, 32, 48, 64, 128, 256)

ARRIBA, ABAJO = (79, 143, 247), (29, 78, 216)
BLANCO, ACENTO = (255, 255, 255), (29, 78, 216)


def caja_redonda(x, y, x0, y0, x1, y1, r):
    """Distancia con signo a un rectángulo de esquinas redondas (negativa = dentro)."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    qx = abs(x - cx) - ((x1 - x0) / 2 - r)
    qy = abs(y - cy) - ((y1 - y0) / 2 - r)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def circulo(x, y, cx, cy, r):
    return math.hypot(x - cx, y - cy) - r


# (distancia, color, opacidad), en coordenadas de 256 × 256, de atrás hacia adelante
FIGURAS = [
    (lambda x, y: caja_redonda(x, y, 8, 8, 248, 248, 56), None, 1.0),          # fondo con degradado
    (lambda x, y: caja_redonda(x, y, 44, 50, 212, 126, 16), BLANCO, 0.96),     # tarjeta grande
    (lambda x, y: caja_redonda(x, y, 66, 98, 190, 108, 5), (210, 222, 245), 1.0),   # pista de la barra
    (lambda x, y: caja_redonda(x, y, 66, 98, 146, 108, 5), ACENTO, 1.0),       # barra
    (lambda x, y: caja_redonda(x, y, 66, 66, 130, 80, 7), ACENTO, 0.85),       # título
    (lambda x, y: caja_redonda(x, y, 44, 142, 120, 210, 16), BLANCO, 0.85),    # cuadro
    (lambda x, y: circulo(x, y, 174, 176, 35), BLANCO, 0.70),                  # círculo
]


def pixeles(tam):
    escala = tam / 256
    filas = []
    for j in range(tam):
        fila = bytearray([0])                           # filtro PNG «ninguno»
        for i in range(tam):
            x, y = (i + 0.5) / escala, (j + 0.5) / escala
            r = g = b = a = 0.0
            for distancia, color, opacidad in FIGURAS:
                cubre = min(1.0, max(0.0, 0.5 - distancia(x, y) * escala)) * opacidad
                if cubre <= 0:
                    continue
                if color is None:
                    t = y / 256
                    color = tuple(ARRIBA[k] + (ABAJO[k] - ARRIBA[k]) * t for k in range(3))
                # «encima de» con alfa premultiplicado
                r, g, b = (c * cubre + v * (1 - cubre) for c, v in zip(color, (r, g, b)))
                a = cubre + a * (1 - cubre)
            if a > 0:
                fila += bytes((round(min(255.0, r / a)), round(min(255.0, g / a)),
                               round(min(255.0, b / a)), round(a * 255)))
            else:
                fila += bytes(4)
        filas.append(bytes(fila))
    return b"".join(filas)


def png(tam):
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))
    cabecera = struct.pack(">IIBBBBB", tam, tam, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) +
            trozo(b"IDAT", zlib.compress(pixeles(tam), 9)) + trozo(b"IEND", b""))


def main():
    imagenes = [png(t) for t in TAMANOS]
    salida = struct.pack("<HHH", 0, 1, len(imagenes))
    posicion = 6 + 16 * len(imagenes)
    for tam, datos in zip(TAMANOS, imagenes):
        lado = 0 if tam == 256 else tam
        salida += struct.pack("<BBBBHHII", lado, lado, 0, 0, 1, 32, len(datos), posicion)
        posicion += len(datos)
    salida += b"".join(imagenes)
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_bytes(salida)
    (DESTINO.parent / "icono.png").write_bytes(imagenes[-1])
    print(f"{DESTINO}  ({len(salida) // 1024} KB)")


if __name__ == "__main__":
    main()
