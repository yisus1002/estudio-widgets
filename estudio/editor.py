"""Editor de código para archivos de Rainmeter: colores, números de línea, búsqueda y ayuda."""
from __future__ import annotations

import re
import tkinter as tk

import customtkinter as ctk

from .idioma import t, tv

# ------------------------------------------------------------------ colores
TEMA = {
    "fondo": "#1e1e1e", "texto": "#d4d4d4", "cursor": "#ffffff", "seleccion": "#264f78",
    "margen": "#1e1e1e", "numeros": "#6e7681", "linea_actual": "#2a2d2e",
    "comentario": "#6a9955", "seccion": "#569cd6", "clave": "#9cdcfe", "tipo": "#4ec9b0",
    "variable": "#ce9178", "bang": "#dcdcaa", "encontrado": "#613214",
    "error": "#f14c4c", "aviso": "#cca700",
}

# ------------------------------------------------------------------ análisis
_RE_COMENTARIO = re.compile(r"^\s*;.*$")
_RE_SECCION = re.compile(r"^\s*\[[^\]]*\]\s*$")
_RE_CLAVE = re.compile(r"^(\s*)([^=;\[\s][^=]*?)\s*=")
_RE_VARIABLE = re.compile(r"#[^#\s]+#")
_RE_BANG = re.compile(r"\[!\w+")
_CLAVES_DE_TIPO = {"meter", "measure"}


def tokens(linea: str) -> list[tuple[str, int, int]]:
    """Devuelve (etiqueta, inicio, fin) para colorear una línea. Función pura: fácil de probar."""
    if _RE_COMENTARIO.match(linea):
        return [("comentario", 0, len(linea))]
    if _RE_SECCION.match(linea):
        return [("seccion", 0, len(linea))]
    m = _RE_CLAVE.match(linea)
    if not m:
        return []
    resultado = [("clave", m.start(2), m.end(2))]
    inicio_valor = m.end()
    if m.group(2).strip().lower() in _CLAVES_DE_TIPO:
        resultado.append(("tipo", inicio_valor, len(linea)))
    for v in _RE_VARIABLE.finditer(linea, inicio_valor):
        resultado.append(("variable", v.start(), v.end()))
    for b in _RE_BANG.finditer(linea, inicio_valor):
        resultado.append(("bang", b.start(), b.end()))
    return resultado


# ------------------------------------------------------------------ ayuda
AYUDA_CLAVES = {
    # secciones especiales
    "[rainmeter]": "Ajustes generales del widget: cada cuánto se actualiza, tamaño de la ventana…",
    "[metadata]": "Información del widget: nombre, autor, descripción. No afecta cómo se ve.",
    "[variables]": "Valores reutilizables. Se usan escribiendo #Nombre# en cualquier otra parte.",
    # [Rainmeter]
    "update": "Cada cuántos milisegundos se actualiza el widget. 1000 = 1 segundo; -1 = nunca (solo al hacer clic).",
    "accuratetext": "1 = mide los textos con precisión (recomendado).",
    "dynamicwindowsize": "1 = la ventana se ajusta sola al tamaño del contenido.",
    "@include": "Incluye otro archivo. #@# es la carpeta @Resources del tema.",
    # metadata
    "name": "Nombre del widget.", "author": "Autor.", "information": "Descripción.", "version": "Versión.",
    # tipos
    "measure": "Esta sección es una MEDIDA: obtiene un dato (hora, CPU, RAM…). El valor dice de qué tipo.",
    "meter": "Esta sección es un METER: dibuja algo en pantalla (texto, figura, imagen…). El valor dice de qué tipo.",
    # medidas
    "format": "Formato de fecha/hora. %H hora 24h, %#I hora 12h, %M minutos, %A día, %#d número de día, %B mes.",
    "formatlocale": "Idioma de la fecha. es-CO = español de Colombia.",
    "formula": "Cálculo matemático. Puede usar otras medidas por su nombre, p. ej. MedidaRAM / MedidaRAMTotal * 100.",
    "drive": "Unidad de disco a medir, p. ej. C:",
    "total": "1 = devuelve el total (capacidad) en vez del valor usado/libre.",
    "invertmeasure": "1 = invierte el valor (p. ej. espacio libre → espacio usado).",
    "updatedivider": "Actualiza esta sección solo cada N actualizaciones del widget (ahorra CPU).",
    "ifcondition": "Condición a evaluar, p. ej. (MedidaCPU > 80). Se combina con IfTrueAction / IfFalseAction.",
    "iftrueaction": "Acción a ejecutar cuando la condición se cumple.",
    "iffalseaction": "Acción a ejecutar cuando la condición NO se cumple.",
    "dynamicvariables": "1 = recalcula las variables y [Secciones] en cada actualización. Necesario si cambian.",
    "substitute": "Reemplaza textos en el valor: \"viejo\":\"nuevo\".",
    "minvalue": "Valor mínimo (para barras y porcentajes).", "maxvalue": "Valor máximo (para barras y porcentajes).",
    # meters
    "measurename": "Medida cuyo valor muestra este meter. En el texto se usa como %1 (MeasureName2 → %2…).",
    "meterstyle": "Copia todas las opciones de otra sección (un «estilo») para no repetirlas.",
    "text": "Texto a mostrar. %1 = valor de MeasureName. #CRLF# = salto de línea.",
    "fontface": "Tipo de letra, p. ej. Segoe UI.",
    "fontsize": "Tamaño de la letra en puntos.",
    "fontcolor": "Color del texto: R,G,B o R,G,B,Transparencia (0-255).",
    "fontweight": "Grosor de la letra: 300 fina, 400 normal, 600 seminegrita, 700 negrita.",
    "stringalign": "Alineación del texto: Left, Center, Right (y LeftCenter, CenterCenter…).",
    "stringeffect": "Efecto del texto: Shadow (sombra) o Border (borde).",
    "fonteffectcolor": "Color de la sombra o el borde del texto.",
    "stringcase": "Mayúsculas: Upper, Lower o Proper.",
    "antialias": "1 = bordes suaves (recomendado).",
    "clipstring": "Recorta o ajusta el texto: 1 corta con «…», 2 hace varias líneas dentro de W.",
    "numofdecimals": "Cantidad de decimales del número.",
    "autoscale": "1 = convierte a k, M, G automáticamente (útil para bytes).",
    "x": "Posición horizontal en píxeles. Con R al final es relativa al meter anterior (10R = 10 px a su derecha).",
    "y": "Posición vertical en píxeles. Con R al final es relativa al meter anterior (10R = 10 px debajo).",
    "w": "Ancho en píxeles.", "h": "Alto en píxeles.",
    "solidcolor": "Color de fondo del meter.",
    "shape": "Figura a dibujar: Rectangle x,y,ancho,alto,radio | Fill Color … | StrokeWidth …  o  Ellipse x,y,radio.",
    "imagename": "Ruta de la imagen a mostrar. #@# = carpeta @Resources.",
    "barcolor": "Color de la barra.", "barorientation": "Horizontal o Vertical.",
    "hidden": "1 = oculta este meter.",
    "group": "Grupo(s) al que pertenece, para controlarlos juntos con bangs.",
    "container": "Usa otro meter como máscara: solo se ve lo que queda dentro de él.",
    "tooltiptext": "Texto que aparece al dejar el mouse encima.",
    "leftmouseupaction": "Qué hacer al hacer clic. [\"programa.exe\"] abre un programa; [!Bang] ejecuta un comando de Rainmeter.",
    "leftmousedoubleclickaction": "Qué hacer al hacer doble clic.",
    "rightmouseupaction": "Qué hacer con clic derecho (reemplaza el menú de Rainmeter).",
    "mouseoveraction": "Qué hacer cuando el mouse entra en este meter.",
    "mouseleaveaction": "Qué hacer cuando el mouse sale de este meter.",
    "mouseactioncursor": "0 = no mostrar la manito al pasar el mouse.",
}

AYUDA_TIPOS = {
    # medidas
    "time": "Medida de fecha y hora.", "cpu": "Medida del uso del procesador (0-100).",
    "physicalmemory": "Medida de memoria RAM usada (en bytes).", "freediskspace": "Medida del espacio en disco.",
    "netin": "Medida de velocidad de bajada (bytes/s).", "netout": "Medida de velocidad de subida (bytes/s).",
    "calc": "Medida que hace cálculos con Formula.", "webparser": "Medida que lee datos de una página web.",
    "plugin": "Medida que usa un plugin (Plugin=Nombre).", "script": "Medida que ejecuta un script Lua.",
    "uptime": "Medida del tiempo que lleva encendido el equipo.",
    # meters
    "string": "Meter de texto (o medida de texto, si va en Measure=).", "shape": "Meter de figuras: rectángulos, círculos, líneas.",
    "image": "Meter de imagen.", "bar": "Meter de barra de progreso.", "roundline": "Meter de arco o círculo de progreso.",
    "line": "Meter de gráfica de líneas.", "histogram": "Meter de histograma.", "button": "Meter de botón con imagen.",
    "rotator": "Meter de imagen que gira.",
}


def ayuda_para(linea: str) -> str:
    limpia = linea.strip()
    if _RE_SECCION.match(limpia):
        especial = AYUDA_CLAVES.get(limpia.lower())
        return tv(especial) if especial else t("Sección: un bloque con nombre. Puede ser una medida, un meter o un estilo.")
    if limpia.startswith(";"):
        return t("Comentario: Rainmeter lo ignora. Úsalo para tus notas.")
    m = _RE_CLAVE.match(linea)
    if not m:
        return ""
    clave = m.group(2).strip()
    base = re.sub(r"\d+$", "", clave.lower())  # IfCondition2 → ifcondition
    texto = AYUDA_CLAVES.get(base, "")
    if base in _CLAVES_DE_TIPO:
        valor = linea[m.end():].strip().lower()
        texto = AYUDA_TIPOS.get(valor, texto)
    return f"{clave}: {tv(texto)}" if texto else ""


# ------------------------------------------------------------------ widget
class EditorCodigo(ctk.CTkFrame):
    """Área de texto con números de línea, colores y búsqueda.
    al_cambiar() se llama cuando el contenido cambia; al_mover(linea) cuando se mueve el cursor."""

    def __init__(self, padre, al_cambiar=None, al_mover=None, **kw):
        super().__init__(padre, fg_color=TEMA["fondo"], corner_radius=10, **kw)
        self.al_cambiar, self.al_mover = al_cambiar, al_mover
        self._pendiente = None

        self.margen = tk.Canvas(self, width=48, bg=TEMA["margen"], highlightthickness=0, bd=0)
        self.margen.grid(row=0, column=0, sticky="ns", pady=8)
        self.texto = tk.Text(
            self, wrap="none", undo=True, maxundo=-1, autoseparators=True,
            bg=TEMA["fondo"], fg=TEMA["texto"], insertbackground=TEMA["cursor"],
            selectbackground=TEMA["seleccion"], selectforeground=TEMA["texto"], inactiveselectbackground=TEMA["seleccion"],
            font=("Cascadia Mono", 12), borderwidth=0, highlightthickness=0, padx=6, pady=8, tabs=("4c",),
        )
        self.texto.grid(row=0, column=1, sticky="nsew")
        barra_v = ctk.CTkScrollbar(self, command=self.texto.yview)
        barra_v.grid(row=0, column=2, sticky="ns", pady=6)
        barra_h = ctk.CTkScrollbar(self, orientation="horizontal", command=self.texto.xview)
        barra_h.grid(row=1, column=1, sticky="ew", padx=6)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        def al_desplazar(*args):
            barra_v.set(*args)
            self._pintar_numeros()
        self.texto.configure(yscrollcommand=al_desplazar, xscrollcommand=barra_h.set)

        for etiqueta in ("comentario", "seccion", "clave", "tipo", "variable", "bang"):
            self.texto.tag_configure(etiqueta, foreground=TEMA[etiqueta])
        self.texto.tag_configure("seccion", font=("Cascadia Mono", 12, "bold"))
        self.texto.tag_configure("linea_actual", background=TEMA["linea_actual"])
        self.texto.tag_configure("encontrado", background=TEMA["encontrado"])
        for sev in ("error", "aviso"):
            try:
                self.texto.tag_configure(f"p_{sev}", underline=True, underlinefg=TEMA[sev])
            except tk.TclError:          # Tk antiguo sin underlinefg
                self.texto.tag_configure(f"p_{sev}", underline=True)
        self.texto.tag_raise("p_aviso")
        self.texto.tag_raise("p_error")
        self.texto.tag_lower("linea_actual")
        self.marcas: dict[int, list] = {}   # fila (desde 0) → problemas de esa línea

        self.texto.bind("<<Modified>>", self._modificado)
        for evento in ("<KeyRelease>", "<ButtonRelease-1>"):
            self.texto.bind(evento, lambda _e: self._cursor_movido(), add="+")
        self.texto.bind("<Configure>", lambda _e: self._pintar_numeros())

        # autocompletado: datos que la página le pasa (variables del tema, fuentes instaladas)
        self.variables_externas: dict[str, str] = {}
        self.fuentes: list[str] | None = None
        self.autocompletado = Autocompletado(self)

    # --- contenido
    def obtener(self) -> str:
        return self.texto.get("1.0", "end-1c")

    def poner(self, contenido: str):
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", contenido)
        self.texto.edit_reset()        # que «deshacer» no borre el archivo recién abierto
        self.texto.mark_set("insert", "1.0")
        self.texto.see("1.0")
        self._resaltar()
        self._cursor_movido()

    def habilitar(self, si: bool):
        self.texto.configure(state="normal" if si else "disabled")

    # --- eventos
    def _modificado(self, _e=None):
        if not self.texto.edit_modified():
            return
        self.texto.edit_modified(False)
        if self._pendiente:
            self.after_cancel(self._pendiente)
        self._pendiente = self.after(120, self._resaltar)
        if self.al_cambiar:
            self.al_cambiar()

    def _cursor_movido(self):
        self.texto.tag_remove("linea_actual", "1.0", "end")
        self.texto.tag_add("linea_actual", "insert linestart", "insert lineend+1c")
        self._pintar_numeros()
        if self.al_mover:
            fila = int(self.texto.index("insert").split(".")[0]) - 1
            self.al_mover(self.texto.get("insert linestart", "insert lineend"), fila)

    # --- colores
    def _resaltar(self):
        self._pendiente = None
        for etiqueta in ("comentario", "seccion", "clave", "tipo", "variable", "bang"):
            self.texto.tag_remove(etiqueta, "1.0", "end")
        for n, linea in enumerate(self.obtener().split("\n"), start=1):
            for etiqueta, ini, fin in tokens(linea):
                self.texto.tag_add(etiqueta, f"{n}.{ini}", f"{n}.{fin}")
        self._pintar_numeros()

    def _pintar_numeros(self):
        self.margen.delete("all")
        actual = int(self.texto.index("insert").split(".")[0])
        indice = self.texto.index("@0,0")
        while True:
            info = self.texto.dlineinfo(indice)
            if info is None:
                break
            n = int(indice.split(".")[0])
            if n - 1 in self.marcas:
                sev = "error" if any(p.severidad == "error" for p in self.marcas[n - 1]) else "aviso"
                cy = info[1] + info[3] // 2
                self.margen.create_oval(3, cy - 4, 11, cy + 4, fill=TEMA[sev], outline="")
            self.margen.create_text(40, info[1] + info[3] // 2, anchor="e", text=str(n),
                                    fill=TEMA["texto"] if n == actual else TEMA["numeros"], font=("Cascadia Mono", 11))
            siguiente = self.texto.index(f"{indice}+1line linestart")
            if siguiente == indice or siguiente == self.texto.index("end"):
                break
            indice = siguiente

    # --- búsqueda
    def buscar(self, patron: str) -> bool:
        self.texto.tag_remove("encontrado", "1.0", "end")
        if not patron:
            return False
        inicio = self.texto.index("insert+1c")
        pos = self.texto.search(patron, inicio, nocase=True, stopindex="end") or \
            self.texto.search(patron, "1.0", nocase=True, stopindex="end")
        if not pos:
            return False
        fin = f"{pos}+{len(patron)}c"
        self.texto.tag_add("encontrado", pos, fin)
        self.texto.mark_set("insert", pos)
        self.texto.see(pos)
        self._cursor_movido()
        return True

    def marcar_problemas(self, problemas):
        """Subraya los problemas (rojo = error, amarillo = aviso) y pone un punto junto al número de línea."""
        for sev in ("error", "aviso"):
            self.texto.tag_remove(f"p_{sev}", "1.0", "end")
        self.marcas = {}
        for p in problemas:
            self.marcas.setdefault(p.linea, []).append(p)
            fila = p.linea + 1
            linea = self.texto.get(f"{fila}.0", f"{fila}.end")
            ini, fin = p.inicio, p.fin
            if fin <= ini:                         # sin rango: toda la línea (sin la sangría)
                ini, fin = len(linea) - len(linea.lstrip()), len(linea.rstrip())
            self.texto.tag_add(f"p_{p.severidad}", f"{fila}.{ini}", f"{fila}.{max(fin, ini + 1)}")
        self._pintar_numeros()

    def problemas_en(self, fila: int) -> list:
        return self.marcas.get(fila, [])

    def ir_a_linea(self, n: int):
        self.texto.mark_set("insert", f"{n}.0")
        self.texto.see(f"{n}.0")
        self._cursor_movido()


# ------------------------------------------------------------------ autocompletado
_ICONOS = {"clave": "◆", "valor": "●", "variable": "#", "bang": "!", "ref": "⟦⟧", "bloque": "❏"}
_TECLAS_QUE_ABREN = set("=#[!@_")
_TECLAS_IGNORADAS = {"Up", "Down", "Left", "Right", "Return", "Tab", "Escape", "Home", "End", "Prior", "Next",
                     "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Caps_Lock", "space"}


class Autocompletado:
    """Lista flotante de sugerencias bajo el cursor (como IntelliSense).
    Se abre sola al escribir; Ctrl+Espacio la abre a mano. ↑/↓ elige, Tab o Enter acepta, Esc cierra."""

    def __init__(self, editor: EditorCodigo):
        self.editor = editor
        self.texto = editor.texto
        self.items = []
        self.ctx = None
        self.ventana: tk.Toplevel | None = None

        t = self.texto
        t.bind("<KeyRelease>", self._al_soltar_tecla, add="+")
        t.bind("<Control-space>", lambda _e: (self.abrir(manual=True), "break")[1])
        for tecla, accion in (("<Down>", lambda: self._mover(1)), ("<Up>", lambda: self._mover(-1)),
                              ("<Next>", lambda: self._mover(8)), ("<Prior>", lambda: self._mover(-8)),
                              ("<Tab>", self.aceptar), ("<Return>", self.aceptar), ("<Escape>", self.cerrar)):
            t.bind(tecla, lambda _e, a=accion: (a(), "break")[1] if self.visible else None)
        t.bind("<Button-1>", lambda _e: self.cerrar(), add="+")
        t.bind("<FocusOut>", lambda _e: t.after(200, self._cerrar_si_sin_foco), add="+")
        raiz = editor.winfo_toplevel()
        # solo cuando se mueve o cambia de tamaño la ventana principal (no cuando cambia algún hijo)
        raiz.bind("<Configure>", lambda e: self.cerrar() if e.widget is raiz else None, add="+")

    @property
    def visible(self) -> bool:
        return self.ventana is not None and self.ventana.winfo_ismapped()

    # --- abrir / cerrar
    def _al_soltar_tecla(self, e):
        if e.keysym in _TECLAS_IGNORADAS or (e.state & 0x4):   # 0x4 = Ctrl presionado
            return
        if e.keysym == "BackSpace":
            if self.visible:
                self.abrir()
            return
        if e.char and (e.char.isalnum() or e.char in _TECLAS_QUE_ABREN):
            self.abrir()
        else:
            self.cerrar()

    def abrir(self, manual: bool = False):
        from .autocompletar import contexto, sugerencias  # aquí para evitar import circular
        fila, col = map(int, self.texto.index("insert").split("."))
        lineas = self.editor.obtener().split("\n")
        self.ctx = contexto(lineas, fila - 1, col)
        if self.ctx.modo == "nada" or (not manual and self.ctx.modo == "clave" and not self.ctx.prefijo):
            return self.cerrar()
        self.items = sugerencias(self.ctx, lineas, self.editor.variables_externas, self.editor.fuentes)[:60]
        ya_escrito = len(self.items) == 1 and self.items[0].insertar.rstrip("=#] ") == self.ctx.prefijo
        if not self.items or ya_escrito:
            return self.cerrar()
        self._mostrar()

    def cerrar(self):
        if self.ventana is not None:
            self.ventana.withdraw()

    def _cerrar_si_sin_foco(self):
        foco = self.texto.focus_get()
        if foco is None or (foco is not self.texto and (self.ventana is None or not str(foco).startswith(str(self.ventana)))):
            self.cerrar()

    # --- ventana
    def _crear_ventana(self):
        v = tk.Toplevel(self.texto)
        v.withdraw()
        v.overrideredirect(True)
        v.attributes("-topmost", True)
        v.configure(bg="#3c3c3c")
        self.lista = tk.Listbox(v, activestyle="none", borderwidth=0, highlightthickness=0, height=8, width=34,
                                bg="#252526", fg="#d4d4d4", selectbackground="#04395e", selectforeground="#ffffff",
                                font=("Cascadia Mono", 11), exportselection=False)
        self.lista.pack(fill="both", expand=True, padx=1, pady=(1, 0))
        self.detalle = tk.Label(v, bg="#1e1e1e", fg="#9cdcfe", font=("Segoe UI", 10), justify="left",
                                anchor="w", wraplength=360, padx=8, pady=5)
        self.detalle.pack(fill="x", padx=1, pady=(0, 1))
        self.lista.bind("<<ListboxSelect>>", lambda _e: self._actualizar_detalle())
        self.lista.bind("<ButtonRelease-1>", lambda _e: self.aceptar())
        self.ventana = v

    def _mostrar(self):
        if self.ventana is None:
            self._crear_ventana()
        self.lista.delete(0, "end")
        for s in self.items:
            self.lista.insert("end", f" {_ICONOS.get(s.tipo, '·')}  {s.etiqueta}")
        self.lista.configure(height=min(8, len(self.items)))
        self.lista.selection_clear(0, "end")
        self.lista.selection_set(0)
        self.lista.see(0)
        self._actualizar_detalle()

        caja = self.texto.bbox("insert")
        if not caja:                       # el cursor quedó fuera de la vista: desplazarse hasta él
            self.texto.see("insert")
            self.texto.update_idletasks()
            caja = self.texto.bbox("insert")
        if not caja:
            return self.cerrar()
        x = self.texto.winfo_rootx() + caja[0]
        y = self.texto.winfo_rooty() + caja[1] + caja[3] + 2
        self.ventana.update_idletasks()
        alto = self.ventana.winfo_reqheight()
        if y + alto > self.texto.winfo_screenheight() - 40:
            y = self.texto.winfo_rooty() + caja[1] - alto - 2
        self.ventana.geometry(f"+{x}+{y}")
        self.ventana.deiconify()
        self.ventana.lift()

    def _actualizar_detalle(self):
        sel = self.lista.curselection()
        texto = self.items[sel[0]].detalle if sel and sel[0] < len(self.items) else ""
        self.detalle.configure(text=texto or " ")

    def _mover(self, paso: int):
        sel = self.lista.curselection()
        i = max(0, min(len(self.items) - 1, (sel[0] if sel else 0) + paso))
        self.lista.selection_clear(0, "end")
        self.lista.selection_set(i)
        self.lista.see(i)
        self._actualizar_detalle()

    # --- aceptar
    def aceptar(self):
        sel = self.lista.curselection() if self.ventana is not None else ()
        if not sel or self.ctx is None:
            return self.cerrar()
        s = self.items[sel[0]]
        fila = self.texto.index("insert").split(".")[0]
        inicio = f"{fila}.{self.ctx.inicio}"
        t = self.texto
        t.edit_separator()
        t.delete(inicio, "insert")
        t.insert(inicio, s.insertar)
        t.edit_separator()
        t.tag_remove("sel", "1.0", "end")
        if s.seleccionar:
            a, b = s.seleccionar
            t.tag_add("sel", f"{inicio}+{a}c", f"{inicio}+{b}c")
            t.mark_set("insert", f"{inicio}+{b}c")
        self.cerrar()
        t.focus_set()
        t.see("insert")
        self.editor._cursor_movido()
        if s.tipo == "clave":           # después de «Meter=» ofrecer los tipos, etc.
            t.after(10, self.abrir)
