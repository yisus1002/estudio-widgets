"""Inglés de los textos de estudio/plantillas.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    "Pendientes": "To-do",
    "• Revisar correo\n• Llamar a …": "• Check email\n• Call …",
    "Hora grande, saludo y fecha en español.": "Large time, greeting and date.",
    "Buenos días, #Nombre#": "Good morning, #Nombre#",
    "Buenas tardes, #Nombre#": "Good afternoon, #Nombre#",
    "Buenas noches, #Nombre#": "Good evening, #Nombre#",
    "Hola, #Nombre#": "Hi, #Nombre#",
    "SISTEMA": "SYSTEM",
    "Uso de procesador, memoria, disco y red.": "CPU, memory, disk and network usage.",
    "Procesador": "CPU",
    "Memoria": "Memory",
    "Disco {unidad}": "Disk {unidad}",
    "Red": "Network",
    "Barra de accesos rápidos. Pasa el mouse para ver el nombre; clic para abrir.":
        "Quick launch bar. Hover to see the name; click to open.",
    "Notas": "Notes",
    "Escribe aquí tus pendientes": "Write your to-dos here",
    "Una nota fija en el escritorio.": "A note pinned to the desktop.",
    "NOTAS": "NOTES",
    "Widget creado desde cero en el lienzo.": "Widget built from scratch on the canvas.",
    "Ya existe un widget «{nombre}» en este tema.": "A widget named “{nombre}” already exists in this theme.",
}

# valores de catálogos que se muestran con tv()
VALORES: dict[str, str] = {
    # TIPOS (también el Name= de los widgets creados)
    "Reloj": "Clock",
    "Sistema": "System",
    "Accesos": "Shortcuts",
    "Nota": "Note",
    # TAMANOS_RELOJ
    "Pequeño": "Small",
    "Mediano": "Medium",
    "Grande": "Large",
    # CATALOGO_ACCESOS
    "Explorador de archivos": "File Explorer",
    "Navegador": "Browser",
    "Descargas": "Downloads",
    "Documentos": "Documents",
    "Terminal": "Terminal",
    "Configuración de Windows": "Windows Settings",
    "Papelera de reciclaje": "Recycle Bin",
    "Calculadora": "Calculator",
    "Bloc de notas": "Notepad",
    "Correo": "Mail",
    # _AYUDAS: comentarios de Variables.inc que «Personalizar» muestra como ayuda
    "Tu nombre, para el saludo del reloj": "Your name, for the clock greeting",
    "Color principal (barras, saludo, botones al pasar el mouse)": "Main color (bars, greeting, buttons on hover)",
    "Color del texto principal": "Main text color",
    "Color del texto secundario (fechas, etiquetas)": "Secondary text color (dates, labels)",
    "Fondo de las tarjetas. El 4.º número es la transparencia (0-255)":
        "Card background. The 4th number is the transparency (0-255)",
    "Borde fino de las tarjetas": "Thin card border",
    "Parte vacía de las barras de progreso": "Empty part of the progress bars",
    "Redondeo de las esquinas de las tarjetas (0 = esquinas rectas)": "Card corner rounding (0 = square corners)",
    "Tipo de letra de los textos": "Font for the text",
    "Tipo de letra de los íconos (no cambiar salvo que sepas lo que haces)":
        "Font for the icons (don't change it unless you know what you're doing)",
    "Página que abre el botón del navegador": "Page that the browser button opens",
    "%H:%M = 24 horas   |   %#I:%M = 12 horas": "%H:%M = 24-hour   |   %#I:%M = 12-hour",
}
