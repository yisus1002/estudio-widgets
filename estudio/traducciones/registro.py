"""Inglés de los textos de estudio/registro.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    "Rainmeter no acepta «{opcion}={valor}» en [{seccion}].": "Rainmeter doesn't accept “{opcion}={valor}” in [{seccion}].",
    "Fórmula con «{nombre}», que Rainmeter no conoce: {formula}. Si es una medida, en un meter va entre corchetes "
    "[{nombre}] con DynamicVariables=1.":
        "Formula with “{nombre}”, which Rainmeter doesn't know: {formula}. If it's a measure, in a meter it goes "
        "in brackets [{nombre}] with DynamicVariables=1.",
    "Error en una fórmula: {detalle}": "Error in a formula: {detalle}",
    "No se pudo abrir o incluir el archivo «{archivo}». Revisa la ruta.":
        "Couldn't open or include the file “{archivo}”. Check the path.",
    "[{seccion}]: MeasureName apunta a «{medida}», que no existe.":
        "[{seccion}]: MeasureName points to “{medida}”, which doesn't exist.",
    "El estilo «{estilo}» no existe.": "The style “{estilo}” doesn't exist.",
    "[{seccion}]: no se pudo cargar la imagen «{imagen}».": "[{seccion}]: couldn't load the image “{imagen}”.",
    "No está instalado el plugin «{plugin}».": "The plugin “{plugin}” isn't installed.",
    "Rainmeter dice: {mensaje}": "Rainmeter says: {mensaje}",
}
