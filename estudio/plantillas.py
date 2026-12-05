"""Plantillas: convierten opciones de un formulario en el texto .ini de un widget.

Estructura modular de un tema (la misma idea que «Moderno»):

    MiTema\\
    ├── @Resources\\
    │   ├── Variables.inc   colores, letras y ajustes (#ColorAcento#, #Fuente#…)
    │   ├── Estilos.inc     estilos compartidos (MeterStyle=EstiloTexto…)
    │   ├── Imagenes\\      imágenes del tema  (#@#Imagenes\\fondo.png)
    │   └── Fonts\\         letras propias: Rainmeter las carga solo
    ├── Reloj\\Reloj.ini
    └── Sistema\\Sistema.ini …

Cada widget incluye los dos .inc, así que al cambiar un color en «Personalizar»
o un estilo en Estilos.inc cambian todos los widgets a la vez.
"""
from __future__ import annotations

import getpass
from dataclasses import dataclass
from pathlib import Path

from . import idioma
from .archivos import UTF16, escribir_texto, leer_texto
from .idioma import desde_mostrado, t, tv
from .variables import ArchivoVariables, archivos_de_variables

# ---------------------------------------------------------------- variables

VARIABLES_BASE: dict[str, str] = {
    "Nombre": getpass.getuser().capitalize(),
    "ColorAcento": "96,165,250",
    "ColorTexto": "255,255,255",
    "ColorTextoSuave": "255,255,255,170",
    "ColorFondo": "18,18,26,150",
    "ColorBorde": "255,255,255,28",
    "ColorPista": "255,255,255,30",
    "RadioEsquinas": "16",
    "Fuente": "Segoe UI",
    "FuenteIconos": "Segoe Fluent Icons",
    "Navegador": "https://www.google.com",
    "FormatoHora": "%H:%M",
}

_AYUDAS = {
    "Nombre": "Tu nombre, para el saludo del reloj",
    "ColorAcento": "Color principal (barras, saludo, botones al pasar el mouse)",
    "ColorTexto": "Color del texto principal",
    "ColorTextoSuave": "Color del texto secundario (fechas, etiquetas)",
    "ColorFondo": "Fondo de las tarjetas. El 4.º número es la transparencia (0-255)",
    "ColorBorde": "Borde fino de las tarjetas",
    "ColorPista": "Parte vacía de las barras de progreso",
    "RadioEsquinas": "Redondeo de las esquinas de las tarjetas (0 = esquinas rectas)",
    "Fuente": "Tipo de letra de los textos",
    "FuenteIconos": "Tipo de letra de los íconos (no cambiar salvo que sepas lo que haces)",
    "Navegador": "Página que abre el botón del navegador",
    "FormatoHora": "%H:%M = 24 horas   |   %#I:%M = 12 horas",
}


def texto_variables_inc() -> str:
    lineas = [
        "; ==========================================================",
        ";  Ajustes del tema. Creado con Estudio de Widgets.",
        ";  Los colores son R,G,B o R,G,B,Transparencia (0-255).",
        "; ==========================================================",
        "[Variables]",
    ]
    for clave, valor in VARIABLES_BASE.items():
        lineas += [f"; {tv(_AYUDAS[clave])}", f"{clave}={valor}", ""]
    return "\n".join(lineas)


def asegurar_variables(carpeta_tema: Path) -> Path:
    """Crea @Resources\\Variables.inc si no existe, o le añade las claves que falten."""
    ruta = carpeta_tema / "@Resources" / "Variables.inc"
    if not ruta.exists():
        escribir_texto(ruta, texto_variables_inc(), UTF16)
        return ruta
    archivo = ArchivoVariables(ruta)
    if archivo.agregar_faltantes(VARIABLES_BASE, "--- Añadido por Estudio de Widgets ---"):
        archivo.guardar()
    return ruta


# ----------------------------------------------------------------- estilos

ESTILOS_BASE: dict[str, tuple[str, list[str]]] = {
    "EstiloTexto": ("Texto normal con la letra y el color del tema",
                    ["FontFace=#Fuente#", "FontColor=#ColorTexto#", "AntiAlias=1"]),
    "EstiloSombra": ("Sombra suave detrás del texto. Se combina:  MeterStyle=EstiloTexto | EstiloSombra",
                     ["StringEffect=Shadow", "FontEffectColor=0,0,0,70"]),
    "EstiloTitulo": ("Título pequeño en el color de acento (encabezado de una tarjeta)",
                     ["FontFace=#Fuente#", "FontSize=9", "FontWeight=700", "FontColor=#ColorAcento#", "AntiAlias=1"]),
    "EstiloEtiqueta": ("Texto secundario, p. ej. «Procesador»",
                       ["FontFace=#Fuente#", "FontSize=11", "FontColor=#ColorTextoSuave#", "AntiAlias=1"]),
    "EstiloValor": ("Valor destacado alineado a la derecha, p. ej. «42 %»",
                    ["FontFace=#Fuente#", "FontSize=11", "FontWeight=600", "FontColor=#ColorTexto#", "AntiAlias=1",
                     "StringAlign=Right"]),
    "EstiloIcono": ("Ícono de Segoe Fluent Icons, centrado. Texto:  Text=[\\xE8B7]",
                    ["FontFace=#FuenteIconos#", "FontSize=15", "FontColor=#ColorTexto#", "StringAlign=CenterCenter",
                     "AntiAlias=1"]),
    "EstiloTarjeta": ("Fondo de tarjeta. Úsalo así:  Shape=Rectangle 0,0,ancho,alto,#RadioEsquinas# | Extend RellenoTarjeta",
                      ["RellenoTarjeta=Fill Color #ColorFondo# | StrokeWidth 1 | Stroke Color #ColorBorde#"]),
}


def _bloque_estilo(nombre: str) -> list[str]:
    ayuda, claves = ESTILOS_BASE[nombre]
    return [f"; {ayuda}", f"[{nombre}]", *claves, ""]


def texto_estilos_inc() -> str:
    lineas = [
        "; ==========================================================",
        ";  Estilos compartidos por todos los widgets del tema.",
        ";  Un widget los usa con  MeterStyle=EstiloTexto  (o varios: EstiloTexto | EstiloSombra).",
        ";  Lo que cambies aquí cambia en todos los widgets a la vez.",
        "; ==========================================================",
        "",
    ]
    for nombre in ESTILOS_BASE:
        lineas += _bloque_estilo(nombre)
    return "\n".join(lineas)


def asegurar_estilos(carpeta_tema: Path) -> Path:
    """Crea @Resources\\Estilos.inc si no existe, o le añade los estilos que falten (sin tocar los demás)."""
    ruta = carpeta_tema / "@Resources" / "Estilos.inc"
    if not ruta.exists():
        escribir_texto(ruta, texto_estilos_inc(), UTF16)
        return ruta
    texto, cod = leer_texto(ruta)
    existentes = {l.strip()[1:-1].strip().lower() for l in texto.splitlines()
                  if l.strip().startswith("[") and l.strip().endswith("]")}
    faltan = [n for n in ESTILOS_BASE if n.lower() not in existentes]
    if faltan:
        lineas = texto.rstrip("\r\n").splitlines() + ["", "; --- Añadido por Estudio de Widgets ---"]
        for n in faltan:
            lineas += _bloque_estilo(n)
        escribir_texto(ruta, "\n".join(lineas), cod)
    return ruta


LEEME = """Tema creado con Estudio de Widgets.

@Resources\\Variables.inc  -> colores, letras y ajustes de todo el tema (#ColorAcento#, #Fuente#...)
@Resources\\Estilos.inc    -> estilos compartidos (MeterStyle=EstiloTexto...)
@Resources\\Imagenes\\     -> pon aquí tus imágenes y úsalas con  ImageName=#@#Imagenes\\archivo.png
@Resources\\Fonts\\        -> pon aquí letras .ttf/.otf: Rainmeter las carga solo para este tema
Cada widget va en su propia carpeta: Reloj\\Reloj.ini, Sistema\\Sistema.ini...
"""


def asegurar_estructura(carpeta_tema: Path) -> None:
    """Deja el tema con la estructura modular completa, sin borrar ni pisar nada que ya exista."""
    recursos = carpeta_tema / "@Resources"
    for sub in ("Imagenes", "Fonts"):
        (recursos / sub).mkdir(parents=True, exist_ok=True)
    asegurar_variables(carpeta_tema)
    asegurar_estilos(carpeta_tema)
    leeme = recursos / "LEEME.txt"
    if not leeme.exists():
        leeme.write_text(LEEME, encoding="utf-8-sig")


def plantilla_por_defecto(tipo: str) -> str:
    if tipo == "Reloj":
        return reloj()
    if tipo == "Sistema":
        return sistema()
    if tipo == "Accesos":
        return accesos(CATALOGO_ACCESOS[:6])
    return nota(t("Pendientes"), t("• Revisar correo\n• Llamar a …"))


def crear_tema(carpeta_tema: Path, tipos: list[str], colores_de: Path | None = None) -> list[Path]:
    """Crea un tema completo: estructura de @Resources + un widget por cada tipo.
    colores_de: carpeta de otro tema del que copiar colores y letras (o None para los predeterminados).
    Devuelve los .ini creados."""
    asegurar_estructura(carpeta_tema)
    if colores_de is not None:
        destino = ArchivoVariables(carpeta_tema / "@Resources" / "Variables.inc")
        for archivo in archivos_de_variables(colores_de):
            origen = ArchivoVariables(archivo)
            for clave in VARIABLES_BASE:
                v = origen.obtener(clave)
                if v is not None and "#" not in v.valor:
                    destino.cambiar(clave, v.valor)
        destino.guardar()
    creados = []
    for tipo in tipos:
        ini = carpeta_tema / tipo / f"{tipo}.ini"
        escribir_texto(ini, plantilla_por_defecto(tipo), UTF16)
        creados.append(ini)
    return creados


# ----------------------------------------------------------------- comunes

def _cabecera(nombre: str, info: str, update: int = 1000, extra: str = "", variables: str = "") -> str:
    """variables: líneas «Clave=valor» propias del widget. Van antes de @Include2 porque todo lo que
    se escriba después de incluir Estilos.inc pasaría a formar parte de su último estilo."""
    return f"""[Rainmeter]
Update={update}
AccurateText=1
{extra}
[Metadata]
Name={nombre}
Author=Estudio de Widgets
Information={info}
Version=1.0

[Variables]
; Variables.inc = colores y letras del tema  ·  Estilos.inc = estilos compartidos (MeterStyle)
@Include=#@#Variables.inc
{variables}@Include2=#@#Estilos.inc
"""


def _texto_seguro(texto: str) -> str:
    """Evita que Rainmeter interprete # o saltos de línea del usuario."""
    return texto.replace("#", "").replace("\r", "").replace("\n", "#CRLF#").strip()


def _fondo(ancho: int, alto: int | str, radio: int | str = "#RadioEsquinas#", extra: str = "") -> str:
    return f"""[Fondo]
Meter=Shape
MeterStyle=EstiloTarjeta
Shape=Rectangle 0.5,0.5,{ancho},{alto},{radio} | Extend RellenoTarjeta
{extra}"""


# ------------------------------------------------------------------- reloj

TAMANOS_RELOJ = {"Pequeño": 48, "Mediano": 80, "Grande": 110}


def reloj(saludo: bool = True, fecha: bool = True, tamano: str = "Mediano") -> str:
    fs = TAMANOS_RELOJ.get(desde_mostrado(tamano, TAMANOS_RELOJ), 80)
    s = _cabecera(tv("Reloj"), t("Hora grande, saludo y fecha en español."), extra="DynamicWindowSize=1\n")
    s += """
; ---------------- Medidas (de dónde salen los datos) ----------------
[MedidaHora]
Measure=Time
Format=#FormatoHora#
"""
    if fecha:
        formato, locale = ("%A, %#d de %B", "es-CO") if idioma.idioma() == "es" else ("%A, %B %#d", "en-US")
        s += f"""
[MedidaFecha]
Measure=Time
Format={formato}
FormatLocale={locale}
"""
    if saludo:
        manana, tarde, noche = t("Buenos días, #Nombre#"), t("Buenas tardes, #Nombre#"), t("Buenas noches, #Nombre#")
        s += f"""
[MedidaH]
Measure=Time
Format=%#H

[MedidaSaludo]
Measure=Calc
Formula=[MedidaH]
DynamicVariables=1
IfCondition=(MedidaSaludo < 12)
IfTrueAction=[!SetOption TextoSaludo Text "{manana}"]
IfCondition2=(MedidaSaludo >= 12) && (MedidaSaludo < 19)
IfTrueAction2=[!SetOption TextoSaludo Text "{tarde}"]
IfCondition3=(MedidaSaludo >= 19)
IfTrueAction3=[!SetOption TextoSaludo Text "{noche}"]
"""
    s += """
; ---------------- Meters (lo que se ve) ----------------
; (los estilos EstiloTexto y EstiloSombra están en @Resources\\Estilos.inc)
"""
    if saludo:
        s += f"""
[TextoSaludo]
Meter=String
MeterStyle=EstiloTexto | EstiloSombra
Text={t('Hola, #Nombre#')}
FontSize={max(11, round(fs * 0.19))}
FontWeight=600
FontColor=#ColorAcento#
X=6
Y=0
"""
    s += f"""
[TextoHora]
Meter=String
MeterStyle=EstiloTexto | EstiloSombra
MeasureName=MedidaHora
FontSize={fs}
FontWeight=300
FontColor=#ColorTexto#
X=0
Y={"-" + str(round(fs * 0.1)) + "R" if saludo else "0"}

[LineaAcento]
Meter=Shape
Shape=Rectangle 0,0,{round(fs * 0.9)},5,2.5 | Fill Color #ColorAcento# | StrokeWidth 0
X={round(fs * 0.1)}
Y=-{round(fs * 0.08)}R
"""
    if fecha:
        s += f"""
[TextoFecha]
Meter=String
MeterStyle=EstiloTexto | EstiloSombra
MeasureName=MedidaFecha
FontSize={max(11, round(fs * 0.21))}
FontColor=#ColorTextoSuave#
X=6
Y=10R
"""
    return s


# ----------------------------------------------------------------- sistema

def sistema(cpu: bool = True, ram: bool = True, disco: bool = True, red: bool = True,
            unidad: str = "C:", titulo: str | None = None) -> str:
    titulo = titulo if titulo is not None else t("SISTEMA")
    unidad = (unidad.strip().rstrip("\\").upper() or "C:")
    if not unidad.endswith(":"):
        unidad += ":"
    ancho, ancho_barra = 260, 224
    s = _cabecera(tv("Sistema"), t("Uso de procesador, memoria, disco y red."), variables=f"AnchoBarra={ancho_barra}\n")
    s += "\n; ---------------- Medidas ----------------\n"
    filas = []  # (etiqueta, medida_porcentaje)
    if cpu:
        s += "[MedidaCPU]\nMeasure=CPU\n\n"
        filas.append((t("Procesador"), "MedidaCPU"))
    if ram:
        s += """[MedidaRAM]
Measure=PhysicalMemory

[MedidaRAMTotal]
Measure=PhysicalMemory
Total=1
UpdateDivider=60

[MedidaRAMPct]
Measure=Calc
Formula=MedidaRAMTotal > 0 ? (MedidaRAM / MedidaRAMTotal * 100) : 0

"""
        filas.append((t("Memoria"), "MedidaRAMPct"))
    if disco:
        s += f"""[MedidaDisco]
Measure=FreeDiskSpace
Drive={unidad}
InvertMeasure=1
UpdateDivider=30

[MedidaDiscoTotal]
Measure=FreeDiskSpace
Drive={unidad}
Total=1
UpdateDivider=300

[MedidaDiscoPct]
Measure=Calc
Formula=MedidaDiscoTotal > 0 ? (MedidaDisco / MedidaDiscoTotal * 100) : 0
UpdateDivider=30

"""
        filas.append((t("Disco {unidad}", unidad=unidad), "MedidaDiscoPct"))
    if red:
        s += "[MedidaBajada]\nMeasure=NetIn\n\n[MedidaSubida]\nMeasure=NetOut\n\n"

    # alto de la tarjeta según las filas elegidas
    y = 42
    posiciones = []
    for _ in filas:
        posiciones.append(y)
        y += 42
    y_red = (posiciones[-1] + 50) if (red and filas) else 42
    if red:
        alto = y_red + 40
    elif filas:
        alto = posiciones[-1] + 48
    else:
        alto = 60

    if filas:
        s += """; ---------------- Estilos propios de este widget ----------------
; (EstiloTitulo, EstiloEtiqueta y EstiloValor están en @Resources\\Estilos.inc)
[EstiloPista]
Shape=Rectangle 0,0,#AnchoBarra#,6,3 | Fill Color #ColorPista# | StrokeWidth 0
X=18

"""
    s += f"""; ---------------- Meters ----------------
{_fondo(ancho, alto)}
[Titulo]
Meter=String
MeterStyle=EstiloTitulo
Text={_texto_seguro(titulo).upper()}
X=18
Y=16
"""
    for n, ((etiqueta, medida), y) in enumerate(zip(filas, posiciones), start=1):
        s += f"""
; --- {etiqueta} ---
[Etiqueta{n}]
Meter=String
MeterStyle=EstiloEtiqueta
X=18
Text={etiqueta}
Y={y}

[Valor{n}]
Meter=String
MeterStyle=EstiloValor
X={ancho - 18}
MeasureName={medida}
Text=%1%
NumOfDecimals=0
Y={y}

[Pista{n}]
Meter=Shape
MeterStyle=EstiloPista
Y={y + 24}

[Barra{n}]
Meter=Shape
Shape=Rectangle 0,0,(Clamp(#AnchoBarra# * [{medida}] / 100, 6, #AnchoBarra#)),6,3 | Fill Color #ColorAcento# | StrokeWidth 0
DynamicVariables=1
X=18
Y={y + 24}
"""
    if red:
        s += f"""
; --- Red ---
[EtiquetaRed]
Meter=String
MeterStyle=EstiloEtiqueta
X=18
Text={t('Red')}
Y={y_red}

[ValorRed]
Meter=String
MeterStyle=EstiloValor
X={ancho - 18}
MeasureName=MedidaBajada
MeasureName2=MedidaSubida
Text=↓ %1B/s   ↑ %2B/s
AutoScale=1
NumOfDecimals=1
FontWeight=400
Y={y_red}
"""
    return s


# ----------------------------------------------------------------- accesos

@dataclass
class Acceso:
    nombre: str
    icono: str      # código del ícono en Segoe Fluent Icons, p. ej. "E8B7"
    accion: str     # acción de Rainmeter, p. ej. ["explorer.exe"]


CATALOGO_ACCESOS: list[Acceso] = [
    Acceso("Explorador de archivos", "E8B7", '["explorer.exe"]'),
    Acceso("Navegador", "E774", '["#Navegador#"]'),
    Acceso("Descargas", "E896", '["explorer.exe" shell:Downloads]'),
    Acceso("Documentos", "E8A5", '["explorer.exe" shell:Personal]'),
    Acceso("Terminal", "E756", '["wt.exe"]'),
    Acceso("Configuración de Windows", "E713", '["ms-settings:"]'),
    Acceso("Papelera de reciclaje", "E74D", '["explorer.exe" shell:RecycleBinFolder]'),
    Acceso("Calculadora", "E8EF", '["calc.exe"]'),
    Acceso("Bloc de notas", "E70F", '["notepad.exe"]'),
    Acceso("Correo", "E715", '["mailto:"]'),
]

ICONO_PROGRAMA = "E8A7"  # ventana con flecha: para programas elegidos por el usuario


def acceso_a_programa(ruta: str) -> Acceso:
    p = Path(ruta)
    return Acceso(p.stem, ICONO_PROGRAMA, f'["{p}"]')


def accesos(botones: list[Acceso]) -> str:
    botones = botones or CATALOGO_ACCESOS[:1]
    diam, sep, pad = 44, 10, 12
    ancho = pad * 2 + len(botones) * diam + (len(botones) - 1) * sep
    alto = diam + pad * 2
    s = _cabecera(tv("Accesos"), t("Barra de accesos rápidos. Pasa el mouse para ver el nombre; clic para abrir."),
                  update=-1, variables="RellenoNormal=Fill Color 255,255,255,20 | StrokeWidth 0\n"
                                       "RellenoHover=Fill Color #ColorAcento#,230 | StrokeWidth 0\n")
    s += f"""
; ---------------- Estilos propios de este widget ----------------
; (EstiloIcono está en @Resources\\Estilos.inc)
[EstiloBoton]
Shape=Ellipse {diam // 2},{diam // 2},{diam // 2} | Extend Relleno
Relleno=#RellenoNormal#
Y={pad}
MouseOverAction=[!SetOption #CURRENTSECTION# Relleno "#RellenoHover#"][!UpdateMeter #CURRENTSECTION#][!Redraw]
MouseLeaveAction=[!SetOption #CURRENTSECTION# Relleno "#RellenoNormal#"][!UpdateMeter #CURRENTSECTION#][!Redraw]

; ---------------- Meters ----------------
{_fondo(ancho, alto, alto // 2)}"""
    for n, b in enumerate(botones, start=1):
        x = pad + (n - 1) * (diam + sep)
        s += f"""
; {n}. {b.nombre}
[Boton{n}]
Meter=Shape
MeterStyle=EstiloBoton
X={x}
ToolTipText={_texto_seguro(tv(b.nombre))}
LeftMouseUpAction={b.accion}
[Icono{n}]
Meter=String
MeterStyle=EstiloIcono
Text=[\\x{b.icono}]
X={x + diam // 2}
Y={pad + diam // 2}
"""
    return s


# -------------------------------------------------------------------- nota

def nota(titulo: str | None = None, texto: str | None = None, ancho: int = 280) -> str:
    titulo = titulo if titulo is not None else t("Notas")
    texto = texto if texto is not None else t("Escribe aquí tus pendientes")
    interior = ancho - 36
    s = _cabecera(tv("Nota"), t("Una nota fija en el escritorio."))
    s += f"""
{_fondo(ancho, '([TextoNota:Y] + [TextoNota:H] + 18)', extra='DynamicVariables=1\n')}
[Titulo]
Meter=String
MeterStyle=EstiloTitulo
Text={_texto_seguro(titulo).upper() or t("NOTAS")}
X=18
Y=16

[TextoNota]
Meter=String
MeterStyle=EstiloTexto
Text={_texto_seguro(texto)}
FontSize=12
ClipString=2
W={interior}
X=18
Y=10R
"""
    return s


TIPOS = ["Reloj", "Sistema", "Accesos", "Nota"]


# ------------------------------------------------------------------- en blanco

def en_blanco(nombre: str = "MiWidget", ancho: int = 260, alto: int = 140, tarjeta: bool = True,
              titulo: str | None = None) -> str:
    """Un widget vacío para armarlo desde cero en el lienzo: la tarjeta de fondo y un título."""
    titulo = _texto_seguro(titulo if titulo is not None else nombre)
    s = _cabecera(nombre, t("Widget creado desde cero en el lienzo."), extra="DynamicWindowSize=1\n")
    s += "\n; ---------------- Meters ----------------\n"
    if tarjeta:
        s += _fondo(ancho, alto) + "\n"
    if titulo:
        s += f"""[Titulo]
Meter=String
MeterStyle=EstiloTexto | EstiloSombra
FontSize=14
FontWeight=600
Text={titulo}
X=18
Y=16
"""
    return s


def crear_widget_en_blanco(carpeta_tema: Path, nombre: str, ancho: int = 260, alto: int = 140,
                           tarjeta: bool = True) -> Path:
    """Crea Tema/Nombre/Nombre.ini (y la estructura del tema si falta). Devuelve la ruta del .ini."""
    asegurar_estructura(carpeta_tema)
    ini = carpeta_tema / nombre / f"{nombre}.ini"
    if ini.exists():
        raise FileExistsError(t("Ya existe un widget «{nombre}» en este tema.", nombre=nombre))
    escribir_texto(ini, en_blanco(nombre, ancho, alto, tarjeta), UTF16)
    return ini
