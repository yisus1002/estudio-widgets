"""Íconos para los widgets, sin tener que saber códigos.

Rainmeter dibuja un ícono como una letra de una fuente de íconos: FontFace=Segoe Fluent Icons y
Text=[\\xE8B7]. Aquí:
- se leen las fuentes de íconos instaladas y, de su tabla de caracteres (cmap), qué íconos traen;
- hay un catálogo con nombres y palabras en español para buscarlos («carpeta», «música», «apagar»…).
"""
from __future__ import annotations

import os
import struct
import unicodedata
import winreg
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from . import idioma
from .idioma import tv

FUENTE_ICONOS = "Segoe Fluent Icons"
# fuentes que trae Windows: no hace falta copiarlas al tema
FUENTES_DE_WINDOWS = {"segoe fluent icons", "segoe mdl2 assets", "segoe ui symbol", "holo mdl2 assets",
                      "webdings", "wingdings", "wingdings 2", "wingdings 3", "symbol", "marlett"}
_PALABRAS_FUENTE = ("icon", "mdl2", "awesome", "material", "glyph", "symbol", "wingding", "webding")


# ------------------------------------------------------------------ catálogo en español
@dataclass(frozen=True)
class Icono:
    codigo: int
    nombre: str
    palabras: str = ""
    grupo: str = "General"

    @property
    def texto_rainmeter(self) -> str:
        return f"[\\x{self.codigo:04X}]"


def _c(grupo, filas):
    return [Icono(int(c, 16), n, p, grupo) for c, n, p in filas]


CATALOGO: list[Icono] = (
    _c("Sistema", [
        ("E713", "Configuración", "ajustes engranaje opciones preferencias"),
        ("E7E8", "Apagar", "encendido power energía salir"),
        ("E770", "Sistema", "computador pc equipo monitor"),
        ("E7F4", "Monitor", "pantalla tv televisor display"),
        ("E7F8", "Portátil", "laptop computador notebook"),
        ("E765", "Teclado", "escribir teclas"),
        ("E962", "Mouse", "ratón cursor"),
        ("E950", "Procesador", "cpu chip componente hardware"),
        ("EEA1", "Memoria", "ram chip hardware"),
        ("EDA2", "Disco duro", "almacenamiento hdd disco unidad"),
        ("E83F", "Batería", "pila carga energía"),
        ("E945", "Rayo", "energía carga velocidad eléctrico"),
        ("E9D9", "Diagnóstico", "rendimiento gráfica monitor actividad"),
        ("EC4A", "Velocidad", "rápido rendimiento velocímetro"),
        ("E72E", "Candado", "bloquear seguridad cerrar privado"),
        ("E785", "Desbloquear", "candado abierto seguridad"),
        ("E7BA", "Advertencia", "alerta peligro cuidado aviso"),
        ("E783", "Error", "fallo problema cruz"),
        ("E946", "Información", "info ayuda detalles"),
        ("E897", "Ayuda", "pregunta interrogación soporte"),
        ("E90F", "Reparar", "herramienta llave arreglar mantenimiento"),
        ("E8AB", "Cambiar", "intercambiar alternar switch"),
        ("E74C", "Apps", "aplicaciones programas cuadrícula"),
        ("E71D", "Todas las apps", "lista aplicaciones programas"),
        ("E7FC", "Juegos", "mando control videojuego gaming"),
        ("E756", "Terminal", "consola comando cmd powershell"),
        ("E943", "Código", "programación desarrollo html"),
    ])
    + _c("Archivos", [
        ("E8B7", "Carpeta", "directorio explorador archivos"),
        ("E838", "Carpeta abierta", "directorio explorar"),
        ("E8F4", "Nueva carpeta", "crear directorio"),
        ("E8A5", "Documento", "archivo página texto"),
        ("E7C3", "Página", "hoja documento"),
        ("E8E5", "Abrir archivo", "documento abrir"),
        ("E74E", "Guardar", "disquete salvar"),
        ("E896", "Descargar", "descargas bajar"),
        ("E898", "Subir", "cargar upload"),
        ("E74D", "Papelera", "eliminar borrar basura"),
        ("E8C8", "Copiar", "duplicar"),
        ("E77F", "Pegar", "portapapeles"),
        ("E8C6", "Cortar", "tijeras"),
        ("E749", "Imprimir", "impresora"),
        ("E723", "Adjuntar", "clip archivo adjunto"),
        ("E8B9", "Imagen", "foto fotografía galería"),
        ("E753", "Nube", "onedrive internet almacenamiento"),
        ("E895", "Sincronizar", "actualizar nube flechas"),
        ("E8F1", "Biblioteca", "libros colección"),
    ])
    + _c("Internet y comunicación", [
        ("E774", "Internet", "globo navegador web mundo"),
        ("E909", "Mundo", "global tierra planeta"),
        ("E701", "Wifi", "inalámbrico red señal"),
        ("E839", "Ethernet", "red cable"),
        ("E968", "Red", "conexión network"),
        ("EC05", "Antena", "torre señal red"),
        ("E702", "Bluetooth", "inalámbrico"),
        ("E709", "Avión", "modo avión vuelo viaje"),
        ("E715", "Correo", "email mail sobre mensaje"),
        ("E8BD", "Mensaje", "chat conversación"),
        ("E8F2", "Chat", "conversación burbujas mensajes"),
        ("E717", "Teléfono", "llamar móvil"),
        ("E716", "Personas", "contactos usuarios grupo"),
        ("E77B", "Contacto", "persona usuario perfil"),
        ("E724", "Enviar", "mandar avión papel"),
        ("E72D", "Compartir", "enviar"),
        ("E71B", "Enlace", "link vínculo url"),
        ("E719", "Tienda", "compras bolsa store"),
    ])
    + _c("Multimedia", [
        ("E768", "Reproducir", "play iniciar música video"),
        ("E769", "Pausa", "pausar detener"),
        ("E71A", "Detener", "stop parar"),
        ("E892", "Anterior", "atrás retroceder pista"),
        ("E893", "Siguiente", "adelante avanzar pista"),
        ("E8B1", "Aleatorio", "mezclar shuffle"),
        ("E8EE", "Repetir", "bucle repeat"),
        ("E767", "Volumen", "sonido altavoz audio"),
        ("E74F", "Silencio", "mute sin sonido"),
        ("E8D6", "Música", "audio nota canción"),
        ("E7F6", "Audífonos", "auriculares música audio"),
        ("E720", "Micrófono", "grabar voz"),
        ("E714", "Video", "película cámara grabar"),
        ("E722", "Cámara", "foto fotografía"),
        ("E790", "Color", "paleta pintura diseño"),
        ("E706", "Brillo", "sol luz pantalla"),
        ("E708", "Luna", "noche no molestar oscuro"),
    ])
    + _c("Acciones", [
        ("E80F", "Inicio", "casa hogar home"),
        ("E721", "Buscar", "lupa encontrar"),
        ("E710", "Agregar", "más sumar nuevo"),
        ("E738", "Quitar", "menos restar"),
        ("E711", "Cerrar", "cancelar equis x"),
        ("E73E", "Listo", "check aceptar correcto visto"),
        ("E70F", "Editar", "lápiz escribir modificar"),
        ("E72C", "Actualizar", "recargar refrescar"),
        ("E7A7", "Deshacer", "volver atrás"),
        ("E7A6", "Rehacer", "adelante"),
        ("E712", "Más", "opciones puntos menú"),
        ("E700", "Menú", "hamburguesa líneas"),
        ("E71C", "Filtro", "embudo filtrar"),
        ("E718", "Fijar", "chincheta anclar pin"),
        ("E734", "Favorito", "estrella"),
        ("E735", "Estrella", "favorito destacado relleno"),
        ("EB51", "Corazón", "me gusta amor favorito"),
        ("E8E1", "Me gusta", "pulgar arriba like"),
        ("E7C1", "Bandera", "marcar reportar"),
        ("E8EC", "Etiqueta", "tag marcar"),
        ("E8A3", "Acercar", "zoom ampliar lupa"),
        ("E71F", "Alejar", "zoom reducir lupa"),
        ("E740", "Pantalla completa", "maximizar expandir"),
        ("E8A7", "Abrir en ventana", "nueva ventana externo"),
        ("E707", "Ubicación", "mapa pin lugar"),
    ])
    + _c("Tiempo", [
        ("E787", "Calendario", "fecha día agenda"),
        ("E823", "Reloj", "hora tiempo reciente"),
        ("E81C", "Historial", "pasado reciente tiempo"),
        ("E916", "Cronómetro", "temporizador tiempo"),
        ("EA8F", "Alarma", "campana despertador notificación"),
    ])
    + _c("Flechas", [
        ("E74A", "Arriba", "flecha subir"),
        ("E74B", "Abajo", "flecha bajar"),
        ("E72B", "Atrás", "flecha izquierda volver"),
        ("E72A", "Adelante", "flecha derecha siguiente"),
        ("E76B", "Izquierda", "chevron anterior"),
        ("E76C", "Derecha", "chevron siguiente"),
        ("E70E", "Pestaña arriba", "chevron subir mostrar"),
        ("E70D", "Pestaña abajo", "chevron bajar desplegar"),
    ])
)


def _normalizar(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")


def _nombres(i: Icono, en_ingles: bool) -> list[str]:
    """Nombre normalizado del ícono; en inglés, también su nombre en inglés."""
    return [_normalizar(i.nombre)] + ([_normalizar(tv(i.nombre))] if en_ingles else [])


def _donde_buscar(i: Icono, en_ingles: bool) -> str:
    """Nombre, palabras y grupo; en inglés se suman los de inglés (y se sigue pudiendo buscar en español)."""
    texto = f"{i.nombre} {i.palabras} {i.grupo}"
    if en_ingles:
        from .traducciones.iconos import PALABRAS
        texto += f" {tv(i.nombre)} {PALABRAS.get(i.nombre, '')} {tv(i.grupo)}"
    return _normalizar(texto)


def buscar(texto: str, catalogo: list[Icono] = CATALOGO) -> list[Icono]:
    """Íconos del catálogo cuyo nombre o palabras contengan todas las palabras buscadas (sin importar tildes).
    Con la interfaz en inglés también vale el nombre y las palabras en inglés («music», «folder»)."""
    palabras = _normalizar(texto).split()
    if not palabras:
        return list(catalogo)
    en_ingles = idioma.idioma() != "es"
    encontrados = [i for i in catalogo if all(p in _donde_buscar(i, en_ingles) for p in palabras)]
    # primero los que lo tienen en el nombre (y, entre ellos, los que empiezan así)
    def orden(i):
        nombres = _nombres(i, en_ingles)
        return (not any(all(p in n for p in palabras) for n in nombres),
                not any(n.startswith(palabras[0]) for n in nombres))
    return sorted(encontrados, key=orden)


def por_codigo(codigo: int) -> Icono | None:
    return next((i for i in CATALOGO if i.codigo == codigo), None)


# ------------------------------------------------------------------ fuentes instaladas
@lru_cache(maxsize=1)
def fuentes_de_iconos() -> dict[str, Path]:
    """Familia → archivo, para las fuentes de íconos instaladas (de Windows y del usuario)."""
    resultado: dict[str, Path] = {}
    claves = [(winreg.HKEY_LOCAL_MACHINE, Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"),
              (winreg.HKEY_CURRENT_USER, Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts")]
    for raiz, carpeta in claves:
        try:
            clave = winreg.OpenKey(raiz, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts")
        except OSError:
            continue
        i = 0
        while True:
            try:
                nombre, archivo, _ = winreg.EnumValue(clave, i)
            except OSError:
                break
            i += 1
            familia = nombre.split(" (")[0].strip()
            if not any(p in familia.lower() for p in _PALABRAS_FUENTE) or familia.lower() == "bookshelf symbol 7":
                continue
            ruta = Path(archivo) if Path(archivo).is_absolute() else carpeta / archivo
            if ruta.suffix.lower() in (".ttf", ".otf") and ruta.is_file():
                resultado.setdefault(familia, ruta)
    orden = sorted(resultado, key=lambda f: (f != FUENTE_ICONOS, f != "Segoe MDL2 Assets", f.lower()))
    return {f: resultado[f] for f in orden}


def es_de_windows(familia: str) -> bool:
    return familia.strip().lower() in FUENTES_DE_WINDOWS


@lru_cache(maxsize=16)
def glifos(ruta: Path) -> tuple[int, ...]:
    """Códigos que la fuente sabe dibujar (leídos de su tabla cmap)."""
    datos = Path(ruta).read_bytes()
    base = 0
    if datos[:4] == b"ttcf":                       # colección: usar la primera fuente
        base = struct.unpack(">I", datos[12:16])[0]
    num_tablas = struct.unpack(">H", datos[base + 4:base + 6])[0]
    cmap = None
    for t in range(num_tablas):
        reg = base + 12 + 16 * t
        if datos[reg:reg + 4] == b"cmap":
            cmap = struct.unpack(">I", datos[reg + 8:reg + 12])[0]
    if cmap is None:
        return ()
    n = struct.unpack(">H", datos[cmap + 2:cmap + 4])[0]
    subtablas = {}
    for k in range(n):
        plataforma, codificacion, desplazamiento = struct.unpack(">HHI", datos[cmap + 4 + 8 * k:cmap + 12 + 8 * k])
        subtablas[(plataforma, codificacion)] = cmap + desplazamiento
    codigos: set[int] = set()
    for clave in ((3, 10), (0, 4), (3, 1), (0, 3), (3, 0)):
        if clave not in subtablas:
            continue
        p = subtablas[clave]
        formato = struct.unpack(">H", datos[p:p + 2])[0]
        if formato == 12:
            grupos = struct.unpack(">I", datos[p + 12:p + 16])[0]
            for g in range(grupos):
                ini, fin, _glifo = struct.unpack(">III", datos[p + 16 + 12 * g:p + 28 + 12 * g])
                codigos.update(range(ini, fin + 1))
            break
        if formato == 4:
            segmentos = struct.unpack(">H", datos[p + 6:p + 8])[0] // 2
            fin_c = p + 14
            ini_c = fin_c + 2 * segmentos + 2
            delta_c = ini_c + 2 * segmentos
            rango_c = delta_c + 2 * segmentos
            for s in range(segmentos):
                fin = struct.unpack(">H", datos[fin_c + 2 * s:fin_c + 2 * s + 2])[0]
                ini = struct.unpack(">H", datos[ini_c + 2 * s:ini_c + 2 * s + 2])[0]
                delta = struct.unpack(">h", datos[delta_c + 2 * s:delta_c + 2 * s + 2])[0]
                rango = struct.unpack(">H", datos[rango_c + 2 * s:rango_c + 2 * s + 2])[0]
                for c in range(ini, fin + 1):
                    if c == 0xFFFF:
                        continue
                    if rango == 0:
                        glifo = (c + delta) & 0xFFFF
                    else:
                        pos = rango_c + 2 * s + rango + 2 * (c - ini)
                        glifo = struct.unpack(">H", datos[pos:pos + 2])[0]
                        if glifo:
                            glifo = (glifo + delta) & 0xFFFF
                    if glifo:
                        codigos.add(c)
            break
    # para fuentes de íconos interesan los símbolos, no letras ni espacios
    # (en las fuentes de símbolos como Wingdings, F000-F020 son los «espacios»)
    return tuple(sorted(c for c in codigos
                        if (c >= 0x2000 and not 0xF000 <= c <= 0xF020) or (c > 0x20 and not chr(c).isalnum())))
