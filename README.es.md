# Estudio de Widgets

[English](README.md) · **Español** · [☕ Apóyalo en Ko-fi](https://ko-fi.com/jesusdavidgarciahernandez)

Programa para crear y personalizar widgets de [Rainmeter](https://www.rainmeter.net/) sin editar archivos `.ini` a mano. Está en español e inglés (sigue el idioma de Windows; se cambia abajo en la barra lateral).

![Lienzo](docs/canvas.png)

## Apoya el proyecto

Estudio de Widgets es gratis y de código abierto. Si te sirve:

- ☕ [Invítame un café en Ko-fi](https://ko-fi.com/jesusdavidgarciahernandez): me ayuda a seguir mejorándolo.
- ⭐ Dale una estrella al repositorio para que más gente de Rainmeter lo encuentre.
- Reporta errores o ideas en [Issues](../../issues).

## Cómo abrirlo

Doble clic en **`Abrir Estudio de Widgets.bat`**. La primera vez prepara el entorno automáticamente.

## Instalador para otras personas

Quien no tenga Python instala la app con **`empaquetado\salida\EstudioWidgets-<versión>-Setup.exe`**: asistente en español o inglés (según Windows), se instala para el usuario sin pedir administrador, crea el acceso en Inicio (y en el escritorio si se marca), se desinstala desde Configuración → Aplicaciones y avisa si falta Rainmeter.

Para generarlo de nuevo (por ejemplo al cambiar `__version__` en `estudio/__init__.py`):

```powershell
powershell -ExecutionPolicy Bypass -File empaquetado\construir.ps1
```

Necesita PyInstaller en el `.venv` (`.venv\Scripts\python.exe -m pip install pyinstaller`) e Inno Setup 6 (`winget install JRSoftware.InnoSetup`). Arma dos programas que comparten carpeta: `EstudioWidgets.exe` (la app) y `EstudioWidgets-IA.exe` (el servidor MCP). En `empaquetado/` están `construir.ps1`, `estudio.spec` (la receta de PyInstaller), `instalador.iss` (el asistente) y `crear_icono.py` (dibuja `estudio/recursos/icono.ico`). `build/`, `dist/` y `salida/` se generan y se pueden borrar.

## Asistente con IA (servidor MCP)

`servidor_mcp.py` deja que una IA (Claude, ChatGPT con MCP, Cursor, VS Code…) arme y cambie tus widgets con las mismas herramientas del lienzo: «hazme un panel con medidores de CPU y RAM en verde». Corre **en tu equipo**, por stdio: no usa internet ni ninguna cuenta, y funciona con cualquier cliente MCP.

| Herramienta | Qué hace |
|---|---|
| `listar_temas`, `ver_widget` | Qué hay instalado y un resumen corto de un widget (piezas, datos, posiciones) |
| `crear_widget`, `agregar`, `cambiar`, `borrar` | Crear un widget desde cero; agregar texto, datos, barras, medidores, íconos o formas; cambiar cualquier propiedad |
| `colores_tema` | Ver o cambiar los colores y letras de un tema completo |
| `deshacer` | Volver atrás el último cambio (se puede repetir) |
| `ver_codigo`, `captura` | El `.ini` de una pieza y una imagen del widget tal como se ve en el escritorio |

Para gastar pocos tokens, la IA trabaja con resúmenes de una línea por pieza en vez de leer el `.ini` (un widget completo cabe en ~100–350 tokens; la definición de las 10 herramientas, ~1100). Cada cambio hace respaldo, se guarda y el widget se recarga solo si está encendido. Si tienes ese widget abierto en el Lienzo mientras la IA lo cambia, vuelve a abrirlo para ver lo nuevo.

**Cómo conectarlo:** botón **«✦ Conectar con IA»** (abajo en la barra lateral). Detecta Claude Desktop, VS Code (Copilot), Continue, Cursor y LM Studio, y con un clic agrega o quita la entrada en su configuración (sin tocar lo demás, con copia `.antes-de-estudio`; si el archivo tiene comentarios o una lista propia, no lo toca y te deja el texto para pegarlo a mano). También da el comando de Claude Code y el JSON para cualquier otro programa. Funciona igual con la app instalada (usa `EstudioWidgets-IA.exe`) que desde el proyecto (usa el `.venv`)..

**IA locales (Ollama, LM Studio):** Ollama corre los modelos pero no se conecta solo a herramientas: se usa desde VS Code (elige un modelo de Ollama en Copilot, o `ollama launch vscode`), Continue (modo Agent) o `ollama launch claude`. LM Studio sí lee servidores MCP directamente. Usa modelos de 7B o más que sepan usar herramientas (qwen2.5-coder:7b, Qwen 3, Llama 3.1); los de 1 a 3B suelen equivocarse al elegir herramientas.

Desde el proyecto necesita el paquete `mcp` en el `.venv` (está en `requirements.txt`). El instalador ya lo trae dentro de `EstudioWidgets-IA.exe`.

## Qué hace

| Pestaña | Para qué |
|---|---|
| **Mis temas** | Lista todos tus temas y widgets. Interruptor para encenderlos o apagarlos al instante. «Editar código» abre el widget en el editor. «Crear tema nuevo» arma un tema completo (ver «Estructura de un tema»), con colores predeterminados o copiados de otro tema. «Exportar .rmskin» crea el paquete instalable de Rainmeter (nombre, autor, versión, qué widget o disposición abrir al instalar; conserva los colores de quien actualiza). «Eliminar» (widget) y «Eliminar tema» los apagan y mandan sus archivos a la Papelera de reciclaje. |
| **Personalizar** | Edita colores (con selector y control de opacidad), letra y textos de un tema. Tiene acentos de color rápidos y aplica los cambios al instante. |
| **Editor de código** | Editor con autocompletado (opciones según el tipo de sección, valores, `#variables#`, `[!comandos]` y bloques listos al escribir `[`; Ctrl+Espacio lo abre a mano), colores, números de línea, búsqueda (Ctrl+F) y una ayuda en español que explica la línea donde está el cursor. Detecta errores mientras escribes (subrayado rojo = error, amarillo = aviso, punto junto al número de línea) y los lista en el panel «Problemas»: clic en uno para ir a la línea. También muestra, traducidos al español, los errores que reporta el propio Rainmeter al cargar el widget (lee `Rainmeter.log`; el registro se activa solo la primera vez). Ctrl+S guarda y recarga el widget en el escritorio. Antes de cada guardado hace un respaldo (botón «Respaldos…» para volver a una versión anterior). |
| **Nuevo widget** | Crea un Reloj, panel de Sistema, barra de Accesos o Nota con un formulario. Muestra el código generado al lado y lo pone en tu escritorio con un clic. Si el tema es nuevo o le falta algo de `@Resources`, lo completa. |
| **Lienzo** | Arma un widget **desde cero** («+ Widget nuevo desde cero»: nombre, tema —o uno nuevo—, tamaño y tarjeta de fondo) o cambia uno que ya tengas, con el mouse. **Agregar**: texto, datos listos (hora, fecha, procesador, memoria, disco, red, batería, tiempo encendido; con su ícono al lado), barras de progreso, **medidores circulares** (anillo que se llena con el dato, brillo, marcas alrededor, número y etiqueta al centro, aguja con un segundo dato; tres cuartos, círculo completo o media luna), íconos, imágenes (se copian a `@Resources\Imagenes`) y formas (rectángulo, círculo, línea y **formas a medida**: hexágono, flecha, burbuja, estrella, ticket…). **Qué muestra** cada texto o barra, elegido de un menú (hora, fecha, mes, procesador, memoria, disco, red… o lo que ya calcula el widget, explicado en español), con lo que va antes y después del valor, decimales y unidades (número, porcentaje, bytes k/M/G); la medida se crea o se reutiliza sola y la que queda sin uso se borra. **Propiedades** de cada pieza: posición, letra (selector con vista previa), tamaño, negrita, cursiva, mayúsculas, sombra, alineación (sin que el texto salte), colores del tema, **forma de cada cuadro** (galería de estilos y, por cada esquina, recta, redonda, cortada o hacia dentro; por cada lado, liso, sierra, ondas, almenas o muesca; se escribe como `Shape=Path` y se puede volver a editar), borde, qué hace **al hacer clic** (abrir un programa, carpeta, página web o acción de Windows) y su globo de ayuda, orden de capas, duplicar (Ctrl+D) y ocultar. Sin pieza elegida, ajustes del widget en el escritorio: capa, opacidad, arrastrable, pegarse a bordes, no salir de la pantalla, clics que atraviesan. Mientras pruebas, el widget del escritorio cambia igual sin tocar el archivo; «Guardar y aplicar» lo deja así y «Descartar» lo devuelve. Respeta cómo está escrita cada posición (`10R`, `(#Ancho#-48)`…). El panel de propiedades se actualiza en su sitio, sin recargarse ni parpadear. |
| **Íconos** | Buscador visual de íconos en español («música», «carpeta», «apagar»…): ~130 con nombre por categorías, o todos los de cualquier letra de íconos instalada (Segoe Fluent Icons, MDL2, Wingdings…), leídos de la propia fuente. Si la letra no viene con Windows, se copia a `@Resources\Fonts` para que viaje con el tema. |

## Estructura de un tema

Cada tema que crea la app tiene la misma estructura modular que «Moderno»:

```
MiTema\
├── @Resources\
│   ├── Variables.inc   colores, letras y ajustes (#ColorAcento#, #Fuente#, #RadioEsquinas#…)
│   ├── Estilos.inc     estilos compartidos: EstiloTexto, EstiloTitulo, EstiloTarjeta…
│   ├── Imagenes\       imágenes del tema  (#@#Imagenes\fondo.png)
│   ├── Fonts\          letras propias: Rainmeter las carga solo
│   └── LEEME.txt
├── Reloj\Reloj.ini
├── Sistema\Sistema.ini
└── …
```

Cada widget incluye `Variables.inc` y `Estilos.inc`, así que un cambio en cualquiera de los dos se ve en todos los widgets del tema.

## Estructura del código

```
estudio/
├── rainmeter.py   ← rutas, estado de widgets y comandos (bangs) a Rainmeter
├── variables.py   ← leer/editar la sección [Variables] sin romper comentarios
├── editor.py      ← editor de código: colores, números de línea, ayuda por línea
├── autocompletar.py ← qué sugerir según dónde está el cursor (lógica pura, con pruebas)
├── diagnostico.py ← detector de errores del código, sin ejecutarlo (lógica pura, con pruebas)
├── registro.py    ← lee Rainmeter.log y explica sus errores en español
├── respaldos.py   ← copias automáticas en %LOCALAPPDATA%\EstudioWidgets\respaldos
├── lienzo.py      ← motor del lienzo: posiciones, fórmulas, estilos y formas (lógica pura, con pruebas)
├── vista_lienzo.py ← página «Lienzo»: dibujo, arrastrar, propiedades y vista en vivo
├── medidores.py  ← medidores circulares: crea y vuelve a calcular sus partes (Roundline + Shape), se mueven juntas (con pruebas)
├── contornos.py  ← formas a medida: esquinas, lados (sierra, ondas…), galería; se guardan como Shape=Path (con pruebas)
├── piezas.py     ← piezas listas para el lienzo: datos con su medida, barras, íconos, imágenes, clic (con pruebas)
├── iconos.py     ← catálogo de íconos en español y lectura de las fuentes de íconos instaladas (cmap)
├── vista_iconos.py ← ventana «Elegir ícono»
├── vista_dialogos.py ← ventana «Widget nuevo desde cero»
├── paquetes.py    ← exportar .rmskin (zip + pie «RMSKIN») y mandar a la Papelera (con pruebas)
├── plantillas.py  ← formulario → texto .ini (aquí se agregan tipos de widget nuevos)
├── archivos.py    ← lectura/escritura con la codificación correcta (UTF-16 para tildes)
├── asistente.py   ← acciones del servidor MCP: resúmenes cortos, agregar/cambiar/borrar, deshacer, captura (con pruebas)
├── servidor_mcp.py ← servidor MCP: publica esas acciones como herramientas para una IA
├── idioma.py      ← idioma de la interfaz: t("texto") y tv(valor); el inglés está en traducciones/ (con pruebas)
├── conexion_ia.py ← agrega/quita el servidor en Claude Desktop, VS Code, Continue, Cursor, LM Studio (con pruebas)
└── app.py         ← interfaz (CustomTkinter)
servidor_mcp.py    ← arranca el servidor MCP (lo que se pone en la configuración del cliente)
tests/             ← pruebas:  .venv\Scripts\python -m unittest discover tests
```

### Agregar un tipo de widget nuevo

1. En `plantillas.py`, escribe una función que reciba las opciones y devuelva el texto `.ini`. Usa `_cabecera()`, las variables `#ColorAcento#`, `#Fuente#`, etc. y los estilos compartidos de `ESTILOS_BASE` (`MeterStyle=EstiloTexto`…).
2. Añade el nombre a `TIPOS`.
3. En `app.py`, en `PaginaNuevo._cambiar_tipo` crea los controles del formulario y, en `generar`, llama a tu función.

## Notas

- **Traducciones:** todo texto visible se escribe en español dentro de `t("…")` (o `tv(valor)` para catálogos) y su inglés va en `estudio/traducciones/<módulo>.py`. `tests/test_idioma.py` falla si a un texto le falta su inglés o si dos tablas lo traducen distinto.
- **Licencia:** MIT (ver `LICENSE`).

- Los widgets que crea usan `@Resources\Variables.inc` y `@Resources\Estilos.inc` del tema. Si no existen, los crea; si existen, solo añade las variables o estilos que falten, sin tocar lo demás.
- Python 3.13.0 tiene un fallo con Tcl/Tk en entornos virtuales; `main.py` lo corrige solo.
