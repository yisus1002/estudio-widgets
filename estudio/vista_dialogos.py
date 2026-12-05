"""Ventanas pequeñas: crear un widget nuevo desde cero y conectar con IA."""
from __future__ import annotations

import re
import subprocess
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from .rainmeter import ruta_skins

FUENTE = "Segoe UI"
GRIS = ("gray40", "gray65")
TEMA_NUEVO = "＋ Tema nuevo…"
PREDETERMINADOS = "Los predeterminados"
TAMANOS = {"Pequeño   200 × 100": (200, 100), "Mediano   260 × 140": (260, 140),
           "Grande   340 × 220": (340, 220), "Barra ancha   480 × 90": (480, 90),
           "Alto   160 × 320": (160, 320), "Otro tamaño…": None}
_NOMBRE_VALIDO = re.compile(r"[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ _\-]{1,40}")


def validar_nombre(nombre: str, que: str) -> str | None:
    """Mensaje de error, o None si el nombre sirve para una carpeta de Rainmeter."""
    if not nombre:
        return f"Escribe un nombre para el {que}."
    if not _NOMBRE_VALIDO.fullmatch(nombre) or nombre.startswith(("@", " ")) or nombre.endswith(" "):
        return (f"El nombre del {que} solo puede tener letras, números, espacios, «-» y «_» "
                "(hasta 40 caracteres).")
    return None


class DialogoWidgetNuevo(ctk.CTkToplevel):
    """al_crear(tema, nombre, ancho, alto, tarjeta, tema_nuevo, colores_de) -> bool (True = cerrar)."""

    def __init__(self, padre, temas: list[str], tema_actual: str, al_crear):
        super().__init__(padre)
        self.title("Widget nuevo desde cero")
        self.geometry("460x600")
        self.resizable(False, False)
        self.transient(padre.winfo_toplevel())
        self.temas, self.al_crear = temas, al_crear

        ctk.CTkLabel(self, text="Widget nuevo desde cero", font=(FUENTE, 20, "bold"), anchor="w").pack(
            fill="x", padx=22, pady=(20, 0))
        ctk.CTkLabel(self, text="Empiezas con una tarjeta vacía y le agregas piezas en el lienzo.",
                     text_color=GRIS, anchor="w").pack(fill="x", padx=22)

        self._etiqueta("Nombre del widget")
        self.nombre = ctk.CTkEntry(self, placeholder_text="Por ejemplo: Panel, Clima, Musica")
        self.nombre.pack(fill="x", padx=22)

        self._etiqueta("Tema donde guardarlo")
        self.tema = ctk.CTkOptionMenu(self, values=temas + [TEMA_NUEVO], command=lambda _v: self._mostrar_tema_nuevo(),
                                      dynamic_resizing=False)
        self.tema.set(tema_actual if tema_actual in temas else (temas[0] if temas else TEMA_NUEVO))
        self.tema.pack(fill="x", padx=22)
        self.caja_tema = ctk.CTkFrame(self, fg_color="transparent")
        self.nombre_tema = ctk.CTkEntry(self.caja_tema, placeholder_text="Nombre del tema nuevo")
        self.nombre_tema.pack(fill="x", pady=(6, 0))
        ctk.CTkLabel(self.caja_tema, text="Colores y letra de partida", font=(FUENTE, 12), anchor="w").pack(
            fill="x", pady=(6, 0))
        self.colores = ctk.CTkOptionMenu(self.caja_tema, values=[PREDETERMINADOS] + temas, dynamic_resizing=False)
        self.colores.pack(fill="x")
        self.despues_tema = ctk.CTkFrame(self, fg_color="transparent", height=0)
        self.despues_tema.pack(fill="x")

        self._etiqueta("Tamaño")
        self.tamano = ctk.CTkOptionMenu(self, values=list(TAMANOS), command=lambda _v: self._mostrar_tamano(),
                                        dynamic_resizing=False)
        self.tamano.set("Mediano   260 × 140")
        self.tamano.pack(fill="x", padx=22)
        self.caja_tamano = ctk.CTkFrame(self, fg_color="transparent")
        ctk.CTkLabel(self.caja_tamano, text="Ancho").pack(side="left")
        self.ancho = ctk.CTkEntry(self.caja_tamano, width=70)
        self.ancho.insert(0, "300")
        self.ancho.pack(side="left", padx=(6, 14))
        ctk.CTkLabel(self.caja_tamano, text="Alto").pack(side="left")
        self.alto = ctk.CTkEntry(self.caja_tamano, width=70)
        self.alto.insert(0, "160")
        self.alto.pack(side="left", padx=6)
        ctk.CTkLabel(self.caja_tamano, text="px", text_color=GRIS).pack(side="left")
        self.despues_tamano = ctk.CTkFrame(self, fg_color="transparent", height=0)
        self.despues_tamano.pack(fill="x")

        self._etiqueta("Fondo")
        self.tarjeta = tk.BooleanVar(value=True)
        ctk.CTkSwitch(self, text="Tarjeta con los colores del tema", variable=self.tarjeta).pack(fill="x", padx=22)
        ctk.CTkLabel(self, text="Sin tarjeta, solo se ve lo que pongas encima (letras sueltas sobre el "
                                "escritorio).", text_color=GRIS, font=(FUENTE, 11), anchor="w", justify="left",
                     wraplength=410).pack(fill="x", padx=22)

        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(side="bottom", fill="x", padx=22, pady=18)
        ctk.CTkButton(botones, text="Crear y abrir en el lienzo", width=200, font=(FUENTE, 13, "bold"),
                      command=self.crear).pack(side="right")
        ctk.CTkButton(botones, text="Cancelar", width=100, fg_color="transparent", border_width=1,
                      command=self.destroy).pack(side="right", padx=10)
        self.bind("<Return>", lambda _e: self.crear())
        self.bind("<Escape>", lambda _e: self.destroy())
        self._mostrar_tema_nuevo()
        self.after(150, self._traer_al_frente)

    def _etiqueta(self, texto):
        ctk.CTkLabel(self, text=texto, font=(FUENTE, 13, "bold"), anchor="w").pack(fill="x", padx=22, pady=(14, 4))

    def _traer_al_frente(self):
        self.lift()
        self.focus_force()
        self.nombre.focus_set()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _mostrar_tema_nuevo(self):
        if self.tema.get() == TEMA_NUEVO:
            self.caja_tema.pack(fill="x", padx=22, before=self.despues_tema)
        else:
            self.caja_tema.pack_forget()

    def _mostrar_tamano(self):
        if TAMANOS.get(self.tamano.get()) is None:
            self.caja_tamano.pack(fill="x", padx=22, pady=(6, 0), before=self.despues_tamano)
        else:
            self.caja_tamano.pack_forget()

    def crear(self):
        nombre = self.nombre.get().strip()
        tema_nuevo = self.tema.get() == TEMA_NUEVO
        tema = self.nombre_tema.get().strip() if tema_nuevo else self.tema.get()
        error = validar_nombre(nombre, "widget") or (validar_nombre(tema, "tema") if tema_nuevo else None)
        if not error and tema_nuevo and (ruta_skins() / tema).exists():
            error = f"Ya existe un tema llamado «{tema}». Elígelo en la lista o usa otro nombre."
        if not error and not tema_nuevo and (ruta_skins() / tema / nombre).exists():
            error = f"El tema «{tema}» ya tiene un widget «{nombre}». Usa otro nombre."
        tamano = TAMANOS.get(self.tamano.get())
        if not error and tamano is None:
            try:
                tamano = (int(self.ancho.get()), int(self.alto.get()))
                if not (20 <= tamano[0] <= 4000 and 20 <= tamano[1] <= 4000):
                    raise ValueError
            except ValueError:
                error = "El ancho y el alto deben ser números entre 20 y 4000."
        if error:
            messagebox.showwarning("Revisa los datos", error, parent=self)
            return
        colores = self.colores.get()
        colores_de = (ruta_skins() / colores) if (tema_nuevo and colores != PREDETERMINADOS) else None
        if self.al_crear(tema, nombre, tamano[0], tamano[1], self.tarjeta.get(), tema_nuevo, colores_de):
            self.destroy()


class DialogoConectarIA(ctk.CTkToplevel):
    """Conecta el servidor MCP con los programas de IA instalados (o muestra cómo hacerlo a mano)."""

    COLORES = {"conectado": "#34d399", "desactualizado": "#fbbf24", "sin conectar": GRIS, "no instalado": GRIS}
    TEXTOS = {"conectado": "● Conectado", "desactualizado": "● Apunta a otra ubicación",
              "sin conectar": "● Sin conectar", "no instalado": "No está instalado"}

    def __init__(self, padre):
        from . import conexion_ia
        super().__init__(padre)
        self.c = conexion_ia
        self.title("Conectar con IA")
        self.geometry("620x700")
        self.minsize(560, 520)
        self.transient(padre.winfo_toplevel())

        ctk.CTkLabel(self, text="Conectar con IA", font=(FUENTE, 20, "bold"), anchor="w").pack(
            fill="x", padx=22, pady=(20, 0))
        ctk.CTkLabel(self, text="Deja que una IA arme y cambie tus widgets: «hazme un panel con medidores de CPU "
                                "y RAM en verde». El conector corre en tu equipo, sin cuentas ni internet; "
                                "funciona con IA en la nube o con modelos locales.",
                     text_color=GRIS, anchor="w", justify="left", wraplength=570).pack(fill="x", padx=22)

        ctk.CTkButton(self, text="Cerrar", width=100, command=self.destroy).pack(side="bottom", anchor="e",
                                                                               padx=22, pady=14)
        self.cuerpo = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.cuerpo.pack(fill="both", expand=True, padx=12, pady=(10, 0))
        self.filas = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        self.filas.pack(fill="x")
        self._dibujar_clientes()

        self._titulo("Claude Code (terminal)")
        if conexion_ia.claude_code_disponible():
            ctk.CTkButton(self.cuerpo, text="Conectar con Claude Code", width=200,
                          command=self._claude_code).pack(anchor="w", padx=10, pady=(0, 6))
            self._nota("O ejecuta tú mismo este comando:")
        else:
            self._nota("Ejecuta este comando en una terminal:")
        self._copiable(conexion_ia.comando_claude_code(), alto=66)

        self._titulo("Otros programas (VS Code, Jan, Windsurf, Open WebUI…)")
        self._nota("Pega esto en su configuración de servidores MCP. Con modelos locales, el programa que los "
                   "corre debe aceptar MCP y el modelo debe saber usar herramientas.")
        self._copiable(conexion_ia.fragmento_json(), alto=190)

        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(150, self._traer_al_frente)

    def _traer_al_frente(self):
        self.lift()
        self.focus_force()
        self.cuerpo._parent_canvas.yview_moveto(0)

    def _titulo(self, texto, padre=None):
        ctk.CTkLabel(padre or self.cuerpo, text=texto, font=(FUENTE, 14, "bold"), anchor="w").pack(
            fill="x", padx=10, pady=(16, 4))

    def _nota(self, texto, padre=None):
        ctk.CTkLabel(padre or self.cuerpo, text=texto, text_color=GRIS, font=(FUENTE, 12), anchor="w",
                     justify="left", wraplength=540).pack(fill="x", padx=10, pady=(0, 4))

    def _copiable(self, texto, alto):
        caja = ctk.CTkFrame(self.cuerpo, fg_color="transparent")
        caja.pack(fill="x", padx=10)
        t = ctk.CTkTextbox(caja, height=alto, font=("Consolas", 12), wrap="char")
        t.insert("1.0", texto)
        t.configure(state="disabled")
        t.pack(side="left", fill="x", expand=True)
        boton = ctk.CTkButton(caja, text="Copiar", width=70)
        boton.configure(command=lambda: self._copiar(texto, boton))
        boton.pack(side="left", anchor="n", padx=(6, 0))

    def _copiar(self, texto, boton):
        self.clipboard_clear()
        self.clipboard_append(texto)
        boton.configure(text="✔")
        self.after(1200, lambda: boton.winfo_exists() and boton.configure(text="Copiar"))

    def _dibujar_clientes(self):
        for hijo in self.filas.winfo_children():
            hijo.destroy()
        self._titulo("Programas de IA en este equipo", self.filas)
        for cliente in self.c.clientes():
            estado = cliente.estado
            fila = ctk.CTkFrame(self.filas)
            fila.pack(fill="x", padx=10, pady=3)
            ctk.CTkLabel(fila, text=cliente.nombre, font=(FUENTE, 13, "bold"), anchor="w", width=200).pack(
                side="left", padx=12, pady=10)
            ctk.CTkLabel(fila, text=self.TEXTOS[estado], text_color=self.COLORES[estado], anchor="w").pack(
                side="left")
            if estado == "conectado":
                ctk.CTkButton(fila, text="Quitar", width=80, fg_color="transparent", border_width=1,
                              command=lambda cl=cliente: self._quitar(cl)).pack(side="right", padx=10)
            elif estado != "no instalado":
                ctk.CTkButton(fila, text="Actualizar" if estado == "desactualizado" else "Conectar", width=100,
                              command=lambda cl=cliente: self._conectar(cl)).pack(side="right", padx=10)
        if self.c.ollama_instalado():
            self._nota("Ollama está instalado: sus modelos no se conectan solos, se usan desde VS Code o Continue "
                       "(conéctalos arriba) o con «ollama launch claude». Elige uno de 7B o más que sepa usar "
                       "herramientas, como qwen2.5-coder:7b; los de 1 a 3B suelen equivocarse.", self.filas)

    def _conectar(self, cliente):
        if not messagebox.askyesno("Conectar con IA", f"¿Agregar Estudio de Widgets a {cliente.nombre}?\n\n"
                                   f"Se añade una entrada en:\n{cliente.config}\n\nEl resto de su configuración "
                                   "no cambia y antes se guarda una copia.", parent=self):
            return
        try:
            self.c.conectar(cliente)
        except (self.c.ErrorConexion, OSError) as e:
            messagebox.showerror("Conectar con IA", str(e), parent=self)
            return
        self._dibujar_clientes()
        messagebox.showinfo("Conectar con IA", f"Listo. {cliente.reiniciar}\n\nLuego pídele, por ejemplo: "
                            "«Hazme un widget con medidores de CPU y RAM».", parent=self)

    def _quitar(self, cliente):
        if not messagebox.askyesno("Conectar con IA", f"¿Quitar Estudio de Widgets de {cliente.nombre}?",
                                   parent=self):
            return
        try:
            self.c.desconectar(cliente)
        except (self.c.ErrorConexion, OSError) as e:
            messagebox.showerror("Conectar con IA", str(e), parent=self)
            return
        self._dibujar_clientes()

    def _claude_code(self):
        try:
            salida = self.c.conectar_claude_code()
        except (self.c.ErrorConexion, OSError, subprocess.TimeoutExpired) as e:
            messagebox.showerror("Conectar con IA", str(e), parent=self)
            return
        messagebox.showinfo("Conectar con IA", (salida + "\n\n" if salida else "") +
                            "Listo. Abre una sesión nueva de Claude Code para usarlo.", parent=self)
