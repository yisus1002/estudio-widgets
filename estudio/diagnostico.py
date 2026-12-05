"""Detección de errores en archivos de Rainmeter, explicados en español.

Rainmeter casi nunca avisa: si algo está mal, el widget no aparece o se ve raro.
Aquí se revisa el texto sin ejecutarlo. Todo es lógica pura, para poder probarlo:
    analizar(lineas, variables_externas, secciones_externas) -> [Problema, ...]
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from .idioma import t

ERROR, AVISO = "error", "aviso"


@dataclass
class Problema:
    linea: int           # desde 0
    inicio: int          # columna donde empieza el subrayado
    fin: int             # columna donde termina
    severidad: str       # "error" | "aviso"
    mensaje: str
    origen: str = "editor"   # "editor" | "rainmeter"


# ----------------------------------------------------------------- conocimiento
TIPOS_METER = ["Bar", "Bitmap", "Button", "Histogram", "Image", "Line", "Rotator", "Roundline", "Shape", "String"]
TIPOS_MEASURE = ["Calc", "CPU", "FreeDiskSpace", "Loop", "Memory", "NetIn", "NetOut", "NetTotal", "PhysicalMemory",
                 "Plugin", "RecycleManager", "Registry", "Script", "String", "SwapMemory", "Time", "Uptime", "VirtualMemory",
                 "WebParser"]

_OPCIONES = """
meter measure meterstyle measurename x y w h hidden updatedivider onupdateaction solidcolor gradientangle
bevelcolor beveltype padding antialias dynamicvariables transformationmatrix group container
tooltiptext tooltiptitle tooltipicon tooltiptype tooltipwidth tooltiphidden mouseactioncursor mouseactioncursorname
leftmouseupaction leftmousedownaction leftmousedoubleclickaction rightmouseupaction rightmousedownaction
rightmousedoubleclickaction middlemouseupaction middlemousedownaction middlemousedoubleclickaction
x1mouseupaction x1mousedownaction x1mousedoubleclickaction x2mouseupaction x2mousedownaction x2mousedoubleclickaction
mousescrollupaction mousescrolldownaction mousescrollleftaction mousescrollrightaction mouseoveraction mouseleaveaction
text prefix postfix fontface fontsize fontcolor fontweight stringalign stringstyle stringcase stringeffect
fonteffectcolor clipstring clipstringw clipstringh angle numofdecimals autoscale percentual scale inlinesetting
inlinepattern imagename imagepath preserveaspectratio imagecrop greyscale imagetint imagealpha colormatrix imageflip
imagerotate tile scalemargins maskimagename maskimagepath maskimageflip maskimagerotate barcolor barorientation
barimage barborder flip startangle rotationangle linelength linelengthshift linestart linestartshift linecolor
linewidth solid controlangle controlstart controllength valueremainder linecount horizontallines horizontallinecolor
graphstart graphorientation primarycolor secondarycolor bothcolor primaryimage secondaryimage bothimage offsetx
offsety buttonimage buttoncommand bitmapimage bitmapframes bitmapzeroframe bitmapextend bitmaporientation
bitmapdigits bitmapalign bitmapseparation shape
minvalue maxvalue invertmeasure averagesize disabled paused onchangeaction ifcondition iftrueaction iffalseaction
ifconditionmode ifabovevalue ifaboveaction ifbelowvalue ifbelowaction ifequalvalue ifequalaction ifmatch
ifmatchaction ifnotmatchaction ifmatchmode substitute regexpsubstitute format formatlocale timezone
daylightsavingtime timestamp timestampformat timestamplocale processor total drive type label ignoreremovable
diskquota interface cumulative netinspeed netoutspeed formula updaterandom uniquerandom lowbound highbound string
regkey reghkey regvalue scriptfile plugin url regexp stringindex updaterate download debug codepage
decodecharacterreference finishaction onregexperroraction onconnecterroraction ondownloaderroraction forcereload
header useragent logsubstringerrors startvalue endvalue increment loopcount adddaystohours secondsvalue
update defaultupdatedivider accuratetext dynamicwindowsize backgroundmode background backgroundmargins
onrefreshaction oncloseaction onunloadaction onfocusaction onunfocusaction onwakeaction transitionupdate
contexttitle contextaction dragmargins skinwidth skinheight blur blurregion
name author information version license @include
"""
OPCIONES_CONOCIDAS = set(_OPCIONES.split())

_VARIABLES_INTEGRADAS = set("""
@ CURRENTSECTION CURRENTCONFIG CURRENTCONFIGX CURRENTCONFIGY CURRENTCONFIGWIDTH CURRENTCONFIGHEIGHT CURRENTFILE
CURRENTPATH ROOTCONFIG ROOTCONFIGPATH SKINSPATH SETTINGSPATH PROGRAMPATH PROGRAMDRIVE ADDONSPATH PLUGINSPATH CRLF
SCREENAREAX SCREENAREAY SCREENAREAWIDTH SCREENAREAHEIGHT WORKAREAX WORKAREAY WORKAREAWIDTH WORKAREAHEIGHT
VSCREENAREAX VSCREENAREAY VSCREENAREAWIDTH VSCREENAREAHEIGHT PSCREENAREAX PSCREENAREAY PSCREENAREAWIDTH
PSCREENAREAHEIGHT PWORKAREAX PWORKAREAY PWORKAREAWIDTH PWORKAREAHEIGHT
""".split())

_ESPECIALES = {"rainmeter", "metadata", "variables"}
_SIN_REVISAR_OPCIONES = {"measure:plugin", "measure:script", "measure:webparser"}  # aceptan opciones propias
_TEXTO_LIBRE = {"text", "tooltiptext", "tooltiptitle", "prefix", "postfix", "substitute", "regexp", "string",
                "inlinepattern", "information", "name", "author", "contexttitle", "url", "header"}

_RE_SECCION = re.compile(r"^\s*\[([^\]]*)\]\s*$")
_RE_CLAVE = re.compile(r"^(\s*)([^=;\[\s][^=]*?)\s*=(.*)$")
_RE_VARIABLE = re.compile(r"#([A-Za-z_@][\w@.\-]*)#")
_RE_REF = re.compile(r"\[([A-Za-z_]\w*)(:[^\]]*)?\]")
_RE_RGB = re.compile(r"^\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*(,\s*\d{1,3}\s*)?$")
_RE_HEX = re.compile(r"^\s*[0-9a-fA-F]{6}([0-9a-fA-F]{2})?\s*$")
_RE_SETVARIABLE = re.compile(r"!SetVariable\s+\"?([\w@.\-]+)", re.IGNORECASE)


def _base(clave: str) -> str:
    """FontColor2 → fontcolor;  IfCondition3 → ifcondition"""
    return re.sub(r"\d+$", "", clave.strip().lower())


def _es_accion(base: str) -> bool:
    return base.endswith("action") or base in ("buttoncommand",)


def _parecida(palabra: str, opciones, corte: float = 0.8) -> str | None:
    r = difflib.get_close_matches(palabra.lower(), [o.lower() for o in opciones], n=1, cutoff=corte)
    if not r:
        return None
    return next(o for o in opciones if o.lower() == r[0])


# ----------------------------------------------------------------- estructura
@dataclass
class _Seccion:
    nombre: str
    linea: int
    tipo: str = ""                  # meter:string | measure:cpu | rainmeter | … | "" (estilo)
    claves: dict = None             # base → [(fila, clave, valor, col_valor)]   (IfCondition2 → ifcondition)
    exactas: dict = None            # clave exacta en minúsculas → [filas]       (para detectar repetidas)


def _leer(lineas: list[str]) -> tuple[list[_Seccion], list[Problema]]:
    secciones, problemas, actual = [], [], None
    for i, linea in enumerate(lineas):
        limpia = linea.strip()
        if not limpia or limpia.startswith(";"):
            continue
        m = _RE_SECCION.match(linea)
        if m:
            actual = _Seccion(m.group(1).strip(), i, claves={}, exactas={})
            if actual.nombre.lower() in _ESPECIALES:
                actual.tipo = actual.nombre.lower()
            secciones.append(actual)
            continue
        mc = _RE_CLAVE.match(linea)
        if not mc:
            problemas.append(Problema(i, 0, len(linea), AVISO,
                                      t("Línea sin «=»: Rainmeter la ignora. Si es una nota, empiézala con «;».")))
            continue
        if actual is None:
            problemas.append(Problema(i, 0, len(linea), AVISO,
                                      t("Esta opción está fuera de cualquier [Sección]: Rainmeter la ignora.")))
            continue
        clave, valor = mc.group(2).strip(), mc.group(3)
        col_valor = mc.end(2) + linea[mc.end(2):].index("=") + 1
        actual.claves.setdefault(_base(clave), []).append((i, clave, valor.strip(), col_valor))
        actual.exactas.setdefault(clave.lower(), []).append(i)
        b = _base(clave)
        if b in ("meter", "measure") and not actual.tipo:
            actual.tipo = f"{b}:{valor.strip().lower()}"
    return secciones, problemas


# ----------------------------------------------------------------- análisis
def analizar(lineas: list[str], variables_externas=None, secciones_externas=None,
             es_include: bool = False) -> list[Problema]:
    """es_include: el archivo es un .inc que otros incluyen (p. ej. Estilos.inc): sus secciones sin
    «Meter=» son estilos que se usan desde los widgets, así que no se avisa por ellas."""
    secciones, problemas = _leer(lineas)
    por_nombre: dict[str, _Seccion] = {}
    externas = {s.lower() for s in (secciones_externas or [])}

    # secciones repetidas
    for s in secciones:
        previa = por_nombre.get(s.nombre.lower())
        if previa:
            problemas.append(Problema(s.linea, 0, len(lineas[s.linea]), ERROR,
                                      t("Sección repetida: [{seccion}] ya existe en la línea {linea}. "
                                        "Cámbiale el nombre a una de las dos.", seccion=s.nombre,
                                        linea=previa.linea + 1)))
        else:
            por_nombre[s.nombre.lower()] = s

    # variables disponibles
    nombres_variables = list(variables_externas or [])
    var_seccion = por_nombre.get("variables")
    if var_seccion:
        nombres_variables += [filas[0][1] for filas in var_seccion.claves.values()]
    for linea in lineas:
        nombres_variables += [m.group(1) for m in _RE_SETVARIABLE.finditer(linea)]
    definidas = {v.upper() for v in nombres_variables} | _VARIABLES_INTEGRADAS

    usados_como_estilo = set()
    for s in secciones:
        for (_f, _c, valor, _col) in s.claves.get("meterstyle", []):
            usados_como_estilo |= {n.strip().lower() for n in re.split(r"[|,]", valor) if n.strip()}

    def tiene_dinamicas(s: _Seccion, vistos=None) -> bool:
        if any(v.strip() == "1" for (_f, _c, v, _col) in s.claves.get("dynamicvariables", [])):
            return True
        vistos = vistos or set()
        for (_f, _c, valor, _col) in s.claves.get("meterstyle", []):
            for n in re.split(r"[|,]", valor):
                estilo = por_nombre.get(n.strip().lower())
                if estilo and estilo.nombre.lower() not in vistos:
                    vistos.add(estilo.nombre.lower())
                    if tiene_dinamicas(estilo, vistos):
                        return True
        return False

    medidas = {n for n, s in por_nombre.items() if s.tipo.startswith("measure")}

    for s in secciones:
        es_variables = s.tipo == "variables"

        # sección sin tipo
        if not s.tipo and not es_include and s.nombre.lower() not in usados_como_estilo:
            problemas.append(Problema(s.linea, 0, len(lineas[s.linea]), AVISO,
                                      t("[{seccion}] no tiene «Meter=» ni «Measure=»: no se dibuja ni mide nada. "
                                        "Agrega una, o úsala como estilo con MeterStyle.", seccion=s.nombre)))

        # opciones repetidas (exactamente la misma clave)
        for filas in s.exactas.values():
            for f in filas[1:]:
                clave = _RE_CLAVE.match(lineas[f]).group(2).strip()
                problemas.append(Problema(f, 0, len(lineas[f]), AVISO,
                                          t("«{clave}» está repetida en [{seccion}] (también en la línea "
                                            "{linea}). Deja solo una.", clave=clave, seccion=s.nombre,
                                            linea=filas[0] + 1)))

        for base, filas in s.claves.items():
            for (f, clave, valor, col) in filas:
                ini_clave = len(lineas[f]) - len(lineas[f].lstrip())
                fin_clave = ini_clave + len(clave)
                ini_valor = col + (len(lineas[f][col:]) - len(lineas[f][col:].lstrip()))
                fin_valor = len(lineas[f].rstrip())

                # opción mal escrita
                if not es_variables and s.tipo not in _SIN_REVISAR_OPCIONES and base not in OPCIONES_CONOCIDAS \
                        and len(base) >= 4:
                    sugerida = _parecida(base, OPCIONES_CONOCIDAS)
                    if sugerida:
                        problemas.append(Problema(f, ini_clave, fin_clave, ERROR,
                                                  t("«{clave}» no es una opción de Rainmeter. ¿Quisiste decir "
                                                    "«{sugerida}»?", clave=clave,
                                                    sugerida=_nombre_bonito(sugerida))))

                # tipo de meter / medida
                if base in ("meter", "measure") and not es_variables:
                    tipos = TIPOS_METER if base == "meter" else TIPOS_MEASURE
                    if valor and not _tiene_variable(valor) and valor.lower() not in {t.lower() for t in tipos}:
                        sug = _parecida(valor, tipos, 0.75)
                        que = "meter" if base == "meter" else t("medida")
                        if sug:      # casi seguro un error de tipeo
                            problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                                      t("«{valor}» no es un tipo de {que}. ¿Quisiste decir «{sug}»?",
                                                        valor=valor, que=que, sug=sug)))
                        else:        # puede ser un tipo nuevo que no conozco: solo avisar
                            problemas.append(Problema(f, ini_valor, fin_valor, AVISO,
                                                      t("No reconozco «{valor}» como tipo de {que}. "
                                                        "Los habituales son: {tipos}.", valor=valor, que=que,
                                                        tipos=", ".join(tipos))))

                # referencias a otras secciones
                if base == "measurename" and valor and not _tiene_variable(valor):
                    nombre = valor.strip()
                    destino = por_nombre.get(nombre.lower())
                    if destino is None and nombre.lower() not in externas:
                        sug = _parecida(nombre, [x.nombre for x in secciones if x.tipo.startswith("measure")], 0.6)
                        extra = t(" ¿Quisiste decir «{sug}»?", sug=sug) if sug else ""
                        problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                                  t("No existe ninguna medida llamada [{nombre}].", nombre=nombre)
                                                  + extra))
                    elif destino is not None and not destino.tipo.startswith("measure"):
                        problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                                  t("[{nombre}] no es una medida (no tiene «Measure=»). "
                                                    "MeasureName debe apuntar a una medida.", nombre=nombre)))
                if base == "meterstyle" and valor and not _tiene_variable(valor):
                    for nombre in (n.strip() for n in re.split(r"[|,]", valor) if n.strip()):
                        if nombre.lower() not in por_nombre and nombre.lower() not in externas:
                            p = lineas[f].find(nombre, col)
                            problemas.append(Problema(f, p, p + len(nombre), ERROR,
                                                      t("No existe ningún estilo llamado [{nombre}].",
                                                        nombre=nombre)))

                # variables sin definir
                for m in _RE_VARIABLE.finditer(lineas[f], col):
                    nombre = re.sub(r"@\d+$", "", m.group(1))
                    if nombre.upper() not in definidas:
                        sug = _parecida(nombre, nombres_variables, 0.7)
                        extra = t(" ¿Quisiste decir #{sug}#?", sug=sug) if sug else ""
                        problemas.append(Problema(f, m.start(), m.end(), AVISO,
                                                  t("La variable #{nombre}# no está definida en [Variables] ni en "
                                                    "el Variables.inc del tema.", nombre=nombre) + extra))

                if es_variables:
                    continue

                # [Seccion] sin DynamicVariables=1
                if not _es_accion(base) and base not in _TEXTO_LIBRE | {"formula"}:
                    for m in _RE_REF.finditer(lineas[f], col):
                        if lineas[f][m.start() - 1:m.start()] == "\\":
                            continue
                        if m.group(1).lower() in por_nombre and not tiene_dinamicas(s):
                            problemas.append(Problema(f, m.start(), m.end(), AVISO,
                                                      t("Usas [{usada}] pero [{seccion}] no tiene "
                                                        "«DynamicVariables=1»: el valor no se actualizará.",
                                                        usada=m.group(1), seccion=s.nombre)))

                # medida escrita sin corchetes dentro de una fórmula de un meter
                if s.tipo.startswith("meter") and base not in ("formula",) and not base.startswith("ifcondition") \
                        and not _es_accion(base) and "(" in valor:
                    sin_refs = _RE_REF.sub(lambda m: " " * len(m.group(0)), lineas[f])
                    for m in re.finditer(r"[A-Za-z_]\w*", sin_refs[col:]):
                        if m.group(0).lower() in medidas and _dentro_de_parentesis(sin_refs[col:], m.start()):
                            p = col + m.start()
                            problemas.append(Problema(f, p, p + len(m.group(0)), ERROR,
                                                      t("En las opciones de un meter, las medidas van entre "
                                                        "corchetes: [{medida}] (y la sección necesita "
                                                        "DynamicVariables=1).", medida=m.group(0))))

                # paréntesis / corchetes
                if base not in _TEXTO_LIBRE and valor.count("(") != valor.count(")"):
                    problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                              t("Los paréntesis no están balanceados: falta un «(» o un «)».")))
                if _es_accion(base) and _sin_charrefs(valor).count("[") != _sin_charrefs(valor).count("]"):
                    problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                              t("Los corchetes no están balanceados: cada acción va entre [ ].")))

                # colores
                if base.endswith("color") or base == "imagetint":
                    if valor and not any(c in valor for c in "#[(") and not (_RE_RGB.match(valor) or _RE_HEX.match(valor)):
                        problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                                  t("Color no válido. Usa R,G,B o R,G,B,Transparencia (números de "
                                                    "0 a 255), p. ej. 96,165,250.")))
                    elif _RE_RGB.match(valor) and any(int(n) > 255 for n in re.findall(r"\d+", valor)):
                        problemas.append(Problema(f, ini_valor, fin_valor, ERROR,
                                                  t("Color no válido: cada número debe estar entre 0 y 255.")))

    problemas.sort(key=lambda p: (p.linea, p.inicio))
    return problemas


def _nombre_bonito(base: str) -> str:
    """Busca cómo se escribe la opción con mayúsculas en los catálogos de ayuda."""
    from .autocompletar import CLAVES
    for lista in CLAVES.values():
        for c in lista:
            if c.lower() == base:
                return c
    return base


def _tiene_variable(valor: str) -> bool:
    return "#" in valor or "[" in valor


def _sin_charrefs(valor: str) -> str:
    return re.sub(r"\[\\x?[0-9A-Fa-f]+\]", "", valor)


def _dentro_de_parentesis(texto: str, pos: int) -> bool:
    return texto[:pos].count("(") > texto[:pos].count(")")
