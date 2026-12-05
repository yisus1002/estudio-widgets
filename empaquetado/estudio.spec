# Receta de PyInstaller (la usa construir.ps1). Arma dos programas que comparten la carpeta _internal:
#   EstudioWidgets.exe     la app (ventana)
#   EstudioWidgets-IA.exe  el servidor MCP para que una IA arme widgets (consola: habla por stdio;
#                          el programa de IA lo abre oculto, no se ve ninguna ventana)
import os

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

RAIZ = os.path.dirname(SPECPATH)
ICONO = os.path.join(RAIZ, "estudio", "recursos", "icono.ico")

app = Analysis(
    [os.path.join(RAIZ, "main.py")],
    pathex=[RAIZ],
    datas=[(os.path.join(RAIZ, "estudio", "recursos"), os.path.join("estudio", "recursos"))]
          + collect_data_files("customtkinter"),
)
ia = Analysis(
    [os.path.join(RAIZ, "servidor_mcp.py")],
    pathex=[RAIZ],
    # anyio carga su motor de asyncio por nombre; mcp y pydantic leen su propia versión instalada
    hiddenimports=collect_submodules("mcp", filter=lambda m: not m.startswith("mcp.cli"))
                  + ["anyio._backends._asyncio"],
    datas=copy_metadata("mcp") + copy_metadata("pydantic"),
    excludes=["tkinter", "customtkinter", "mcp.cli"],
)

exe_app = EXE(PYZ(app.pure), app.scripts, [], exclude_binaries=True, name="EstudioWidgets",
              icon=ICONO, console=False)
exe_ia = EXE(PYZ(ia.pure), ia.scripts, [], exclude_binaries=True, name="EstudioWidgets-IA",
             icon=ICONO, console=True)

COLLECT(exe_app, app.binaries, app.datas,
        exe_ia, ia.binaries, ia.datas,
        name="EstudioWidgets")
