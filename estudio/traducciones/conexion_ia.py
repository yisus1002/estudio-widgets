"""Inglés de los textos de estudio/conexion_ia.py (clave = texto en español tal como va en t())."""

EN: dict[str, str] = {
    # qué hacer después de conectar (Cliente.reiniciar)
    "Cierra Claude Desktop por completo (también desde el ícono junto al reloj) y ábrelo de nuevo.":
        "Quit Claude Desktop completely (also from the icon next to the clock) and open it again.",
    "En VS Code abre el chat en modo Agente; en el ícono de herramientas aparece «estudio-widgets». Para usar un "
    "modelo local, elige uno de Ollama en el selector de modelos (o abre VS Code con «ollama launch vscode»).":
        "In VS Code, open the chat in Agent mode; “estudio-widgets” appears under the tools icon. To use a local "
        "model, pick an Ollama model in the model picker (or open VS Code with “ollama launch vscode”).",
    "En Continue usa el modo Agent con un modelo que sepa usar herramientas (por ejemplo uno de Ollama como "
    "qwen2.5-coder:7b; agrégalo en la configuración de modelos de Continue).":
        "In Continue, use Agent mode with a model that can use tools (for example an Ollama model such as "
        "qwen2.5-coder:7b; add it in Continue's model settings).",
    "Reinicia Cursor.": "Restart Cursor.",
    "En LM Studio, abre un chat y activa «estudio-widgets» en el menú de herramientas (Program). Usa un modelo que "
    "sepa usar herramientas, como Qwen 3 o Llama 3.1 de 8B o más.":
        "In LM Studio, open a chat and turn on “estudio-widgets” in the tools menu (Program). Use a model that can "
        "use tools, such as Qwen 3 or Llama 3.1 8B or larger.",
    # errores
    "La configuración de {archivo} tiene comentarios o un error y no la toqué ({error}). Copia el fragmento de "
    "abajo y pégalo tú mismo.":
        "The settings in {archivo} have comments or an error, so I left them alone ({error}). Copy the snippet "
        "below and paste it yourself.",
    "La configuración de {archivo} no tiene el formato esperado; no la toqué.":
        "The settings in {archivo} aren't in the expected format, so I left them alone.",
    "«{clave}» no tiene el formato esperado; no toqué la configuración.":
        "“{clave}” isn't in the expected format, so I left the settings alone.",
    "La configuración de Continue ya tiene su propia lista «mcpServers»; no la toqué. Agrega «estudio-widgets» ahí "
    "a mano con el comando de abajo.":
        "Continue's settings already have their own “mcpServers” list, so I left them alone. Add "
        "“estudio-widgets” there by hand with the command below.",
    "No encontré el comando «claude».": "Couldn't find the “claude” command.",
    "Claude Code no aceptó el comando.": "Claude Code didn't accept the command.",
}

VALORES: dict[str, str] = {
    # Cliente.nombre (sigue en español en el código; los demás nombres son iguales en inglés)
    "LM Studio (IA local)": "LM Studio (local AI)",
}
