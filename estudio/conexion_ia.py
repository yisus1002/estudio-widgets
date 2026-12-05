"""Conectar el servidor MCP con programas de IA, en la nube o locales.

Sabe dónde está el servidor (el .exe instalado o el .venv del proyecto) y agrega o quita su
entrada en la configuración de cada programa sin tocar lo demás, con respaldo antes de escribir.
Ollama no lee servidores MCP por sí mismo: sus modelos se usan desde VS Code, Continue, Cline o
Claude Code (`ollama launch …`), que sí los leen.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .idioma import t

NOMBRE = "estudio-widgets"
EXE_IA = "EstudioWidgets-IA.exe"
RAIZ = Path(__file__).resolve().parent.parent
INICIO_BLOQUE, FIN_BLOQUE = "# >>> Estudio de Widgets", "# <<< Estudio de Widgets"


class ErrorConexion(Exception):
    pass


def comando_servidor() -> tuple[str, list[str]]:
    """(programa, argumentos) para arrancar el servidor MCP en este equipo."""
    if getattr(sys, "frozen", False):                       # instalado con el .exe
        return str(Path(sys.executable).with_name(EXE_IA)), []
    python = Path(sys.executable)
    consola = python.with_name("python.exe")                # pythonw no tiene stdio
    return str(consola if consola.is_file() else python), [str(RAIZ / "servidor_mcp.py")]


def entrada() -> dict:
    programa, args = comando_servidor()
    return {"command": programa, "args": args}


def fragmento_json() -> str:
    """Lo que se pega en la configuración de cualquier cliente MCP."""
    return json.dumps({"mcpServers": {NOMBRE: entrada()}}, indent=2, ensure_ascii=False)


def comando_claude_code() -> str:
    programa, args = comando_servidor()
    return "claude mcp add --scope user " + NOMBRE + " -- " + " ".join(
        f'"{p}"' if " " in p else p for p in [programa, *args])


# ------------------------------------------------------------------ clientes
@dataclass
class Cliente:
    nombre: str
    config: Path              # archivo de configuración (puede no existir aún)
    instalado: bool
    reiniciar: str            # qué hacer para que tome el cambio (ya traducido; nombre sigue en español)
    formato: str = "mcpServers"   # «mcpServers» (Claude, Cursor, LM Studio), «servers» (VS Code), «continue» (YAML)

    @property
    def estado(self) -> str:
        """«no instalado», «sin conectar», «conectado» o «desactualizado» (apunta a otra ubicación)."""
        if not self.instalado:
            return "no instalado"
        try:
            actual = _entrada_actual(self)
        except ErrorConexion:
            return "sin conectar"
        if not actual:
            return "sin conectar"
        return "conectado" if _misma(actual, entrada()) else "desactualizado"


def _misma(a: dict, b: dict) -> bool:
    norm = lambda d: ([os.path.normcase(os.path.normpath(d.get("command", "")))] +
                      [os.path.normcase(os.path.normpath(x)) for x in d.get("args", [])])
    return norm(a) == norm(b)


def clientes(appdata: Path | None = None, localappdata: Path | None = None,
             inicio: Path | None = None) -> list[Cliente]:
    appdata = Path(appdata or os.environ.get("APPDATA", ""))
    localappdata = Path(localappdata or os.environ.get("LOCALAPPDATA", ""))
    inicio = Path(inicio or Path.home())

    # Claude Desktop: instalador normal (%APPDATA%\Claude) o versión de la Tienda (carpeta del paquete)
    claude = appdata / "Claude"
    if not claude.is_dir():
        paquetes = sorted((localappdata / "Packages").glob("Claude_*/LocalCache/Roaming/Claude")) \
            if (localappdata / "Packages").is_dir() else []
        claude = paquetes[0] if paquetes else claude
    vscode = appdata / "Code" / "User"
    continuar = inicio / ".continue"
    lmstudio = inicio / ".lmstudio"
    return [
        Cliente("Claude Desktop", claude / "claude_desktop_config.json", claude.is_dir(),
                t("Cierra Claude Desktop por completo (también desde el ícono junto al reloj) y ábrelo de nuevo.")),
        Cliente("VS Code (Copilot)", vscode / "mcp.json", vscode.is_dir(),
                t("En VS Code abre el chat en modo Agente; en el ícono de herramientas aparece «estudio-widgets». "
                  "Para usar un modelo local, elige uno de Ollama en el selector de modelos (o abre VS Code con "
                  "«ollama launch vscode»)."), "servers"),
        Cliente("Continue (VS Code)", continuar / "config.yaml", continuar.is_dir(),
                t("En Continue usa el modo Agent con un modelo que sepa usar herramientas (por ejemplo uno de "
                  "Ollama como qwen2.5-coder:7b; agrégalo en la configuración de modelos de Continue)."), "continue"),
        Cliente("Cursor", inicio / ".cursor" / "mcp.json", (inicio / ".cursor").is_dir(), t("Reinicia Cursor.")),
        Cliente("LM Studio (IA local)", lmstudio / "mcp.json", lmstudio.is_dir(),
                t("En LM Studio, abre un chat y activa «estudio-widgets» en el menú de herramientas (Program). "
                  "Usa un modelo que sepa usar herramientas, como Qwen 3 o Llama 3.1 de 8B o más.")),
    ]


def ollama_instalado(localappdata: Path | None = None, inicio: Path | None = None) -> bool:
    localappdata = Path(localappdata or os.environ.get("LOCALAPPDATA", ""))
    inicio = Path(inicio or Path.home())
    return ((localappdata / "Programs" / "Ollama" / "ollama.exe").is_file() or (inicio / ".ollama").is_dir()
            or shutil.which("ollama") is not None)


# ------------------------------------------------------------------ JSON (Claude, VS Code, Cursor, LM Studio)
def _leer(ruta: Path) -> dict:
    if not ruta.is_file() or not ruta.read_bytes().strip():
        return {}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise ErrorConexion(t("La configuración de {archivo} tiene comentarios o un error y no la toqué ({error}). "
                              "Copia el fragmento de abajo y pégalo tú mismo.", archivo=ruta.name, error=e)) from None
    if not isinstance(datos, dict):
        raise ErrorConexion(t("La configuración de {archivo} no tiene el formato esperado; no la toqué.",
                              archivo=ruta.name))
    return datos


def _guardar(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if ruta.is_file():
        shutil.copy2(ruta, ruta.with_name(ruta.name + ".antes-de-estudio"))
    temporal = ruta.with_name(ruta.name + ".tmp")
    temporal.write_text(texto, encoding="utf-8")
    os.replace(temporal, ruta)


def _escribir(ruta: Path, datos: dict) -> None:
    _guardar(ruta, json.dumps(datos, indent=2, ensure_ascii=False) + "\n")


def _servidores(cliente: Cliente, datos: dict) -> dict:
    servidores = datos.setdefault(cliente.formato, {})
    if not isinstance(servidores, dict):
        raise ErrorConexion(t("«{clave}» no tiene el formato esperado; no toqué la configuración.",
                              clave=cliente.formato))
    return servidores


# ------------------------------------------------------------------ YAML de Continue (bloque marcado)
_BLOQUE = re.compile(rf"\n?{re.escape(INICIO_BLOQUE)}\n.*?{re.escape(FIN_BLOQUE)}\n?", re.S)


def _bloque_continue() -> str:
    programa, args = comando_servidor()
    q = lambda t: json.dumps(t, ensure_ascii=False)          # una cadena JSON también es YAML válido
    lineas = [INICIO_BLOQUE, "mcpServers:", f"  - name: {NOMBRE}", f"    command: {q(programa)}"]
    if args:
        lineas += ["    args:"] + [f"      - {q(a)}" for a in args]
    return "\n".join(lineas + [FIN_BLOQUE]) + "\n"


def _leer_texto(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8-sig") if ruta.is_file() else ""


def _entrada_continue(texto: str) -> dict | None:
    m = _BLOQUE.search(texto)
    if not m:
        return None
    bloque = m.group(0)
    programa = re.search(r"^\s*command:\s*(\".*\")\s*$", bloque, re.M)
    args = re.findall(r"^\s*-\s*(\".*\")\s*$", bloque, re.M)
    return {"command": json.loads(programa.group(1)) if programa else "", "args": [json.loads(a) for a in args]}


# ------------------------------------------------------------------ conectar / quitar
def _entrada_actual(cliente: Cliente) -> dict | None:
    if cliente.formato == "continue":
        return _entrada_continue(_leer_texto(cliente.config))
    return _leer(cliente.config).get(cliente.formato, {}).get(NOMBRE)


def conectar(cliente: Cliente) -> None:
    if cliente.formato == "continue":
        texto = _BLOQUE.sub("\n", _leer_texto(cliente.config)).rstrip("\n")
        if re.search(r"^mcpServers\s*:", texto, re.M):
            raise ErrorConexion(t("La configuración de Continue ya tiene su propia lista «mcpServers»; no la "
                                  "toqué. Agrega «estudio-widgets» ahí a mano con el comando de abajo."))
        _guardar(cliente.config, (texto + "\n\n" if texto else "") + _bloque_continue())
        return
    datos = _leer(cliente.config)
    nueva = entrada()
    if cliente.formato == "servers":
        nueva = {"type": "stdio", **nueva}
    _servidores(cliente, datos)[NOMBRE] = nueva
    _escribir(cliente.config, datos)


def desconectar(cliente: Cliente) -> None:
    if cliente.formato == "continue":
        texto = _leer_texto(cliente.config)
        if _BLOQUE.search(texto):
            _guardar(cliente.config, _BLOQUE.sub("\n", texto).rstrip("\n") + "\n")
        return
    datos = _leer(cliente.config)
    if NOMBRE in datos.get(cliente.formato, {}):
        del datos[cliente.formato][NOMBRE]
        _escribir(cliente.config, datos)


# ------------------------------------------------------------------ Claude Code
def claude_code_disponible() -> bool:
    return shutil.which("claude") is not None


def conectar_claude_code() -> str:
    """Registra el servidor en Claude Code con su propio comando. Devuelve lo que respondió."""
    programa, args = comando_servidor()
    exe = shutil.which("claude")
    if not exe:
        raise ErrorConexion(t("No encontré el comando «claude»."))
    r = subprocess.run([exe, "mcp", "add", "--scope", "user", NOMBRE, "--", programa, *args],
                       capture_output=True, text=True, timeout=60,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    salida = (r.stdout + r.stderr).strip()
    if r.returncode != 0:
        raise ErrorConexion(salida or t("Claude Code no aceptó el comando."))
    return salida
