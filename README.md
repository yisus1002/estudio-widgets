# Estudio de Widgets

**English** · [Español](README.es.md) · [☕ Support on Ko-fi](https://ko-fi.com/jesusdavidgarciahernandez)

A free visual editor for [Rainmeter](https://www.rainmeter.net/) skins. Build widgets from scratch or change the ones you already have with the mouse, and see every change live on your desktop, without editing `.ini` files by hand.

The app is available in English and Spanish (it follows your Windows language; switch it at the bottom of the sidebar).

![Canvas: edit any skin with the mouse, live on the desktop](docs/canvas.png)

## Download

Get the installer from [Releases](../../releases/latest): `EstudioWidgets-<version>-Setup.exe`. It installs for your user without admin rights and can be removed from Settings → Apps. You need [Rainmeter](https://www.rainmeter.net/) installed (Windows 10/11).

> Windows SmartScreen may warn that the publisher is unknown, because the installer is not code-signed yet. Click **More info → Run anyway**. The full source is in this repository.

## What it does

- **Canvas:** build a widget from scratch or open any existing skin and edit it with the mouse: drag pieces, change fonts, colors, sizes and alignment. The skin on your desktop updates while you work; **Save and apply** keeps it, **Discard** reverts it. It respects how each position is written (`10R`, `(#Width#-48)`…), so hand-made skins stay intact.
- **What it shows:** connect any text or bar to live data from a menu (time, date, CPU, RAM, disk, network, battery, uptime…) with text before/after the value, decimals and units. The measure is created, reused or removed for you: no need to know what a measure is.
- **Pieces:** text, ready-made data with icons, progress bars, **circular gauges** (ring, glow, ticks, center value, label, a needle with a second value; three-quarter, full circle or half moon), icons, images and shapes.
- **Custom shapes:** per-corner style (straight, round, cut, inward) and per-side style (plain, saw, waves, battlements, notch), plus a gallery (hexagon, arrow, speech bubble, star, ticket…). Saved as `Shape=Path` and editable again later.
- **Click actions:** open a program, folder, web page or Windows action, with a tooltip.
- **Themes:** create complete themes, edit their colors (with opacity) and fonts with instant preview, turn widgets on and off, and export a `.rmskin` package.
- **Code editor:** autocomplete for options, values, `#variables#` and `[!bangs]`, syntax colors, an explanation of the line under the cursor, live error detection, and Rainmeter's own log errors explained. Every save makes a backup you can restore.
- **Icon picker:** search ~130 named icons or every glyph of any installed icon font; fonts that don't ship with Windows are copied into the theme.

| New widget | Code editor |
|---|---|
| ![New widget form](docs/new-widget.png) | ![Code editor with live error checking](docs/code-editor.png) |

## AI assistant (MCP)

Estudio de Widgets includes a local [MCP](https://modelcontextprotocol.io/) server so an AI can build and change your widgets for you: *"make me a panel with green CPU and RAM gauges"*. It runs **on your PC** with no account or internet connection of its own, and works with any MCP client, cloud or local:

- Click **✦ Connect with AI** in the sidebar. It detects Claude Desktop, VS Code (Copilot), Continue, Cursor and LM Studio and connects them in one click (it only adds its own entry and keeps a backup of the config).
- **Local models:** Ollama models work through VS Code, Continue or `ollama launch claude`; LM Studio reads MCP servers directly. Use a 7B+ model that supports tools (qwen2.5-coder:7b, Qwen 3, Llama 3.1).
- To save tokens, the AI works with one-line summaries of each piece instead of reading `.ini` files (a whole widget fits in ~100–350 tokens). Every change is backed up and can be undone.

Tools: `listar_temas`, `ver_widget`, `crear_widget`, `agregar`, `cambiar`, `borrar`, `deshacer`, `colores_tema`, `ver_codigo`, `captura`.

## Support

Estudio de Widgets is free and open source. If it saves you time:

- ☕ [Buy me a coffee on Ko-fi](https://ko-fi.com/jesusdavidgarciahernandez) — it helps me keep improving it.
- ⭐ Star the repository so more Rainmeter users find it.
- Report bugs or ideas in [Issues](../../issues).
- Share what you build with it.

## Run from source

Requires Python 3.13 on Windows.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

Or double-click `Abrir Estudio de Widgets.bat`, which prepares the environment the first time.

- Tests: `.venv\Scripts\python.exe -m unittest discover tests`
- Installer: `powershell -ExecutionPolicy Bypass -File empaquetado\construir.ps1` (needs PyInstaller and Inno Setup 6). It builds `EstudioWidgets.exe` (the app) and `EstudioWidgets-IA.exe` (the MCP server), which share one folder.
- MCP server from source: `.venv\Scripts\python.exe servidor_mcp.py`.
- Translations: texts are written in Spanish inside `t("…")` and translated in `estudio/traducciones/`; a test fails if any text lacks its English.

The code and its comments are in Spanish; [README.es.md](README.es.md) describes every module.

## License

[MIT](LICENSE) © 2026 Jesus Garcia. Rainmeter is a separate project under GPL-2.0; Estudio de Widgets only writes skin files for it.
