"""Inglés de los textos de estudio/vista_dialogos.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    # nombres para carpetas
    "Escribe un nombre para el {que}.": "Type a name for the {que}.",
    "El nombre del {que} solo puede tener letras, números, espacios, «-» y «_» (hasta 40 caracteres).":
        "The {que} name can only have letters, numbers, spaces, “-” and “_” (up to 40 characters).",
    "tema": "theme",
    # widget nuevo desde cero
    "Widget nuevo desde cero": "New widget from scratch",
    "＋ Tema nuevo…": "＋ New theme…",
    "Los predeterminados": "The defaults",
    "Empiezas con una tarjeta vacía y le agregas piezas en el lienzo.":
        "You start with an empty card and add pieces to it on the Canvas.",
    "Nombre del widget": "Widget name",
    "Por ejemplo: Panel, Clima, Musica": "For example: Panel, Weather, Music",
    "Tema donde guardarlo": "Theme to save it in",
    "Nombre del tema nuevo": "New theme name",
    "Colores y letra de partida": "Starting colors and font",
    "Tamaño": "Size",
    "Ancho": "Width",
    "Alto": "Height",
    "Fondo": "Background",
    "Tarjeta con los colores del tema": "Card with the theme colors",
    "Sin tarjeta, solo se ve lo que pongas encima (letras sueltas sobre el escritorio).":
        "Without a card, only what you put on top shows (bare text on the desktop).",
    "Crear y abrir en el lienzo": "Create and open in the Canvas",
    "Cancelar": "Cancel",
    "Ya existe un tema llamado «{tema}». Elígelo en la lista o usa otro nombre.":
        "A theme named “{tema}” already exists. Pick it from the list or use another name.",
    "El tema «{tema}» ya tiene un widget «{nombre}». Usa otro nombre.":
        "The theme “{tema}” already has a widget named “{nombre}”. Use another name.",
    "El ancho y el alto deben ser números entre 20 y 4000.": "Width and height must be numbers between 20 and 4000.",
    "Revisa los datos": "Check your input",
    # conectar con IA
    "● Conectado": "● Connected",
    "● Apunta a otra ubicación": "● Points to another location",
    "● Sin conectar": "● Not connected",
    "No está instalado": "Not installed",
    "Conectar con IA": "Connect to AI",
    "Deja que una IA arme y cambie tus widgets: «hazme un panel con medidores de CPU y RAM en verde». El conector "
    "corre en tu equipo, sin cuentas ni internet; funciona con IA en la nube o con modelos locales.":
        "Let an AI build and change your widgets: “make me a panel with green CPU and RAM meters”. The connector "
        "runs on your PC, with no accounts or internet; it works with cloud AI or with local models.",
    "Cerrar": "Close",
    "Conectar con Claude Code": "Connect to Claude Code",
    "O ejecuta tú mismo este comando:": "Or run this command yourself:",
    "Ejecuta este comando en una terminal:": "Run this command in a terminal:",
    "Otros programas (VS Code, Jan, Windsurf, Open WebUI…)": "Other programs (VS Code, Jan, Windsurf, Open WebUI…)",
    "Pega esto en su configuración de servidores MCP. Con modelos locales, el programa que los corre debe aceptar "
    "MCP y el modelo debe saber usar herramientas.":
        "Paste this into its MCP server settings. With local models, the program that runs them must support MCP "
        "and the model must be able to use tools.",
    "Copiar": "Copy",
    "Programas de IA en este equipo": "AI programs on this PC",
    "Quitar": "Remove",
    "Actualizar": "Update",
    "Conectar": "Connect",
    "Ollama está instalado: sus modelos no se conectan solos, se usan desde VS Code o Continue (conéctalos arriba) "
    "o con «ollama launch claude». Elige uno de 7B o más que sepa usar herramientas, como qwen2.5-coder:7b; los de "
    "1 a 3B suelen equivocarse.":
        "Ollama is installed: its models don't connect on their own; use them from VS Code or Continue (connect "
        "those above) or with “ollama launch claude”. Pick a 7B or larger model that can use tools, such as "
        "qwen2.5-coder:7b; 1B to 3B models often get things wrong.",
    "¿Agregar Estudio de Widgets a {cliente}?\n\nSe añade una entrada en:\n{config}\n\nEl resto de su configuración "
    "no cambia y antes se guarda una copia.":
        "Add Estudio de Widgets to {cliente}?\n\nAn entry will be added to:\n{config}\n\nThe rest of its settings "
        "stay the same, and a backup is saved first.",
    "Listo. {reiniciar}\n\nLuego pídele, por ejemplo: «Hazme un widget con medidores de CPU y RAM».":
        "Done. {reiniciar}\n\nThen ask it, for example: “Make me a widget with CPU and RAM meters.”",
    "¿Quitar Estudio de Widgets de {cliente}?": "Remove Estudio de Widgets from {cliente}?",
    "Listo. Abre una sesión nueva de Claude Code para usarlo.": "Done. Open a new Claude Code session to use it.",
}

VALORES: dict[str, str] = {
    # TAMANOS (las claves siguen en español; se muestran con tv() y se recuperan con desde_mostrado)
    "Pequeño   200 × 100": "Small   200 × 100",
    "Mediano   260 × 140": "Medium   260 × 140",
    "Grande   340 × 220": "Large   340 × 220",
    "Barra ancha   480 × 90": "Wide bar   480 × 90",
    "Alto   160 × 320": "Tall   160 × 320",
    "Otro tamaño…": "Custom size…",
}
