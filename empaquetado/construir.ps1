# Genera el instalador de Estudio de Widgets:
#   1. PyInstaller convierte la app en empaquetado\dist\EstudioWidgets\EstudioWidgets.exe
#      (y el servidor MCP en EstudioWidgets-IA.exe, junto a ella)
#   2. Inno Setup arma empaquetado\salida\EstudioWidgets-<versión>-Instalador.exe
# Uso (desde la carpeta del proyecto):  powershell -ExecutionPolicy Bypass -File empaquetado\construir.ps1
$ErrorActionPreference = "Stop"
$aqui = $PSScriptRoot
$raiz = Split-Path $aqui -Parent
$python = Join-Path $raiz ".venv\Scripts\python.exe"

$version = (& $python -c "import sys; sys.path.insert(0, r'$raiz'); import estudio; print(estudio.__version__)").Trim()
Write-Host "Estudio de Widgets $version" -ForegroundColor Cyan

# --- herramientas
& $python -c "import mcp" *> $null
if ($LASTEXITCODE -ne 0) { throw "Falta mcp: .venv\Scripts\python.exe -m pip install mcp" }
& $python -m PyInstaller --version *> $null
if ($LASTEXITCODE -ne 0) { throw "Falta PyInstaller: .venv\Scripts\python.exe -m pip install pyinstaller" }
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe",
          "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
          "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Falta Inno Setup 6: winget install JRSoftware.InnoSetup" }

# --- 1. la app
# Python 3.13.0 en un .venv no encuentra Tcl/Tk; sin esto PyInstaller deja tkinter fuera («installation is broken»)
$base = (& $python -c "import sys; print(sys.base_prefix)").Trim()
$env:TCL_LIBRARY = Join-Path $base "tcl\tcl8.6"
$env:TK_LIBRARY = Join-Path $base "tcl\tk8.6"
$icono = Join-Path $raiz "estudio\recursos\icono.ico"
if (-not (Test-Path $icono)) { & $python (Join-Path $aqui "crear_icono.py") }
# estudio.spec arma la app y el servidor MCP para IA (EstudioWidgets-IA.exe) en la misma carpeta
& $python -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $aqui "dist") --workpath (Join-Path $aqui "build") `
    (Join-Path $aqui "estudio.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

# --- 2. el instalador
& $iscc /Q "/DVersion=$version" (Join-Path $aqui "instalador.iss")
if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló" }
$salida = Get-Item (Join-Path $aqui "salida\EstudioWidgets-$version-Instalador.exe")
Write-Host ("Listo: {0}  ({1:N1} MB)" -f $salida.FullName, ($salida.Length / 1MB)) -ForegroundColor Green
