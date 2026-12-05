"""Inglés de los textos de estudio/diagnostico.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    "Línea sin «=»: Rainmeter la ignora. Si es una nota, empiézala con «;».":
        "Line without “=”: Rainmeter ignores it. If it's a note, start it with “;”.",
    "Esta opción está fuera de cualquier [Sección]: Rainmeter la ignora.":
        "This option is outside any [Section]: Rainmeter ignores it.",
    "Sección repetida: [{seccion}] ya existe en la línea {linea}. Cámbiale el nombre a una de las dos.":
        "Duplicate section: [{seccion}] already exists on line {linea}. Rename one of them.",
    "[{seccion}] no tiene «Meter=» ni «Measure=»: no se dibuja ni mide nada. Agrega una, o úsala como estilo con "
    "MeterStyle.":
        "[{seccion}] has no “Meter=” or “Measure=”: it neither draws nor measures anything. Add one, or use it as "
        "a style with MeterStyle.",
    "«{clave}» está repetida en [{seccion}] (también en la línea {linea}). Deja solo una.":
        "“{clave}” is repeated in [{seccion}] (also on line {linea}). Keep only one.",
    "«{clave}» no es una opción de Rainmeter. ¿Quisiste decir «{sugerida}»?":
        "“{clave}” isn't a Rainmeter option. Did you mean “{sugerida}”?",
    "medida": "measure",
    "«{valor}» no es un tipo de {que}. ¿Quisiste decir «{sug}»?": "“{valor}” isn't a {que} type. Did you mean “{sug}”?",
    "No reconozco «{valor}» como tipo de {que}. Los habituales son: {tipos}.":
        "I don't recognize “{valor}” as a {que} type. The usual ones are: {tipos}.",
    " ¿Quisiste decir «{sug}»?": " Did you mean “{sug}”?",
    "No existe ninguna medida llamada [{nombre}].": "There's no measure named [{nombre}].",
    "[{nombre}] no es una medida (no tiene «Measure=»). MeasureName debe apuntar a una medida.":
        "[{nombre}] isn't a measure (it has no “Measure=”). MeasureName must point to a measure.",
    "No existe ningún estilo llamado [{nombre}].": "There's no style named [{nombre}].",
    " ¿Quisiste decir #{sug}#?": " Did you mean #{sug}#?",
    "La variable #{nombre}# no está definida en [Variables] ni en el Variables.inc del tema.":
        "The variable #{nombre}# isn't defined in [Variables] or in the theme's Variables.inc.",
    "Usas [{usada}] pero [{seccion}] no tiene «DynamicVariables=1»: el valor no se actualizará.":
        "You use [{usada}] but [{seccion}] doesn't have “DynamicVariables=1”: the value won't update.",
    "En las opciones de un meter, las medidas van entre corchetes: [{medida}] (y la sección necesita "
    "DynamicVariables=1).":
        "In a meter's options, measures go in brackets: [{medida}] (and the section needs DynamicVariables=1).",
    "Los paréntesis no están balanceados: falta un «(» o un «)».": "Unbalanced parentheses: a “(” or a “)” is missing.",
    "Los corchetes no están balanceados: cada acción va entre [ ].": "Unbalanced brackets: each action goes inside [ ].",
    "Color no válido. Usa R,G,B o R,G,B,Transparencia (números de 0 a 255), p. ej. 96,165,250.":
        "Invalid color. Use R,G,B or R,G,B,Alpha (numbers from 0 to 255), e.g. 96,165,250.",
    "Color no válido: cada número debe estar entre 0 y 255.": "Invalid color: each number must be between 0 and 255.",
}
