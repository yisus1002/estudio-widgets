"""Piezas listas para agregar a un widget desde el lienzo, sin escribir código.

Cada función recibe el Documento abierto en el lienzo, escribe las secciones que hagan falta y
devuelve el nombre del meter nuevo. Los «datos» (hora, procesador, memoria…) agregan además su
medida, o reutilizan la que ya tenga el widget si es la misma.
"""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from . import idioma
from .iconos import FUENTE_ICONOS
from .idioma import t, tv
from .lienzo import Documento


# ------------------------------------------------------------------ estilo y colores del tema
def _var(doc: Documento, nombre: str, defecto: str) -> str:
    """#Variable# si el tema la tiene; si no, el valor fijo."""
    return f"#{doc.nombres_variables.get(nombre.lower(), nombre)}#" if nombre.lower() in doc.variables else defecto


def estilo_texto(doc: Documento) -> list[tuple[str, str]]:
    if doc.seccion("EstiloTexto"):
        return [("MeterStyle", "EstiloTexto")]
    return [("FontFace", _var(doc, "Fuente", "Segoe UI")), ("FontColor", _var(doc, "ColorTexto", "255,255,255")),
            ("AntiAlias", "1")]


def color_acento(doc: Documento) -> str:
    return _var(doc, "ColorAcento", "96,165,250")


# ------------------------------------------------------------------ piezas sencillas
def texto(doc: Documento, x: int, y: int, contenido: str | None = None, tamano: int = 16) -> str:
    contenido = contenido if contenido is not None else t("Texto nuevo")
    return doc.agregar("Texto", [("Meter", "String"), *estilo_texto(doc), ("FontSize", str(tamano)),
                                 ("Text", contenido), ("X", str(x)), ("Y", str(y))])


def rectangulo(doc: Documento, x: int, y: int, ancho: int = 120, alto: int = 60) -> str:
    radio = _var(doc, "RadioEsquinas", "8")
    return doc.agregar("Rectangulo", [
        ("Meter", "Shape"),
        ("Shape", f"Rectangle 0,0,{ancho},{alto},{radio} | Fill Color {color_acento(doc)} | StrokeWidth 0"),
        ("X", str(x)), ("Y", str(y))])


def circulo(doc: Documento, x: int, y: int, diametro: int = 60) -> str:
    r = diametro / 2
    r = int(r) if r.is_integer() else r
    return doc.agregar("Circulo", [
        ("Meter", "Shape"),
        ("Shape", f"Ellipse {r},{r},{r} | Fill Color {color_acento(doc)} | StrokeWidth 0"),
        ("X", str(x)), ("Y", str(y))])


def linea(doc: Documento, x: int, y: int, largo: int = 160) -> str:
    color = _var(doc, "ColorBorde", "255,255,255,60")
    return doc.agregar("Linea", [
        ("Meter", "Shape"),
        ("Shape", f"Line 0,1,{largo},1 | StrokeWidth 2 | Stroke Color {color} | StrokeStartCap Round "
                  "| StrokeEndCap Round"),
        ("X", str(x)), ("Y", str(y))])


def icono(doc: Documento, x: int, y: int, codigo: int, fuente: str = FUENTE_ICONOS, tamano: int = 20) -> str:
    del_tema = doc.expandir(doc.variables.get("fuenteiconos", "")).strip().lower() == fuente.lower()
    cara = _var(doc, "FuenteIconos", fuente) if del_tema else fuente
    return doc.agregar("Icono", [
        ("Meter", "String"), ("FontFace", cara), ("FontSize", str(tamano)),
        ("FontColor", _var(doc, "ColorTexto", "255,255,255")), ("AntiAlias", "1"),
        ("Text", f"[\\x{codigo:04X}]"), ("X", str(x)), ("Y", str(y))])


def es_icono(doc: Documento, nombre: str) -> int | None:
    """Código del ícono si el meter es un solo ícono (Text=[\\xE8B7]); si no, None."""
    t = doc.opciones(nombre).get("text", "").strip()
    m = re.fullmatch(r"\[\\x([0-9a-fA-F]{2,6})\]", t)
    return int(m[1], 16) if m else None


def cambiar_icono(doc: Documento, nombre: str, codigo: int, fuente: str):
    doc.poner(nombre, "Text", f"[\\x{codigo:04X}]")
    actual = doc.expandir(doc.opciones(nombre).get("fontface", ""), nombre).strip().lower()
    if actual != fuente.lower():
        del_tema = doc.expandir(doc.variables.get("fuenteiconos", "")).strip().lower() == fuente.lower()
        doc.poner(nombre, "FontFace", _var(doc, "FuenteIconos", fuente) if del_tema else fuente)


# ------------------------------------------------------------------ imágenes
IMAGENES = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".ico", ".tif", ".tiff", ".webp")


def copiar_imagen(origen: Path, carpeta_tema: Path) -> str:
    """Copia la imagen a @Resources\\Imagenes del tema (si no está ya dentro del tema) y devuelve
    cómo escribirla en ImageName (#@#Imagenes\\foto.png)."""
    origen = Path(origen)
    recursos = carpeta_tema / "@Resources"
    try:
        return "#@#" + str(origen.resolve().relative_to(recursos.resolve()))
    except ValueError:
        pass
    destino_dir = recursos / "Imagenes"
    destino_dir.mkdir(parents=True, exist_ok=True)
    nombre = re.sub(r"[^\w.\- ]", "_", origen.name)
    destino = destino_dir / nombre
    n = 2
    while destino.exists() and destino.read_bytes() != origen.read_bytes():
        destino = destino_dir / f"{Path(nombre).stem}{n}{Path(nombre).suffix}"
        n += 1
    if not destino.exists():
        shutil.copy2(origen, destino)
    return "#@#Imagenes\\" + destino.name


def imagen(doc: Documento, x: int, y: int, origen: Path, carpeta_tema: Path, ancho: int | None = 120) -> str:
    opciones = [("Meter", "Image"), ("ImageName", copiar_imagen(origen, carpeta_tema))]
    if ancho:
        opciones.append(("W", str(ancho)))          # el alto se calcula solo, sin deformar
    opciones += [("PreserveAspectRatio", "1"), ("AntiAlias", "1"), ("X", str(x)), ("Y", str(y))]
    return doc.agregar("Imagen", opciones)


# ------------------------------------------------------------------ datos del sistema
@dataclass(frozen=True)
class Dato:
    clave: str
    nombre: str                         # como se ve en el menú
    grupo: str
    base: str                           # nombre de la medida: MedidaCPU
    medida: tuple                       # opciones de la medida
    meter: str                          # nombre base del meter
    texto: str = "%1"                   # Text= del meter
    extra: tuple = ()                   # opciones del meter (Percentual, AutoScale…)
    barra: bool = False                 # tiene sentido como barra (0 a 100 %)
    icono: int | None = None            # ícono sugerido (Segoe Fluent Icons)


DATOS: list[Dato] = [
    Dato("hora", "Hora  (14:35)", "Fecha y hora", "MedidaHora", (("Measure", "Time"), ("Format", "%H:%M")),
         "Hora", icono=0xE823),
    Dato("hora_seg", "Hora con segundos  (14:35:08)", "Fecha y hora", "MedidaHoraSegundos",
         (("Measure", "Time"), ("Format", "%H:%M:%S")), "Hora", icono=0xE823),
    Dato("hora_12", "Hora de 12 horas  (2:35 PM)", "Fecha y hora", "MedidaHora12",
         (("Measure", "Time"), ("Format", "%#I:%M %p")), "Hora", icono=0xE823),
    Dato("fecha", "Fecha  (jueves, 4 de diciembre)", "Fecha y hora", "MedidaFecha",
         (("Measure", "Time"), ("Format", "%A, %#d de %B"), ("FormatLocale", "es-CO")), "Fecha", icono=0xE787),
    Dato("fecha_corta", "Fecha corta  (04/12/2026)", "Fecha y hora", "MedidaFechaCorta",
         (("Measure", "Time"), ("Format", "%d/%m/%Y")), "Fecha", icono=0xE787),
    Dato("dia", "Día de la semana  (jueves)", "Fecha y hora", "MedidaDia",
         (("Measure", "Time"), ("Format", "%A"), ("FormatLocale", "es-CO")), "Dia", icono=0xE787),
    Dato("mes", "Mes  (diciembre)", "Fecha y hora", "MedidaMes",
         (("Measure", "Time"), ("Format", "%B"), ("FormatLocale", "es-CO")), "Mes", icono=0xE787),
    Dato("anio", "Año  (2026)", "Fecha y hora", "MedidaAnio", (("Measure", "Time"), ("Format", "%Y")),
         "Anio", icono=0xE787),
    Dato("encendido", "Tiempo encendido  (1 d 4 h 25 min)", "Fecha y hora", "MedidaEncendido",
         (("Measure", "Uptime"), ("Format", "%4!i! d %3!i! h %2!i! min")), "Encendido", icono=0xE916),
    Dato("cpu", "Uso del procesador  (42 %)", "Sistema", "MedidaCPU", (("Measure", "CPU"),),
         "CPU", "%1 %", (("NumOfDecimals", "0"),), barra=True, icono=0xE950),
    Dato("ram", "Memoria en uso  (42 %)", "Sistema", "MedidaRAM", (("Measure", "PhysicalMemory"),),
         "Memoria", "%1 %", (("Percentual", "1"), ("NumOfDecimals", "0")), barra=True, icono=0xEEA1),
    Dato("ram_gb", "Memoria en uso  (8.2 GB)", "Sistema", "MedidaRAM", (("Measure", "PhysicalMemory"),),
         "Memoria", "%1B", (("AutoScale", "1"), ("NumOfDecimals", "1")), barra=True, icono=0xEEA1),
    Dato("disco", "Disco C: en uso  (42 %)", "Sistema", "MedidaDisco",
         (("Measure", "FreeDiskSpace"), ("Drive", "C:"), ("InvertMeasure", "1"), ("UpdateDivider", "30")),
         "Disco", "%1 %", (("Percentual", "1"), ("NumOfDecimals", "0")), barra=True, icono=0xEDA2),
    Dato("disco_libre", "Espacio libre en C:  (120 GB libres)", "Sistema", "MedidaDiscoLibre",
         (("Measure", "FreeDiskSpace"), ("Drive", "C:"), ("UpdateDivider", "30")),
         "DiscoLibre", "%1B libres", (("AutoScale", "1"), ("NumOfDecimals", "0")), barra=False, icono=0xEDA2),
    Dato("bateria", "Batería  (42 %)", "Sistema", "MedidaBateria",
         (("Measure", "Plugin"), ("Plugin", "PowerPlugin"), ("PowerState", "Percent"), ("MinValue", "0"),
          ("MaxValue", "100")), "Bateria", "%1 %", barra=True, icono=0xE83F),
    Dato("bajada", "Velocidad de bajada  (↓ 1.2 MB/s)", "Internet", "MedidaBajada", (("Measure", "NetIn"),),
         "Bajada", "↓ %1B/s", (("AutoScale", "1"), ("NumOfDecimals", "1")), icono=0xE896),
    Dato("subida", "Velocidad de subida  (↑ 300 kB/s)", "Internet", "MedidaSubida", (("Measure", "NetOut"),),
         "Subida", "↑ %1B/s", (("AutoScale", "1"), ("NumOfDecimals", "1")), icono=0xE898),
]
POR_CLAVE = {d.clave: d for d in DATOS}
# en inglés las fechas se escriben con nombres en inglés; las dos variantes cuentan como el mismo dato
_FECHA_EN = {("Format", "%A, %#d de %B"): ("Format", "%A, %B %#d"), ("FormatLocale", "es-CO"): ("FormatLocale", "en-US")}


def _medida_en(dato: Dato) -> tuple:
    return tuple(_FECHA_EN.get(op, op) for op in dato.medida)


def opciones_medida(dato: Dato) -> tuple:
    """Las opciones con que se crea la medida del dato (fechas en el idioma de la interfaz)."""
    return dato.medida if idioma.idioma() == "es" else _medida_en(dato)


def texto_de(dato: Dato) -> str:
    """El Text= del meter, con sus palabras («libres») en el idioma de la interfaz."""
    return tv(dato.texto)
DATOS_CON_BARRA = [d for d in DATOS if d.barra and d.clave != "ram_gb"]

# opciones que cambian el valor de una medida: dos medidas son «la misma» si coinciden en estas
_QUE_CAMBIAN_EL_VALOR = {"total": "0", "invertmeasure": "0"}
_NO_IMPORTAN = {"updatedivider", "minvalue", "maxvalue"}


def coincide(doc: Documento, medida: str, dato: Dato) -> bool:
    """¿La medida «medida» del widget da exactamente este dato?"""
    s = doc.seccion(medida)
    if s is None or "measure" not in s.opciones:
        return False
    tiene = {k: v.strip().lower() for k, (_f, _c, v) in s.opciones.items()}
    for opciones in dict.fromkeys((dato.medida, _medida_en(dato))):
        quiero = {k.lower(): v.strip().lower() for k, v in opciones if k.lower() not in _NO_IMPORTAN}
        for k, v in _QUE_CAMBIAN_EL_VALOR.items():
            quiero.setdefault(k, v)
        if all(tiene.get(k, _QUE_CAMBIAN_EL_VALOR.get(k, "")) == v for k, v in quiero.items()):
            return True
    return False


def medidas(doc: Documento) -> list[str]:
    """Las medidas escritas en el archivo del widget, en orden."""
    return [s.nombre for s in doc.secciones if "measure" in s.opciones]


def buscar_medida(doc: Documento, dato: Dato) -> str | None:
    """Una medida del widget que ya da este dato (para no repetirla)."""
    return next((m for m in medidas(doc) if coincide(doc, m, dato)), None)


def medida_para(doc: Documento, dato: Dato) -> str:
    return buscar_medida(doc, dato) or doc.agregar(dato.base, list(opciones_medida(dato)), antes_de_meters=True)


def dato_como_texto(doc: Documento, dato: Dato, x: int, y: int, tamano: int = 14) -> str:
    medida = medida_para(doc, dato)
    return doc.agregar(dato.meter, [("Meter", "String"), *estilo_texto(doc), ("FontSize", str(tamano)),
                                    ("MeasureName", medida), ("Text", texto_de(dato)), *dato.extra,
                                    ("X", str(x)), ("Y", str(y))])


def dato_como_barra(doc: Documento, dato: Dato, x: int, y: int, ancho: int = 180, alto: int = 6) -> str:
    medida = medida_para(doc, dato)
    return doc.agregar("Barra" + dato.meter, [
        ("Meter", "Bar"), ("MeasureName", medida), ("BarOrientation", "Horizontal"),
        ("BarColor", color_acento(doc)), ("SolidColor", _var(doc, "ColorPista", "255,255,255,30")),
        ("W", str(ancho)), ("H", str(alto)), ("X", str(x)), ("Y", str(y))])


# ------------------------------------------------------------------ qué muestra un texto o una barra
TIPOS_MEDIDA = {
    "cpu": "Uso del procesador", "physicalmemory": "Memoria", "swapmemory": "Memoria de intercambio",
    "virtualmemory": "Memoria virtual", "freediskspace": "Espacio en disco", "netin": "Velocidad de bajada",
    "netout": "Velocidad de subida", "nettotal": "Tráfico de red (bajada + subida)", "time": "Fecha y hora",
    "uptime": "Tiempo encendido", "calc": "Un cálculo", "string": "Un texto", "plugin": "Un complemento",
    "script": "Un script Lua", "webparser": "Datos de una página web", "registry": "Un valor del registro",
    "loop": "Un contador", "recyclemanager": "La papelera",
}
_TEXTUALES = {"time", "uptime", "string", "webparser", "script", "registry"}
UNIDADES = {"Número": (), "Porcentaje": (("Percentual", "1"),),
            "Bytes (k, M, G)": (("AutoScale", "1"),)}
_FORMATO = ("NumOfDecimals", "AutoScale", "Percentual")


def fijar(doc: Documento, nombre: str, clave: str, valor: str, defecto: str):
    """Clave=valor; si es el valor por defecto quita la línea (salvo que un estilo diga otra cosa)."""
    if valor.strip().lower() == defecto.lower():
        origen = doc.origen(nombre, clave)
        if origen and origen.lower() != nombre.lower():
            doc.poner(nombre, clave, valor)
        else:
            doc.quitar(nombre, clave)
    else:
        doc.poner(nombre, clave, valor)


def tipo_medida(doc: Documento, medida: str) -> str:
    return doc.expandir(doc.opciones(medida).get("measure", ""), medida).strip().lower()


def medida_de(doc: Documento, meter: str) -> str | None:
    """La medida que muestra un texto o una barra (su MeasureName); None si es texto fijo."""
    m = doc.expandir(doc.opciones(meter).get("measurename", ""), meter).strip()
    return m or None


def es_numerica(doc: Documento, medida: str) -> bool:
    """Las medidas de texto (hora, tiempo encendido, web…) no llevan decimales ni unidades."""
    return tipo_medida(doc, medida) not in _TEXTUALES


def dato_de(doc: Documento, meter: str, barra: bool = False) -> Dato | None:
    """El dato del menú que muestra este texto o barra, si es uno de los conocidos."""
    medida = medida_de(doc, meter)
    if not medida:
        return None
    candidatos = [d for d in (DATOS_CON_BARRA if barra else DATOS) if coincide(doc, medida, d)]
    o = doc.opciones(meter)

    def parecido(d: Dato) -> int:
        extra = {k.lower(): v for k, v in d.extra}
        return sum(doc.expandir(o.get(k, "0"), meter).strip() == extra.get(k, "0")
                   for k in ("percentual", "autoscale"))
    return max(candidatos, key=parecido) if candidatos else None


def describir_medida(doc: Documento, medida: str) -> str:
    """Qué da una medida, en palabras: «Espacio usado en C:», «Un cálculo: …»."""
    if doc.seccion(medida) is None:
        return t("«{medida}» no existe en este widget", medida=medida)
    o = doc.opciones(medida)
    tipo = tipo_medida(doc, medida)

    def ex(clave, defecto=""):
        return doc.expandir(o.get(clave, defecto), medida).strip()
    al_reves, total = ex("invertmeasure", "0") == "1", ex("total", "0") == "1"
    if tipo == "calc":
        return t("Un cálculo: {formula}", formula=ex("formula") or t("(sin fórmula)"))
    if tipo == "freediskspace":
        unidad = ex("drive", "C:")
        if total:
            return t("Tamaño total del disco {unidad}", unidad=unidad)
        return t("Espacio usado en {unidad}", unidad=unidad) if al_reves else t("Espacio libre en {unidad}", unidad=unidad)
    if tipo in ("physicalmemory", "swapmemory", "virtualmemory"):
        base = tv(TIPOS_MEDIDA[tipo])
        if total:
            return t("{base}: total", base=base)
        return t("{base} libre", base=base) if al_reves else t("{base} en uso", base=base)
    if tipo == "cpu":
        return t("Procesador libre (al revés del uso)") if al_reves else t("Uso del procesador")
    if tipo == "time":
        return t("Fecha y hora con el formato «{formato}»", formato=ex("format", "%H:%M:%S"))
    if tipo == "plugin":
        return t("Complemento {plugin}", plugin=ex("plugin") or "?")
    if tipo == "string":
        return t("Un texto: «{texto}»", texto=ex("string"))
    return tv(TIPOS_MEDIDA[tipo]) if tipo in TIPOS_MEDIDA else t("Medida «{tipo}»", tipo=tipo or "?")


def _en_uso(doc: Documento, medida: str) -> bool:
    patron = re.compile(r"(?<!\w)" + re.escape(medida) + r"(?!\w)", re.I)
    propia = range(*doc._bloque(medida)) if medida.lower() in doc.por_nombre else range(0)
    lineas = [t for i, t in enumerate(doc.lineas) if i not in propia]
    lineas += [t for incluido in doc.incluidos for t in incluido]
    return any(patron.search(t) for t in lineas if not t.strip().startswith(";"))


def _quitar_si_sobra(doc: Documento, medida: str | None):
    """Borra una medida que ya nadie usa (así no gasta procesador de balde)."""
    s = doc.por_nombre.get((medida or "").lower())
    if s is not None and "measure" in s.opciones and not _en_uso(doc, s.nombre):
        doc.borrar(s.nombre)


def _formato(doc: Documento, meter: str, extra: dict[str, str]):
    for clave in _FORMATO:
        if clave in extra and clave == "NumOfDecimals":     # «0» se escribe: sin él Rainmeter usa el texto
            doc.poner(meter, clave, extra[clave])           # de la medida, con todos sus decimales
        else:
            fijar(doc, meter, clave, extra.get(clave, "0"), "0")


def mostrar_dato(doc: Documento, meter: str, dato: Dato, barra: bool = False) -> str:
    """Hace que el texto (o la barra) muestre este dato: busca o crea su medida y pone el formato."""
    anterior = medida_de(doc, meter)
    medida = medida_para(doc, dato)
    doc.poner(meter, "MeasureName", medida)
    if not barra:
        doc.poner(meter, "Text", texto_de(dato))
        _formato(doc, meter, dict(dato.extra))
    if anterior and anterior.lower() != medida.lower():
        _quitar_si_sobra(doc, anterior)
    return medida


def mostrar_medida(doc: Documento, meter: str, medida: str, barra: bool = False):
    """Hace que el texto (o la barra) muestre una medida que ya tiene el widget."""
    anterior = medida_de(doc, meter)
    doc.poner(meter, "MeasureName", medida)
    if not barra:
        texto = doc.opciones(meter).get("text")
        if texto is not None and not re.search(r"%\d", texto):
            doc.poner(meter, "Text", "%1")
        if not es_numerica(doc, medida):        # con decimales Rainmeter mostraría el número, no el texto
            _formato(doc, meter, {})
    if anterior and anterior.lower() != medida.lower():
        _quitar_si_sobra(doc, anterior)


def mostrar_texto_fijo(doc: Documento, meter: str):
    """El texto deja de mostrar un dato y se queda con lo que tenía escrito alrededor."""
    anterior = medida_de(doc, meter)
    texto = doc.opciones(meter).get("text", "%1")
    limpio = re.sub(r"\s+", " ", re.sub(r"%\d", "", texto)).strip()
    doc.poner(meter, "Text", limpio or t("Texto"))
    for i in ("", *range(2, 10)):
        doc.quitar(meter, f"MeasureName{i}")
    _formato(doc, meter, {})
    _quitar_si_sobra(doc, anterior)


def partes(texto: str) -> tuple[str, str] | None:
    """«↓ %1B/s» → («↓ », «B/s»): lo que va antes y después del valor. None si hay varios valores."""
    if re.findall(r"%\d", texto) != ["%1"]:
        return None
    antes, despues = texto.split("%1")
    return antes, despues


def poner_partes(doc: Documento, meter: str, antes: str | None = None, despues: str | None = None):
    """Cambia lo que va antes o después del valor conservando los espacios que ya había."""
    a, d = partes(doc.opciones(meter).get("text", "%1")) or ("", "")
    if antes is not None:
        espacio = a[len(a.rstrip()):] if a.strip() else " "
        a = antes.strip() + espacio if antes.strip() else ""
    if despues is not None:
        espacio = d[:len(d) - len(d.lstrip())]
        d = espacio + despues.strip() if despues.strip() else ""
    doc.poner(meter, "Text", f"{a}%1{d}")


def unidad(doc: Documento, meter: str) -> str:
    o = doc.opciones(meter)
    if doc.expandir(o.get("autoscale", "0"), meter).strip() not in ("", "0"):
        return "Bytes (k, M, G)"
    if doc.expandir(o.get("percentual", "0"), meter).strip() == "1":
        return "Porcentaje"
    return "Número"


def poner_unidad(doc: Documento, meter: str, nombre: str):
    extra = dict(UNIDADES[nombre])
    for clave in ("AutoScale", "Percentual"):
        fijar(doc, meter, clave, extra.get(clave, "0"), "0")


# ------------------------------------------------------------------ al hacer clic
COMANDOS: dict[str, str] = {
    "Abrir el Explorador de archivos": '["explorer.exe"]',
    "Abrir «Este equipo»": '["explorer.exe" shell:MyComputerFolder]',
    "Abrir la Papelera": '["explorer.exe" shell:RecycleBinFolder]',
    "Abrir Descargas": '["explorer.exe" shell:Downloads]',
    "Abrir la Configuración de Windows": '["ms-settings:"]',
    "Abrir el Administrador de tareas": '["taskmgr.exe"]',
    "Abrir la Calculadora": '["calc.exe"]',
    "Abrir el Bloc de notas": '["notepad.exe"]',
    "Bloquear el equipo": '["rundll32.exe" user32.dll,LockWorkStation]',
    "Recargar este widget": "[!Refresh]",
}


def accion_abrir(destino: str) -> str:
    """Acción que abre un programa, archivo, carpeta o página web."""
    destino = destino.strip().strip('"')
    if re.match(r"(?i)^www\.", destino):
        destino = "https://" + destino
    return f'["{destino}"]'


def describir_accion(valor: str | None) -> str:
    """Qué hace un clic. «Nada» y los nombres de COMANDOS vuelven en español (son las opciones del menú:
    se muestran con tv()); el resto ya viene traducido."""
    if not valor or not valor.strip():
        return "Nada"
    v = valor.strip()
    for nombre, comando in COMANDOS.items():
        if v.lower() == comando.lower():
            return nombre
    m = re.fullmatch(r'\["([^"]+)"\]', v)
    if m:
        destino = m[1]
        if re.match(r"(?i)^https?://", destino):
            return t("Abrir la página {destino}", destino=destino)
        return t("Abrir {nombre}", nombre=Path(destino).name or destino)
    return v


def poner_accion(doc: Documento, nombre: str, accion: str | None, ayuda: str | None = None):
    """Acción al hacer clic (LeftMouseUpAction) y el globo de ayuda al pasar el mouse. None = quitar."""
    if accion:
        doc.poner(nombre, "LeftMouseUpAction", accion)
        if ayuda:
            doc.poner(nombre, "ToolTipText", ayuda.replace("#", ""))
    else:
        doc.quitar(nombre, "LeftMouseUpAction")
        doc.quitar(nombre, "ToolTipText")


# ------------------------------------------------------------------ formas a medida (galería)
def forma_galeria(doc: Documento, x: int, y: int, nombre: str, ancho: int = 160, alto: int = 90) -> str:
    """Una forma de la galería (esquinas cortadas, sierra, hexágono…) con los colores del tema."""
    from .contornos import de_galeria
    forma = de_galeria(nombre, ancho, alto, 0.5, 0.5)
    base = re.sub(r"[^A-Za-z]", "", nombre.title().replace("á", "a").replace("é", "e").replace("í", "i")) or "Forma"
    n = doc.agregar(base, [("Meter", "Shape"),
                           ("Shape", f"Rectangle 0,0,{ancho},{alto} | Fill Color {_var(doc, 'ColorFondo', '18,18,26,150')}"
                                     f" | StrokeWidth 1 | Stroke Color {_var(doc, 'ColorBorde', '255,255,255,40')}"),
                           ("X", str(x)), ("Y", str(y))])
    doc.poner_contorno(n, forma)
    return n
