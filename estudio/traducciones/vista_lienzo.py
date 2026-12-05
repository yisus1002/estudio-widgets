"""Inglés de los textos de estudio/vista_lienzo.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    # cabecera y columna izquierda
    "Lienzo": "Canvas",
    "Mueve las piezas de tu widget con el mouse. El widget del escritorio se mueve igual mientras pruebas; "
    "«Guardar y aplicar» lo deja así.":
        "Move your widget's parts with the mouse. The widget on the desktop moves along while you try things; "
        "“Save and apply” keeps it that way.",
    "Tema": "Theme",
    "Widget": "Widget",
    "+ Widget nuevo desde cero": "+ New widget from scratch",
    "Piezas  (de atrás hacia adelante)": "Parts  (back to front)",

    # barra de herramientas
    "Guardar y aplicar  (Ctrl+S)": "Save and apply  (Ctrl+S)",
    "Descartar": "Discard",
    "Agregar:": "Add:",
    "Texto": "Text",
    "Dato ▾": "Data ▾",
    "Barra ▾": "Bar ▾",
    "Medidor ▾": "Gauge ▾",
    "Ícono…": "Icon…",
    "Imagen…": "Image…",
    "Forma ▾": "Shape ▾",
    "Clic para elegir una pieza · arrástrala para moverla · flechas = 1 px (Shift = 10 px) · "
    "Ctrl+D = duplicar · Supr = eliminar · Ctrl+Z = deshacer · Ctrl+rueda = zoom":
        "Click to select a part · drag it to move it · arrows = 1 px (Shift = 10 px) · "
        "Ctrl+D = duplicate · Del = delete · Ctrl+Z = undo · Ctrl+wheel = zoom",
    "● sin guardar": "● unsaved",
    "Elige un widget a la izquierda.": "Choose a widget on the left.",
    "(oculta)": "(hidden)",

    # avisos y mensajes
    "Cambios sin guardar": "Unsaved changes",
    "¿Guardar los cambios de «{nombre}» hechos en el lienzo?": "Save the changes made to “{nombre}” on the canvas?",
    "No se pudo abrir": "Couldn't open",
    "Este widget está apagado: lo que muevas se verá en el escritorio cuando lo guardes.":
        "This widget is turned off: what you move will show on the desktop when you save it.",
    "«{texto}» no es un número.": "“{texto}” is not a number.",
    "Las piezas nuevas o eliminadas se verán en el escritorio al guardar.":
        "New or deleted parts will show on the desktop when you save.",
    "No hay nada que deshacer.": "There's nothing to undo.",
    "Moviendo «{nombre}»:  {x}, {y}   ({dx}, {dy})": "Moving “{nombre}”:  {x}, {y}   ({dx}, {dy})",
    "La letra «{familia}» se copió al tema (@Resources\\Fonts) para que viaje con él.":
        "The font “{familia}” was copied into the theme (@Resources\\Fonts) so it travels with it.",

    # propiedades: cabecera, posición y orden
    "Medidor circular": "Circular gauge",
    "Ícono": "Icon",
    "sin tipo": "no type",
    "oculta": "hidden",
    "Posición": "Position",
    "= {x}, {y} px en el widget · {ancho} × {alto} px.": "= {x}, {y} px in the widget · {ancho} × {alto} px.",
    "Viene del estilo «{estilo}»: al moverla se escribe en esta pieza.":
        "It comes from the style “{estilo}”: moving it writes the value into this part.",
    "«R» = desde el borde de la pieza anterior.": "“R” = from the edge of the previous part.",
    "Orden  (qué queda adelante)": "Order  (what's in front)",
    "⤒ Frente": "⤒ Front",
    "⤓ Fondo": "⤓ Back",
    "Duplicar  (Ctrl+D)": "Duplicate  (Ctrl+D)",
    "Mostrar": "Show",
    "Ocultar": "Hide",
    "Ver en el código": "View in code",
    "Eliminar pieza": "Delete part",

    # ícono y texto
    "Cambiar ícono…": "Change icon…",
    "Tamaño": "Size",
    "Color": "Color",
    "Letra": "Font",
    "N": "B",
    "K": "I",
    "Sombra": "Shadow",
    "N = negrita · K = cursiva · AA = mayúsculas": "B = bold · I = italic · AA = uppercase",
    "Alineación": "Alignment",
    "Color del texto": "Text color",

    # qué muestra
    "Qué muestra": "What it shows",
    "Nada": "Nothing",
    "Texto fijo (lo que escribas)": "Fixed text (whatever you type)",
    "«{medida}» del widget": "Widget's “{medida}”",
    "«{medida}»": "“{medida}”",
    "Ahora es un texto fijo: escríbelo abajo.": "It's fixed text now: type it below.",
    "Muestra: {dato}.": "Shows: {dato}.",
    "LO QUE YA CALCULA ESTE WIDGET": "WHAT THIS WIDGET ALREADY CALCULATES",
    "Muestra «{medida}».": "Shows “{medida}”.",
    "Elige arriba la hora, el procesador, la red… y el valor se pone solo.":
        "Choose the time, the processor, the network… above and the value fills itself in.",
    "Lo calcula la medida «{medida}».": "Calculated by the measure “{medida}”.",
    "{descripcion}   (medida «{medida}»)": "{descripcion}   (measure “{medida}”)",
    "Antes del valor": "Before the value",
    "Después": "After",
    "Por ejemplo «CPU» antes y «%» después.  #CRLF# = salto de línea":
        "For example “CPU” before and “%” after.  #CRLF# = line break",
    "#CRLF# = salto de línea": "#CRLF# = line break",
    "%{numero} = «{medida}»": "%{numero} = “{medida}”",
    "Decimales": "Decimals",
    "Se verá así:  {texto}": "It will look like this:  {texto}",
    "En el lienzo los datos llevan un valor de ejemplo; en el escritorio, el real.":
        "On the canvas, data shows a sample value; on the desktop, the real one.",

    # medidor circular
    "Sin aguja": "No needle",
    "Lo calcula la medida «{medida}». El anillo se llena de 0 a 100 %.":
        "Calculated by the measure “{medida}”. The ring fills from 0 to 100 %.",
    "Elige qué dato llena el anillo.": "Choose which data fills the ring.",
    "Radio": "Radius",
    "Grosor": "Thickness",
    "Forma del arco": "Arc shape",
    "Empieza": "Starts",
    "Recorre": "Sweeps",
    "En grados: 0 = derecha, 90 = abajo; avanza como las agujas del reloj.":
        "In degrees: 0 = right, 90 = down; it runs clockwise.",
    "Brillo": "Glow",
    "Número al centro": "Number in the center",
    "Marcas alrededor": "Tick marks",
    "0 = sin marcas": "0 = no tick marks",
    "Etiqueta bajo el número": "Label under the number",
    "Por ejemplo «CPU». Vacío = sin etiqueta.": "For example “CPU”. Empty = no label.",
    "Aguja con otro dato": "Needle with other data",
    "Una rayita blanca que marca un segundo valor sobre el anillo.":
        "A thin white line that marks a second value on the ring.",
    "Colores": "Colors",
    "Anillo": "Ring",
    "Pista (la parte vacía y las marcas)": "Track (the empty part and the tick marks)",
    "Número": "Number",

    # formas
    "Línea": "Line",
    "Largo": "Length",
    "Color de la línea": "Line color",
    "Esta forma es compleja (Path, Arc…): sus colores se cambian en el código.":
        "This shape is complex (Path, Arc…): change its colors in the code.",
    "Relleno": "Fill",
    "Grosor del borde": "Border thickness",
    "0 = sin borde": "0 = no border",
    "Color del borde": "Border color",
    "Forma": "Shape",
    "Elige un estilo; luego ajusta cada esquina y cada lado.": "Choose a style, then adjust each corner and each side.",
    "Forma: {nombre}.": "Shape: {nombre}.",
    "Ancho": "Width",
    "Alto": "Height",
    "Esquinas redondeadas": "Rounded corners",
    "Para cortar esquinas o hacer bordes de sierra, elige un estilo de «Forma» arriba.":
        "To cut corners or make sawtooth edges, choose a “Shape” style above.",
    "Esquinas": "Corners",
    "Igual que «{nombre}» en todas": "Same as “{nombre}” on all",
    "arr. izq.": "top left",
    "arr. der.": "top right",
    "abajo der.": "bottom right",
    "abajo izq.": "bottom left",
    "Lados": "Sides",
    "arriba": "top",
    "derecha": "right",
    "abajo": "bottom",
    "izquierda": "left",
    "El número es el tamaño del corte, la curva o el diente, en píxeles.":
        "The number is the size of the cut, curve or tooth, in pixels.",

    # imagen y barra
    "Imagen": "Image",
    "Deja el alto vacío para que no se deforme.": "Leave the height empty so it doesn't get distorted.",
    "Cambiar imagen…": "Change image…",
    "Barra": "Bar",
    "Color de la barra": "Bar color",
    "Color del fondo": "Background color",

    # al hacer clic
    "Al hacer clic": "On click",
    "¿Qué programa o archivo abrir?": "Which program or file should it open?",
    "Programas": "Programs",
    "Todos los archivos": "All files",
    "¿Qué carpeta abrir?": "Which folder should it open?",
    "Abrir una página web": "Open a web page",
    "Dirección de la página (por ejemplo youtube.com):": "Page address (for example youtube.com):",
    "✔ Acción lista. Guarda y haz clic en la pieza en el escritorio para probarla.":
        "✔ Action ready. Save, then click the part on the desktop to try it.",
    "Texto al pasar el mouse": "Text on mouse hover",

    # sin pieza: el widget entero
    "Ningún widget abierto": "No widget open",
    "Elige uno a la izquierda o crea uno con «+ Widget nuevo desde cero».":
        "Choose one on the left or create one with “+ New widget from scratch”.",
    "Haz clic en una pieza para cambiarla, o agrega piezas con los botones de arriba (Texto, Dato, Barra, Ícono…).":
        "Click a part to change it, or add parts with the buttons above (Text, Data, Bar, Icon…).",
    "Tamaño actual: {ancho} × {alto} px.": "Current size: {ancho} × {alto} px.",
    "Cambiar el fondo…": "Change the background…",
    "En el escritorio": "On the desktop",
    "Este widget está apagado.": "This widget is turned off.",
    "Mostrarlo en el escritorio": "Show it on the desktop",
    "Capa": "Layer",
    "Opacidad": "Opacity",
    "Se puede arrastrar con el mouse": "Can be dragged with the mouse",
    "Se pega a los bordes y a otros widgets": "Snaps to edges and other widgets",
    "No se puede salir de la pantalla": "Stays on screen",
    "Los clics lo atraviesan": "Click-through",
    "«Los clics lo atraviesan»: no se puede tocar ni arrastrar; útil para fondos. Para quitarlo, vuelve aquí.":
        "“Click-through”: it can't be clicked or dragged; useful for backgrounds. To turn it off, come back here.",
    "Estos ajustes se aplican al momento y Rainmeter los recuerda.":
        "These settings apply right away and Rainmeter remembers them.",

    # imágenes
    "Elegir imagen": "Choose image",
    "Imágenes": "Images",

    # menús «Agregar»
    "Con su ícono al lado": "With its icon beside it",
    "Barra de progreso que muestra…": "Progress bar that shows…",
    "Medidor circular que muestra…": "Circular gauge that shows…",
    "Medidor de {dato}": "Gauge ({dato})",
    "Rectángulo": "Rectangle",
    "Círculo": "Circle",
    "FORMAS A MEDIDA": "CUSTOM SHAPES",
    "Primero elige un widget a la izquierda o crea uno desde cero.":
        "First choose a widget on the left or create one from scratch.",
    "✔ {que} agregado como «{nombre}». Arrástralo a su lugar; se verá en el escritorio al guardar.":
        "✔ {que} added as “{nombre}”. Drag it into place; it will show on the desktop when you save.",
    "Barra de {dato}": "Bar ({dato})",
    "Dato {dato}": "Data ({dato})",
    "✔ Copia creada: «{nombre}».": "✔ Copy created: “{nombre}”.",

    # widget nuevo, eliminar, guardar y descartar
    "No se pudo crear el widget": "Couldn't create the widget",
    "✔ Widget «{nombre}» creado y encendido. Agrégale piezas con los botones de arriba.":
        "✔ Widget “{nombre}” created and turned on. Add parts to it with the buttons above.",
    "Creando «{nombre}»…": "Creating “{nombre}”…",
    "¿Eliminar «{nombre}» del widget?\nPuedes recuperarla con Ctrl+Z mientras no guardes.":
        "Delete “{nombre}” from the widget?\nYou can get it back with Ctrl+Z until you save.",
    "✔ Guardado. «{nombre}» recargado en el escritorio.": "✔ Saved. “{nombre}” reloaded on the desktop.",
    "No hay cambios que descartar.": "There are no changes to discard.",
    "Descartar cambios": "Discard changes",
    "¿Volver a como estaba guardado? Se pierde lo que moviste.":
        "Go back to the saved version? What you moved will be lost.",
    "↩ Cambios descartados.": "↩ Changes discarded.",
}

# valores de las listas propias de vista_lienzo.py (se muestran con tv() y vuelven con desde_mostrado())
VALORES: dict[str, str] = {
    # fondo del lienzo (FONDOS)
    "Oscuro": "Dark",
    "Claro": "Light",
    # tipos de pieza (NOMBRES_TIPO)
    "Texto": "Text",
    "Forma": "Shape",
    "Imagen": "Image",
    "Barra": "Bar",
    "Arco": "Arc",
    "Histograma": "Histogram",
    "Gráfica": "Graph",
    "Rotador": "Rotator",
    "Botón": "Button",
    "Bitmap": "Bitmap",
    # capa del widget (CAPAS)
    "Siempre encima de todo": "Always on top of everything",
    "Encima de las ventanas": "On top of windows",
    "Normal": "Normal",
    "Debajo de las ventanas": "Below windows",
    "Pegado al escritorio": "On the desktop",
    # al hacer clic
    "Nada": "Nothing",
    "Abrir un programa o archivo…": "Open a program or file…",
    "Abrir una carpeta…": "Open a folder…",
    "Abrir una página web…": "Open a web page…",
    # alineación (ALINEACIONES)
    "Izquierda": "Left",
    "Centro": "Center",
    "Derecha": "Right",
    # arco del medidor que no está en medidores.ARCOS
    "A medida": "Custom",
    # selector de color
    "Elegir otro…": "Choose another…",
}
