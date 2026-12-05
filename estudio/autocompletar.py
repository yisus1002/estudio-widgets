"""Autocompletado para archivos de Rainmeter.

Todo es lógica pura (sin interfaz), para poder probarlo:
    ctx = contexto(lineas, fila, columna)        # ¿dónde está el cursor?
    sugerencias(ctx, lineas, variables_externas)  # ¿qué ofrecer ahí?
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .editor import AYUDA_CLAVES, AYUDA_TIPOS
from .idioma import t, tv

# ------------------------------------------------------------------ catálogo
_DESC_EXTRA = {
    "backgroundmode": "Fondo de la ventana: 0 transparente, 2 color sólido (SolidColor).",
    "onrefreshaction": "Acción al cargar o recargar el widget.", "onupdateaction": "Acción en cada actualización.",
    "onunloadaction": "Acción al cerrar el widget.", "contexttitle": "Texto de una opción extra en el menú de clic derecho.",
    "contextaction": "Acción de la opción extra del menú de clic derecho.",
    "defaultupdatedivider": "UpdateDivider por defecto para todas las secciones.",
    "skinwidth": "Ancho fijo del widget.", "skinheight": "Alto fijo del widget.",
    "license": "Licencia del widget.", "percentual": "1 = muestra el valor como porcentaje.",
    "inlinesetting": "Formato parcial del texto: Color | 255,0,0 (se combina con InlinePattern).",
    "inlinepattern": "Parte del texto a la que se aplica InlineSetting (expresión regular).",
    "preserveaspectratio": "1 = la imagen no se deforma al cambiar W/H.", "imagetint": "Tiñe la imagen de un color.",
    "imagealpha": "Transparencia de la imagen (0-255).", "barimage": "Imagen para la barra.",
    "startangle": "Ángulo de inicio en radianes.", "rotationangle": "Ángulo total en radianes (6.2832 = vuelta completa).",
    "linelength": "Radio exterior.", "linestart": "Radio interior.", "linecolor": "Color de la línea.",
    "linewidth": "Grosor de la línea.", "solid": "1 = arco relleno.",
    "timezone": "Zona horaria (p. ej. -5).", "daylightsavingtime": "0 = ignorar el horario de verano.",
    "processor": "Núcleo a medir (0 = todos).", "type": "Tipo de dato a medir.", "interface": "Tarjeta de red a medir.",
    "cumulative": "1 = total acumulado en lugar de velocidad.", "string": "Texto fijo de la medida.",
    "url": "Dirección web a leer.", "regexp": "Expresión regular para extraer datos.",
    "stringindex": "Qué grupo de RegExp devuelve.", "updaterate": "Cada cuántas actualizaciones vuelve a leer la web.",
    "plugin": "Nombre del plugin.", "scriptfile": "Archivo .lua a ejecutar.",
    "regexpsubstitute": "1 = Substitute usa expresiones regulares.", "onchangeaction": "Acción cuando cambia el valor.",
    "disabled": "1 = desactiva esta medida.", "measurename2": "Segunda medida (en el texto es %2).",
}

CLAVES = {
    "rainmeter": ["Update", "AccurateText", "DynamicWindowSize", "BackgroundMode", "SolidColor", "OnRefreshAction",
                  "OnUpdateAction", "OnUnloadAction", "ContextTitle", "ContextAction", "DefaultUpdateDivider",
                  "SkinWidth", "SkinHeight", "MouseOverAction", "MouseLeaveAction", "LeftMouseUpAction"],
    "metadata": ["Name", "Author", "Information", "Version", "License"],
    "variables": ["@Include"],
    "nueva": ["Meter", "Measure", "MeterStyle"],
    "meter": ["MeterStyle", "X", "Y", "W", "H", "Hidden", "SolidColor", "AntiAlias", "DynamicVariables",
              "UpdateDivider", "Group", "Container", "ToolTipText", "LeftMouseUpAction", "LeftMouseDoubleClickAction",
              "RightMouseUpAction", "MouseOverAction", "MouseLeaveAction", "MouseActionCursor"],
    "meter:string": ["MeasureName", "MeasureName2", "Text", "FontFace", "FontSize", "FontColor", "FontWeight",
                     "StringAlign", "StringEffect", "FontEffectColor", "StringCase", "ClipString", "NumOfDecimals",
                     "AutoScale", "Percentual", "InlineSetting", "InlinePattern"],
    "meter:shape": ["Shape", "Shape2", "Shape3"],
    "meter:image": ["ImageName", "PreserveAspectRatio", "ImageTint", "ImageAlpha", "MeasureName"],
    "meter:bar": ["MeasureName", "BarColor", "BarOrientation", "BarImage"],
    "meter:roundline": ["MeasureName", "StartAngle", "RotationAngle", "LineLength", "LineStart", "LineColor",
                        "LineWidth", "Solid"],
    "measure": ["MinValue", "MaxValue", "UpdateDivider", "IfCondition", "IfTrueAction", "IfFalseAction",
                "OnChangeAction", "Substitute", "RegExpSubstitute", "DynamicVariables", "InvertMeasure", "Group",
                "Disabled"],
    "measure:time": ["Format", "FormatLocale", "TimeZone", "DaylightSavingTime"],
    "measure:cpu": ["Processor"],
    "measure:physicalmemory": ["Total"],
    "measure:freediskspace": ["Drive", "Total", "Type"],
    "measure:netin": ["Interface", "Cumulative"], "measure:netout": ["Interface", "Cumulative"],
    "measure:calc": ["Formula"],
    "measure:string": ["String"],
    "measure:webparser": ["URL", "RegExp", "StringIndex", "UpdateRate"],
    "measure:plugin": ["Plugin"],
    "measure:script": ["ScriptFile"],
}

TIPOS_METER = ["String", "Shape", "Image", "Bar", "Roundline", "Line", "Histogram", "Button", "Rotator"]
TIPOS_MEASURE = ["Time", "CPU", "PhysicalMemory", "FreeDiskSpace", "NetIn", "NetOut", "Calc", "String",
                 "WebParser", "Plugin", "Script", "Uptime"]

VALORES = {
    "meter": TIPOS_METER, "measure": TIPOS_MEASURE,
    "stringalign": ["Left", "Center", "Right", "LeftCenter", "CenterCenter", "RightCenter", "LeftBottom", "CenterBottom", "RightBottom"],
    "stringeffect": ["Shadow", "Border", "None"], "stringcase": ["Upper", "Lower", "Proper", "None"],
    "fontweight": ["300", "400", "600", "700"], "antialias": ["1", "0"], "dynamicvariables": ["1"],
    "accuratetext": ["1"], "dynamicwindowsize": ["1"], "hidden": ["1", "0"], "clipstring": ["2", "1", "0"],
    "autoscale": ["1", "2"], "barorientation": ["Horizontal", "Vertical"], "backgroundmode": ["0", "2"],
    "formatlocale": ["es-CO", "es-ES", "es-MX", "en-US"], "total": ["1"], "invertmeasure": ["1"],
    "preserveaspectratio": ["1", "0"], "mouseactioncursor": ["0", "1"], "percentual": ["1"],
    "format": ["%H:%M", "%#I:%M %p", "%H:%M:%S", "%A, %#d de %B", "%d/%m/%Y", "%A", "%B %Y"],
    "update": ["1000", "500", "-1"], "drive": ["C:", "D:"],
    "shape": ["Rectangle 0,0,200,100,12 | Fill Color #ColorFondo# | StrokeWidth 0",
              "Ellipse 50,50,50 | Fill Color #ColorAcento# | StrokeWidth 0",
              "Line 0,0,200,0 | StrokeWidth 2 | Stroke Color #ColorBorde#"],
    "leftmouseupaction": ['["explorer.exe"]', '["https://www.google.com"]', "[!Refresh]", "[!ToggleMeter Nombre][!Redraw]"],
}

BANGS = {
    "SetOption": "Cambia una opción: [!SetOption Seccion Opcion \"valor\"]",
    "SetVariable": "Cambia una variable: [!SetVariable Nombre \"valor\"]",
    "WriteKeyValue": "Guarda un valor en el archivo: [!WriteKeyValue Variables Nombre \"valor\"]",
    "UpdateMeter": "Vuelve a calcular un meter: [!UpdateMeter Nombre] (o * para todos)",
    "UpdateMeasure": "Vuelve a calcular una medida: [!UpdateMeasure Nombre]",
    "Redraw": "Redibuja el widget. Úsalo después de cambiar opciones.",
    "Refresh": "Recarga el widget completo.",
    "ShowMeter": "Muestra un meter oculto.", "HideMeter": "Oculta un meter.", "ToggleMeter": "Muestra/oculta un meter.",
    "ShowMeterGroup": "Muestra un grupo de meters.", "HideMeterGroup": "Oculta un grupo de meters.",
    "ActivateConfig": "Abre otro widget: [!ActivateConfig \"Tema\\Widget\"]",
    "DeactivateConfig": "Cierra un widget.", "ToggleConfig": "Abre o cierra un widget.",
    "Move": "Mueve el widget: [!Move X Y]", "SetTransparency": "Transparencia del widget (0-255).",
    "Log": "Escribe un mensaje en el registro de Rainmeter.", "CommandMeasure": "Envía un comando a un plugin o script.",
}

VARIABLES_INTEGRADAS = {
    "@": "Carpeta @Resources del tema", "CURRENTSECTION": "Nombre de la sección actual",
    "CURRENTCONFIG": "Nombre del widget (Tema\\Widget)", "CRLF": "Salto de línea dentro de un texto",
    "SKINSPATH": "Carpeta de skins", "ROOTCONFIGPATH": "Carpeta del tema", "CURRENTPATH": "Carpeta del widget",
    "SCREENAREAWIDTH": "Ancho de la pantalla", "SCREENAREAHEIGHT": "Alto de la pantalla",
    "WORKAREAWIDTH": "Ancho sin la barra de tareas", "WORKAREAHEIGHT": "Alto sin la barra de tareas",
}

BLOQUES = {  # etiqueta: (nombre de la sección, ayuda, líneas)
    "Texto": ("MiTexto", "Un texto en pantalla", ["Meter=String", "Text=Hola", "FontFace=#Fuente#", "FontSize=14",
                                        "FontColor=#ColorTexto#", "AntiAlias=1", "X=0", "Y=0R"]),
    "Texto con una medida": ("TextoMedida", "Muestra el valor de una medida (%1)", ["Meter=String", "MeasureName=MedidaCPU",
                             "Text=CPU: %1%", "FontFace=#Fuente#", "FontSize=14", "FontColor=#ColorTexto#",
                             "AntiAlias=1", "X=0", "Y=0R"]),
    "Rectángulo redondeado": ("Fondo", "Fondo o tarjeta", ["Meter=Shape",
                              "Shape=Rectangle 0,0,240,120,14 | Fill Color #ColorFondo# | StrokeWidth 1 | Stroke Color #ColorBorde#"]),
    "Círculo": ("Circulo", "Círculo de color", ["Meter=Shape", "Shape=Ellipse 20,20,20 | Fill Color #ColorAcento# | StrokeWidth 0"]),
    "Imagen": ("MiImagen", "Muestra una imagen de @Resources", ["Meter=Image", "ImageName=#@#imagen.png", "W=100",
                                                   "PreserveAspectRatio=1", "X=0", "Y=0"]),
    "Botón que abre un programa": ("Boton", "Texto clicable", ["Meter=String", "Text=Abrir", "FontFace=#Fuente#", "FontSize=13",
                                   "FontColor=#ColorAcento#", "AntiAlias=1", "ToolTipText=Abrir el explorador",
                                   'LeftMouseUpAction=["explorer.exe"]']),
    "Medida: hora": ("MedidaHora", "Hora actual", ["Measure=Time", "Format=%H:%M"]),
    "Medida: fecha": ("MedidaFecha", "Fecha en español", ["Measure=Time", "Format=%A, %#d de %B", "FormatLocale=es-CO"]),
    "Medida: CPU": ("MedidaCPU", "Uso del procesador (0-100)", ["Measure=CPU"]),
    "Medida: RAM": ("MedidaRAM", "Memoria usada (bytes)", ["Measure=PhysicalMemory"]),
    "Medida: disco": ("MedidaDisco", "Espacio usado del disco C:", ["Measure=FreeDiskSpace", "Drive=C:", "InvertMeasure=1"]),
    "Medida: red (bajada)": ("MedidaBajada", "Velocidad de descarga", ["Measure=NetIn"]),
    "Medida: cálculo": ("MedidaCalculo", "Fórmula con otras medidas", ["Measure=Calc", "Formula=MedidaCPU * 2"]),
}


def descripcion(clave: str) -> str:
    base = re.sub(r"\d+$", "", clave.lower())
    texto = AYUDA_CLAVES.get(base) or _DESC_EXTRA.get(base, "")
    return tv(texto) if texto else ""


# ------------------------------------------------------------------ análisis
_RE_SECCION = re.compile(r"^\s*\[([^\]]*)\]\s*$")
_RE_CLAVE = re.compile(r"^\s*([^=;\[\s][^=]*?)\s*=(.*)$")


@dataclass
class Contexto:
    modo: str              # clave | valor | variable | bang | ref | bloque | nada
    prefijo: str = ""
    inicio: int = 0        # columna desde donde se reemplaza al aceptar
    clave: str = ""        # en modo valor: la clave de la línea
    tipo_seccion: str = "nueva"
    claves_existentes: set = field(default_factory=set)


def _seccion_de(lineas: list[str], fila: int) -> tuple[str, str, set]:
    """(nombre, tipo, claves ya escritas) de la sección donde está la fila."""
    inicio = None
    nombre = ""
    for i in range(fila, -1, -1):
        m = _RE_SECCION.match(lineas[i])
        if m:
            inicio, nombre = i, m.group(1).strip()
            break
    if inicio is None:
        return "", "nueva", set()
    claves, tipo = set(), ""
    for i in range(inicio + 1, len(lineas)):
        if _RE_SECCION.match(lineas[i]):
            break
        m = _RE_CLAVE.match(lineas[i])
        if m and i != fila:
            k = m.group(1).strip()
            claves.add(k.lower())
            if k.lower() in ("meter", "measure") and not tipo:
                tipo = f"{k.lower()}:{m.group(2).strip().lower()}"
    especial = nombre.lower()
    if especial in ("rainmeter", "metadata", "variables"):
        return nombre, especial, claves
    return nombre, tipo or "nueva", claves


def contexto(lineas: list[str], fila: int, columna: int) -> Contexto:
    """fila desde 0. Mira el texto a la izquierda del cursor y decide qué sugerir."""
    linea = lineas[fila] if fila < len(lineas) else ""
    antes = linea[:columna]
    if antes.lstrip().startswith(";"):
        return Contexto("nada")
    _nombre, tipo, existentes = _seccion_de(lineas, fila)

    if antes.lstrip().startswith("[") and "=" not in antes:
        p = antes.index("[")
        if "]" in antes[p:]:
            return Contexto("nada")
        return Contexto("bloque", antes[p + 1:], p, tipo_seccion=tipo)

    if "=" not in antes:
        prefijo = antes.strip()
        if prefijo and not re.fullmatch(r"[\w@]+", prefijo):
            return Contexto("nada")
        return Contexto("clave", prefijo, columna - len(prefijo), tipo_seccion=tipo, claves_existentes=existentes)

    clave, valor = antes.split("=", 1)
    clave = clave.strip()
    base_valor = len(antes) - len(valor)
    if valor.count("#") % 2 == 1:
        p = valor.rindex("#")
        return Contexto("variable", valor[p + 1:], base_valor + p + 1, clave, tipo)
    abre, cierra = valor.rfind("["), valor.rfind("]")
    if abre > cierra:
        if valor[abre + 1:abre + 2] == "!":
            return Contexto("bang", valor[abre + 2:], base_valor + abre + 2, clave, tipo)
        return Contexto("ref", valor[abre + 1:], base_valor + abre + 1, clave, tipo)
    prefijo = valor.lstrip()
    return Contexto("valor", prefijo, columna - len(prefijo), clave, tipo)


# ------------------------------------------------------------------ sugerencias
@dataclass
class Sugerencia:
    etiqueta: str          # lo que se ve en la lista
    insertar: str          # lo que se escribe al aceptar
    detalle: str = ""      # ayuda que se ve abajo
    tipo: str = ""         # clave | valor | variable | bang | ref | bloque
    seleccionar: tuple[int, int] | None = None  # (inicio, fin) dentro de `insertar` a dejar seleccionado


def _filtrar(items: list[Sugerencia], prefijo: str) -> list[Sugerencia]:
    p = prefijo.lower()
    if not p:
        return items
    empiezan = [s for s in items if s.etiqueta.lower().startswith(p)]
    contienen = [s for s in items if p in s.etiqueta.lower() and s not in empiezan]
    return empiezan + contienen


def secciones(lineas: list[str]) -> dict[str, str]:
    """{nombre: tipo} de todas las secciones del archivo."""
    resultado = {}
    for i, l in enumerate(lineas):
        m = _RE_SECCION.match(l)
        if m:
            resultado[m.group(1).strip()] = _seccion_de(lineas, i)[1]
    return resultado


def variables_locales(lineas: list[str]) -> dict[str, str]:
    """{nombre: valor} de la sección [Variables] del archivo."""
    nombres, dentro = {}, False
    for l in lineas:
        m = _RE_SECCION.match(l)
        if m:
            dentro = m.group(1).strip().lower() == "variables"
            continue
        mc = _RE_CLAVE.match(l)
        if dentro and mc and not mc.group(1).strip().startswith("@"):
            nombres[mc.group(1).strip()] = mc.group(2).strip()
    return nombres


def sugerencias(ctx: Contexto, lineas: list[str], variables_externas: dict[str, str] | list[str] | None = None,
                fuentes: list[str] | None = None) -> list[Sugerencia]:
    if ctx.modo == "clave":
        claves = list(CLAVES.get(ctx.tipo_seccion, []))
        if ctx.tipo_seccion.startswith(("meter:", "measure:")):
            claves = CLAVES.get(ctx.tipo_seccion, []) + CLAVES[ctx.tipo_seccion.split(":")[0]]
        elif ctx.tipo_seccion == "nueva":
            claves += CLAVES["meter"]
        vistas, items = set(), []
        for c in claves:
            if c.lower() in vistas or c.lower() in ctx.claves_existentes:
                continue
            vistas.add(c.lower())
            items.append(Sugerencia(c, f"{c}=", descripcion(c), "clave"))
        return _filtrar(items, ctx.prefijo)

    if ctx.modo == "valor":
        base = re.sub(r"\d+$", "", ctx.clave.lower())
        todas = secciones(lineas)
        if base in ("measurename",):
            opciones = [n for n, tipo in todas.items() if tipo.startswith("measure")]
        elif base == "meterstyle":
            opciones = [n for n, tipo in todas.items() if tipo == "nueva"]
        elif base in ("fontface",) and fuentes:
            opciones = ["#Fuente#"] + fuentes
        else:
            opciones = VALORES.get(base, [])
        items = []
        for v in opciones:
            detalle = tv(AYUDA_TIPOS.get(v.lower(), "")) if base in ("meter", "measure") else ""
            items.append(Sugerencia(v, v, detalle, "valor"))
        return _filtrar(items, ctx.prefijo)

    if ctx.modo == "variable":
        externas = variables_externas or {}
        if not isinstance(externas, dict):
            externas = {n: "" for n in externas}
        items, vistas = [], set()
        for n, valor in list(variables_locales(lineas).items()) + list(externas.items()):
            if n.lower() not in vistas:
                vistas.add(n.lower())
                detalle = t("Variable del tema  =  {valor}", valor=valor) if valor else t("Variable del tema")
                items.append(Sugerencia(n, f"{n}#", detalle, "variable"))
        for n, d in VARIABLES_INTEGRADAS.items():
            items.append(Sugerencia(n, f"{n}#", tv(d), "variable"))
        return _filtrar(items, ctx.prefijo)

    if ctx.modo == "bang":
        return _filtrar([Sugerencia(n, f"{n} ", tv(d), "bang") for n, d in BANGS.items()], ctx.prefijo)

    if ctx.modo == "ref":
        items = [Sugerencia(n, f"{n}]", t("Valor de [{n}] (requiere DynamicVariables=1)", n=n), "ref")
                 for n, tipo in secciones(lineas).items() if tipo.startswith("measure")]
        return _filtrar(items, ctx.prefijo)

    if ctx.modo == "bloque":
        items = []
        for etiqueta, (nombre, detalle, cuerpo) in BLOQUES.items():
            texto = f"[{nombre}]\n" + "\n".join(cuerpo)
            items.append(Sugerencia(tv(etiqueta), texto, tv(detalle), "bloque", seleccionar=(1, 1 + len(nombre))))
        return _filtrar(items, ctx.prefijo)
    return []
