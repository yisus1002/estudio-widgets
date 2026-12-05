"""Interfaz gráfica de Estudio de Widgets (CustomTkinter)."""
from __future__ import annotations

import ctypes
import getpass
import os
import subprocess
import webbrowser
import queue
import re
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox

import customtkinter as ctk

from . import APOYO, idioma, plantillas
from .idioma import desde_mostrado, t, tv
from . import paquetes, registro, respaldos
from .autocompletar import variables_locales
from .diagnostico import ERROR, Problema
from .diagnostico import analizar as analizar_codigo
from .archivos import UTF16, escribir_texto, leer_texto
from .editor import EditorCodigo, ayuda_para
from .rainmeter import Rainmeter, Tema, Widget, listar_temas, ruta_configuracion, ruta_skins
from .variables import ArchivoVariables, archivos_de_variables, color_a_hex, hex_a_color
from .vista_lienzo import PaginaLienzo

FUENTE = "Segoe UI"
GRIS = ("gray40", "gray65")
ACENTOS_RAPIDOS = {
    "Azul": "96,165,250", "Morado": "167,139,250", "Rosa": "244,114,182",
    "Rojo": "248,113,113", "Naranja": "251,146,60", "Verde": "52,211,153", "Cian": "34,211,238",
}
ICONO = Path(__file__).resolve().parent / "recursos" / "icono.ico"


def _usar_icono_propio():
    """Todas las ventanas (también los diálogos) con el ícono de la app en vez del de CustomTkinter."""
    if not ICONO.exists():
        return

    def poner(ventana):
        try:
            ventana.iconbitmap(str(ICONO))
        except tk.TclError:
            pass
    ctk.CTk._windows_set_titlebar_icon = poner
    ctk.CTkToplevel._windows_set_titlebar_icon = poner
    try:        # que la barra de tareas la muestre como app propia y no como «Python»
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("EstudioWidgets.App")
    except (AttributeError, OSError):
        pass


def _nombre_valido(texto: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "", texto).strip().strip(".")


def _titulo(padre, texto, subtitulo):
    ctk.CTkLabel(padre, text=texto, font=(FUENTE, 26, "bold"), anchor="w").pack(fill="x", padx=28, pady=(24, 0))
    ctk.CTkLabel(padre, text=subtitulo, font=(FUENTE, 13), text_color=GRIS, anchor="w",
                 justify="left").pack(fill="x", padx=28, pady=(2, 14))


# =====================================================================
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.title("Estudio de Widgets")
        self.geometry("1120x740")
        self.minsize(980, 640)

        self.rm = Rainmeter()
        self._cola_ui: queue.Queue = queue.Queue()
        self.after(100, self._procesar_cola_ui)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_barra_lateral()

        self.contenedor = ctk.CTkFrame(self, fg_color="transparent")
        self.contenedor.grid(row=0, column=1, sticky="nsew")
        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

        self.estado = ctk.CTkLabel(self, text="", anchor="w", font=(FUENTE, 12), text_color=GRIS)
        self.estado.grid(row=1, column=1, sticky="ew", padx=28, pady=(0, 10))

        self.paginas = {
            "temas": PaginaTemas(self.contenedor, self),
            "personalizar": PaginaPersonalizar(self.contenedor, self),
            "nuevo": PaginaNuevo(self.contenedor, self),
            "lienzo": PaginaLienzo(self.contenedor, self),
            "editor": PaginaEditor(self.contenedor, self),
        }
        self.pagina_actual: str | None = None
        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        for p in self.paginas.values():
            p.grid(row=0, column=0, sticky="nsew")
        self.mostrar("temas")

        if not self.rm.instalado:
            messagebox.showwarning(t("Rainmeter no encontrado"),
                                   t("No encontré Rainmeter instalado. Instálalo desde rainmeter.net y vuelve a abrir el programa."))

    # ---------------------------------------------------------- estructura
    def _crear_barra_lateral(self):
        barra = ctk.CTkFrame(self, width=220, corner_radius=0)
        barra.grid(row=0, column=0, rowspan=2, sticky="nsw")
        barra.grid_propagate(False)
        ctk.CTkLabel(barra, text="Estudio de\nWidgets", font=(FUENTE, 22, "bold"), justify="left",
                     anchor="w").pack(fill="x", padx=20, pady=(26, 4))
        ctk.CTkLabel(barra, text=t("para Rainmeter"), font=(FUENTE, 12), text_color=GRIS,
                     anchor="w").pack(fill="x", padx=20, pady=(0, 24))

        self.botones_nav = {}
        for clave, texto in (("temas", t("Mis temas")), ("personalizar", t("Personalizar")),
                             ("nuevo", t("Nuevo widget")), ("lienzo", t("Lienzo")), ("editor", t("Editor de código"))):
            b = ctk.CTkButton(barra, text=texto, anchor="w", height=40, font=(FUENTE, 14),
                              fg_color="transparent", text_color=("gray10", "gray90"),
                              hover_color=("gray75", "gray25"), command=lambda c=clave: self.mostrar(c))
            b.pack(fill="x", padx=12, pady=3)
            self.botones_nav[clave] = b

        abajo = ctk.CTkFrame(barra, fg_color="transparent")
        abajo.pack(side="bottom", fill="x", padx=12, pady=16)
        ctk.CTkButton(abajo, text=t("✦  Conectar con IA"), height=32,
                      command=self.conectar_ia).pack(fill="x", pady=3)
        ctk.CTkButton(abajo, text=t("Abrir carpeta de skins"), height=32, fg_color="transparent", border_width=1,
                      command=lambda: os.startfile(ruta_skins())).pack(fill="x", pady=3)
        ctk.CTkButton(abajo, text=t("Recargar Rainmeter"), height=32, fg_color="transparent", border_width=1,
                      command=self.recargar_rainmeter).pack(fill="x", pady=3)
        pie = ctk.CTkFrame(abajo, fg_color="transparent")
        pie.pack(fill="x", pady=(8, 0))
        ctk.CTkButton(pie, text=t("♥  Apoyar"), width=96, height=28, fg_color="transparent",
                      text_color=("#be185d", "#f472b6"), hover_color=("gray80", "gray25"),
                      command=lambda: webbrowser.open(APOYO)).pack(side="left")
        idiomas = list(idioma.IDIOMAS.values())
        selector = ctk.CTkOptionMenu(pie, values=idiomas, width=96, height=28, command=self._cambiar_idioma)
        selector.set(idioma.IDIOMAS[idioma.idioma()])
        selector.pack(side="right")
        ok = self.rm.instalado
        ctk.CTkLabel(abajo, text=t("● Rainmeter detectado") if ok else t("● Rainmeter no encontrado"),
                     text_color="#34d399" if ok else "#f87171", font=(FUENTE, 12)).pack(anchor="w", pady=(8, 0))

    def mostrar(self, clave: str, **kwargs):
        actual = self.paginas.get(self.pagina_actual)
        if actual is not None and clave != self.pagina_actual and not actual.puede_salir():
            return
        self.pagina_actual = clave
        for c, b in self.botones_nav.items():
            b.configure(fg_color=("gray75", "gray25") if c == clave else "transparent")
        pagina = self.paginas[clave]
        pagina.tkraise()
        pagina.al_mostrar(**kwargs)

    # ---------------------------------------------------------- utilidades
    def avisar(self, texto: str):
        self.estado.configure(text=texto)

    def en_ui(self, funcion):
        """Para llamar desde el hilo de Rainmeter: ejecuta en el hilo de la interfaz."""
        self._cola_ui.put(funcion)

    def _procesar_cola_ui(self):
        while not self._cola_ui.empty():
            self._cola_ui.get()()
        self.after(100, self._procesar_cola_ui)

    def _cerrar(self):
        if all(p.puede_salir() for p in self.paginas.values()):
            self.destroy()

    def crear_tema(self, nombre: str, tipos: list[str], colores_de: Path | None = None):
        """Crea la estructura modular del tema y sus widgets, y los muestra en el escritorio."""
        carpeta = ruta_skins() / nombre
        try:
            creados = plantillas.crear_tema(carpeta, tipos, colores_de)
        except OSError as e:
            messagebox.showerror(t("No se pudo crear el tema"), str(e), parent=self)
            return
        ancho = ctypes.windll.user32.GetSystemMetrics(0)
        alto = ctypes.windll.user32.GetSystemMetrics(1)
        lugares = {"Reloj": (60, 60), "Sistema": (ancho - 320, 60), "Nota": (ancho - 340, alto // 2),
                   "Accesos": (ancho // 2 - 200, alto - 170)}
        self.avisar(t("Creando el tema «{nombre}»…", nombre=nombre))
        self.rm.refrescar_todo()
        for ini in creados:
            config = f"{nombre}\\{ini.parent.name}"
            self.rm.activar(config, ini.name)
            self.rm.mover(config, *lugares.get(ini.parent.name, (120, 120)))

        def listo():
            if len(creados) == 1:
                self.avisar(t("✔ Tema «{nombre}» creado con 1 widget. Arrástralos en el escritorio para ubicarlos.",
                              nombre=nombre))
            else:
                self.avisar(t("✔ Tema «{nombre}» creado con {n} widgets. Arrástralos en el escritorio para ubicarlos.",
                              nombre=nombre, n=len(creados)))
            if self.pagina_actual == "temas":
                self.paginas["temas"].cargar()
            else:
                self.paginas["nuevo"].elegir_tema(nombre)
        self.rm.bang("!Log", f"Estudio de Widgets: tema {nombre} creado", listo=lambda: self.en_ui(listo))

    # ---------------------------------------------------------- eliminar
    def eliminar_widget(self, tema: Tema, widget: Widget):
        rutas = paquetes.rutas_de_widget(tema, widget)
        if not messagebox.askyesno(
                t("Eliminar widget"),
                t("¿Eliminar el widget «{widget}» del tema «{tema}»?\n\n"
                  "Se apaga y sus archivos van a la Papelera de reciclaje: si te arrepientes, puedes restaurarlos "
                  "desde ahí.", widget=widget.nombre, tema=tema.nombre), icon="warning", parent=self):
            return
        self._eliminar([widget.config] if widget.activo else [], rutas, t("«{nombre}»", nombre=widget.nombre))

    def eliminar_tema(self, tema: Tema):
        activos = [w.config for w in tema.widgets if w.activo]
        if not messagebox.askyesno(
                t("Eliminar tema"),
                t("¿Eliminar el tema «{tema}» con sus {n} widget(s)?\n\n"
                  "Se apagan ({activos} encendidos) y la carpeta completa, con sus colores, estilos e "
                  "imágenes, va a la Papelera de reciclaje: si te arrepientes, puedes restaurarla desde ahí.",
                  tema=tema.nombre, n=len(tema.widgets), activos=len(activos)),
                icon="warning", parent=self):
            return
        self._eliminar(activos, [tema.carpeta], t("el tema «{nombre}»", nombre=tema.nombre))

    def _eliminar(self, configs: list[str], rutas: list[Path], descripcion: str):
        for pagina in self.paginas.values():
            if hasattr(pagina, "olvidar"):
                pagina.olvidar(rutas)
        for config in configs:
            self.rm.desactivar(config)
        self.avisar(t("Eliminando {descripcion}…", descripcion=descripcion))

        def borrar():          # cuando Rainmeter ya soltó los archivos
            try:
                paquetes.a_papelera(rutas)
            except OSError as e:
                messagebox.showerror(t("No se pudo eliminar"), str(e), parent=self)
                self.avisar(t("No se pudo eliminar {descripcion}.", descripcion=descripcion))
            else:
                self.avisar(t("🗑 Eliminado {descripcion}. Está en la Papelera de reciclaje por si lo necesitas.",
                              descripcion=descripcion))
            if self.pagina_actual == "temas":
                self.paginas["temas"].cargar()
        self.rm.bang("!Log", f"Estudio de Widgets: eliminando {descripcion}",
                     listo=lambda: self.en_ui(lambda: self.after(700, borrar)))

    def _cambiar_idioma(self, nombre: str):
        codigo = next(c for c, n in idioma.IDIOMAS.items() if n == nombre)
        if codigo == idioma.idioma():
            return
        idioma.guardar(codigo)
        # el aviso va en el idioma elegido, que es el que la persona entiende
        aviso = {"es": ("Idioma", "Listo. Cierra y vuelve a abrir Estudio de Widgets para verlo en español."),
                 "en": ("Language", "Done. Close and reopen Estudio de Widgets to see it in English.")}[codigo]
        messagebox.showinfo(*aviso)

    def conectar_ia(self):
        from .vista_dialogos import DialogoConectarIA
        DialogoConectarIA(self)

    def recargar_rainmeter(self):
        self.avisar(t("Recargando Rainmeter…"))
        self.rm.refrescar_todo(listo=lambda: self.en_ui(lambda: self.avisar(t("✔ Rainmeter recargado"))))


# =====================================================================
class Pagina(ctk.CTkFrame):
    def __init__(self, padre, app: App):
        super().__init__(padre, fg_color="transparent")
        self.app = app

    def al_mostrar(self, **kwargs):
        pass

    def puede_salir(self) -> bool:
        """False si hay cambios sin guardar y el usuario decide quedarse."""
        return True


# ------------------------------------------------------------ Mis temas
class PaginaTemas(Pagina):
    def __init__(self, padre, app):
        super().__init__(padre, app)
        _titulo(self, t("Mis temas"), t("Enciende o apaga widgets con el interruptor. Los cambios aparecen al instante en tu escritorio.\n"
                                        "Para moverlos, arrástralos directamente en el escritorio."))
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=28)
        ctk.CTkButton(barra, text=t("↻  Actualizar lista"), width=150, command=self.cargar).pack(side="left")
        ctk.CTkButton(barra, text=t("+  Crear tema nuevo"), width=170, font=(FUENTE, 13, "bold"),
                      command=lambda: DialogoTemaNuevo(self, self.app.crear_tema)).pack(side="left", padx=10)
        self.lista = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.lista.pack(fill="both", expand=True, padx=18, pady=12)

    def al_mostrar(self, **kwargs):
        self.cargar()

    def cargar(self):
        for w in self.lista.winfo_children():
            w.destroy()
        temas = listar_temas()
        if not temas:
            ctk.CTkLabel(self.lista, text=t("No hay temas todavía. Pulsa «Crear tema nuevo»."),
                         text_color=GRIS).pack(pady=40)
        for tema in temas:
            self._tarjeta_tema(tema)

    def _tarjeta_tema(self, tema: Tema):
        tarjeta = ctk.CTkFrame(self.lista, corner_radius=14)
        tarjeta.pack(fill="x", padx=10, pady=8)
        cab = ctk.CTkFrame(tarjeta, fg_color="transparent")
        cab.pack(fill="x", padx=18, pady=(14, 6))
        activos = sum(1 for w in tema.widgets if w.activo)
        ctk.CTkLabel(cab, text=tema.nombre, font=(FUENTE, 17, "bold")).pack(side="left")
        ctk.CTkLabel(cab, text=t("   {activos} de {total} activos", activos=activos, total=len(tema.widgets)), text_color=GRIS).pack(side="left")
        ctk.CTkButton(cab, text=t("Eliminar tema"), width=110, height=30, fg_color="transparent", border_width=1,
                      text_color="#f87171", command=lambda: self.app.eliminar_tema(tema)).pack(side="right")
        ctk.CTkButton(cab, text=t("Exportar .rmskin"), width=130, height=30, fg_color="transparent", border_width=1,
                      command=lambda: DialogoExportar(self, self.app, tema)).pack(side="right", padx=8)
        if archivos_de_variables(tema.carpeta):
            ctk.CTkButton(cab, text=t("Personalizar colores"), width=160, height=30,
                          command=lambda: self.app.mostrar("personalizar", tema=tema.nombre)).pack(side="right")

        for widget in tema.widgets:
            fila = ctk.CTkFrame(tarjeta, fg_color="transparent")
            fila.pack(fill="x", padx=18, pady=3)
            ctk.CTkLabel(fila, text=widget.nombre, font=(FUENTE, 14), anchor="w").pack(side="left")

            interruptor = ctk.CTkSwitch(fila, text="")
            interruptor.pack(side="right")
            if widget.activo:
                interruptor.select()

            boton_editar = ctk.CTkButton(fila, text=t("Editar código"), width=110, height=28, fg_color="transparent",
                                         border_width=1, text_color=GRIS)
            boton_editar.pack(side="right", padx=10)
            boton_disenar = ctk.CTkButton(fila, text=t("Diseñar"), width=80, height=28, fg_color="transparent",
                                          border_width=1, text_color=GRIS)
            boton_disenar.pack(side="right")
            ctk.CTkButton(fila, text=t("Eliminar"), width=74, height=28, fg_color="transparent", border_width=1,
                          text_color="#f87171", command=lambda w=widget: self.app.eliminar_widget(tema, w)
                          ).pack(side="right", padx=(0, 10))

            variante = None
            if len(widget.variantes) > 1:
                variante = ctk.CTkOptionMenu(fila, values=widget.variantes, width=170, height=28)
                variante.set(widget.variante_activa or widget.variantes[0])
                variante.pack(side="right")
            boton_editar.configure(command=lambda w=widget, v=variante: self._editar(w, v))
            boton_disenar.configure(command=lambda w=widget, v=variante: self._editar(w, v, "lienzo"))

            def cambiar(w=widget, sw=interruptor, v=variante):
                if sw.get():
                    archivo = v.get() if v else w.variantes[0]
                    self.app.rm.activar(w.config, archivo)
                    self.app.avisar(t("✔ «{nombre}» activado", nombre=w.nombre))
                else:
                    self.app.rm.desactivar(w.config)
                    self.app.avisar(t("«{nombre}» desactivado", nombre=w.nombre))

            interruptor.configure(command=cambiar)
            if variante:
                variante.configure(command=lambda _v, sw=interruptor, f=cambiar: sw.get() and f())
        ctk.CTkFrame(tarjeta, height=10, fg_color="transparent").pack()

    def _editar(self, widget, variante, pagina="editor"):
        archivo = variante.get() if variante else widget.variantes[0]
        self.app.mostrar(pagina, ruta=widget.carpeta / archivo)


# --------------------------------------------------------- Personalizar
class PaginaPersonalizar(Pagina):
    def __init__(self, padre, app):
        super().__init__(padre, app)
        _titulo(self, t("Personalizar"), t("Cambia colores, letra y textos de un tema. Afecta a todos sus widgets a la vez."))

        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=28)
        ctk.CTkLabel(barra, text=t("Tema:")).pack(side="left")
        self.menu_tema = ctk.CTkOptionMenu(barra, values=["—"], width=180, command=lambda _: self._cargar_archivos())
        self.menu_tema.pack(side="left", padx=(6, 16))
        self.etiqueta_archivo = ctk.CTkLabel(barra, text=t("Archivo:"))
        self.menu_archivo = ctk.CTkOptionMenu(barra, values=["—"], width=200, command=lambda _: self._cargar_formulario())
        self.al_instante = ctk.CTkCheckBox(barra, text=t("Aplicar al instante"))
        self.al_instante.select()
        self.al_instante.pack(side="right")

        self.rapidos = ctk.CTkFrame(self, fg_color="transparent")
        self.rapidos.pack(fill="x", padx=28, pady=(14, 0))

        self.formulario = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.formulario.pack(fill="both", expand=True, padx=18, pady=10)

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(fill="x", padx=28, pady=(0, 6))
        ctk.CTkButton(botones, text=t("Guardar y aplicar"), width=170, height=38, font=(FUENTE, 14, "bold"),
                      command=self.aplicar).pack(side="right")
        self.boton_descartar = ctk.CTkButton(botones, text=t("Descartar cambios"), width=150, height=38,
                                             fg_color="transparent", border_width=1, command=self.descartar)
        self.boton_descartar.pack(side="right", padx=10)

        self.temas: dict[str, Tema] = {}
        self.archivos: dict[str, Path] = {}
        self.archivo: ArchivoVariables | None = None
        self.campos: dict[str, ctk.StringVar] = {}
        # Último estado confirmado de cada archivo (al abrirlo o al pulsar «Guardar»).
        # «Aplicar al instante» solo previsualiza; «Descartar» vuelve a este estado.
        self.originales: dict[Path, dict[str, str]] = {}
        self._pendiente = None
        self._fuentes = None

    def al_mostrar(self, tema: str | None = None, **kwargs):
        self.temas = {tm.nombre: tm for tm in listar_temas() if archivos_de_variables(tm.carpeta)}
        nombres = list(self.temas) or ["—"]
        self.menu_tema.configure(values=nombres)
        if tema in self.temas:
            self.menu_tema.set(tema)
        elif self.menu_tema.get() not in self.temas:
            self.menu_tema.set(nombres[0])
        self._cargar_archivos()

    def _cargar_archivos(self):
        tema = self.temas.get(self.menu_tema.get())
        rutas = archivos_de_variables(tema.carpeta) if tema else []
        self.archivos = {str(r.relative_to(tema.carpeta)): r for r in rutas}
        if len(self.archivos) > 1:
            self.etiqueta_archivo.pack(side="left")
            self.menu_archivo.pack(side="left", padx=6)
            self.menu_archivo.configure(values=list(self.archivos))
            self.menu_archivo.set(next(iter(self.archivos)))
        else:
            self.etiqueta_archivo.pack_forget()
            self.menu_archivo.pack_forget()
        self._cargar_formulario()

    def _archivo_actual(self) -> Path | None:
        if not self.archivos:
            return None
        if len(self.archivos) == 1:
            return next(iter(self.archivos.values()))
        return self.archivos.get(self.menu_archivo.get())

    def _cargar_formulario(self):
        self._cancelar_pendiente()
        for w in self.formulario.winfo_children() + self.rapidos.winfo_children():
            w.destroy()
        self.campos = {}
        ruta = self._archivo_actual()
        if ruta is None:
            ctk.CTkLabel(self.formulario, text=t("Este tema no tiene ajustes editables."), text_color=GRIS).pack(pady=40)
            self.archivo = None
            return
        self.archivo = ArchivoVariables(ruta)
        self.originales.setdefault(ruta, {v.clave: v.valor for v in self.archivo.variables})

        if self.archivo.obtener("ColorAcento"):
            ctk.CTkLabel(self.rapidos, text=t("Acento rápido:")).pack(side="left", padx=(0, 10))
            for nombre, rgb in ACENTOS_RAPIDOS.items():
                hexa, _ = color_a_hex(rgb)
                ctk.CTkButton(self.rapidos, text="", width=28, height=28, corner_radius=14, fg_color=hexa,
                              hover_color=hexa, border_width=2, border_color=("gray70", "gray30"),
                              command=lambda r=rgb: self._fijar("ColorAcento", r, inmediato=True)).pack(side="left", padx=3)

        for var in self.archivo.variables:
            self._fila(var)

    def _fila(self, var):
        fila = ctk.CTkFrame(self.formulario, corner_radius=12)
        fila.pack(fill="x", padx=10, pady=5)
        fila.grid_columnconfigure(0, weight=1)
        textos = ctk.CTkFrame(fila, fg_color="transparent")
        textos.grid(row=0, column=0, sticky="w", padx=16, pady=10)
        ctk.CTkLabel(textos, text=var.clave, font=(FUENTE, 14, "bold"), anchor="w").pack(anchor="w")
        if var.ayuda:
            ctk.CTkLabel(textos, text=tv(var.ayuda), text_color=GRIS, font=(FUENTE, 12), anchor="w",
                         wraplength=430, justify="left").pack(anchor="w")

        valor = ctk.StringVar(value=var.valor)
        self.campos[var.clave] = valor
        controles = ctk.CTkFrame(fila, fg_color="transparent")
        controles.grid(row=0, column=1, sticky="e", padx=16, pady=10)

        if var.tipo == "color":
            hexa, alfa = color_a_hex(var.valor)
            muestra = ctk.CTkButton(controles, text="", width=40, height=30, corner_radius=8, fg_color=hexa,
                                    hover_color=hexa, border_width=1, border_color=("gray60", "gray40"))
            muestra.pack(side="left", padx=(0, 8))
            if alfa:
                ctk.CTkLabel(controles, text=t("Opacidad"), text_color=GRIS, font=(FUENTE, 12)).pack(side="left")
                deslizador = ctk.CTkSlider(controles, from_=0, to=255, width=120, number_of_steps=255)
                deslizador.set(int(alfa))
                deslizador.pack(side="left", padx=(4, 10))

                def mover(v, clave=var.clave, original=var.valor):
                    h, _ = color_a_hex(self.campos[clave].get())
                    self._fijar(clave, hex_a_color(h, str(int(v)), original), inmediato=False)
                deslizador.configure(command=mover)

            def elegir(clave=var.clave, original=var.valor):
                h, a = color_a_hex(self.campos[clave].get())
                elegido = colorchooser.askcolor(color=h, title=t("Elige {clave}", clave=clave), parent=self)[1]
                if elegido:
                    self._fijar(clave, hex_a_color(elegido, a, original), inmediato=True)
            muestra.configure(command=elegir)

            def actualizar_muestra(*_a, m=muestra, v=valor):
                h, _ = color_a_hex(v.get())
                m.configure(fg_color=h, hover_color=h)
            valor.trace_add("write", actualizar_muestra)
            ctk.CTkEntry(controles, textvariable=valor, width=150).pack(side="left")

        elif var.tipo == "fuente":
            boton = ctk.CTkButton(controles, text=var.valor, width=230, height=32, anchor="w",
                                  fg_color=("gray85", "gray20"), hover_color=("gray75", "gray25"),
                                  text_color=("gray10", "gray90"), font=(var.valor, 14))
            boton.pack(side="left", padx=(0, 8))

            def abrir(clave=var.clave, b=boton):
                def elegida(fuente):
                    b.configure(text=fuente, font=(fuente, 14))
                    self._fijar(clave, fuente, inmediato=True)
                SelectorFuente(self, self._lista_fuentes(), self.campos[clave].get(), elegida)
            boton.configure(command=abrir)
            ctk.CTkButton(controles, text=t("Cambiar…"), width=90, height=32, command=abrir).pack(side="left")

        elif var.tipo == "fuente_iconos":
            ctk.CTkLabel(controles, text=f"🔒  {var.valor}", font=(FUENTE, 13)).pack(anchor="e")
            ctk.CTkLabel(controles, text=t("Protegida: si se cambia, los íconos se ven como cuadros."),
                         text_color=GRIS, font=(FUENTE, 11)).pack(anchor="e")
        else:
            ctk.CTkEntry(controles, textvariable=valor, width=300).pack(side="left")

    def _lista_fuentes(self):
        if self._fuentes is None:
            self._fuentes = sorted({f for f in tkfont.families(self) if not f.startswith("@")}, key=str.lower)
        return self._fuentes

    def _fijar(self, clave, valor, inmediato):
        if clave in self.campos:
            self.campos[clave].set(valor)
            self._programar_aplicar(0 if inmediato else 500)

    def _programar_aplicar(self, espera_ms):
        if not self.al_instante.get():
            return
        self._cancelar_pendiente()
        self._pendiente = self.after(espera_ms, lambda: self.aplicar(confirmar=False))

    def _cancelar_pendiente(self):
        if self._pendiente:
            self.after_cancel(self._pendiente)
            self._pendiente = None

    def _refrescar_tema(self):
        tema = self.temas.get(self.menu_tema.get())
        for w in (tema.widgets if tema else []):
            if w.activo:
                self.app.rm.refrescar(w.config)

    def aplicar(self, confirmar: bool = True):
        """confirmar=False: vista previa de «Aplicar al instante» (se puede descartar).
        confirmar=True: botón «Guardar y aplicar» (pasa a ser el nuevo punto de partida)."""
        self._cancelar_pendiente()
        if not self.archivo:
            return
        cambios = 0
        for clave, var in self.campos.items():
            actual = self.archivo.obtener(clave)
            if actual and actual.valor != var.get().strip():
                self.archivo.cambiar(clave, var.get().strip())
                cambios += 1
        if cambios:
            self.archivo.guardar()
            self._refrescar_tema()

        if not confirmar:
            if cambios:
                self.app.avisar(t("Vista previa aplicada. Pulsa «Guardar» para conservarla o «Descartar» para volver atrás."))
            return
        actuales = {v.clave: v.valor for v in self.archivo.variables}
        if actuales == self.originales.get(self.archivo.ruta):
            self.app.avisar(t("No hay cambios que guardar."))
            return
        self.originales[self.archivo.ruta] = actuales
        self.app.avisar(t("✔ Cambios guardados."))

    def descartar(self):
        self._cancelar_pendiente()
        ruta = self._archivo_actual()
        originales = self.originales.get(ruta) if ruta else None
        if not originales:
            return
        archivo = ArchivoVariables(ruta)  # se relee: puede tener la vista previa ya guardada
        restaurados = 0
        for clave, valor in originales.items():
            actual = archivo.obtener(clave)
            if actual and actual.valor != valor:
                archivo.cambiar(clave, valor)
                restaurados += 1
        if restaurados:
            archivo.guardar()
            self._refrescar_tema()
        self._cargar_formulario()
        self.app.avisar(t("↩ Cambios descartados.") if restaurados else t("No había cambios que descartar."))


class SelectorFuente(ctk.CTkToplevel):
    """Ventana para elegir una letra: buscador, lista y vista previa.
    No cambia nada hasta que se pulsa «Usar esta letra» (o doble clic / Enter)."""

    def __init__(self, padre, fuentes: list[str], actual: str, al_elegir):
        super().__init__(padre)
        self.title(t("Elegir letra"))
        self.geometry("480x560")
        self.resizable(False, True)
        self.transient(padre.winfo_toplevel())
        self.fuentes, self.al_elegir = fuentes, al_elegir

        self.buscar = ctk.CTkEntry(self, placeholder_text=t("Buscar letra…  (ej. segoe, montserrat)"), height=36)
        self.buscar.pack(fill="x", padx=16, pady=(16, 8))
        self.buscar.bind("<KeyRelease>", lambda _e: self._filtrar())

        marco = ctk.CTkFrame(self, corner_radius=10)
        marco.pack(fill="both", expand=True, padx=16)

        self.lista = tk.Listbox(marco, activestyle="none", borderwidth=0, highlightthickness=0,
                                bg="#2b2b2b", fg="#e5e5e5", selectbackground="#1f6aa5",
                                selectforeground="white", font=(FUENTE, 12), exportselection=False)
        barra = ctk.CTkScrollbar(marco, command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.lista.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=8)
        self.lista.bind("<<ListboxSelect>>", lambda _e: self._previsualizar())
        self.lista.bind("<Double-Button-1>", lambda _e: self._aceptar())

        ctk.CTkLabel(self, text=t("Vista previa"), text_color=GRIS, anchor="w").pack(fill="x", padx=18, pady=(10, 0))
        self.vista = ctk.CTkLabel(self, text=t("Buenas tardes · 13:08 · Áé Ñ 0123"), height=50, anchor="w", font=(actual, 20))
        self.vista.pack(fill="x", padx=18)

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(fill="x", padx=16, pady=14)
        ctk.CTkButton(botones, text=t("Usar esta letra"), width=150, command=self._aceptar).pack(side="right")
        ctk.CTkButton(botones, text=t("Cancelar"), width=100, fg_color="transparent", border_width=1,
                      command=self.destroy).pack(side="right", padx=10)
        self.bind("<Return>", lambda _e: self._aceptar())
        self.bind("<Escape>", lambda _e: self.destroy())

        self._filtrar(seleccionar=actual)
        self.after(150, self._traer_al_frente)

    def _traer_al_frente(self):
        self.lift()
        self.focus_force()
        self.buscar.focus_set()
        self.grab_set()  # mientras esté abierta, no se puede tocar la ventana principal

    def _filtrar(self, seleccionar: str | None = None):
        texto = self.buscar.get().strip().lower()
        self.visibles = [f for f in self.fuentes if texto in f.lower()]
        self.lista.delete(0, "end")
        for f in self.visibles:
            self.lista.insert("end", f)
        objetivo = seleccionar if seleccionar in self.visibles else (self.visibles[0] if self.visibles else None)
        if objetivo:
            i = self.visibles.index(objetivo)
            self.lista.selection_set(i)
            self.lista.see(i)
            self._previsualizar()

    def _seleccionada(self) -> str | None:
        sel = self.lista.curselection()
        return self.visibles[sel[0]] if sel else None

    def _previsualizar(self):
        fuente = self._seleccionada()
        if fuente:
            self.vista.configure(font=(fuente, 20))

    def _aceptar(self):
        fuente = self._seleccionada()
        self.destroy()
        if fuente:
            self.al_elegir(fuente)


# --------------------------------------------------------- Nuevo widget
class PaginaNuevo(Pagina):
    def __init__(self, padre, app):
        super().__init__(padre, app)
        _titulo(self, t("Nuevo widget"), t("Elige un tipo, ajusta las opciones y pulsa «Crear». "
                                           "A la derecha ves el código que se genera, por si quieres aprender cómo funciona."))
        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=28, pady=(0, 6))
        cuerpo.grid_columnconfigure(1, weight=1)
        cuerpo.grid_rowconfigure(0, weight=1)

        izq = ctk.CTkScrollableFrame(cuerpo, width=430, corner_radius=14)
        izq.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
        self.izq = izq

        def etiqueta(texto):
            ctk.CTkLabel(izq, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(12, 4))

        etiqueta(t("Tipo de widget"))
        self.tipo = ctk.CTkSegmentedButton(izq, values=[tv(x) for x in plantillas.TIPOS], command=self._cambiar_tipo)
        self.tipo.pack(fill="x", padx=14)

        etiqueta(t("Tema (carpeta donde se guarda)"))
        fila_tema = ctk.CTkFrame(izq, fg_color="transparent")
        fila_tema.pack(fill="x", padx=14)
        self.tema = ctk.CTkComboBox(fila_tema, values=["Moderno"], command=lambda _v: self.actualizar())
        self.tema.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(fila_tema, text=t("+ Tema nuevo"), width=110, fg_color="transparent", border_width=1,
                      command=lambda: DialogoTemaNuevo(self, self.app.crear_tema)).pack(side="left", padx=(8, 0))
        ctk.CTkLabel(izq, text=t("El widget usa los colores (Variables.inc) y estilos (Estilos.inc) de la carpeta "
                                 "@Resources del tema; si faltan, se crean."),
                     text_color=GRIS, font=(FUENTE, 12), wraplength=390, justify="left").pack(anchor="w", padx=14)

        etiqueta(t("Nombre del widget"))
        self.nombre = ctk.CTkEntry(izq)
        self.nombre.pack(fill="x", padx=14)

        self.opciones = ctk.CTkFrame(izq, fg_color="transparent")
        self.opciones.pack(fill="x", padx=14, pady=(8, 0))

        self.boton_crear = ctk.CTkButton(izq, text=t("Crear y mostrar en el escritorio"), height=42,
                                         font=(FUENTE, 14, "bold"), command=self.crear)
        self.boton_crear.pack(fill="x", padx=14, pady=18)

        der = ctk.CTkFrame(cuerpo, corner_radius=14)
        der.grid(row=0, column=1, sticky="nsew")
        ctk.CTkLabel(der, text=t("Código generado (.ini)"), font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(12, 4))
        self.codigo = ctk.CTkTextbox(der, font=("Cascadia Mono", 12), wrap="none")
        self.codigo.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self.programas: list[plantillas.Acceso] = []
        self.tipo.set(tv("Reloj"))
        self._cambiar_tipo(tv("Reloj"))

    def elegir_tema(self, nombre: str):
        self.tema.configure(values=[tm.nombre for tm in listar_temas()])
        self.tema.set(nombre)
        self.actualizar()

    def al_mostrar(self, **kwargs):
        temas = [tm.nombre for tm in listar_temas()]
        self.tema.configure(values=temas or [t("MiTema")])
        if not self.tema.get():
            self.tema.set("Moderno" if "Moderno" in temas else (temas[0] if temas else t("MiTema")))
        self.actualizar()

    # --- opciones según el tipo
    def _cambiar_tipo(self, tipo):
        tipo = desde_mostrado(tipo, plantillas.TIPOS)   # el botón muestra el tipo traducido
        for w in self.opciones.winfo_children():
            w.destroy()
        self.nombre.delete(0, "end")
        self.nombre.insert(0, tv(tipo))
        self.nombre.bind("<KeyRelease>", lambda _e: self.actualizar())
        o = self.opciones
        act = lambda *_a: self.actualizar()

        def titulo(texto):
            ctk.CTkLabel(o, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", pady=(10, 4))

        if tipo == "Reloj":
            titulo(t("Opciones"))
            self.saludo = ctk.CTkSwitch(o, text=t("Mostrar saludo («Buenos días, …»)"), command=act)
            self.saludo.select()
            self.saludo.pack(anchor="w", pady=3)
            self.fecha = ctk.CTkSwitch(o, text=t("Mostrar fecha"), command=act)
            self.fecha.select()
            self.fecha.pack(anchor="w", pady=3)
            titulo(t("Tamaño"))
            self.tamano = ctk.CTkSegmentedButton(o, values=[tv(x) for x in plantillas.TAMANOS_RELOJ], command=act)
            self.tamano.set(tv("Mediano"))
            self.tamano.pack(fill="x")
            ctk.CTkLabel(o, text=t("El formato 12/24 h y tu nombre se cambian en «Personalizar»."),
                         text_color=GRIS, font=(FUENTE, 12), wraplength=380, justify="left").pack(anchor="w", pady=6)

        elif tipo == "Sistema":
            titulo(t("¿Qué mostrar?"))
            self.chk = {}
            for clave, texto in (("cpu", t("Procesador")), ("ram", t("Memoria RAM")), ("disco", t("Disco")),
                               ("red", t("Velocidad de red"))):
                c = ctk.CTkCheckBox(o, text=texto, command=act)
                c.select()
                c.pack(anchor="w", pady=3)
                self.chk[clave] = c
            titulo(t("Unidad de disco"))
            self.unidad = ctk.CTkEntry(o, width=80)
            self.unidad.insert(0, "C:")
            self.unidad.pack(anchor="w")
            self.unidad.bind("<KeyRelease>", act)
            titulo(t("Título de la tarjeta"))
            self.titulo_sis = ctk.CTkEntry(o)
            self.titulo_sis.insert(0, t("Sistema"))
            self.titulo_sis.pack(fill="x")
            self.titulo_sis.bind("<KeyRelease>", act)

        elif tipo == "Accesos":
            titulo(t("Botones"))
            self.chk_accesos = []
            for i, acceso in enumerate(plantillas.CATALOGO_ACCESOS):
                c = ctk.CTkCheckBox(o, text=tv(acceso.nombre), command=act)
                if i < 6:
                    c.select()
                c.pack(anchor="w", pady=2)
                self.chk_accesos.append((c, acceso))
            titulo(t("Tus programas"))
            self.marco_programas = ctk.CTkFrame(o, fg_color="transparent")
            self.marco_programas.pack(fill="x")
            ctk.CTkButton(o, text=t("+ Agregar programa…"), fg_color="transparent", border_width=1,
                          command=self._agregar_programa).pack(anchor="w", pady=6)
            self._pintar_programas()

        elif tipo == "Nota":
            titulo(t("Título"))
            self.titulo_nota = ctk.CTkEntry(o)
            self.titulo_nota.insert(0, t("Pendientes"))
            self.titulo_nota.pack(fill="x")
            self.titulo_nota.bind("<KeyRelease>", act)
            titulo(t("Texto"))
            self.texto_nota = ctk.CTkTextbox(o, height=140)
            self.texto_nota.insert("1.0", t("• Revisar correo\n• Llamar a …"))
            self.texto_nota.pack(fill="x")
            self.texto_nota.bind("<KeyRelease>", act)
        self.actualizar()

    def _agregar_programa(self):
        ruta = filedialog.askopenfilename(parent=self, title=t("Elige un programa"),
                                          filetypes=[(t("Programas y accesos directos"), "*.exe *.lnk *.bat *.url"),
                                                     (t("Todos los archivos"), "*.*")])
        if ruta:
            self.programas.append(plantillas.acceso_a_programa(ruta))
            self._pintar_programas()
            self.actualizar()

    def _pintar_programas(self):
        for w in self.marco_programas.winfo_children():
            w.destroy()
        if not self.programas:
            ctk.CTkLabel(self.marco_programas, text=t("Ninguno todavía."), text_color=GRIS).pack(anchor="w")
        for prog in self.programas:
            f = ctk.CTkFrame(self.marco_programas, fg_color="transparent")
            f.pack(fill="x", pady=1)
            ctk.CTkLabel(f, text=prog.nombre, anchor="w").pack(side="left")
            ctk.CTkButton(f, text=t("Quitar"), width=60, height=24, fg_color="transparent", border_width=1,
                          command=lambda p=prog: (self.programas.remove(p), self._pintar_programas(),
                                                  self.actualizar())).pack(side="right")

    # --- generación
    def generar(self) -> str:
        tipo = desde_mostrado(self.tipo.get(), plantillas.TIPOS)
        if tipo == "Reloj":
            tamano = desde_mostrado(self.tamano.get(), plantillas.TAMANOS_RELOJ)
            return plantillas.reloj(bool(self.saludo.get()), bool(self.fecha.get()), tamano)
        if tipo == "Sistema":
            c = {k: bool(v.get()) for k, v in self.chk.items()}
            return plantillas.sistema(**c, unidad=self.unidad.get(), titulo=self.titulo_sis.get())
        if tipo == "Accesos":
            botones = [a for c, a in self.chk_accesos if c.get()] + self.programas
            return plantillas.accesos(botones)
        return plantillas.nota(self.titulo_nota.get(), self.texto_nota.get("1.0", "end").rstrip())

    def actualizar(self):
        try:
            codigo = self.generar()
        except AttributeError:
            return  # el formulario aún se está construyendo
        self.codigo.configure(state="normal")
        self.codigo.delete("1.0", "end")
        self.codigo.insert("1.0", codigo)
        self.codigo.configure(state="disabled")

    def crear(self):
        tema = _nombre_valido(self.tema.get())
        nombre = _nombre_valido(self.nombre.get())
        if not tema or not nombre:
            messagebox.showerror(t("Falta información"), t("Escribe un nombre de tema y de widget."), parent=self)
            return
        carpeta_tema = ruta_skins() / tema
        archivo = carpeta_tema / nombre / f"{nombre}.ini"
        es_nuevo = not archivo.exists()
        if not es_nuevo and not messagebox.askyesno(
                t("Ya existe"), t("Ya hay un widget «{nombre}» en el tema «{tema}».\n¿Quieres reemplazarlo?",
                                  nombre=nombre, tema=tema), parent=self):
            return

        plantillas.asegurar_estructura(carpeta_tema)
        escribir_texto(archivo, self.generar(), UTF16)
        config = f"{tema}\\{nombre}"
        rm = self.app.rm
        rm.refrescar_todo()
        rm.aplicar(config, archivo.name)
        if es_nuevo:
            ancho = ctypes.windll.user32.GetSystemMetrics(0)
            alto = ctypes.windll.user32.GetSystemMetrics(1)
            rm.mover(config, ancho // 2 - 170, alto // 3)
        self.app.avisar(t("Creando «{nombre}»…", nombre=nombre))
        rm.bang("!Log", f"Estudio de Widgets: creado {config}",
                listo=lambda: self.app.en_ui(lambda: self.app.avisar(
                    t("✔ «{nombre}» creado en el tema «{tema}». Arrástralo en el escritorio para ubicarlo.",
                      nombre=nombre, tema=tema))))


class DialogoExportar(ctk.CTkToplevel):
    """Datos del paquete .rmskin: nombre, autor, versión, qué mostrar al instalar y dónde guardarlo."""
    def __init__(self, padre, app, tema: Tema):
        super().__init__(padre)
        self.app, self.tema = app, tema
        self.ninguno = t("Ningún widget (solo instalar)")
        self.disposicion = t("Todos los encendidos, en su lugar (disposición)")
        self.title(t("Exportar «{nombre}»", nombre=tema.nombre))
        self.geometry("520x640")
        self.resizable(False, False)
        self.transient(padre.winfo_toplevel())

        def etiqueta(texto):
            ctk.CTkLabel(self, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=20, pady=(12, 4))

        def entrada(valor):
            e = ctk.CTkEntry(self, height=32)
            e.insert(0, valor)
            e.pack(fill="x", padx=20)
            return e

        autor = getpass.getuser()
        for archivo in archivos_de_variables(tema.carpeta):
            v = ArchivoVariables(archivo).obtener("Nombre")
            if v and v.valor.strip() and "#" not in v.valor:
                autor = v.valor.strip()
                break
        etiqueta(t("Nombre del paquete"))
        self.nombre = entrada(tema.nombre)
        fila = ctk.CTkFrame(self, fg_color="transparent")
        fila.pack(fill="x", padx=20)
        izq, der = ctk.CTkFrame(fila, fg_color="transparent"), ctk.CTkFrame(fila, fg_color="transparent")
        izq.pack(side="left", fill="x", expand=True, padx=(0, 6))
        der.pack(side="left", fill="x", expand=True, padx=(6, 0))
        ctk.CTkLabel(izq, text=t("Autor"), font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", pady=(12, 4))
        self.autor = ctk.CTkEntry(izq, height=32)
        self.autor.insert(0, autor)
        self.autor.pack(fill="x")
        ctk.CTkLabel(der, text=t("Versión"), font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", pady=(12, 4))
        self.version = ctk.CTkEntry(der, height=32)
        self.version.insert(0, "1.0")
        self.version.pack(fill="x")

        etiqueta(t("Al instalarlo, mostrar"))
        self.cargas = {self.ninguno: None}
        primero = None
        for w in tema.widgets:
            archivo = w.variante_activa or w.variantes[0]
            texto = w.nombre if len(w.variantes) == 1 else f"{w.nombre} ({archivo})"
            self.cargas[texto] = f"{w.config}\\{archivo}"
            if w.activo and primero is None:
                primero = texto
        if any(w.activo for w in tema.widgets):
            self.cargas[self.disposicion] = "disposicion"
        self.carga = ctk.CTkOptionMenu(self, values=list(self.cargas), command=lambda _v: self._nota_carga())
        self.carga.set(primero or (list(self.cargas)[1] if len(self.cargas) > 1 else self.ninguno))
        self.carga.pack(fill="x", padx=20)
        self.nota_carga = ctk.CTkLabel(self, text="", text_color=GRIS, font=(FUENTE, 12), anchor="w", justify="left",
                                       wraplength=470)
        self.nota_carga.pack(fill="x", padx=20, pady=(4, 0))

        etiqueta(t("Guardar en"))
        fila2 = ctk.CTkFrame(self, fg_color="transparent")
        fila2.pack(fill="x", padx=20)
        self.destino = ctk.CTkEntry(fila2, height=32)
        self.destino.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(fila2, text=t("Cambiar…"), width=90, fg_color="transparent", border_width=1,
                      command=self._elegir_destino).pack(side="left", padx=(8, 0))
        self._destino_automatico = True
        self._poner_destino()
        self.nombre.bind("<KeyRelease>", lambda _e: self._poner_destino())
        self.version.bind("<KeyRelease>", lambda _e: self._poner_destino())

        avisos = [t("Incluye toda la carpeta del tema (widgets, @Resources, imágenes y letras). Al actualizar un "
                    "paquete ya instalado, Rainmeter conserva los colores que haya elegido cada persona.")]
        externos = paquetes.plugins_externos(tema.carpeta)
        if externos:
            avisos.append(t("⚠ Usa plugins que no vienen con Rainmeter y no se incluyen: {plugins}. "
                            "Quien lo instale tendrá que tenerlos.", plugins=", ".join(externos)))
        ctk.CTkLabel(self, text="\n\n".join(avisos), text_color=GRIS, font=(FUENTE, 12), anchor="w", justify="left",
                     wraplength=470).pack(fill="x", padx=20, pady=(14, 0))

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(fill="x", padx=20, pady=16, side="bottom")
        ctk.CTkButton(botones, text=t("Exportar"), width=140, font=(FUENTE, 13, "bold"),
                      command=self.exportar).pack(side="right")
        ctk.CTkButton(botones, text=t("Cancelar"), width=100, fg_color="transparent", border_width=1,
                      command=self.destroy).pack(side="right", padx=10)
        self.bind("<Escape>", lambda _e: self.destroy())
        self._nota_carga()
        self.after(150, lambda: (self.lift(), self.focus_force()))

    def _nota_carga(self):
        notas = {self.ninguno: t("Se instala sin abrir nada; luego se enciende desde Rainmeter."),
                 self.disposicion: t("Abre todos los widgets encendidos donde los tienes ahora. Ojo: cargar una "
                                     "disposición cierra los widgets que tenga abiertos quien lo instale.")}
        self.nota_carga.configure(text=notas.get(self.carga.get(), t("Al terminar la instalación se abre este widget.")))

    def _nombre_archivo(self) -> str:
        base = _nombre_valido(self.nombre.get()) or self.tema.nombre
        version = _nombre_valido(self.version.get())
        return f"{base}_{version}.rmskin" if version else f"{base}.rmskin"

    def _poner_destino(self):
        if not self._destino_automatico:
            return
        self.destino.delete(0, "end")
        self.destino.insert(0, str(paquetes.carpeta_escritorio() / self._nombre_archivo()))

    def _elegir_destino(self):
        actual = Path(self.destino.get())
        ruta = filedialog.asksaveasfilename(parent=self, title=t("Guardar paquete"), defaultextension=".rmskin",
                                            initialdir=str(actual.parent), initialfile=actual.name,
                                            filetypes=[(t("Paquete de Rainmeter"), "*.rmskin")])
        if ruta:
            self._destino_automatico = False
            self.destino.delete(0, "end")
            self.destino.insert(0, str(Path(ruta)))

    def exportar(self):
        nombre = self.nombre.get().strip() or self.tema.nombre
        autor = self.autor.get().strip() or getpass.getuser()
        version = self.version.get().strip() or "1.0"
        destino = Path(self.destino.get().strip())
        if destino.suffix.lower() != ".rmskin":
            destino = destino.with_suffix(".rmskin")
        if destino.exists() and self._destino_automatico and not messagebox.askyesno(
                t("Ya existe"), t("Ya hay un archivo «{nombre}» ahí. ¿Reemplazarlo?", nombre=destino.name),
                parent=self):
            return
        carga = self.cargas.get(self.carga.get())
        layout = None
        if carga == "disposicion":
            try:
                layout = paquetes.texto_layout(self.tema.carpeta.name, leer_texto(ruta_configuracion())[0])
            except OSError:
                layout = None
            carga = None
        try:
            paquetes.exportar(self.tema.carpeta, destino, nombre, autor, version, cargar=carga, layout=layout)
            paquetes.leer_rmskin(destino)                 # comprobar que quedó bien hecho
        except (OSError, ValueError) as e:
            messagebox.showerror(t("No se pudo exportar"), str(e), parent=self)
            return
        self.destroy()
        self.app.avisar(t("✔ Paquete creado: {destino}", destino=destino))
        if messagebox.askyesno(t("Paquete listo"),
                               t("Se creó «{nombre}».\n\nCualquiera con Rainmeter lo instala con doble clic. "
                                 "¿Abrir la carpeta donde quedó?", nombre=destino.name), parent=self.app):
            subprocess.Popen(["explorer", "/select,", str(destino)])


class DialogoTemaNuevo(ctk.CTkToplevel):
    """Pide nombre, colores de partida y widgets; luego llama a al_crear(nombre, tipos, carpeta_colores)."""

    def __init__(self, padre, al_crear):
        super().__init__(padre)
        self.title(t("Crear tema nuevo"))
        self.geometry("470x600")
        self.resizable(False, False)
        self.transient(padre.winfo_toplevel())
        self.al_crear = al_crear
        self.temas = listar_temas()

        def etiqueta(texto):
            ctk.CTkLabel(self, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=20, pady=(14, 4))

        etiqueta(t("Nombre del tema"))
        self.nombre = ctk.CTkEntry(self, placeholder_text=t("Ej.: Minimal, Oscuro, Neón…"), height=34)
        self.nombre.pack(fill="x", padx=20)

        etiqueta(t("Colores y letras de partida"))
        con_colores = [tm.nombre for tm in self.temas if archivos_de_variables(tm.carpeta)]
        self.opciones_colores: dict[str, Path | None] = {t("Predeterminados"): None}
        for n in con_colores:
            self.opciones_colores[t("Copiar de «{nombre}»", nombre=n)] = ruta_skins() / n
        self.colores = ctk.CTkOptionMenu(self, values=list(self.opciones_colores))
        self.colores.pack(fill="x", padx=20)

        etiqueta(t("Widgets que incluye"))
        self.tipos = []
        for tipo in plantillas.TIPOS:
            c = ctk.CTkCheckBox(self, text=tv(tipo))
            c.select()
            c.pack(anchor="w", padx=24, pady=3)
            self.tipos.append((c, tipo))

        ctk.CTkLabel(self, text=t("Se crea la misma estructura que «Moderno»:\n"
                                  "   @Resources\\Variables.inc   colores y letras\n"
                                  "   @Resources\\Estilos.inc      estilos compartidos\n"
                                  "   @Resources\\Imagenes y Fonts\n"
                                  "   una carpeta por widget (Reloj\\Reloj.ini…)"),
                     text_color=GRIS, font=(FUENTE, 12), justify="left", anchor="w").pack(fill="x", padx=20, pady=(14, 0))
        self.error = ctk.CTkLabel(self, text="", text_color="#f87171", anchor="w")
        self.error.pack(fill="x", padx=20, pady=(6, 0))

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(fill="x", padx=20, pady=14, side="bottom")
        ctk.CTkButton(botones, text=t("Crear tema"), width=150, font=(FUENTE, 13, "bold"),
                      command=self._crear).pack(side="right")
        ctk.CTkButton(botones, text=t("Cancelar"), width=100, fg_color="transparent", border_width=1,
                      command=self.destroy).pack(side="right", padx=10)
        self.bind("<Return>", lambda _e: self._crear())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(150, self._enfocar)

    def _enfocar(self):
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.nombre.focus_set()

    def _crear(self):
        nombre = _nombre_valido(self.nombre.get())
        if not nombre or nombre.startswith("@"):
            self.error.configure(text=t("Escribe un nombre para el tema."))
            return
        if (ruta_skins() / nombre).exists():
            self.error.configure(text=t("Ya existe un tema llamado «{nombre}». Elige otro nombre.", nombre=nombre))
            return
        tipos = [tipo for c, tipo in self.tipos if c.get()]
        colores = self.opciones_colores.get(self.colores.get())
        self.destroy()
        self.al_crear(nombre, tipos, colores)


# ----------------------------------------------------- Editor de código
class PaginaEditor(Pagina):
    EXTENSIONES = (".ini", ".inc", ".lua")
    def __init__(self, padre, app):
        super().__init__(padre, app)
        self.ayuda_inicial = t("Pon el cursor en una línea y aquí verás qué hace. Mientras escribes aparecen "
                               "sugerencias (Tab o Enter para aceptar); Ctrl+Espacio las pide a mano.")
        _titulo(self, t("Editor de código"),
                t("Edita el código de tus widgets. Ctrl+S guarda y lo ves al instante en el escritorio; "
                  "antes de guardar se hace una copia de seguridad."))
        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=28, pady=(0, 6))
        cuerpo.grid_columnconfigure(1, weight=1)
        cuerpo.grid_rowconfigure(0, weight=1)

        # --- archivos
        lateral = ctk.CTkFrame(cuerpo, width=230, corner_radius=14)
        lateral.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
        lateral.grid_propagate(False)
        ctk.CTkLabel(lateral, text=t("Tema"), font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(12, 4))
        self.menu_tema = ctk.CTkOptionMenu(lateral, values=["—"], command=lambda _t: self._cambiar_tema())
        self.menu_tema.pack(fill="x", padx=14)
        ctk.CTkLabel(lateral, text=t("Archivos"), font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=14, pady=(14, 4))
        self.lista = ctk.CTkScrollableFrame(lateral, fg_color="transparent")
        self.lista.pack(fill="both", expand=True, padx=6, pady=(0, 10))

        # --- editor
        der = ctk.CTkFrame(cuerpo, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew")
        barra = ctk.CTkFrame(der, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 8))
        self.nombre_archivo = ctk.CTkLabel(barra, text="", font=(FUENTE, 15, "bold"), anchor="w")
        self.nombre_archivo.pack(side="left")
        self.indicador = ctk.CTkLabel(barra, text="", text_color="#fbbf24", font=(FUENTE, 12))
        self.indicador.pack(side="left", padx=8)
        ctk.CTkButton(barra, text=t("Guardar y aplicar  (Ctrl+S)"), width=200, font=(FUENTE, 13, "bold"),
                      command=self.guardar).pack(side="right")
        acciones = ctk.CTkFrame(der, fg_color="transparent")
        acciones.pack(fill="x", pady=(0, 8))
        self.buscar = ctk.CTkEntry(acciones, placeholder_text=t("Buscar…  (Ctrl+F)"), width=220)
        self.buscar.pack(side="left")
        ctk.CTkButton(acciones, text=t("Deshacer cambios"), width=130, fg_color="transparent", border_width=1,
                      command=self.deshacer).pack(side="right")
        ctk.CTkButton(acciones, text=t("Respaldos…"), width=100, fg_color="transparent", border_width=1,
                      command=self.ver_respaldos).pack(side="right", padx=8)
        ctk.CTkButton(acciones, text=t("Ver en el lienzo"), width=120, fg_color="transparent", border_width=1,
                      command=self._ver_en_lienzo).pack(side="right")
        self.buscar.bind("<Return>", lambda _e: self._buscar())

        self.editor = EditorCodigo(der, al_cambiar=self._al_cambiar, al_mover=self._mostrar_ayuda)
        self.editor.texto.configure(height=8)
        self.editor.pack(fill="both", expand=True)
        self.ayuda = ctk.CTkLabel(der, text=self.ayuda_inicial, anchor="w", justify="left", wraplength=760,
                                  font=(FUENTE, 13), text_color=("#1d4ed8", "#93c5fd"))
        self.ayuda.pack(fill="x", pady=(8, 0))

        # --- panel de problemas
        panel = ctk.CTkFrame(der, corner_radius=10)
        panel.pack(fill="x", pady=(8, 0))
        cabecera = ctk.CTkFrame(panel, fg_color="transparent")
        cabecera.pack(fill="x", padx=12, pady=(8, 0))
        ctk.CTkLabel(cabecera, text=t("Problemas"), font=(FUENTE, 13, "bold")).pack(side="left")
        self.resumen_problemas = ctk.CTkLabel(cabecera, text="", text_color=GRIS)
        self.resumen_problemas.pack(side="left", padx=10)
        self.lista_problemas = ctk.CTkScrollableFrame(panel, height=92, fg_color="transparent")
        self.lista_problemas._scrollbar.configure(height=92)   # si no, la barra pide ~200 px y agranda el panel
        self.lista_problemas.pack(fill="x", padx=4, pady=(0, 6))
        self.problemas_rainmeter: list[Problema] = []
        self._revision_pendiente = None
        self._registro_revisado = False

        for campo in (self.editor.texto, self.buscar):
            for tecla in ("<Control-s>", "<Control-S>"):
                campo.bind(tecla, lambda _e: (self.guardar(), "break")[1])
            for tecla in ("<Control-f>", "<Control-F>"):
                campo.bind(tecla, lambda _e: (self.buscar.focus_set(), "break")[1])

        self.temas: dict[str, Tema] = {}
        self.ruta: Path | None = None
        self.original = ""
        self.codificacion = UTF16
        self.editor.habilitar(False)

    # --- estado
    @property
    def modificado(self) -> bool:
        return self.ruta is not None and self.editor.obtener() != self.original

    def _actualizar_indicador(self):
        self.indicador.configure(text=t("● sin guardar") if self.modificado else "")

    def _al_cambiar(self):
        self._actualizar_indicador()
        if self._revision_pendiente:
            self.after_cancel(self._revision_pendiente)
        self._revision_pendiente = self.after(400, self.revisar)

    def _mostrar_ayuda(self, linea: str, fila: int | None = None):
        problemas = self.editor.problemas_en(fila) if fila is not None else []
        if problemas:
            p = sorted(problemas, key=lambda x: x.severidad != ERROR)[0]
            es_error = p.severidad == ERROR
            self.ayuda.configure(text=("⛔  " if es_error else "⚠  ") + p.mensaje,
                                 text_color="#f87171" if es_error else "#fbbf24")
        else:
            self.ayuda.configure(text=ayuda_para(linea) or self.ayuda_inicial, text_color=("#1d4ed8", "#93c5fd"))

    # --- problemas
    def revisar(self):
        """Busca errores en el código (sin ejecutarlo) y los junta con los que reportó Rainmeter."""
        self._revision_pendiente = None
        if self.ruta is None:
            return
        lineas = self.editor.obtener().split("\n")
        vars_incluidas, secciones_incluidas, problemas = self._incluidos(lineas)
        variables = list(self.editor.variables_externas) + vars_incluidas
        problemas += analizar_codigo(lineas, variables, secciones_incluidas,
                                     es_include=self.ruta.suffix.lower() == ".inc")
        # lo que reporta Rainmeter, salvo que el editor ya haya marcado un error en esa misma línea
        con_error = {p.linea for p in problemas if p.severidad == ERROR}
        problemas += [p for p in self.problemas_rainmeter if p.linea < len(lineas) and p.linea not in con_error]
        problemas.sort(key=lambda p: (p.linea, p.severidad != ERROR))
        self.editor.marcar_problemas(problemas)
        self._pintar_problemas(problemas)
        fila = int(self.editor.texto.index("insert").split(".")[0]) - 1
        self._mostrar_ayuda(self.editor.texto.get("insert linestart", "insert lineend"), fila)
        return problemas

    def _incluidos(self, lineas):
        """Variables y secciones de los archivos @Include (para no marcarlas como inexistentes)."""
        variables, secciones, problemas = [], [], []
        carpeta = self._carpeta_tema()
        reemplazos = {"#@#": (carpeta / "@Resources") if carpeta else None, "#CURRENTPATH#": self.ruta.parent,
                      "#ROOTCONFIGPATH#": carpeta, "#SKINSPATH#": ruta_skins()}
        for i, l in enumerate(lineas):
            m = re.match(r"^\s*@Include\d*\s*=\s*(.+?)\s*$", l, re.IGNORECASE)
            if not m:
                continue
            ruta = m.group(1).strip('"')
            for var, valor in reemplazos.items():
                if valor is not None:
                    ruta = re.sub(re.escape(var), lambda _m, v=valor: str(v) + "\\", ruta, flags=re.IGNORECASE)
            if "#" in ruta:
                continue                     # usa otras variables: no se puede resolver aquí
            archivo = Path(ruta) if Path(ruta).is_absolute() else self.ruta.parent / ruta
            try:
                texto, _ = leer_texto(archivo)
            except OSError:
                problemas.append(Problema(i, 0, len(l), ERROR,
                                          t("No encuentro el archivo incluido «{ruta}». Revisa la ruta.",
                                            ruta=m.group(1))))
                continue
            incluidas = texto.splitlines()
            variables += list(variables_locales(incluidas))
            secciones += [x.strip()[1:-1] for x in incluidas if re.match(r"^\s*\[[^\]]+\]\s*$", x)]
        return variables, secciones, problemas

    def _pintar_problemas(self, problemas):
        for w in self.lista_problemas.winfo_children():
            w.destroy()
        errores = sum(p.severidad == ERROR for p in problemas)
        avisos = len(problemas) - errores
        if not problemas:
            self.resumen_problemas.configure(text=t("✔ Sin problemas detectados"), text_color="#34d399")
            return
        partes = []
        if errores:
            partes.append(t("{n} errores", n=errores) if errores > 1 else t("{n} error", n=errores))
        if avisos:
            partes.append(t("{n} avisos", n=avisos) if avisos > 1 else t("{n} aviso", n=avisos))
        self.resumen_problemas.configure(text=" · ".join(partes) + t("   (clic para ir a la línea)"),
                                         text_color="#f87171" if errores else "#fbbf24")
        for p in problemas[:100]:
            es_error = p.severidad == ERROR
            origen = "   · Rainmeter" if p.origen == "rainmeter" else ""
            ctk.CTkButton(self.lista_problemas, text=t("{icono}  Línea {linea}:  {mensaje}{origen}", icono="⛔" if es_error else "⚠",
                                                    linea=p.linea + 1, mensaje=p.mensaje, origen=origen),
                          anchor="w", height=24, font=(FUENTE, 12), fg_color="transparent",
                          hover_color=("gray80", "gray25"), text_color="#f87171" if es_error else "#fbbf24",
                          command=lambda f=p.linea: (self.editor.ir_a_linea(f + 1), self.editor.texto.focus_set())
                          ).pack(fill="x")

    def _errores_actuales_de_rainmeter(self) -> list[Problema]:
        """Errores que Rainmeter registró la última vez que cargó este widget."""
        if self.ruta is None or self.ruta.suffix.lower() != ".ini":
            return []
        relativo = str(self.ruta.relative_to(ruta_skins()))
        entradas = registro.leer_desde(max(0, registro.posicion() - 400_000))
        ultima_carga = max((i for i, e in enumerate(entradas)
                            if e.nivel == "NOTE" and e.archivo.lower() == relativo.lower()
                            and "refreshing" in e.mensaje.lower()), default=None)
        if ultima_carga is None:
            return []                       # el widget no se ha cargado recientemente
        return registro.problemas_de(entradas[ultima_carga + 1:], relativo, self.editor.obtener().split("\n"))

    def _leer_registro_tras_guardar(self, posicion: int, ruta: Path):
        if ruta != self.ruta:
            return
        relativo = str(ruta.relative_to(ruta_skins()))
        self.problemas_rainmeter = registro.problemas_de(registro.leer_desde(posicion), relativo,
                                                         self.editor.obtener().split("\n"))
        problemas = self.revisar() or []
        errores = sum(p.severidad == ERROR for p in problemas)
        if errores:
            if errores > 1:
                self.app.avisar(t("⚠ Guardado y recargado, pero hay {n} errores: revisa «Problemas».", n=errores))
            else:
                self.app.avisar(t("⚠ Guardado y recargado, pero hay 1 error: revisa «Problemas»."))

    def puede_salir(self) -> bool:
        if not self.modificado:
            return True
        r = messagebox.askyesnocancel(t("Cambios sin guardar"),
                                      t("¿Guardar los cambios de «{nombre}» antes de salir?", nombre=self.ruta.name),
                                      parent=self)
        if r is None:
            return False
        if r:
            self.guardar()
        else:
            self.editor.poner(self.original)
            self._actualizar_indicador()
        return True

    def olvidar(self, rutas: list[Path]):
        """Cierra el archivo abierto si está entre lo que se va a eliminar."""
        if self.ruta and any(self.ruta == r or r in self.ruta.parents for r in rutas):
            self.ruta, self.original = None, ""
            self.editor.poner("")
            self.editor.habilitar(False)
            self.nombre_archivo.configure(text="")
            self.problemas_rainmeter = []
            self._pintar_problemas([])
            self._actualizar_indicador()

    # --- navegación
    def al_mostrar(self, ruta: Path | None = None, **kwargs):
        if not self._registro_revisado and self.app.rm.instalado:
            self._registro_revisado = True
            if not registro.registro_activo():
                registro.activar(self.app.rm)
                self.app.avisar(t("Activé el registro de errores de Rainmeter para mostrarte sus mensajes aquí."))
        self.temas = {tm.nombre: tm for tm in listar_temas()}
        self.menu_tema.configure(values=list(self.temas) or ["—"])
        if ruta is not None and Path(ruta) != self.ruta:
            if not self.puede_salir():
                return
            self.menu_tema.set(Path(ruta).relative_to(ruta_skins()).parts[0])
            self.abrir(Path(ruta), preguntar=False)
            return
        if self.menu_tema.get() not in self.temas and self.temas:
            self.menu_tema.set("Moderno" if "Moderno" in self.temas else next(iter(self.temas)))
        self._cargar_lista()
        if self.ruta is None or not self.ruta.exists():
            archivos = self._archivos()
            if archivos:
                self.abrir(archivos[0], preguntar=False)
        elif not self.modificado:
            try:
                en_disco = leer_texto(self.ruta)[0].replace("\r\n", "\n")
            except OSError:
                en_disco = self.original
            if en_disco != self.original:
                self.abrir(self.ruta, preguntar=False)        # se cambió en otra pestaña (el lienzo)

    def _carpeta_tema(self) -> Path | None:
        tema = self.temas.get(self.menu_tema.get())
        return tema.carpeta if tema else None

    def _archivos(self) -> list[Path]:
        carpeta = self._carpeta_tema()
        if not carpeta:
            return []
        return sorted((p for p in carpeta.rglob("*") if p.suffix.lower() in self.EXTENSIONES),
                      key=lambda p: (p.parent != carpeta / "@Resources", str(p).lower()))

    def _cambiar_tema(self):
        if not self.puede_salir():
            return
        archivos = self._archivos()
        if archivos:
            self.abrir(archivos[0], preguntar=False)
        else:
            self._cargar_lista()

    def _cargar_lista(self):
        for w in self.lista.winfo_children():
            w.destroy()
        carpeta = self._carpeta_tema()
        for archivo in self._archivos():
            actual = archivo == self.ruta
            ctk.CTkButton(self.lista, text=str(archivo.relative_to(carpeta)), anchor="w", height=30, font=(FUENTE, 13),
                          fg_color=("gray75", "gray25") if actual else "transparent",
                          text_color=("gray10", "gray90"), hover_color=("gray80", "gray30"),
                          command=lambda a=archivo: self.abrir(a)).pack(fill="x", pady=1)

    def abrir(self, ruta: Path, preguntar: bool = True):
        if preguntar and ruta != self.ruta and not self.puede_salir():
            return
        try:
            texto, self.codificacion = leer_texto(ruta)
        except OSError as e:
            messagebox.showerror(t("No se pudo abrir"), str(e), parent=self)
            return
        self.ruta = Path(ruta)
        self.original = texto.replace("\r\n", "\n")
        self._preparar_autocompletado()
        self.editor.habilitar(True)
        self.editor.poner(self.original)
        carpeta = self._carpeta_tema()
        self.nombre_archivo.configure(text=str(self.ruta.relative_to(carpeta)) if carpeta else self.ruta.name)
        self._actualizar_indicador()
        self._cargar_lista()
        self.problemas_rainmeter = self._errores_actuales_de_rainmeter()
        self.revisar()

    def _preparar_autocompletado(self):
        """Le pasa al editor las variables del tema (#ColorAcento#…) y las letras instaladas."""
        nombres = {}
        carpeta = self._carpeta_tema()
        for archivo in (archivos_de_variables(carpeta) if carpeta else []):
            try:
                nombres.update({v.clave: v.valor for v in ArchivoVariables(archivo).variables})
            except OSError:
                pass
        self.editor.variables_externas = nombres
        if self.editor.fuentes is None:
            self.editor.fuentes = sorted({f for f in tkfont.families(self) if not f.startswith("@")}, key=str.lower)

    # --- acciones
    def guardar(self):
        if self.ruta is None:
            return
        contenido = self.editor.obtener()
        if contenido != self.original:
            respaldos.respaldar(self.ruta, ruta_skins())
            escribir_texto(self.ruta, contenido, self.codificacion)
            self.original = contenido
            self._actualizar_indicador()
        self.problemas_rainmeter = []          # los de antes ya no aplican; se vuelven a leer tras recargar
        self.revisar()
        self._aplicar_en_escritorio()

    def _aplicar_en_escritorio(self):
        relativo = self.ruta.relative_to(ruta_skins())
        if self.ruta.suffix.lower() == ".ini" and "@" not in str(relativo.parent):
            posicion, ruta = registro.posicion(), self.ruta
            self.app.rm.aplicar(str(relativo.parent), self.ruta.name,  # si ya estaba activo, lo recarga
                                listo=lambda: self.app.en_ui(
                                    lambda: self.after(1500, lambda: self._leer_registro_tras_guardar(posicion, ruta))))
            self.app.avisar(t("✔ Guardado. «{nombre}» recargado en el escritorio.", nombre=self.ruta.stem))
            return
        tema = self.temas.get(relativo.parts[0])
        for w in (tema.widgets if tema else []):
            if w.activo:
                self.app.rm.refrescar(w.config)
        self.app.avisar(t("✔ Guardado. Recargados los widgets activos de «{tema}».", tema=relativo.parts[0]))

    def deshacer(self):
        if not self.modificado:
            self.app.avisar(t("No hay cambios sin guardar."))
            return
        if messagebox.askyesno(t("Deshacer cambios"),
                               t("¿Volver a la última versión guardada? Se perderá lo que escribiste."), parent=self):
            self.editor.poner(self.original)
            self._actualizar_indicador()
            self.app.avisar(t("↩ Cambios deshechos."))

    def _ver_en_lienzo(self):
        if self.ruta is None or self.ruta.suffix.lower() != ".ini" or "@" in str(self.ruta.relative_to(ruta_skins())):
            self.app.avisar(t("El lienzo muestra widgets (.ini); este archivo es de recursos."))
            return
        self.app.mostrar("lienzo", ruta=self.ruta)

    def _buscar(self):
        if not self.editor.buscar(self.buscar.get()):
            self.app.avisar(t("No encontré «{texto}».", texto=self.buscar.get()))

    def ver_respaldos(self):
        if self.ruta is None:
            return
        copias = respaldos.listar(self.ruta, ruta_skins())
        if not copias:
            messagebox.showinfo(t("Respaldos"), t("Este archivo todavía no tiene respaldos.\n"
                                                  "Se crea uno automáticamente cada vez que guardas desde el editor."),
                                parent=self)
            return
        ventana = ctk.CTkToplevel(self)
        ventana.title(t("Respaldos de {nombre}", nombre=self.ruta.name))
        ventana.geometry("420x420")
        ventana.transient(self.winfo_toplevel())
        ctk.CTkLabel(ventana, text=t("Elige una versión anterior. Se carga en el editor;\n"
                                     "luego pulsa «Guardar y aplicar» si quieres conservarla."),
                     justify="left", anchor="w").pack(fill="x", padx=16, pady=(14, 8))
        lista = tk.Listbox(ventana, activestyle="none", borderwidth=0, highlightthickness=0, bg="#2b2b2b",
                           fg="#e5e5e5", selectbackground="#1f6aa5", font=(FUENTE, 12), exportselection=False)
        lista.pack(fill="both", expand=True, padx=16)
        for c in copias:
            partes = c.stem.split("_")
            lista.insert("end", f"  {partes[0]}   {partes[1].replace('-', ':')}" if len(partes) > 1 else c.name)
        lista.selection_set(0)

        def cargar():
            sel = lista.curselection()
            if sel:
                texto, _ = leer_texto(copias[sel[0]])
                self.editor.poner(texto.replace("\r\n", "\n"))
                self._actualizar_indicador()
                self.app.avisar(t("Versión anterior cargada. Pulsa «Guardar y aplicar» para conservarla."))
            ventana.destroy()
        lista.bind("<Double-Button-1>", lambda _e: cargar())
        ctk.CTkButton(ventana, text=t("Cargar en el editor"), command=cargar).pack(pady=12)
        ventana.after(150, lambda: (ventana.lift(), ventana.focus_force(), ventana.grab_set()))


def main():
    _usar_icono_propio()
    App().mainloop()
