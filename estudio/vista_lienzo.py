"""Página «Lienzo»: el widget dibujado, para elegir y mover sus piezas con el mouse.

Mientras se mueve algo, el widget real del escritorio cambia también (con !SetOption, sin tocar el archivo).
El archivo solo se escribe con «Guardar y aplicar»; «Descartar» deja todo como estaba.
"""
from __future__ import annotations

import ctypes
import math
import shutil
from fractions import Fraction
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox

import customtkinter as ctk

from . import contornos, medidores, piezas, plantillas, respaldos
from .archivos import UTF16, escribir_texto, leer_texto
from .idioma import desde_mostrado, t, tv
from .iconos import es_de_windows, fuentes_de_iconos
from .lienzo import Diseno, Documento, Elemento, Fuente, leer_color, leer_secciones, resolver_incluidos
from .rainmeter import Tema, ajustes_widget, listar_temas, ruta_configuracion, ruta_skins
from .vista_dialogos import DialogoWidgetNuevo
from .vista_iconos import SelectorIcono

FUENTE = "Segoe UI"
GRIS = ("gray40", "gray65")
MARGEN = 40
FONDOS = {"Oscuro": "#1b1f27", "Claro": "#e8ecf1"}
ZOOMS = {"100%": 1.0, "150%": 1.5, "200%": 2.0, "300%": 3.0}
SELECCION = "#3b82f6"
NOMBRES_TIPO = {"string": "Texto", "shape": "Forma", "image": "Imagen", "bar": "Barra", "roundline": "Arco",
                "histogram": "Histograma", "line": "Gráfica", "rotator": "Rotador", "button": "Botón",
                "bitmap": "Bitmap"}
ICONOS_TIPO = {"string": "T", "shape": "◆", "image": "▣", "bar": "▬", "roundline": "◔"}
CAPAS = {"Siempre encima de todo": "2", "Encima de las ventanas": "1", "Normal": "0",
         "Debajo de las ventanas": "-1", "Pegado al escritorio": "-2"}
ACCION_PROGRAMA, ACCION_CARPETA, ACCION_WEB = ("Abrir un programa o archivo…", "Abrir una carpeta…",
                                               "Abrir una página web…")
ALINEACIONES = {"Izquierda": "Left", "Centro": "Center", "Derecha": "Right"}


def _hex(color, fondo_hex: str) -> str:
    """(r, g, b, a) mezclado con el fondo del lienzo (el lienzo de Tk no tiene transparencia)."""
    r, g, b, a = color
    fr, fg, fb = (int(fondo_hex[i:i + 2], 16) for i in (1, 3, 5))
    t = a / 255
    return "#%02x%02x%02x" % (round(r * t + fr * (1 - t)), round(g * t + fg * (1 - t)), round(b * t + fb * (1 - t)))


def _rect_redondeado(x0, y0, x1, y1, r):
    r = max(0.0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(7):
            a = math.radians(a0 + i * 15)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts


class PaginaLienzo(ctk.CTkFrame):
    def __init__(self, padre, app):
        super().__init__(padre, fg_color="transparent")
        self.app = app
        ctk.CTkLabel(self, text=t("Lienzo"), font=(FUENTE, 26, "bold"), anchor="w").pack(fill="x", padx=28, pady=(24, 0))
        ctk.CTkLabel(self, text=t("Mueve las piezas de tu widget con el mouse. El widget del escritorio se mueve igual "
                                       "mientras pruebas; «Guardar y aplicar» lo deja así."),
                     font=(FUENTE, 13), text_color=GRIS, anchor="w").pack(fill="x", padx=28, pady=(2, 10))

        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=28, pady=(0, 6))
        cuerpo.grid_columnconfigure(1, weight=1)
        cuerpo.grid_rowconfigure(0, weight=1)

        # --- izquierda: tema, widgets y piezas
        izq = ctk.CTkFrame(cuerpo, width=220, corner_radius=14)
        izq.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        izq.grid_propagate(False)
        izq.pack_propagate(False)
        self._etiqueta(izq, t("Tema"))
        self.menu_tema = ctk.CTkOptionMenu(izq, values=["—"], command=lambda _t: self._cambiar_tema())
        self.menu_tema.pack(fill="x", padx=14)
        self._etiqueta(izq, t("Widget"))
        self.lista_widgets = ctk.CTkScrollableFrame(izq, height=110, fg_color="transparent")
        self.lista_widgets.pack(fill="x", padx=6)
        ctk.CTkButton(izq, text=t("+ Widget nuevo desde cero"), height=30, font=(FUENTE, 12, "bold"),
                      command=self.nuevo_widget).pack(fill="x", padx=14, pady=(4, 0))
        self._etiqueta(izq, t("Piezas  (de atrás hacia adelante)"))
        self.lista_piezas = ctk.CTkScrollableFrame(izq, fg_color="transparent")
        self.lista_piezas.pack(fill="both", expand=True, padx=6, pady=(0, 10))

        # --- centro: barra de herramientas + lienzo
        centro = ctk.CTkFrame(cuerpo, fg_color="transparent")
        centro.grid(row=0, column=1, sticky="nsew")
        barra = ctk.CTkFrame(centro, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 8))
        self.nombre_archivo = ctk.CTkLabel(barra, text="", font=(FUENTE, 15, "bold"))
        self.nombre_archivo.pack(side="left")
        self.indicador = ctk.CTkLabel(barra, text="", text_color="#fbbf24", font=(FUENTE, 12))
        self.indicador.pack(side="left", padx=8)
        ctk.CTkButton(barra, text=t("Guardar y aplicar  (Ctrl+S)"), width=190, font=(FUENTE, 13, "bold"),
                      command=self.guardar).pack(side="right")
        ctk.CTkButton(barra, text=t("Descartar"), width=90, fg_color="transparent", border_width=1,
                      command=self.descartar).pack(side="right", padx=8)
        ctk.CTkButton(barra, text="↷", width=34, fg_color="transparent", border_width=1,
                      command=self.rehacer).pack(side="right")
        ctk.CTkButton(barra, text="↶", width=34, fg_color="transparent", border_width=1,
                      command=self.deshacer).pack(side="right", padx=(0, 4))

        herramientas = ctk.CTkFrame(centro, fg_color="transparent")
        herramientas.pack(fill="x", pady=(0, 8))
        ctk.CTkLabel(herramientas, text=t("Agregar:"), text_color=GRIS).pack(side="left", padx=(0, 6))
        self.con_icono = tk.BooleanVar(value=True)
        self._menus = {"dato": self._menu_datos(), "barra": self._menu_barras(), "forma": self._menu_formas(),
                       "medidor": self._menu_medidores()}
        for texto, accion in ((t("Texto"), lambda: self.agregar("texto")),
                              (t("Dato ▾"), "dato"), (t("Barra ▾"), "barra"), (t("Medidor ▾"), "medidor"),
                              (t("Ícono…"), self.agregar_icono), (t("Imagen…"), self.agregar_imagen),
                              (t("Forma ▾"), "forma")):
            b = ctk.CTkButton(herramientas, text=texto, width=56, height=28, fg_color="transparent", border_width=1)
            b.pack(side="left", padx=2)
            if isinstance(accion, str):
                menu = self._menus[accion]
                b.configure(command=lambda b=b, m=menu: m.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height()))
            else:
                b.configure(command=accion)

        marco = ctk.CTkFrame(centro, corner_radius=10)
        marco.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(marco, highlightthickness=0, bg=FONDOS["Oscuro"], cursor="arrow")
        sy = ctk.CTkScrollbar(marco, command=self.canvas.yview)
        sx = ctk.CTkScrollbar(marco, orientation="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        sy.pack(side="right", fill="y", pady=6)
        sx.pack(side="bottom", fill="x", padx=6)
        self.canvas.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=(6, 0))
        # fondo y zoom flotan en la esquina del dibujo: así la fila «Agregar» tiene todo el ancho
        flotante = ctk.CTkFrame(marco, corner_radius=8)
        flotante.place(relx=1.0, x=-22, y=12, anchor="ne")
        self.zoom_menu = ctk.CTkOptionMenu(flotante, values=list(ZOOMS), width=76, height=26,
                                           command=lambda _v: self.dibujar())
        self.zoom_menu.set("150%")
        self.zoom_menu.pack(side="left", padx=(4, 6), pady=4)
        self.fondo = ctk.CTkSegmentedButton(flotante, values=[tv(f) for f in FONDOS], height=26,
                                            command=lambda _v: self.dibujar())
        self.fondo.set(tv("Oscuro"))
        self.fondo.pack(side="left", padx=(0, 4), pady=4)
        self.ayuda = ctk.CTkLabel(centro, text=t(
            "Clic para elegir una pieza · arrástrala para moverla · flechas = 1 px (Shift = 10 px) · "
            "Ctrl+D = duplicar · Supr = eliminar · Ctrl+Z = deshacer · Ctrl+rueda = zoom"), anchor="w", text_color=GRIS, font=(FUENTE, 12))
        self.ayuda.pack(fill="x", pady=(6, 0))

        # --- derecha: propiedades
        self.props = ctk.CTkScrollableFrame(cuerpo, width=250, corner_radius=14)
        self.props.grid(row=0, column=2, sticky="nse", padx=(12, 0))

        # --- eventos
        c = self.canvas
        c.bind("<ButtonPress-1>", self._presionar)
        c.bind("<B1-Motion>", self._arrastrar)
        c.bind("<ButtonRelease-1>", self._soltar)
        c.bind("<Motion>", self._pasar)
        c.bind("<Control-MouseWheel>", self._zoom_rueda)
        c.bind("<MouseWheel>", lambda e: c.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        for tecla, (dx, dy) in {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}.items():
            c.bind(f"<{tecla}>", lambda _e, d=(dx, dy): self._empujar(*d))
            c.bind(f"<Shift-{tecla}>", lambda _e, d=(dx, dy): self._empujar(d[0] * 10, d[1] * 10))
        c.bind("<Delete>", lambda _e: self.eliminar())
        for tecla, accion in (("s", self.guardar), ("z", self.deshacer), ("y", self.rehacer), ("d", self.duplicar)):
            c.bind(f"<Control-{tecla}>", lambda _e, a=accion: (a(), "break")[1])
            c.bind(f"<Control-{tecla.upper()}>", lambda _e, a=accion: (a(), "break")[1])

        # --- estado
        self.temas: dict[str, Tema] = {}
        self.ruta: Path | None = None
        self.carpeta_tema: Path | None = None
        self.codificacion = UTF16
        self.original = ""
        self.doc: Documento | None = None
        self.diseno: Diseno | None = None
        self.seleccion: str | None = None
        self.historia: list[list[str]] = []
        self.futuro: list[list[str]] = []
        self.config: str | None = None          # «Tema\\Widget» si está encendido en el escritorio
        self.en_vivo_tocado = False             # se mandaron cambios al escritorio sin guardar
        self.pendiente_recarga = False          # hay piezas nuevas/borradas que solo se ven al guardar
        self._arrastre = None
        self._fuentes: dict = {}
        self._imagenes: dict = {}
        self._piezas_pintadas: list[str] = []
        self._botones_piezas: dict[str, ctk.CTkButton] = {}
        self._clave_base = None                 # (zoom, fondo, ancho, alto) de la cuadrícula dibujada
        self._panel = None                      # contenido actual del panel de propiedades
        self._firma_panel = None
        self._vivos: list = []                  # campos que se actualizan sin rehacer el panel

    @staticmethod
    def _etiqueta(padre, texto):
        ctk.CTkLabel(padre, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(12, 4))

    # ================================================================ estado
    @property
    def modificado(self) -> bool:
        return self.doc is not None and self.doc.texto() != self.original

    def _actualizar_indicador(self):
        self.indicador.configure(text=t("● sin guardar") if self.modificado else "")

    def puede_salir(self) -> bool:
        if not self.modificado:
            return True
        r = messagebox.askyesnocancel(t("Cambios sin guardar"),
                                      t("¿Guardar los cambios de «{nombre}» hechos en el lienzo?",
                                        nombre=self.ruta.name), parent=self)
        if r is None:
            return False
        if r:
            self.guardar()
        else:
            self.descartar(preguntar=False)
        return True

    def olvidar(self, rutas: list[Path]):
        """Cierra el widget abierto si está entre lo que se va a eliminar."""
        if self.ruta and any(self.ruta == r or r in self.ruta.parents for r in rutas):
            self.ruta = self.doc = self.diseno = self.seleccion = self.config = None
            self.original = ""
            self.historia.clear()
            self.futuro.clear()
            self.nombre_archivo.configure(text="")
            self.dibujar()
            self._pintar_piezas()
            self._pintar_propiedades()
            self._actualizar_indicador()

    # ================================================================ navegación
    def al_mostrar(self, ruta: Path | None = None, **kwargs):
        self.temas = {t.nombre: t for t in listar_temas()}
        self.menu_tema.configure(values=list(self.temas) or ["—"])
        if ruta is not None and Path(ruta) != self.ruta:
            if not self.puede_salir():
                return
            self.menu_tema.set(Path(ruta).relative_to(ruta_skins()).parts[0])
            self.abrir(Path(ruta))
            return
        if self.menu_tema.get() not in self.temas and self.temas:
            self.menu_tema.set("Moderno" if "Moderno" in self.temas else next(iter(self.temas)))
        self._pintar_widgets()
        if self.ruta is None or not self.ruta.exists():
            archivos = self._archivos()
            if archivos:
                self.abrir(archivos[0])
        elif not self.modificado:
            self.abrir(self.ruta, conservar_seleccion=True)     # por si se cambió en el editor
        self.canvas.focus_set()

    def _carpeta_tema(self) -> Path | None:
        tema = self.temas.get(self.menu_tema.get())
        return tema.carpeta if tema else None

    def _archivos(self) -> list[Path]:
        carpeta = self._carpeta_tema()
        if not carpeta:
            return []
        return sorted((p for p in carpeta.rglob("*.ini") if "@" not in str(p.relative_to(carpeta))),
                      key=lambda p: str(p).lower())

    def _cambiar_tema(self):
        if not self.puede_salir():
            return
        archivos = self._archivos()
        if archivos:
            self.abrir(archivos[0])
        else:
            self._pintar_widgets()

    def _pintar_widgets(self):
        for w in self.lista_widgets.winfo_children():
            w.destroy()
        carpeta = self._carpeta_tema()
        for archivo in self._archivos():
            actual = archivo == self.ruta
            ctk.CTkButton(self.lista_widgets, text=str(archivo.relative_to(carpeta).with_suffix("")), anchor="w",
                          height=28, font=(FUENTE, 13), fg_color=("gray75", "gray25") if actual else "transparent",
                          text_color=("gray10", "gray90"), hover_color=("gray80", "gray30"),
                          command=lambda a=archivo: (self.puede_salir() and self.abrir(a))).pack(fill="x", pady=1)

    # ================================================================ abrir
    def abrir(self, ruta: Path, conservar_seleccion: bool = False):
        try:
            texto, self.codificacion = leer_texto(ruta)
        except OSError as e:
            messagebox.showerror(t("No se pudo abrir"), str(e), parent=self)
            return
        skins = ruta_skins()
        relativo = ruta.relative_to(skins)
        carpeta_tema = skins / relativo.parts[0]
        lineas = texto.replace("\r\n", "\n").split("\n")
        incluidos = []
        for p in resolver_incluidos(lineas, ruta, carpeta_tema, skins):
            try:
                incluidos.append(leer_texto(p)[0])
            except OSError:
                pass
        ancho = ctypes.windll.user32.GetSystemMetrics(0)
        alto = ctypes.windll.user32.GetSystemMetrics(1)
        entorno = {"@": f"{carpeta_tema / '@Resources'}\\", "CURRENTPATH": f"{ruta.parent}\\",
                   "ROOTCONFIGPATH": f"{carpeta_tema}\\", "SKINSPATH": f"{skins}\\",
                   "CURRENTCONFIG": str(relativo.parent), "CURRENTFILE": ruta.name,
                   "SCREENAREAWIDTH": str(ancho), "SCREENAREAHEIGHT": str(alto), "SCREENAREAX": "0",
                   "SCREENAREAY": "0", "WORKAREAWIDTH": str(ancho), "WORKAREAHEIGHT": str(alto - 48),
                   "WORKAREAX": "0", "WORKAREAY": "0"}
        self.ruta = Path(ruta)
        self.carpeta_tema = carpeta_tema
        self.original = "\n".join(lineas)
        self.doc = Documento(self.original, incluidos, entorno, carpeta=ruta.parent)
        self.historia.clear()
        self.futuro.clear()
        self.en_vivo_tocado = self.pendiente_recarga = False
        if not conservar_seleccion or (self.seleccion and not self.doc.seccion(self.seleccion)):
            self.seleccion = None
        self.config = self._config_activa()
        self.nombre_archivo.configure(text=str(relativo.relative_to(relativo.parts[0])))
        self._pintar_widgets()
        self._recalcular()
        if self.config is None:
            self.app.avisar(t("Este widget está apagado: lo que muevas se verá en el escritorio cuando lo guardes."))

    def _config_activa(self) -> str | None:
        relativo = self.ruta.relative_to(ruta_skins())
        config = str(relativo.parent)
        for tema in self.temas.values():
            for w in tema.widgets:
                if w.config.lower() == config.lower() and (w.variante_activa or "").lower() == self.ruta.name.lower():
                    return w.config
        return None

    # ================================================================ cálculo y dibujo
    def _fuente_tk(self, f: Fuente, zoom: float = 1.0) -> tkfont.Font:
        clave = (f.familia, max(1, round(f.px * zoom)), f.negrita, f.cursiva)
        if clave not in self._fuentes:
            self._fuentes[clave] = tkfont.Font(root=self, family=f.familia, size=-clave[1],
                                               weight="bold" if f.negrita else "normal",
                                               slant="italic" if f.cursiva else "roman")
        return self._fuentes[clave]

    def _medir_texto(self, texto: str, f: Fuente, ancho_max):
        fuente = self._fuente_tk(f)
        alto_linea = fuente.metrics("linespace")
        lineas = texto.split("\n") or [""]
        if ancho_max:
            filas = 0
            for linea in lineas:
                filas += 1
                actual = ""
                for palabra in linea.split(" "):
                    prueba = f"{actual} {palabra}".strip()
                    if actual and fuente.measure(prueba) > ancho_max:
                        filas += 1
                        actual = palabra
                    else:
                        actual = prueba
            return ancho_max, filas * alto_linea
        return max(fuente.measure(l) for l in lineas), len(lineas) * alto_linea

    def _imagen_base(self, ruta: str):
        if ruta not in self._imagenes:
            img = None
            if Path(ruta).suffix.lower() in (".png", ".gif") and Path(ruta).is_file():
                try:
                    img = tk.PhotoImage(master=self, file=ruta)
                except tk.TclError:
                    img = None
            self._imagenes[ruta] = img
        return self._imagenes[ruta]

    def _imagen(self, ruta: str, ancho: float | None = None, alto: float | None = None):
        """La imagen al tamaño pedido (Tk solo agranda/achica por fracciones enteras: basta para la vista)."""
        base = self._imagen_base(ruta)
        if base is None or not ancho or not alto:
            return base
        bw, bh = base.width(), base.height()
        ancho, alto = max(1, round(ancho)), max(1, round(alto))
        if (ancho, alto) == (bw, bh) or not bw or not bh:
            return base
        clave = (ruta, ancho, alto)
        if clave not in self._imagenes:
            fx = max(Fraction(ancho, bw).limit_denominator(16), Fraction(1, 16))
            fy = max(Fraction(alto, bh).limit_denominator(16), Fraction(1, 16))
            img = base
            if fx.numerator > 1 or fy.numerator > 1:
                img = img.zoom(fx.numerator, fy.numerator)
            if fx.denominator > 1 or fy.denominator > 1:
                img = img.subsample(fx.denominator, fy.denominator)
            self._imagenes[clave] = img
        return self._imagenes[clave]

    def _medir_imagen(self, ruta):
        img = self._imagen_base(str(ruta))
        return (img.width(), img.height()) if img else None

    def _recalcular(self):
        if self.doc is None:
            return
        self.diseno = self.doc.calcular(self._medir_texto, self._medir_imagen)
        if self.seleccion and not self.diseno.buscar(self.seleccion):
            self.seleccion = None
        self.dibujar()
        self._pintar_piezas()
        self._pintar_propiedades()
        self._actualizar_indicador()

    @property
    def zoom(self) -> float:
        return ZOOMS.get(self.zoom_menu.get(), 1.0)

    def _a_lienzo(self, x, y):
        z = self.zoom
        return MARGEN + x * z, MARGEN + y * z

    def _a_skin(self, ex, ey):
        z = self.zoom
        return (self.canvas.canvasx(ex) - MARGEN) / z, (self.canvas.canvasy(ey) - MARGEN) / z

    def dibujar(self):
        c, z = self.canvas, self.zoom
        fondo = FONDOS.get(desde_mostrado(self.fondo.get(), FONDOS), FONDOS["Oscuro"])
        if self.diseno is None:
            c.configure(bg=fondo)
            c.delete("all")
            self._clave_base = None
            c.create_text(30, 30, anchor="nw", text=t("Elige un widget a la izquierda."), fill="#9ca3af",
                          font=(FUENTE, 13))
            return
        d = self.diseno
        ancho, alto = d.ancho * z, d.alto * z
        clave = (z, fondo, round(d.ancho, 1), round(d.alto, 1))
        if clave != self._clave_base:
            # la cuadrícula y el marco solo se rehacen si cambia el zoom, el fondo o el tamaño
            self._clave_base = clave
            c.configure(bg=fondo)
            c.delete("all")
            total_w, total_h = ancho + 2 * MARGEN + 200, alto + 2 * MARGEN + 120
            c.configure(scrollregion=(0, 0, total_w, total_h))
            cuadricula = "#232833" if fondo == FONDOS["Oscuro"] else "#dde2e8"
            paso = 10 * z if z >= 2 else 20 * z
            x = MARGEN
            while x < total_w:
                c.create_line(x, 0, x, total_h, fill=cuadricula, tags=("base",))
                x += paso
            y = MARGEN
            while y < total_h:
                c.create_line(0, y, total_w, y, fill=cuadricula, tags=("base",))
                y += paso
            c.create_rectangle(MARGEN, MARGEN, MARGEN + ancho, MARGEN + alto, outline="#64748b", dash=(4, 3),
                               tags=("base",))
            c.create_text(MARGEN, MARGEN + alto + 8, anchor="nw", fill="#94a3b8", font=(FUENTE, 10),
                          text=f"{d.ancho:.0f} × {d.alto:.0f} px", tags=("base",))
        else:
            c.delete("contenido")
        for p in d.fondo:
            self._primitiva(p, fondo, ("fondo", "contenido"))
        for e in d.elementos:
            if not e.oculto:
                for p in e.dibujo:
                    self._primitiva(p, fondo, ("pieza", f"p:{e.nombre}", "contenido"))
        c.tag_lower("base")          # cuadrícula y marco siempre detrás de las piezas
        self._marcar_seleccion()

    def _primitiva(self, p: dict, fondo: str, tags):
        c, z = self.canvas, self.zoom
        color = lambda col: _hex(col, fondo) if col and col[3] > 0 else ""    # noqa: E731
        t = p["t"]
        if t == "rect":
            x0, y0 = self._a_lienzo(p["x0"], p["y0"])
            x1, y1 = self._a_lienzo(p["x1"], p["y1"])
            ancho = p["grosor"] * z if p.get("borde") else 0
            if p.get("r"):
                c.create_polygon(_rect_redondeado(x0, y0, x1, y1, p["r"] * z), fill=color(p.get("relleno")),
                                 outline=color(p.get("borde")), width=ancho, tags=tags)
            else:
                c.create_rectangle(x0, y0, x1, y1, fill=color(p.get("relleno")), outline=color(p.get("borde")),
                                   width=ancho, tags=tags)
        elif t == "elipse":
            x0, y0 = self._a_lienzo(p["cx"] - p["rx"], p["cy"] - p["ry"])
            x1, y1 = self._a_lienzo(p["cx"] + p["rx"], p["cy"] + p["ry"])
            c.create_oval(x0, y0, x1, y1, fill=color(p.get("relleno")), outline=color(p.get("borde")),
                          width=p["grosor"] * z if p.get("borde") else 0, tags=tags)
        elif t == "poli":
            pts = []
            for i in range(0, len(p["pts"]), 2):
                pts += self._a_lienzo(p["pts"][i], p["pts"][i + 1])
            if p.get("cerrado") and len(pts) >= 6:
                c.create_polygon(pts, fill=color(p.get("relleno")), outline=color(p.get("borde")),
                                 width=p["grosor"] * z if p.get("borde") else 0, tags=tags)
            elif len(pts) >= 4:
                c.create_line(pts, fill=color(p.get("borde")) or "#ffffff", width=max(1, p["grosor"] * z), tags=tags)
        elif t == "texto":
            x0, y0 = self._a_lienzo(p["x0"], p["y0"])
            w = p["w"] * z
            fuente = self._fuente_tk(p["fuente"], z)
            alin = p["alinear"]
            x = x0 if alin == "left" else x0 + w if alin == "right" else x0 + w / 2
            ancla = {"left": "nw", "right": "ne", "center": "n"}[alin]
            justificar = {"left": "left", "right": "right", "center": "center"}[alin]
            opciones = {"anchor": ancla, "justify": justificar, "font": fuente, "text": p["texto"], "tags": tags}
            if p.get("ancho_max"):
                opciones["width"] = p["ancho_max"] * z
            if p.get("sombra") and p["sombra"][3] > 0:
                c.create_text(x + max(1, z), y0 + max(1, z), fill=_hex(p["sombra"], fondo), **opciones)
            c.create_text(x, y0, fill=_hex(p["color"], fondo) if p["color"][3] > 0 else "", **opciones)
        elif t == "imagen":
            x0, y0 = self._a_lienzo(p["x0"], p["y0"])
            img = self._imagen(p["ruta"], (p["x1"] - p["x0"]) * self.zoom, (p["y1"] - p["y0"]) * self.zoom)
            if img:
                c.create_image(x0, y0, anchor="nw", image=img, tags=tags)
        elif t == "marca":
            x0, y0 = self._a_lienzo(p["x0"], p["y0"])
            x1, y1 = self._a_lienzo(p["x1"], p["y1"])
            c.create_rectangle(x0, y0, x1, y1, outline="#94a3b8", dash=(3, 3), tags=tags)
            c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=p.get("texto", ""), fill="#94a3b8",
                          font=(FUENTE, 9), tags=tags)

    def _marcar_seleccion(self):
        c = self.canvas
        c.delete("sel")
        e = self.diseno.buscar(self.seleccion) if (self.diseno and self.seleccion) else None
        if not e:
            return
        x0, y0 = self._a_lienzo(e.x, e.y)
        x1, y1 = self._a_lienzo(e.x + e.w, e.y + e.h)
        c.create_rectangle(x0 - 1, y0 - 1, x1 + 1, y1 + 1, outline=SELECCION, width=2, tags=("sel",))
        etiqueta = f"{e.nombre}   {e.x:.0f}, {e.y:.0f}"
        c.create_rectangle(x0 - 1, y0 - 20, x0 + 8 + len(etiqueta) * 6.5, y0 - 2, fill=SELECCION, outline="",
                           tags=("sel",))
        c.create_text(x0 + 4, y0 - 11, anchor="w", text=etiqueta, fill="white", font=(FUENTE, 9, "bold"),
                      tags=("sel",))

    # ================================================================ listas
    def _pintar_piezas(self):
        nombres = [e.nombre for e in self.diseno.elementos] if self.diseno else []
        if nombres != self._piezas_pintadas:
            for w in self.lista_piezas.winfo_children():
                w.destroy()
            self._botones_piezas = {}
            for e in reversed(self.diseno.elementos if self.diseno else []):   # la de adelante, arriba
                icono = ICONOS_TIPO.get(e.tipo, "▢")
                texto = f"{icono}  {e.nombre}" + ("   " + t("(oculta)") if e.oculto else "")
                b = ctk.CTkButton(self.lista_piezas, text=texto, anchor="w", height=26, font=(FUENTE, 12),
                                  fg_color="transparent", text_color=("gray10", "gray90") if not e.oculto else GRIS,
                                  hover_color=("gray80", "gray30"), command=lambda n=e.nombre: self.elegir(n))
                b.pack(fill="x", pady=0)
                self._botones_piezas[e.nombre] = b
            self._piezas_pintadas = nombres
        for nombre, b in self._botones_piezas.items():
            b.configure(fg_color=SELECCION if nombre == self.seleccion else "transparent")

    def elegir(self, nombre: str | None):
        if self.doc is not None and nombre:
            nombre = medidores.base_de(self.doc, nombre) or nombre
        self.seleccion = nombre
        self._marcar_seleccion()
        self._pintar_piezas()
        self._pintar_propiedades()
        self.canvas.focus_set()

    # ================================================================ propiedades
    # El panel se construye una vez por pieza (o cuando cambia qué controles necesita). Cada control
    # lee su valor con una función, y tras cada cambio solo se vuelven a leer los valores: rehacer los
    # controles de CustomTkinter tarda más de un segundo y hace parpadear la ventana.
    def _vivo(self, refrescar):
        self._vivos.append(refrescar)

    def _seccion(self, padre, titulo):
        ctk.CTkLabel(padre, text=titulo, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", pady=(14, 2))

    def _nota(self, padre, texto):
        etiqueta = ctk.CTkLabel(padre, text=texto() if callable(texto) else texto, text_color=GRIS,
                                font=(FUENTE, 11), anchor="w", justify="left", wraplength=230)
        etiqueta.pack(fill="x")
        if callable(texto):
            self._vivo(lambda: etiqueta.cget("text") != texto() and etiqueta.configure(text=texto()))
        return etiqueta

    def _entrada(self, padre, valor, poner, width=None, vacio_quita: str | None = None, estado=None):
        """valor(): texto actual. poner(texto): aplica el cambio. estado(): «normal» o «disabled»."""
        entrada = ctk.CTkEntry(padre, width=width) if width else ctk.CTkEntry(padre)
        entrada.insert(0, valor())

        def aplicar(_e=None):
            try:
                nuevo = entrada.get().strip()
                if nuevo == valor():
                    return
            except (tk.TclError, KeyError, AttributeError):    # el panel ya cambió
                return
            if not nuevo and vacio_quita:
                self._cambio(lambda: self.doc.quitar(self.seleccion, vacio_quita))
            else:
                self._cambio(lambda: poner(nuevo))
        entrada.bind("<Return>", aplicar)
        entrada.bind("<FocusOut>", aplicar)

        def refrescar():
            if estado:
                quiero = estado()
                if entrada.cget("state") != quiero:
                    entrada.configure(state="normal")
                    entrada.delete(0, "end")
                    entrada.insert(0, valor())
                    entrada.configure(state=quiero)
            if self.focus_get() is entrada._entry:
                return
            v = valor()
            if entrada.get() != v:
                previo = entrada.cget("state")
                entrada.configure(state="normal")
                entrada.delete(0, "end")
                entrada.insert(0, v)
                entrada.configure(state=previo)
        if estado and estado() == "disabled":
            entrada.configure(state="disabled")
        self._vivo(refrescar)
        return entrada

    def _campo(self, padre, titulo, nombre, clave, ayuda="", width=None):
        if titulo:
            ctk.CTkLabel(padre, text=titulo, font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(6, 1))
        self._entrada(padre, lambda: self.doc.opciones(nombre).get(clave.lower(), ""),
                      lambda v: self.doc.poner(nombre, clave, v), width,
                      vacio_quita=clave).pack(fill="x" if not width else None, anchor="w")
        if ayuda:
            self._nota(padre, ayuda)

    def _opcion(self, nombre, clave, defecto=""):
        return lambda: self.doc.opciones(nombre).get(clave.lower(), defecto)

    def _fila_numeros(self, padre, campos):
        """campos: [(etiqueta, valor(), poner(texto)[, estado()])] en una sola fila."""
        fila = ctk.CTkFrame(padre, fg_color="transparent")
        fila.pack(fill="x", pady=(2, 0))
        for campo in campos:
            etiqueta, valor, poner = campo[:3]
            ctk.CTkLabel(fila, text=etiqueta, font=(FUENTE, 12)).pack(side="left", padx=(0, 4))
            self._entrada(fila, valor, poner, width=56, estado=campo[3] if len(campo) > 3 else None).pack(
                side="left", padx=(0, 10))
        return fila

    def _poner_o_quitar(self, nombre, clave):
        return lambda v: self.doc.poner(nombre, clave, v) if v else self.doc.quitar(nombre, clave)

    def _numero(self, texto: str, minimo: float = 0) -> float | None:
        try:
            return max(minimo, float(texto.replace(",", ".")))
        except ValueError:
            self.app.avisar(t("«{texto}» no es un número.", texto=texto))
            return None

    def _fijar(self, nombre, clave, valor, defecto):
        """Escribe Clave=valor; si es el valor por defecto y no lo pide un estilo, quita la línea."""
        doc = self.doc
        if valor.lower() == defecto.lower():
            origen = doc.origen(nombre, clave)
            if origen and origen.lower() != nombre.lower():
                doc.poner(nombre, clave, valor)
            else:
                doc.quitar(nombre, clave)
        else:
            doc.poner(nombre, clave, valor)

    def _interruptor(self, padre, texto, encendido, al_cambiar, width=44, font=None):
        """encendido(): estado actual. al_cambiar(nuevo) se llama con el estado contrario."""
        b = ctk.CTkButton(padre, text=texto, width=width, height=28, border_width=1,
                          font=font or (FUENTE, 13), command=lambda: al_cambiar(not encendido()))
        b.pack(side="left", padx=(0, 4))
        ultimo = {"v": None}

        def refrescar():
            v = encendido()
            if v != ultimo["v"]:
                ultimo["v"] = v
                b.configure(fg_color=SELECCION if v else "transparent",
                            text_color="white" if v else ("gray10", "gray90"))
        refrescar()
        self._vivo(refrescar)
        return b

    def _menu_vivo(self, padre, valores, valor, al_elegir, **kw):
        """valores y valor() van en español (son las claves); el menú los muestra con tv() y
        al_elegir recibe la clave en español."""
        valores = list(valores)
        menu = ctk.CTkOptionMenu(padre, values=[tv(v) for v in valores], dynamic_resizing=False,
                                 command=lambda mostrado: al_elegir(desde_mostrado(mostrado, valores)), **kw)
        menu.set(tv(valor()))
        self._vivo(lambda: menu.get() != tv(valor()) and menu.set(tv(valor())))
        return menu

    def _firma(self):
        """Qué controles necesita el panel. Si no cambia, el panel se queda y solo se refrescan los valores."""
        if not self.doc:
            return None
        e = self.diseno.buscar(self.seleccion) if (self.diseno and self.seleccion) else None
        if e is None:
            return ("widget", str(self.ruta), self.config)
        doc, n = self.doc, e.nombre
        if medidores.base_de(doc, n):
            return ("medidor", n, str(self.ruta))
        o = doc.opciones(n)
        linea = para = relleno = None
        if e.tipo == "shape":                 # la galería muestra u oculta sus partes sin rehacer el panel
            simple = doc.forma_simple(n)
            linea = bool(simple and simple["forma"] == "line")
            para = doc.contorno_para(n) is not None
            relleno = doc.modificador(n, "Fill Color") is None
        icono = piezas.es_icono(doc, n) is not None if e.tipo == "string" else None
        return (n, str(self.ruta), e.tipo, icono, bool(o.get("leftmouseupaction")),
                linea, para, relleno)

    def _pintar_propiedades(self, forzar: bool = False):
        firma = self._firma()
        if not forzar and self._panel is not None and firma == self._firma_panel:
            self._refrescar_vivos()
            return
        lienzo = self.props._parent_canvas
        misma_pieza = bool(firma and self._firma_panel and firma[0] == self._firma_panel[0])
        arriba = lienzo.yview()[0] if misma_pieza else 0.0
        nuevo = ctk.CTkFrame(self.props, fg_color="transparent")
        self._vivos = []
        self._construir_propiedades(nuevo)
        viejo, self._panel, self._firma_panel = self._panel, nuevo, firma
        nuevo.pack(fill="x")               # el nuevo aparece en el mismo instante en que se va el viejo
        if viejo is not None:
            viejo.destroy()
        if arriba:
            self.after_idle(lambda: lienzo.yview_moveto(arriba))

    def _refrescar_vivos(self):
        for refrescar in list(self._vivos):
            try:
                refrescar()
            except (tk.TclError, KeyError, AttributeError, ValueError, TypeError, IndexError):
                pass

    def _construir_propiedades(self, p):
        e = self.diseno.buscar(self.seleccion) if (self.diseno and self.seleccion) else None
        if e is None:
            self._panel_widget(p)
            return
        doc, n = self.doc, e.nombre
        o = doc.opciones(n)
        elemento = lambda: self.diseno.buscar(n)       # noqa: E731
        ctk.CTkLabel(p, text=n, font=(FUENTE, 15, "bold"), anchor="w").pack(fill="x", pady=(8, 0))
        icono = piezas.es_icono(doc, n) if e.tipo == "string" else None
        es_medidor = medidores.base_de(doc, n) is not None
        tipo = t("Medidor circular") if es_medidor else t("Ícono") if icono is not None else \
            tv(NOMBRES_TIPO.get(e.tipo, e.tipo)) if e.tipo else t("sin tipo")
        self._nota(p, lambda: tipo + ("   ·   " + t("oculta") if elemento().oculto else ""))

        # --- posición
        self._seccion(p, t("Posición"))
        self._fila_numeros(p, [("X", self._opcion(n, "x"), self._poner_o_quitar(n, "X")),
                               ("Y", self._opcion(n, "y"), self._poner_o_quitar(n, "Y"))])

        def nota():
            el = elemento()
            texto = t("= {x}, {y} px en el widget · {ancho} × {alto} px.", x=f"{el.x:.0f}", y=f"{el.y:.0f}",
                      ancho=f"{el.w:.0f}", alto=f"{el.h:.0f}")
            origen_x = doc.origen(n, "x")
            if origen_x and origen_x.lower() != n.lower():
                texto += " " + t("Viene del estilo «{estilo}»: al moverla se escribe en esta pieza.", estilo=origen_x)
            return texto + "  " + t("«R» = desde el borde de la pieza anterior.")
        self._nota(p, nota)

        if es_medidor:
            self._props_medidor(p, n)
        elif e.tipo == "string" and icono is not None:
            self._props_icono(p, n)
        elif e.tipo == "string":
            self._props_texto(p, n, o)
        elif e.tipo == "shape":
            self._props_forma(p, n)
        elif e.tipo == "image":
            self._props_imagen(p, n)
        elif e.tipo == "bar":
            self._props_barra(p, n)

        self._props_clic(p, n, o)

        # --- orden y acciones
        self._seccion(p, t("Orden  (qué queda adelante)"))
        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x")

        def posicion():
            capas = [c.lower() for c in doc.capas()]
            return (capas.index(n.lower()) if n.lower() in capas else 0), len(capas)

        botones = ((t("⤒ Frente"), lambda i, total: total - 1, True), ("↑", lambda i, total: i + 1, None),
                   ("↓", lambda i, total: i - 1, None), (t("⤓ Fondo"), lambda i, total: 0, False))
        if es_medidor:          # sus partes van juntas: solo al frente o al fondo
            botones = (botones[0], botones[3])
        for texto, destino, al_frente in botones:
            def mover(destino=destino, al_frente=al_frente):
                i, total = posicion()
                d = destino(i, total)
                if es_medidor:
                    self._cambio(lambda: medidores.capa(doc, n, al_frente, self.diseno))
                elif 0 <= d < total and d != i:
                    self._cambio(lambda: doc.cambiar_capa(n, d, self.diseno))
            b = ctk.CTkButton(fila, text=texto, width=62 if len(texto) > 1 else 36, height=28, fg_color="transparent",
                              border_width=1, command=mover)
            b.pack(side="left", padx=(0, 4))

            def estado(b=b, destino=destino):
                i, total = posicion()
                d = destino(i, total)
                quiero = "normal" if es_medidor or (0 <= d < total and d != i) else "disabled"
                if b.cget("state") != quiero:
                    b.configure(state=quiero)
            estado()
            self._vivo(estado)
        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x", pady=(8, 0))
        ctk.CTkButton(fila, text=t("Duplicar  (Ctrl+D)"), width=130, height=28, fg_color="transparent", border_width=1,
                      command=self.duplicar).pack(side="left", padx=(0, 4))
        ocultar = ctk.CTkButton(fila, text="", width=90, height=28, fg_color="transparent", border_width=1,
                                command=lambda: self._cambio(
                                    lambda: medidores.ocultar(doc, n, not elemento().oculto) if es_medidor
                                    else doc.ocultar(n, not elemento().oculto)))
        ocultar.pack(side="left")

        def texto_ocultar():
            texto = t("Mostrar") if elemento().oculto else t("Ocultar")
            if ocultar.cget("text") != texto:
                ocultar.configure(text=texto)
        texto_ocultar()
        self._vivo(texto_ocultar)
        ctk.CTkButton(p, text=t("Ver en el código"), fg_color="transparent", border_width=1,
                      command=lambda: self._ver_codigo(elemento())).pack(fill="x", pady=(14, 4))
        ctk.CTkButton(p, text=t("Eliminar pieza"), fg_color="transparent", border_width=1, text_color="#f87171",
                      command=self.eliminar).pack(fill="x")

    # --------------------------------------------------------------- por tipo
    def _props_icono(self, p, n):
        doc = self.doc
        self._seccion(p, t("Ícono"))
        familia = lambda: doc.expandir(doc.opciones(n).get("fontface", "Arial"), n).strip()   # noqa: E731
        codigo = lambda: piezas.es_icono(doc, n) or 0x20                                     # noqa: E731
        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x")
        vista = ctk.CTkLabel(fila, text=chr(codigo()), font=(familia(), 30), width=50)
        vista.pack(side="left")
        self._vivo(lambda: vista.cget("text") != chr(codigo()) and vista.configure(text=chr(codigo()),
                                                                                   font=(familia(), 30)))
        ctk.CTkButton(fila, text=t("Cambiar ícono…"), command=lambda: SelectorIcono(
            self, lambda c, f: self._cambio(lambda: (self._fuente_al_tema(f), piezas.cambiar_icono(doc, n, c, f))),
            familia(), codigo())).pack(side="left", fill="x", expand=True, padx=(8, 0))
        self._fila_numeros(p, [(t("Tamaño"), self._opcion(n, "fontsize", "10"),
                                lambda v: doc.poner(n, "FontSize", v))])
        self._selector_color(p, t("Color"), self._opcion(n, "fontcolor", "0,0,0,255"),
                             lambda v: doc.poner(n, "FontColor", v))

    def _props_texto(self, p, n, o):
        doc = self.doc
        self._props_que_muestra(p, n)

        self._seccion(p, t("Letra"))
        cara = lambda: doc.expandir(doc.opciones(n).get("fontface", "Arial"), n)   # noqa: E731
        boton = ctk.CTkButton(p, text=f"{cara()}  ✎", anchor="w", fg_color="transparent", border_width=1,
                              font=(cara(), 13),
                              command=lambda: self._elegir_letra(n, doc.opciones(n).get("fontface", "Arial")))
        boton.pack(fill="x")
        self._vivo(lambda: boton.cget("text") != f"{cara()}  ✎" and boton.configure(text=f"{cara()}  ✎",
                                                                                     font=(cara(), 13)))
        estilo = lambda: doc.expandir(doc.opciones(n).get("stringstyle", ""), n).lower()     # noqa: E731
        negrita = lambda: doc.numero(doc.opciones(n).get("fontweight"), n, {}, 400) >= 600 or "bold" in estilo()  # noqa
        cursiva = lambda: "italic" in estilo()                                                # noqa: E731
        mayus = lambda: doc.expandir(doc.opciones(n).get("stringcase", ""), n).strip().lower() == "upper"  # noqa
        sombra = lambda: doc.expandir(doc.opciones(n).get("stringeffect", ""), n).strip().lower() == "shadow"  # noqa
        fila = self._fila_numeros(p, [(t("Tamaño"), self._opcion(n, "fontsize", "10"),
                                       lambda v: doc.poner(n, "FontSize", v))])
        fila.pack_configure(pady=(6, 0))
        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x", pady=(6, 0))

        def letra(neg, cur):
            self._cambio(lambda: (self._fijar(n, "FontWeight", "700" if neg else "400", "400"),
                                  self._fijar(n, "StringStyle", "Italic" if cur else "Normal", "Normal")))
        self._interruptor(fila, t("N"), negrita, lambda v: letra(v, cursiva()), font=(FUENTE, 13, "bold"))
        self._interruptor(fila, t("K"), cursiva, lambda v: letra(negrita(), v), font=(FUENTE, 13, "italic"))
        self._interruptor(fila, "AA", mayus, lambda v: self._cambio(
            lambda: self._fijar(n, "StringCase", "Upper" if v else "None", "None")))

        def poner_sombra(v):
            def hacer():
                self._fijar(n, "StringEffect", "Shadow" if v else "None", "None")
                if v and not doc.opciones(n).get("fonteffectcolor"):
                    doc.poner(n, "FontEffectColor", "0,0,0,90")
            self._cambio(hacer)
        self._interruptor(fila, t("Sombra"), sombra, poner_sombra, width=70)
        self._nota(p, t("N = negrita · K = cursiva · AA = mayúsculas"))

        def alineacion():
            alin = doc.expandir(doc.opciones(n).get("stringalign", "Left"), n).strip().lower()
            return "Derecha" if alin.startswith("right") else "Centro" if alin.startswith("center") else "Izquierda"
        ctk.CTkLabel(p, text=t("Alineación"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(8, 1))
        seg = ctk.CTkSegmentedButton(p, values=[tv(a) for a in ALINEACIONES], command=lambda v: self._cambio(
            lambda: doc.cambiar_alineacion(n, ALINEACIONES[desde_mostrado(v, ALINEACIONES)], self.diseno)))
        seg.set(tv(alineacion()))
        seg.pack(fill="x")
        self._vivo(lambda: seg.get() != tv(alineacion()) and seg.set(tv(alineacion())))
        self._selector_color(p, t("Color del texto"), self._opcion(n, "fontcolor", "0,0,0,255"),
                             lambda v: doc.poner(n, "FontColor", v))

    # ----------------------------------------------------------- qué muestra (texto o barra)
    def _props_que_muestra(self, p, n, barra=False):
        """Elegir el dato de un texto o una barra desde un menú, sin escribir %1 ni medidas."""
        doc = self.doc
        fijo = t("Nada") if barra else t("Texto fijo (lo que escribas)")
        self._seccion(p, t("Qué muestra"))
        medida = lambda: piezas.medida_de(doc, n)        # noqa: E731

        def actual():
            m = medida()
            if m is None:
                return fijo
            dato = piezas.dato_de(doc, n, barra)
            return tv(dato.nombre) if dato else t("«{medida}» del widget", medida=m)

        def elegir(hacer, aviso):
            self._cambio(hacer)
            self.app.avisar(aviso)

        def abrir():
            menu = self._menu()
            if not barra:
                menu.add_command(label=fijo, command=lambda: elegir(
                    lambda: piezas.mostrar_texto_fijo(doc, n), t("Ahora es un texto fijo: escríbelo abajo.")))
            grupo = None
            for dato in (piezas.DATOS_CON_BARRA if barra else piezas.DATOS):
                if dato.grupo != grupo:
                    grupo = dato.grupo
                    menu.add_separator()
                    menu.add_command(label=tv(grupo).upper(), state="disabled")
                menu.add_command(label="    " + tv(dato.nombre), command=lambda d=dato: elegir(
                    lambda: piezas.mostrar_dato(doc, n, d, barra),
                    t("Muestra: {dato}.", dato=tv(d.nombre).split("  (")[0])))
            propias = [m for m in piezas.medidas(doc) if not barra or piezas.es_numerica(doc, m)]
            if propias:
                menu.add_separator()
                menu.add_command(label=t("LO QUE YA CALCULA ESTE WIDGET"), state="disabled")
                for m in propias:
                    menu.add_command(label=f"    {m}  —  {piezas.describir_medida(doc, m)[:45]}",
                                     command=lambda m=m: elegir(lambda: piezas.mostrar_medida(doc, n, m, barra),
                                                                t("Muestra «{medida}».", medida=m)))
            menu.tk_popup(boton.winfo_rootx(), boton.winfo_rooty() + boton.winfo_height())

        boton = ctk.CTkButton(p, text=actual() + "  ▾", anchor="w", command=abrir, font=(FUENTE, 12))
        boton.pack(fill="x")
        self._vivo(lambda: boton.cget("text") != actual() + "  ▾" and boton.configure(text=actual() + "  ▾"))

        def descripcion():
            m = medida()
            if m is None:
                return t("Elige arriba la hora, el procesador, la red… y el valor se pone solo.")
            if piezas.dato_de(doc, n, barra):
                return t("Lo calcula la medida «{medida}».", medida=m)
            return t("{descripcion}   (medida «{medida}»)", descripcion=piezas.describir_medida(doc, m), medida=m)
        self._nota(p, descripcion)
        if barra:
            return

        def texto():
            return doc.opciones(n).get("text", "%1" if medida() else "")
        partes = lambda: piezas.partes(texto()) if medida() else None      # noqa: E731

        # el valor con algo antes y después: «↓ » 120.6 k «B/s»
        g_partes = ctk.CTkFrame(p, fg_color="transparent")
        fila = ctk.CTkFrame(g_partes, fg_color="transparent")
        fila.pack(fill="x", pady=(6, 0))
        for i, titulo in enumerate((t("Antes del valor"), t("Después"))):
            col = ctk.CTkFrame(fila, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True, padx=(0, 6 if i == 0 else 0))
            ctk.CTkLabel(col, text=titulo, font=(FUENTE, 12), anchor="w").pack(fill="x")
            self._entrada(col, lambda i=i: (partes() or ("", ""))[i].strip(),
                          lambda v, i=i: piezas.poner_partes(doc, n, **{("antes", "despues")[i]: v})
                          ).pack(fill="x")
        self._nota(g_partes, t("Por ejemplo «CPU» antes y «%» después.  #CRLF# = salto de línea"))

        # texto libre: fijo, o con varios valores (%1, %2…)
        g_libre = ctk.CTkFrame(p, fg_color="transparent")
        ctk.CTkLabel(g_libre, text=t("Texto"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(6, 1))
        self._entrada(g_libre, texto, lambda v: doc.poner(n, "Text", v), vacio_quita="Text").pack(fill="x")

        def ayuda_libre():
            nombres = [doc.expandir(doc.opciones(n).get(f"measurename{i if i > 1 else ''}", ""), n)
                       for i in range(1, 10)]
            usados = [t("%{numero} = «{medida}»", numero=i, medida=m) for i, m in enumerate(nombres, start=1) if m]
            return "  ·  ".join(usados + [t("#CRLF# = salto de línea")])
        self._nota(g_libre, ayuda_libre)

        # números: decimales y unidades
        g_numero = ctk.CTkFrame(p, fg_color="transparent")
        fila = ctk.CTkFrame(g_numero, fg_color="transparent")
        fila.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(fila, text=t("Decimales"), font=(FUENTE, 12)).pack(side="left", padx=(0, 4))

        def decimales(v):
            if self._numero(v) is not None:
                doc.poner(n, "NumOfDecimals", str(int(self._numero(v))))
        self._entrada(fila, self._opcion(n, "numofdecimals", ""), decimales, width=40,
                      vacio_quita="NumOfDecimals").pack(side="left", padx=(0, 8))
        self._menu_vivo(fila, list(piezas.UNIDADES), lambda: piezas.unidad(doc, n),
                        lambda v: self._cambio(lambda: piezas.poner_unidad(doc, n, v)),
                        width=150).pack(side="left", fill="x", expand=True)

        def vista():
            el = self.diseno.buscar(n) if self.diseno else None
            visto = el.dibujo[0].get("texto", "") if el is not None and el.dibujo else ""
            return t("Se verá así:  {texto}", texto=visto.replace(chr(10), " ⏎ "))
        g_vista = ctk.CTkFrame(p, fg_color="transparent")
        self._nota(g_vista, vista).pack_configure(pady=(6, 0))
        self._nota(g_vista, t("En el lienzo los datos llevan un valor de ejemplo; en el escritorio, el real."))

        self._grupos(p, [(g_partes, lambda: partes() is not None),
                         (g_libre, lambda: partes() is None),
                         (g_numero, lambda: bool(medida()) and piezas.es_numerica(doc, medida())),
                         (g_vista, lambda: bool(medida()))])

    # ----------------------------------------------------------- medidor circular
    def _props_medidor(self, p, base):
        doc = self.doc
        m = lambda: medidores.medidor(doc, base)       # noqa: E731
        self._seccion(p, t("Qué muestra"))

        def actual():
            medida = medidores.medida(doc, base)
            if not medida:
                return t("Nada")
            dato = piezas.dato_de(doc, base + "Valor", barra=True)
            return tv(dato.nombre).split("  (")[0] if dato else t("«{medida}» del widget", medida=medida)

        def menu_datos(boton, al_elegir_dato, al_elegir_medida, con_nada=False):
            menu = self._menu()
            if con_nada:
                menu.add_command(label=t("Sin aguja"), command=lambda: al_elegir_dato(None))
                menu.add_separator()
            for dato in piezas.DATOS_CON_BARRA:
                menu.add_command(label=tv(dato.nombre).split("  (")[0], command=lambda d=dato: al_elegir_dato(d))
            propias = [x for x in piezas.medidas(doc) if piezas.es_numerica(doc, x)]
            if propias and al_elegir_medida:
                menu.add_separator()
                menu.add_command(label=t("LO QUE YA CALCULA ESTE WIDGET"), state="disabled")
                for x in propias:
                    menu.add_command(label=f"    {x}  —  {piezas.describir_medida(doc, x)[:45]}",
                                     command=lambda x=x: al_elegir_medida(x))
            menu.tk_popup(boton.winfo_rootx(), boton.winfo_rooty() + boton.winfo_height())

        boton = ctk.CTkButton(p, text=actual() + "  ▾", anchor="w", font=(FUENTE, 12))
        boton.configure(command=lambda: menu_datos(
            boton, lambda d: self._cambio(lambda: medidores.poner_dato(doc, base, d)),
            lambda x: self._cambio(lambda: medidores.poner_medida(doc, base, x))))
        boton.pack(fill="x")
        self._vivo(lambda: boton.cget("text") != actual() + "  ▾" and boton.configure(text=actual() + "  ▾"))
        self._nota(p, lambda: (t("Lo calcula la medida «{medida}». El anillo se llena de 0 a 100 %.",
                                 medida=medidores.medida(doc, base))
                               if medidores.medida(doc, base) else t("Elige qué dato llena el anillo.")))

        def con(cambio, *, numero=True, minimo=0.0):
            """poner(texto): cambia el medidor y vuelve a calcular todas sus partes."""
            def poner(v):
                actual_m = m()
                if numero:
                    valor = self._numero(v, minimo)
                    if valor is None:
                        return
                    cambio(actual_m, valor)
                else:
                    cambio(actual_m, v)
                medidores.escribir(doc, base, actual_m)
            return poner

        self._seccion(p, t("Tamaño"))
        self._fila_numeros(p, [(t("Radio"), lambda: f"{m().radio:g}",
                                con(lambda x, v: setattr(x, "radio", v), minimo=8)),
                               (t("Grosor"), lambda: f"{m().grosor:g}",
                                con(lambda x, v: setattr(x, "grosor", v), minimo=1))])

        self._seccion(p, t("Forma del arco"))

        def arco_actual():
            x = m()
            return next((k for k, (a, r) in medidores.ARCOS.items() if (a, r) == (x.inicio, x.recorrido)), "A medida")

        def elegir_arco(valor):
            if valor in medidores.ARCOS:
                a, r = medidores.ARCOS[valor]
                self._cambio(con(lambda x, _v: (setattr(x, "inicio", a), setattr(x, "recorrido", r)), numero=False))
        self._menu_vivo(p, list(medidores.ARCOS), arco_actual, elegir_arco).pack(fill="x")
        self._fila_numeros(p, [(t("Empieza"), lambda: f"{m().inicio:g}",
                                con(lambda x, v: setattr(x, "inicio", v % 360), minimo=-720)),
                               (t("Recorre"), lambda: f"{m().recorrido:g}",
                                con(lambda x, v: setattr(x, "recorrido", max(-360, min(360, v)) or 270),
                                    minimo=-360))])
        self._nota(p, t("En grados: 0 = derecha, 90 = abajo; avanza como las agujas del reloj."))

        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x", pady=(8, 0))
        self._interruptor(fila, t("Brillo"), lambda: m().brillo, lambda v: self._cambio(
            con(lambda x, _v: setattr(x, "brillo", v), numero=False)), width=70)
        self._interruptor(fila, t("Número al centro"), lambda: m().centro, lambda v: self._cambio(
            con(lambda x, _v: setattr(x, "centro", v), numero=False)), width=130)
        self._fila_numeros(p, [(t("Marcas alrededor"), lambda: str(m().marcas),
                                con(lambda x, v: setattr(x, "marcas", int(min(120, v)))))])
        self._nota(p, t("0 = sin marcas"))

        ctk.CTkLabel(p, text=t("Etiqueta bajo el número"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(8, 1))
        self._entrada(p, lambda: medidores.etiqueta(doc, base),
                      lambda v: medidores.poner_etiqueta(doc, base, v)).pack(fill="x")
        self._nota(p, t("Por ejemplo «CPU». Vacío = sin etiqueta."))

        ctk.CTkLabel(p, text=t("Aguja con otro dato"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(8, 1))

        def aguja():
            medida = medidores.medida(doc, base, "Aguja")
            if not medida:
                return t("Sin aguja")
            dato = piezas.dato_de(doc, base + "Aguja", barra=True)
            return tv(dato.nombre).split("  (")[0] if dato else t("«{medida}»", medida=medida)
        boton_aguja = ctk.CTkButton(p, text=aguja() + "  ▾", anchor="w", font=(FUENTE, 12), fg_color="transparent",
                                    border_width=1)
        boton_aguja.configure(command=lambda: menu_datos(
            boton_aguja, lambda d: self._cambio(lambda: medidores.poner_aguja(doc, base, d)), None, con_nada=True))
        boton_aguja.pack(fill="x")
        self._vivo(lambda: boton_aguja.cget("text") != aguja() + "  ▾" and
                   boton_aguja.configure(text=aguja() + "  ▾"))
        self._nota(p, t("Una rayita blanca que marca un segundo valor sobre el anillo."))

        self._seccion(p, t("Colores"))
        self._selector_color(p, t("Anillo"), lambda: medidores.color_valor(doc, base),
                             lambda v: medidores.poner_color_valor(doc, base, v))
        self._selector_color(p, t("Pista (la parte vacía y las marcas)"), lambda: medidores.color_pista(doc, base),
                             lambda v: medidores.escribir(doc, base, m(), pista=v))
        g_numero = ctk.CTkFrame(p, fg_color="transparent")
        self._selector_color(g_numero, t("Número"), lambda: doc.opciones(base + "Texto").get("fontcolor", "255,255,255"),
                             lambda v: doc.poner(base + "Texto", "FontColor", v))
        self._grupos(p, [(g_numero, lambda: doc.seccion(base + "Texto") is not None)])

    def _props_forma(self, p, n):
        doc = self.doc
        simple = doc.forma_simple(n)
        if simple and simple["forma"] == "line":
            self._seccion(p, t("Línea"))
            self._fila_numeros(p, [(t("Largo"), lambda: f"{(doc.forma_simple(n) or {}).get('w', 0):g}",
                                    lambda v: self._numero(v) is not None and doc.cambiar_forma(n, w=self._numero(v)))])
            self._fila_numeros(p, [(t("Grosor"), lambda: doc.modificador(n, "StrokeWidth") or "1",
                                    lambda v: doc.poner_modificador(n, "StrokeWidth", v))])
            self._selector_color(p, t("Color de la línea"), lambda: doc.modificador(n, "Stroke Color") or "0,0,0",
                                 lambda v: doc.poner_modificador(n, "Stroke Color", v))
            return
        if doc.contorno_para(n) is not None:
            self._props_contorno(p, n)
        elif doc.modificador(n, "Fill Color") is None:
            self._nota(p, t("Esta forma es compleja (Path, Arc…): sus colores se cambian en el código."))
            return
        self._seccion(p, t("Colores"))
        self._selector_color(p, t("Relleno"), lambda: doc.modificador(n, "Fill Color") or "255,255,255",
                             lambda v: doc.cambiar_color_forma(n, v) or doc.poner_modificador(n, "Fill Color", v))
        self._fila_numeros(p, [(t("Grosor del borde"), lambda: doc.modificador(n, "StrokeWidth") or "1",
                                lambda v: doc.poner_modificador(n, "StrokeWidth", v))])
        self._nota(p, t("0 = sin borde"))
        self._selector_color(p, t("Color del borde"), lambda: doc.modificador(n, "Stroke Color") or "0,0,0",
                             lambda v: doc.poner_modificador(n, "Stroke Color", v))

    def _grupos(self, p, grupos):
        """grupos: [(frame, visible())]. Se muestran u ocultan en su orden sin rehacer nada."""
        fin = ctk.CTkFrame(p, fg_color="transparent", height=2)
        fin.pack(fill="x")
        mostrado = {"v": None}

        def refrescar():
            visibles = tuple(bool(v()) for _g, v in grupos)
            if visibles == mostrado["v"]:
                return
            mostrado["v"] = visibles
            for g, _v in grupos:
                g.pack_forget()
            for (g, _v), ver in zip(grupos, visibles):
                if ver:
                    g.pack(fill="x", before=fin)
        refrescar()
        self._vivo(refrescar)

    def _props_contorno(self, p, n):
        doc = self.doc
        self._seccion(p, t("Forma"))
        self._nota(p, t("Elige un estilo; luego ajusta cada esquina y cada lado."))
        oscuro = ctk.get_appearance_mode() == "Dark"
        fondo, relleno, borde = ("#2b2b2b", "#3b82f6", "#93c5fd") if oscuro else ("#e5e7eb", "#60a5fa", "#1d4ed8")
        rejilla = ctk.CTkFrame(p, fg_color="transparent")
        rejilla.pack(fill="x", pady=(4, 0))
        for i, nombre in enumerate(contornos.GALERIA):
            celda = tk.Canvas(rejilla, width=54, height=40, bg=fondo, highlightthickness=1,
                              highlightbackground=fondo, cursor="hand2")
            celda.grid(row=i // 4, column=i % 4, padx=2, pady=2)
            celda.create_polygon(contornos.puntos(contornos.de_galeria(nombre, 42, 26, 6, 7), 4),
                                 fill=relleno, outline=borde)

            def elegir(_e=None, nombre=nombre):
                actual = doc.contorno_para(n)
                nueva = contornos.de_galeria(nombre, actual.w, actual.h, actual.x, actual.y)
                self._cambio(lambda: doc.poner_contorno(n, nueva))
                self.app.avisar(t("Forma: {nombre}.", nombre=tv(nombre)))
            celda.bind("<Button-1>", elegir)
            celda.bind("<Enter>", lambda _e, c=celda, nm=nombre: (c.configure(highlightbackground=SELECCION),
                                                                   self.app.avisar(tv(nm))))
            celda.bind("<Leave>", lambda _e, c=celda: c.configure(highlightbackground=fondo))

        forma = lambda: doc.contorno_para(n)                  # noqa: E731
        es_contorno = lambda: doc.contorno(n) is not None     # noqa: E731
        tipo = lambda: forma().tipo if es_contorno() else None   # noqa: E731

        def con(cambio):
            """poner(texto): aplica cambio(forma, texto) a la forma actual y la escribe."""
            def poner(valor=None):
                f = doc.contorno_para(n)
                if f is None:
                    return
                try:
                    cambio(f, valor)
                except ValueError:
                    return
                doc.poner_contorno(n, f)
            return poner

        def numero(texto, minimo=0.0):
            v = self._numero(texto, minimo)
            if v is None:
                raise ValueError(texto)
            return v

        def dato(atributo):
            return lambda: f"{getattr(forma(), atributo):g}"

        # tamaño (vale para todas)
        g_tam = ctk.CTkFrame(p, fg_color="transparent")
        self._seccion(g_tam, t("Tamaño"))
        self._fila_numeros(g_tam, [(t("Ancho"), dato("w"), con(lambda f, v: setattr(f, "w", numero(v, 4)))),
                                   (t("Alto"), dato("h"), con(lambda f, v: setattr(f, "h", numero(v, 4))))])
        # rectángulo / elipse de siempre: sus esquinas redondeadas
        g_simple = ctk.CTkFrame(p, fg_color="transparent")
        radio = lambda: f"{(doc.forma_simple(n) or {}).get('radio', 0):g}"      # noqa: E731
        self._fila_numeros(g_simple, [(t("Esquinas redondeadas"), radio,
                                       lambda v: self._numero(v) is not None and doc.cambiar_forma(
                                           n, radio=self._numero(v)))])
        self._nota(g_simple, t("Para cortar esquinas o hacer bordes de sierra, elige un estilo de «Forma» arriba."))
        # parámetro propio (hexágono, flecha, estrella…)
        g_punta = ctk.CTkFrame(p, fg_color="transparent")
        etiqueta_punta = ctk.CTkLabel(g_punta, text="", font=(FUENTE, 12), anchor="w")
        etiqueta_punta.pack(fill="x", pady=(6, 0))
        self._vivo(lambda: etiqueta_punta.configure(text=tv(contornos.PUNTA.get(tipo(), ""))))
        self._fila_numeros(g_punta, [("", dato("punta"), con(lambda f, v: setattr(f, "punta", numero(v))))])
        g_radio = ctk.CTkFrame(p, fg_color="transparent")
        self._fila_numeros(g_radio, [(t("Esquinas"), dato("radio"), con(lambda f, v: setattr(f, "radio", numero(v))))])
        # caja: cada esquina y cada lado
        g_caja = ctk.CTkFrame(p, fg_color="transparent")

        def filas(titulo, flechas, nombres, estilos, atributo, planos):
            self._seccion(g_caja, titulo)
            inverso = {v: k for k, v in estilos.items()}
            for i, (flecha, ayuda) in enumerate(zip(flechas, nombres)):
                fila = ctk.CTkFrame(g_caja, fg_color="transparent")
                fila.pack(fill="x", pady=1)
                ctk.CTkLabel(fila, text=flecha, width=22, font=(FUENTE, 14)).pack(side="left")
                item = lambda i=i: getattr(forma(), atributo)[i]      # noqa: E731

                def cambiar_estilo(valor, i=i):
                    def hacer(f, _v):
                        items = list(getattr(f, atributo))
                        nuevo, t = inverso[valor], items[i][1]
                        if t <= 0 and nuevo not in planos:
                            t = 12 if atributo == "esquinas" else 8
                        items[i] = (nuevo, t)
                        setattr(f, atributo, items)
                    self._cambio(con(hacer))
                self._menu_vivo(fila, list(estilos.values()), lambda item=item: estilos.get(item()[0], item()[0]),
                                cambiar_estilo, width=120).pack(side="left", padx=(0, 6))

                def cambiar_tam(f, v, i=i):
                    items = list(getattr(f, atributo))
                    items[i] = (items[i][0], numero(v))
                    setattr(f, atributo, items)
                self._entrada(fila, lambda item=item: f"{item()[1]:g}", con(cambiar_tam), width=50,
                              estado=lambda item=item: "disabled" if item()[0] in planos else "normal"
                              ).pack(side="left")
                ctk.CTkLabel(fila, text=ayuda, text_color=GRIS, font=(FUENTE, 10)).pack(side="left", padx=4)

            def igual_todas(f, _v):
                setattr(f, atributo, [getattr(f, atributo)[0]] * 4)
            ctk.CTkButton(g_caja, text=t("Igual que «{nombre}» en todas", nombre=nombres[0]), height=24, fg_color="transparent",
                          border_width=1, font=(FUENTE, 11), command=lambda: self._cambio(con(igual_todas))
                          ).pack(fill="x", pady=(2, 0))

        filas(t("Esquinas"), ["↖", "↗", "↘", "↙"],
              [t("arr. izq."), t("arr. der."), t("abajo der."), t("abajo izq.")],
              contornos.ESQUINAS, "esquinas", ("recta",))
        filas(t("Lados"), ["↑", "→", "↓", "←"], [t("arriba"), t("derecha"), t("abajo"), t("izquierda")],
              contornos.LADOS, "lados", ("liso",))
        self._nota(g_caja, t("El número es el tamaño del corte, la curva o el diente, en píxeles."))

        self._grupos(p, [(g_tam, lambda: True),
                         (g_simple, lambda: not es_contorno() and (doc.forma_simple(n) or {}).get("forma") == "rectangle"),
                         (g_punta, lambda: tipo() in contornos.PUNTA),
                         (g_radio, lambda: tipo() == "burbuja"),
                         (g_caja, lambda: tipo() == "caja")])

    def _props_imagen(self, p, n):
        doc = self.doc
        self._seccion(p, t("Imagen"))
        self._fila_numeros(p, [(t("Ancho"), self._opcion(n, "w"), self._poner_o_quitar(n, "W")),
                               (t("Alto"), self._opcion(n, "h"), self._poner_o_quitar(n, "H"))])
        self._nota(p, t("Deja el alto vacío para que no se deforme."))
        ctk.CTkButton(p, text=t("Cambiar imagen…"), fg_color="transparent", border_width=1,
                      command=lambda: self._elegir_imagen(n)).pack(fill="x", pady=(6, 0))

    def _props_barra(self, p, n):
        doc = self.doc
        self._props_que_muestra(p, n, barra=True)
        self._seccion(p, t("Barra"))
        self._fila_numeros(p, [(t("Ancho"), self._opcion(n, "w"), self._poner_o_quitar(n, "W")),
                               (t("Alto"), self._opcion(n, "h"), self._poner_o_quitar(n, "H"))])

        def direccion():
            v = doc.expandir(doc.opciones(n).get("barorientation", "Vertical"), n).strip().lower()
            return "Horizontal" if v == "horizontal" else "Vertical"
        seg = ctk.CTkSegmentedButton(p, values=["Horizontal", "Vertical"],
                                     command=lambda v: self._cambio(lambda: doc.poner(n, "BarOrientation", v)))
        seg.set(direccion())
        seg.pack(fill="x", pady=(8, 0))
        self._vivo(lambda: seg.get() != direccion() and seg.set(direccion()))
        self._selector_color(p, t("Color de la barra"), self._opcion(n, "barcolor", "0,255,0"),
                             lambda v: doc.poner(n, "BarColor", v))
        self._selector_color(p, t("Color del fondo"), self._opcion(n, "solidcolor", "0,0,0,0"),
                             lambda v: doc.poner(n, "SolidColor", v))

    def _props_clic(self, p, n, o):
        doc = self.doc
        self._seccion(p, t("Al hacer clic"))
        opciones = ["Nada", ACCION_PROGRAMA, ACCION_CARPETA, ACCION_WEB, *piezas.COMANDOS]
        actual = lambda: piezas.describir_accion(doc.opciones(n).get("leftmouseupaction"))   # noqa: E731
        menu = None

        def elegir(valor):
            ayuda = None
            if valor == "Nada":
                nueva = None
            elif valor == ACCION_PROGRAMA:
                ruta = filedialog.askopenfilename(parent=self, title=t("¿Qué programa o archivo abrir?"),
                                                  filetypes=[(t("Programas"), "*.exe *.lnk *.bat *.cmd"),
                                                             (t("Todos los archivos"), "*.*")])
                nueva, ayuda = (piezas.accion_abrir(str(Path(ruta))), Path(ruta).stem) if ruta else (None, None)
            elif valor == ACCION_CARPETA:
                ruta = filedialog.askdirectory(parent=self, title=t("¿Qué carpeta abrir?"))
                nueva, ayuda = (piezas.accion_abrir(str(Path(ruta))), Path(ruta).name) if ruta else (None, None)
            elif valor == ACCION_WEB:
                url = ctk.CTkInputDialog(title=t("Abrir una página web"),
                                         text=t("Dirección de la página (por ejemplo youtube.com):")).get_input()
                url = (url or "").strip()
                if url and "://" not in url:
                    url = "https://" + url
                nueva, ayuda = (piezas.accion_abrir(url), url.split("://", 1)[1].split("/")[0]) if url else (None, None)
            else:
                nueva, ayuda = piezas.COMANDOS[valor], tv(valor).replace("Abrir ", "").replace("Open ", "").capitalize()
            if valor != "Nada" and nueva is None:
                menu.set(tv(actual()))         # canceló
                return
            self._cambio(lambda: piezas.poner_accion(doc, n, nueva, ayuda))
            if nueva:
                self.app.avisar(t("✔ Acción lista. Guarda y haz clic en la pieza en el escritorio para probarla."))
        menu = self._menu_vivo(p, opciones, actual, elegir)
        menu.pack(fill="x")
        if o.get("leftmouseupaction"):
            self._campo(p, t("Texto al pasar el mouse"), n, "ToolTipText")

    # --------------------------------------------------------------- sin pieza: el widget entero
    def _panel_widget(self, p):
        if self.doc is None:
            ctk.CTkLabel(p, text=t("Ningún widget abierto"), font=(FUENTE, 14, "bold"), anchor="w").pack(
                fill="x", pady=8)
            self._nota(p, t("Elige uno a la izquierda o crea uno con «+ Widget nuevo desde cero»."))
            return
        ctk.CTkLabel(p, text=self.ruta.stem, font=(FUENTE, 15, "bold"), anchor="w").pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(p, text=t("Widget"), text_color=GRIS, anchor="w").pack(fill="x")
        self._nota(p, t("Haz clic en una pieza para cambiarla, o agrega piezas con los botones de arriba "
                        "(Texto, Dato, Barra, Ícono…)."))
        if self.diseno:
            self._nota(p, t("Tamaño actual: {ancho} × {alto} px.", ancho=f"{self.diseno.ancho:.0f}",
                            alto=f"{self.diseno.alto:.0f}"))
        if self.doc.seccion("Fondo") and "meter" in self.doc.seccion("Fondo").opciones:
            ctk.CTkButton(p, text=t("Cambiar el fondo…"), fg_color="transparent",
                          border_width=1, command=lambda: self.elegir("Fondo")).pack(fill="x", pady=(8, 0))

        self._seccion(p, t("En el escritorio"))
        if self.config is None:
            self._nota(p, t("Este widget está apagado."))
            ctk.CTkButton(p, text=t("Mostrarlo en el escritorio"), command=self.guardar).pack(fill="x", pady=(6, 0))
            return
        aj = ajustes_widget(self.config)
        rm, config = self.app.rm, self.config

        ctk.CTkLabel(p, text=t("Capa"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(6, 1))
        capa = ctk.CTkOptionMenu(p, values=[tv(k) for k in CAPAS], dynamic_resizing=False,
                                 command=lambda v: rm.bang("!ZPos", CAPAS[desde_mostrado(v, CAPAS)], config))
        valor = aj.get("alwaysontop", "0").strip()
        capa.set(tv(next((k for k, v in CAPAS.items() if v == valor), "Normal")))
        capa.pack(fill="x")

        ctk.CTkLabel(p, text=t("Opacidad"), font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(10, 1))
        fila = ctk.CTkFrame(p, fg_color="transparent")
        fila.pack(fill="x")
        try:
            alfa = max(0, min(255, int(aj.get("alphavalue", "255"))))
        except ValueError:
            alfa = 255
        porcentaje = ctk.CTkLabel(fila, text=f"{round(alfa / 2.55)} %", width=46)
        pendiente = {"id": None}

        def mover(v):
            porcentaje.configure(text=f"{round(v)} %")
            if pendiente["id"]:
                self.after_cancel(pendiente["id"])
            pendiente["id"] = self.after(120, lambda: opacidad(str(round(max(v, 5) * 2.55))))

        def opacidad(alfa):
            rm.bang("!SetTransparency", alfa, config)
            # !SetTransparency no se guarda: se anota también en Rainmeter.ini para que dure
            rm.bang("!WriteKeyValue", config, "AlphaValue", alfa, str(ruta_configuracion()))
        barra = ctk.CTkSlider(fila, from_=5, to=100, command=mover)
        barra.set(max(5, alfa / 2.55))
        barra.pack(side="left", fill="x", expand=True)
        porcentaje.pack(side="left")

        for texto, clave, bang, defecto in (
                (t("Se puede arrastrar con el mouse"), "draggable", "!Draggable", "1"),
                (t("Se pega a los bordes y a otros widgets"), "snapedges", "!SnapEdges", "1"),
                (t("No se puede salir de la pantalla"), "keeponscreen", "!KeepOnScreen", "1"),
                (t("Los clics lo atraviesan"), "clickthrough", "!ClickThrough", "0")):
            v = tk.BooleanVar(value=aj.get(clave, defecto).strip() == "1")
            ctk.CTkCheckBox(p, text=texto, variable=v, font=(FUENTE, 12),
                            command=lambda b=bang, v=v: rm.bang(b, "1" if v.get() else "0", config)
                            ).pack(fill="x", pady=(8, 0))
        self._nota(p, t("«Los clics lo atraviesan»: no se puede tocar ni arrastrar; útil para fondos. "
                        "Para quitarlo, vuelve aquí."))
        self._nota(p, t("Estos ajustes se aplican al momento y Rainmeter los recuerda."))

    # --------------------------------------------------------------- color
    def _selector_color(self, padre, titulo, valor, poner):
        """valor(): el color escrito (p. ej. «#ColorAcento#» o «255,0,0»)."""
        ctk.CTkLabel(padre, text=titulo, font=(FUENTE, 12), anchor="w").pack(fill="x", pady=(10, 1))
        fila = ctk.CTkFrame(padre, fg_color="transparent")
        fila.pack(fill="x")
        resuelto = lambda: leer_color(self.doc.expandir(valor())) or (255, 255, 255, 255)     # noqa: E731
        hexa = lambda: "#%02x%02x%02x" % resuelto()[:3]                                      # noqa: E731
        muestra = ctk.CTkFrame(fila, width=28, height=28, corner_radius=6, border_width=1, fg_color=hexa())
        muestra.pack(side="left", padx=(0, 8))
        del_tema = [f"#{self.doc.nombres_variables[k]}#" for k, v in sorted(self.doc.variables.items())
                    if leer_color(self.doc.expandir(v)) and "color" in k]
        nombres = {k.lower(): k for k in del_tema}
        mostrado = lambda: nombres.get(valor().strip().lower(), valor().strip())             # noqa: E731
        menu = None

        def elegir(elegido):
            if elegido == "Elegir otro…":
                actual = resuelto()
                h = colorchooser.askcolor(color=hexa(), parent=self, title=titulo)[1]
                if not h:
                    menu.set(tv(mostrado()))
                    return
                r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
                elegido = f"{r},{g},{b}" + (f",{actual[3]}" if actual[3] < 255 else "")
            self._cambio(lambda: poner(elegido))
        menu = self._menu_vivo(fila, del_tema + ["Elegir otro…"], mostrado, elegir)
        menu.pack(side="left", fill="x", expand=True)
        ultimo = {"c": hexa()}

        def refrescar():
            c = hexa()
            if c != ultimo["c"]:
                ultimo["c"] = c
                muestra.configure(fg_color=c)
        self._vivo(refrescar)

    # --------------------------------------------------------------- letras, íconos e imágenes
    def _elegir_letra(self, nombre, actual):
        from .app import SelectorFuente          # aquí para no importar en círculo
        if not hasattr(self, "_lista_fuentes"):
            self._lista_fuentes = sorted({f for f in tkfont.families(self) if not f.startswith("@")}, key=str.lower)
        del_tema = self.doc.expandir("#Fuente#")

        def elegida(familia):
            valor = "#Fuente#" if "fuente" in self.doc.variables and familia.lower() == del_tema.lower() else familia
            self._cambio(lambda: self.doc.poner(nombre, "FontFace", valor))
        SelectorFuente(self, self._lista_fuentes, self.doc.expandir(actual, nombre), elegida)

    def _fuente_al_tema(self, familia: str):
        """Las letras de íconos que no son de Windows se copian a @Resources\\Fonts (Rainmeter las carga de ahí)."""
        if es_de_windows(familia) or not self.carpeta_tema:
            return
        ruta = fuentes_de_iconos().get(familia)
        if ruta and ruta.is_file():
            destino = self.carpeta_tema / "@Resources" / "Fonts" / ruta.name
            if not destino.exists():
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ruta, destino)
                self.app.avisar(t("La letra «{familia}» se copió al tema (@Resources\\Fonts) para que viaje con él.",
                                  familia=familia))

    def _pedir_imagen(self) -> Path | None:
        ruta = filedialog.askopenfilename(parent=self, title=t("Elegir imagen"), filetypes=[
            (t("Imágenes"), " ".join("*" + e for e in piezas.IMAGENES)), (t("Todos los archivos"), "*.*")])
        return Path(ruta) if ruta else None

    def _elegir_imagen(self, nombre):
        ruta = self._pedir_imagen()
        if ruta:
            self._cambio(lambda: self.doc.poner(nombre, "ImageName", piezas.copiar_imagen(ruta, self.carpeta_tema)))

    def _ver_codigo(self, e: Elemento):
        ruta = self.ruta
        self.app.mostrar("editor", ruta=ruta)
        if self.app.pagina_actual == "editor":
            fila = self.doc.por_nombre[e.nombre.lower()].inicio if e.nombre.lower() in self.doc.por_nombre else 0
            editor = self.app.paginas["editor"].editor
            editor.ir_a_linea(fila + 1)
            editor.texto.focus_set()

    # ================================================================ ratón y teclado
    def _pieza_en(self, sx, sy) -> Elemento | None:
        if not self.diseno:
            return None
        for e in reversed(self.diseno.elementos):
            if not e.oculto and e.x <= sx <= e.x + e.w and e.y <= sy <= e.y + e.h:
                return e
        return None

    def _presionar(self, ev):
        self.canvas.focus_set()
        sx, sy = self._a_skin(ev.x, ev.y)
        e = self._pieza_en(sx, sy)
        self.elegir(e.nombre if e else None)
        if e:
            nombre = self.seleccion
            base = medidores.base_de(self.doc, nombre)
            juntas = list(medidores.partes(self.doc, base).values()) if base else [nombre]
            self._arrastre = {"nombre": nombre, "juntas": juntas, "x": sx, "y": sy, "dx": 0.0, "dy": 0.0}
        else:
            self._arrastre = None

    def _arrastrar(self, ev):
        a = self._arrastre
        if not a:
            return
        sx, sy = self._a_skin(ev.x, ev.y)
        dx, dy = round(sx - a["x"]), round(sy - a["y"])
        if (dx, dy) == (a["dx"], a["dy"]):
            return
        z = self.zoom
        mover = ((dx - a["dx"]) * z, (dy - a["dy"]) * z)
        for parte in a["juntas"]:
            self.canvas.move(f"p:{parte}", *mover)
        self.canvas.move("sel", *mover)
        a["dx"], a["dy"] = dx, dy
        e = self.diseno.buscar(a["nombre"])
        self.canvas.configure(cursor="fleur")
        self.app.avisar(t("Moviendo «{nombre}»:  {x}, {y}   ({dx}, {dy})", nombre=a["nombre"], x=f"{e.x + dx:.0f}",
                          y=f"{e.y + dy:.0f}", dx=f"{dx:+d}", dy=f"{dy:+d}"))

    def _soltar(self, _ev):
        a, self._arrastre = self._arrastre, None
        self.canvas.configure(cursor="arrow")
        if a and (a["dx"] or a["dy"]):
            self._cambio(lambda: self.doc.mover(a["nombre"], a["dx"], a["dy"]))

    def _pasar(self, ev):
        if self._arrastre:
            return
        self.canvas.delete("hover")
        e = self._pieza_en(*self._a_skin(ev.x, ev.y))
        if e and e.nombre != self.seleccion:
            x0, y0 = self._a_lienzo(e.x, e.y)
            x1, y1 = self._a_lienzo(e.x + e.w, e.y + e.h)
            self.canvas.create_rectangle(x0, y0, x1, y1, outline="#93c5fd", dash=(2, 2), tags=("hover",))
        self.canvas.configure(cursor="fleur" if e else "arrow")

    def _empujar(self, dx, dy):
        if self.seleccion:
            self._cambio(lambda: self.doc.mover(self.seleccion, dx, dy))
        return "break"

    def _zoom_rueda(self, ev):
        claves = list(ZOOMS)
        i = claves.index(self.zoom_menu.get()) + (1 if ev.delta > 0 else -1)
        self.zoom_menu.set(claves[max(0, min(len(claves) - 1, i))])
        self.dibujar()

    # ================================================================ cambios
    def _cambio(self, funcion):
        """Aplica un cambio al documento, lo guarda en el historial y lo muestra en el escritorio."""
        if self.doc is None:
            return
        antes = list(self.doc.lineas)
        funcion()
        if self.doc.lineas == antes:
            return
        self.historia.append(antes)
        del self.historia[:-100]
        self.futuro.clear()
        self._despues_de_cambiar(antes)

    def _despues_de_cambiar(self, antes: list[str]):
        self._recalcular()
        self._en_vivo(antes)

    def _en_vivo(self, antes: list[str]):
        """Manda al widget del escritorio las opciones que cambiaron (sin escribir el archivo)."""
        if self.config is None:
            return
        previas = {s.nombre.lower(): s for s in leer_secciones(antes)}
        actuales = {s.nombre.lower(): s for s in self.doc.secciones}
        if set(previas) != set(actuales):
            self.pendiente_recarga = True
            self.app.avisar(t("Las piezas nuevas o eliminadas se verán en el escritorio al guardar."))
        rm, enviado = self.app.rm, False
        for nombre, s in actuales.items():
            p = previas.get(nombre)
            if p is None:
                continue
            claves = set(s.opciones) | set(p.opciones)
            for clave in claves:
                nuevo = s.opciones.get(clave, (0, clave, ""))
                viejo = p.opciones.get(clave, (0, clave, ""))
                if nuevo[2] != viejo[2]:
                    rm.bang("!SetOption", s.nombre, nuevo[1], nuevo[2], self.config)
                    enviado = True
        if enviado:
            rm.bang("!UpdateMeter", "*", self.config)
            rm.bang("!Redraw", self.config)
            self.en_vivo_tocado = True

    def deshacer(self):
        if not self.historia:
            self.app.avisar(t("No hay nada que deshacer."))
            return
        antes = list(self.doc.lineas)
        self.futuro.append(antes)
        self.doc.lineas = self.historia.pop()
        self.doc._analizar()
        self._despues_de_cambiar(antes)

    def rehacer(self):
        if not self.futuro:
            return
        antes = list(self.doc.lineas)
        self.historia.append(antes)
        self.doc.lineas = self.futuro.pop()
        self.doc._analizar()
        self._despues_de_cambiar(antes)

    # ================================================================ agregar / eliminar
    def _menu(self):
        return tk.Menu(self, tearoff=0, font=(FUENTE, 11))

    def _menu_datos(self):
        m = self._menu()
        m.add_checkbutton(label=t("Con su ícono al lado"), variable=self.con_icono)
        grupo = None
        for dato in piezas.DATOS:
            if dato.grupo != grupo:
                grupo = dato.grupo
                m.add_separator()
                m.add_command(label=tv(grupo).upper(), state="disabled")
            m.add_command(label="    " + tv(dato.nombre), command=lambda d=dato: self.agregar_dato(d))
        return m

    def _menu_barras(self):
        m = self._menu()
        m.add_command(label=t("Barra de progreso que muestra…"), state="disabled")
        for dato in piezas.DATOS_CON_BARRA:
            m.add_command(label="    " + tv(dato.nombre).split("  (")[0],
                          command=lambda d=dato: self.agregar_dato(d, barra=True))
        return m

    def _menu_medidores(self):
        m = self._menu()
        m.add_command(label=t("Medidor circular que muestra…"), state="disabled")
        for dato in piezas.DATOS_CON_BARRA:
            nombre = tv(dato.nombre).split("  (")[0]
            m.add_command(label="    " + nombre, command=lambda d=dato, nm=nombre: self._agregar(
                lambda doc, x, y: medidores.crear(doc, x, y, d), t("Medidor de {dato}", dato=nm.lower())))
        return m

    def _menu_formas(self):
        m = self._menu()
        for texto, tipo in ((t("Rectángulo"), "rectangulo"), (t("Círculo"), "circulo"), (t("Línea"), "linea")):
            m.add_command(label=texto, command=lambda tp=tipo: self.agregar(tp))
        m.add_separator()
        m.add_command(label=t("FORMAS A MEDIDA"), state="disabled")
        for nombre in contornos.GALERIA:
            if nombre not in ("Recta",):
                m.add_command(label="    " + tv(nombre), command=lambda nm=nombre: self._agregar(
                    lambda doc, x, y: piezas.forma_galeria(doc, x, y, nm), tv(nm)))
        return m

    def _posicion_nueva(self) -> tuple[int, int]:
        """Debajo de la pieza elegida; si no hay, cerca de la esquina de arriba a la izquierda."""
        e = self.diseno.buscar(self.seleccion) if (self.diseno and self.seleccion) else None
        if e and e.nombre.lower() != "fondo":
            fila = [o for o in self.diseno.elementos if not o.oculto and o.nombre.lower() != "fondo"
                    and o.y < e.y + e.h and e.y < o.y + o.h and o.x <= e.x and o.w < self.diseno.ancho * 0.8]
            abajo = max(o.y + o.h for o in fila + [e])
            return round(min(o.x for o in fila + [e])), round(abajo + 6)
        n = len(self.diseno.elementos) if self.diseno else 0
        return 18 + (n % 6) * 8, 44 + (n % 6) * 8

    def _agregar(self, crear, que: str):
        if self.doc is None:
            self.app.avisar(t("Primero elige un widget a la izquierda o crea uno desde cero."))
            return
        x, y = self._posicion_nueva()
        nombre = None

        def hacer():
            nonlocal nombre
            nombre = crear(self.doc, x, y)
        self._cambio(hacer)
        if nombre:
            self.elegir(nombre)
            self.app.avisar(t("✔ {que} agregado como «{nombre}». Arrástralo a su lugar; se verá en el escritorio "
                              "al guardar.", que=que, nombre=nombre))

    def agregar(self, tipo: str):
        crear = {"texto": piezas.texto, "rectangulo": piezas.rectangulo, "circulo": piezas.circulo,
                 "linea": piezas.linea}[tipo]
        self._agregar(crear, {"texto": t("Texto"), "rectangulo": t("Rectángulo"), "circulo": t("Círculo"),
                              "linea": t("Línea")}[tipo])

    def agregar_dato(self, dato: piezas.Dato, barra: bool = False):
        def crear(doc, x, y):
            if barra:
                return piezas.dato_como_barra(doc, dato, x, y)
            if self.con_icono.get() and dato.icono:
                piezas.icono(doc, x, y + 4, dato.icono, tamano=14)
                return piezas.dato_como_texto(doc, dato, x + 28, y)
            return piezas.dato_como_texto(doc, dato, x, y)
        nombre = tv(dato.nombre).split("  (")[0].lower()
        self._agregar(crear, t("Barra de {dato}", dato=nombre) if barra else t("Dato {dato}", dato=nombre))

    def agregar_icono(self):
        if self.doc is None:
            self.app.avisar(t("Primero elige un widget a la izquierda o crea uno desde cero."))
            return

        def elegido(codigo, familia):
            self._fuente_al_tema(familia)
            self._agregar(lambda doc, x, y: piezas.icono(doc, x, y, codigo, familia, tamano=20), t("Ícono"))
        SelectorIcono(self, elegido)

    def agregar_imagen(self):
        if self.doc is None:
            self.app.avisar(t("Primero elige un widget a la izquierda o crea uno desde cero."))
            return
        ruta = self._pedir_imagen()
        if ruta:
            self._agregar(lambda doc, x, y: piezas.imagen(doc, x, y, ruta, self.carpeta_tema), t("Imagen"))

    def duplicar(self):
        if not (self.doc and self.seleccion):
            return
        nuevo = None

        def hacer():
            nonlocal nuevo
            base = medidores.base_de(self.doc, self.seleccion)
            nuevo = medidores.duplicar(self.doc, base) if base else self.doc.duplicar(self.seleccion, self.diseno)
        self._cambio(hacer)
        if nuevo:
            self.elegir(nuevo)
            self.app.avisar(t("✔ Copia creada: «{nombre}».", nombre=nuevo))

    # ================================================================ widget nuevo
    def nuevo_widget(self):
        if not self.puede_salir():
            return
        self.temas = {t.nombre: t for t in listar_temas()}
        DialogoWidgetNuevo(self, list(self.temas), self.menu_tema.get(), self.crear_widget)

    def crear_widget(self, tema: str, nombre: str, ancho: int, alto: int, tarjeta: bool,
                     tema_nuevo: bool = False, colores_de: Path | None = None) -> bool:
        carpeta = ruta_skins() / tema
        try:
            if tema_nuevo:
                plantillas.crear_tema(carpeta, [], colores_de)
            ini = plantillas.crear_widget_en_blanco(carpeta, nombre, ancho, alto, tarjeta)
        except OSError as e:
            messagebox.showerror(t("No se pudo crear el widget"), str(e), parent=self)
            return False
        config = f"{tema}\\{nombre}"
        rm = self.app.rm

        def listo():
            self.temas = {t.nombre: t for t in listar_temas()}
            self.menu_tema.configure(values=list(self.temas))
            self.menu_tema.set(tema)
            self.abrir(ini)
            self.app.avisar(t("✔ Widget «{nombre}» creado y encendido. Agrégale piezas con los botones de arriba.",
                              nombre=nombre))
        if not rm.instalado:
            listo()
            return True
        pantalla_w = ctypes.windll.user32.GetSystemMetrics(0)
        pantalla_h = ctypes.windll.user32.GetSystemMetrics(1)
        rm.refrescar_todo()
        rm.activar(config, ini.name)
        rm.mover(config, max(0, pantalla_w // 2 - ancho), max(0, pantalla_h // 3 - alto // 2))
        rm.bang("!Log", f"Estudio de Widgets: widget {config} creado",
                listo=lambda: self.app.en_ui(lambda: self.after(400, listo)))
        self.app.avisar(t("Creando «{nombre}»…", nombre=nombre))
        return True

    def eliminar(self):
        if not self.seleccion:
            return
        nombre = self.seleccion
        if not messagebox.askyesno(t("Eliminar pieza"), t("¿Eliminar «{nombre}» del widget?\n"
                                                          "Puedes recuperarla con Ctrl+Z mientras no guardes.",
                                                          nombre=nombre), parent=self):
            return
        self.seleccion = None
        base = medidores.base_de(self.doc, nombre)
        self._cambio(lambda: medidores.borrar(self.doc, base) if base else self.doc.borrar(nombre))

    # ================================================================ guardar / descartar
    def guardar(self):
        if self.doc is None:
            return
        contenido = self.doc.texto()
        if contenido != self.original:
            respaldos.respaldar(self.ruta, ruta_skins())
            escribir_texto(self.ruta, contenido, self.codificacion)
            self.original = contenido
        relativo = self.ruta.relative_to(ruta_skins())
        self.app.rm.aplicar(str(relativo.parent), self.ruta.name)     # recarga (o enciende) el widget
        self.config = str(relativo.parent)
        self.en_vivo_tocado = self.pendiente_recarga = False
        self._actualizar_indicador()
        self.app.avisar(t("✔ Guardado. «{nombre}» recargado en el escritorio.", nombre=self.ruta.stem))

    def descartar(self, preguntar: bool = True):
        if self.doc is None:
            return
        if not self.modificado and not self.en_vivo_tocado:
            self.app.avisar(t("No hay cambios que descartar."))
            return
        if preguntar and not messagebox.askyesno(t("Descartar cambios"),
                                                 t("¿Volver a como estaba guardado? Se pierde lo que moviste."),
                                                 parent=self):
            return
        if self.config and self.en_vivo_tocado:
            self.app.rm.refrescar(self.config)                    # el escritorio vuelve a leer el archivo
        self.doc.lineas = self.original.split("\n")
        self.doc._analizar()
        self.historia.clear()
        self.futuro.clear()
        self.en_vivo_tocado = self.pendiente_recarga = False
        self._recalcular()
        self.app.avisar(t("↩ Cambios descartados."))
