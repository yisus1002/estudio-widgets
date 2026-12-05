"""Ventana para elegir un ícono viéndolos, con buscador en español, sin saber códigos."""
from __future__ import annotations

import tkinter as tk

import customtkinter as ctk

from .iconos import CATALOGO, FUENTE_ICONOS, buscar, fuentes_de_iconos, glifos, _normalizar
from .idioma import idioma, t, tv

FUENTE = "Segoe UI"
GRIS = ("gray40", "gray65")
TODOS = "Todos"
TODA_LA_LETRA = "Todos los de la letra"
CON_NOMBRES = {"segoe fluent icons", "segoe mdl2 assets"}      # el catálogo en español vale para estas
GRUPOS = list(dict.fromkeys(i.grupo for i in CATALOGO))
POR_CODIGO = {i.codigo: i for i in CATALOGO}
_GLIFOS: dict[str, tuple[int, ...]] = {}


def glifos_de(familia: str) -> tuple[int, ...]:
    if familia not in _GLIFOS:
        ruta = fuentes_de_iconos().get(familia)
        try:
            _GLIFOS[familia] = glifos(ruta) if ruta else ()
        except (OSError, ValueError, IndexError):
            _GLIFOS[familia] = ()
    return _GLIFOS[familia]


def buscar_mostrado(texto: str) -> list:
    """buscar() en el catálogo en español y, si la interfaz está en inglés, también en los nombres mostrados."""
    lista = buscar(texto)
    palabras = _normalizar(texto).split()
    if idioma() == "es" or not palabras:
        return lista
    vistos = {i.codigo for i in lista}
    propios = [i for i in CATALOGO if i.codigo not in vistos
               and all(p in _normalizar(f"{tv(i.nombre)} {tv(i.grupo)}") for p in palabras)]
    return propios + lista


class SelectorIcono(ctk.CTkToplevel):
    """al_elegir(codigo, familia) se llama al pulsar «Usar este ícono» (o doble clic / Enter)."""

    CW, CH = 92, 84

    def __init__(self, padre, al_elegir, familia: str = FUENTE_ICONOS, codigo: int | None = None):
        super().__init__(padre)
        self.title(t("Elegir ícono"))
        self.geometry("860x620")
        self.minsize(720, 480)
        self.transient(padre.winfo_toplevel())
        self.al_elegir = al_elegir
        oscuro = ctk.get_appearance_mode() == "Dark"
        self.bg, self.fg, self.suave, self.marca = (("#242424", "#f1f5f9", "#94a3b8", "#1f6aa5") if oscuro
                                                    else ("#f8fafc", "#0f172a", "#64748b", "#93c5fd"))
        fuentes = list(fuentes_de_iconos()) or [FUENTE_ICONOS]
        if familia not in fuentes:
            familia = fuentes[0]
        self.grupo = TODOS
        self.items: list[tuple[int, str]] = []
        self.codigo = codigo
        self._columnas = 0

        arriba = ctk.CTkFrame(self, fg_color="transparent")
        arriba.pack(fill="x", padx=16, pady=(16, 8))
        self.buscar = ctk.CTkEntry(arriba, height=36,
                                   placeholder_text=t("Buscar en español: música, carpeta, apagar, wifi, reloj…"))
        self.buscar.pack(side="left", fill="x", expand=True)
        self.buscar.bind("<KeyRelease>", lambda _e: self._llenar())
        ctk.CTkLabel(arriba, text=t("Letra de íconos:"), text_color=GRIS).pack(side="left", padx=(14, 6))
        self.menu_fuente = ctk.CTkOptionMenu(arriba, values=fuentes, width=190, command=lambda _f: self._cambiar_fuente())
        self.menu_fuente.set(familia)
        self.menu_fuente.pack(side="left")

        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=16)
        self.grupos = ctk.CTkScrollableFrame(cuerpo, width=170, corner_radius=10)
        self.grupos.pack(side="left", fill="y", padx=(0, 10))
        marco = ctk.CTkFrame(cuerpo, corner_radius=10)
        marco.pack(side="left", fill="both", expand=True)
        self.canvas = tk.Canvas(marco, bg=self.bg, highlightthickness=0)
        barra = ctk.CTkScrollbar(marco, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y", padx=(0, 4), pady=6)
        self.canvas.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        self.canvas.bind("<Configure>", lambda _e: self._pintar(si_cambia=True))
        self.canvas.bind("<Button-1>", self._clic)
        self.canvas.bind("<Double-Button-1>", lambda e: (self._clic(e), self._aceptar()))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-2 if e.delta > 0 else 2, "units"))

        abajo = ctk.CTkFrame(self, fg_color="transparent")
        abajo.pack(fill="x", padx=16, pady=14)
        self.vista = ctk.CTkLabel(abajo, text="", width=70, height=60, font=(familia, 40))
        self.vista.pack(side="left")
        textos = ctk.CTkFrame(abajo, fg_color="transparent")
        textos.pack(side="left", padx=10)
        self.nombre = ctk.CTkLabel(textos, text=t("Elige un ícono"), font=(FUENTE, 15, "bold"), anchor="w")
        self.nombre.pack(fill="x")
        self.detalle = ctk.CTkLabel(textos, text=t("Clic para verlo · doble clic para usarlo"), text_color=GRIS,
                                    anchor="w")
        self.detalle.pack(fill="x")
        self.boton = ctk.CTkButton(abajo, text=t("Usar este ícono"), width=160, height=36,
                                   font=(FUENTE, 13, "bold"), command=self._aceptar, state="disabled")
        self.boton.pack(side="right")
        ctk.CTkButton(abajo, text=t("Cancelar"), width=100, height=36, fg_color="transparent", border_width=1,
                      command=self.destroy).pack(side="right", padx=10)
        self.bind("<Return>", lambda _e: self._aceptar())
        self.bind("<Escape>", lambda _e: self.destroy())

        self._cambiar_fuente(conservar=True)
        self.after(150, self._traer_al_frente)

    def _traer_al_frente(self):
        self.lift()
        self.focus_force()
        self.buscar.focus_set()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    # ------------------------------------------------------------ datos
    @property
    def familia(self) -> str:
        return self.menu_fuente.get()

    @property
    def con_nombres(self) -> bool:
        return self.familia.lower() in CON_NOMBRES

    def _cambiar_fuente(self, conservar: bool = False):
        if not conservar:
            self.codigo = None
            self.buscar.delete(0, "end")
        self.grupo = TODOS if self.con_nombres else TODA_LA_LETRA
        self._pintar_grupos()
        self._llenar()

    def _pintar_grupos(self):
        for w in self.grupos.winfo_children():
            w.destroy()
        nombres = ([TODOS] + GRUPOS if self.con_nombres else []) + [TODA_LA_LETRA]
        for g in nombres:
            if g == TODA_LA_LETRA:
                texto = t("Todos los de la letra  ({n})", n=len(glifos_de(self.familia)))
            else:
                texto = t("Todos") if g == TODOS else tv(g)      # g sigue en español: es la clave del grupo
            ctk.CTkButton(self.grupos, text=texto, anchor="w", height=28, font=(FUENTE, 12),
                          fg_color=("gray75", "gray30") if g == self.grupo else "transparent",
                          text_color=("gray10", "gray90"), hover_color=("gray80", "gray30"),
                          command=lambda g=g: self._elegir_grupo(g)).pack(fill="x", pady=1)

    def _elegir_grupo(self, grupo):
        self.grupo = grupo
        self.buscar.delete(0, "end")
        self._pintar_grupos()
        self._llenar()

    def _llenar(self):
        texto = self.buscar.get().strip()
        existentes = set(glifos_de(self.familia))
        if self.grupo == TODA_LA_LETRA or not self.con_nombres:
            items = []
            for c in glifos_de(self.familia):
                icono = POR_CODIGO.get(c) if self.con_nombres else None
                items.append((c, tv(icono.nombre) if icono else f"{c:04X}"))
            if texto:
                buscado = _normalizar(texto)
                items = [(c, n) for c, n in items
                         if buscado in _normalizar(n) or buscado.upper() in f"{c:04X}"
                         or (c in POR_CODIGO and self.con_nombres
                             and buscado in _normalizar(f"{POR_CODIGO[c].nombre} {POR_CODIGO[c].palabras}"))]
        else:
            lista = buscar_mostrado(texto) if texto else [i for i in CATALOGO if self.grupo in (TODOS, i.grupo)]
            items = [(i.codigo, tv(i.nombre)) for i in lista if not existentes or i.codigo in existentes]
        self.items = items
        self._pintar()

    # ------------------------------------------------------------ dibujo
    def _pintar(self, si_cambia: bool = False):
        c = self.canvas
        columnas = max(1, c.winfo_width() // self.CW)
        if si_cambia and columnas == self._columnas:
            return
        self._columnas = columnas
        c.delete("all")
        letra = (self.familia, -28)
        for n, (codigo, nombre) in enumerate(self.items):
            x, y = (n % columnas) * self.CW, (n // columnas) * self.CH
            if codigo == self.codigo:
                c.create_rectangle(x + 3, y + 3, x + self.CW - 3, y + self.CH - 3, fill=self.marca, outline="",
                                   tags="marca")
            c.create_text(x + self.CW / 2, y + 32, text=chr(codigo), font=letra, fill=self.fg)
            corto = nombre if len(nombre) <= 13 else nombre[:12] + "…"
            c.create_text(x + self.CW / 2, y + 66, text=corto, font=(FUENTE, 9), fill=self.suave)
        filas = -(-len(self.items) // columnas)
        c.configure(scrollregion=(0, 0, columnas * self.CW, max(filas * self.CH, c.winfo_height())))
        if not self.items:
            c.create_text(20, 20, anchor="nw", fill=self.suave, font=(FUENTE, 12),
                          text=t("No hay íconos con ese nombre. Prueba otra palabra o mira «Todos los de la letra»."))
        self._mostrar()

    def _clic(self, ev):
        col = int(self.canvas.canvasx(ev.x) // self.CW)
        fila = int(self.canvas.canvasy(ev.y) // self.CH)
        n = fila * self._columnas + col
        if 0 <= col < self._columnas and 0 <= n < len(self.items):
            self.codigo = self.items[n][0]
            self._pintar()

    def _mostrar(self):
        if self.codigo is None:
            self.boton.configure(state="disabled")
            return
        icono = POR_CODIGO.get(self.codigo) if self.con_nombres else None
        self.vista.configure(text=chr(self.codigo), font=(self.familia, 40))
        self.nombre.configure(text=tv(icono.nombre) if icono else t("Ícono {codigo}", codigo=f"{self.codigo:04X}"))
        self.detalle.configure(text=t("{familia}  ·  código {codigo}", familia=self.familia,
                                      codigo=f"{self.codigo:04X}")
                                    + (f"  ·  {tv(icono.grupo)}" if icono else ""))
        self.boton.configure(state="normal")

    def _aceptar(self):
        if self.codigo is None:
            return
        codigo, familia = self.codigo, self.familia
        self.destroy()
        self.al_elegir(codigo, familia)
