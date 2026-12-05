"""Conectar el servidor MCP con clientes de IA, sobre carpetas temporales (no toca la configuración real)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from estudio import conexion_ia as c


class ConexionIA(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        self.appdata, self.local, self.inicio = r / "Roaming", r / "Local", r / "home"
        for p in (self.appdata, self.local, self.inicio):
            p.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def lista(self):
        return {cl.nombre: cl for cl in c.clientes(self.appdata, self.local, self.inicio)}

    def test_detecta_instalados(self):
        todos = self.lista()
        self.assertEqual(set(todos), {"Claude Desktop", "VS Code (Copilot)", "Continue (VS Code)", "Cursor",
                                      "LM Studio (IA local)"})
        self.assertTrue(all(cl.estado == "no instalado" for cl in todos.values()))
        (self.appdata / "Claude").mkdir()
        (self.inicio / ".lmstudio").mkdir()
        todos = self.lista()
        self.assertEqual(todos["Claude Desktop"].estado, "sin conectar")
        self.assertEqual(todos["LM Studio (IA local)"].config, self.inicio / ".lmstudio" / "mcp.json")

    def test_claude_de_la_tienda(self):
        tienda = self.local / "Packages" / "Claude_abc" / "LocalCache" / "Roaming" / "Claude"
        tienda.mkdir(parents=True)
        claude = self.lista()["Claude Desktop"]
        self.assertTrue(claude.instalado)
        self.assertEqual(claude.config.parent, tienda)

    def test_conectar_respeta_lo_demas_y_respalda(self):
        (self.appdata / "Claude").mkdir()
        claude = self.lista()["Claude Desktop"]
        original = {"mcpServers": {"otro": {"command": "x"}}, "preferencias": {"tema": "oscuro"}}
        claude.config.write_text(json.dumps(original), encoding="utf-8")
        c.conectar(claude)
        datos = json.loads(claude.config.read_text(encoding="utf-8"))
        self.assertEqual(datos["preferencias"], {"tema": "oscuro"})
        self.assertEqual(datos["mcpServers"]["otro"], {"command": "x"})
        self.assertEqual(datos["mcpServers"]["estudio-widgets"], c.entrada())
        self.assertEqual(claude.estado, "conectado")
        respaldo = claude.config.with_name(claude.config.name + ".antes-de-estudio")
        self.assertEqual(json.loads(respaldo.read_text(encoding="utf-8")), original)
        c.desconectar(claude)
        datos = json.loads(claude.config.read_text(encoding="utf-8"))
        self.assertNotIn("estudio-widgets", datos["mcpServers"])
        self.assertEqual(claude.estado, "sin conectar")

    def test_sin_archivo_lo_crea(self):
        (self.inicio / ".cursor").mkdir()
        cursor = self.lista()["Cursor"]
        c.conectar(cursor)
        self.assertEqual(json.loads(cursor.config.read_text(encoding="utf-8")),
                         {"mcpServers": {"estudio-widgets": c.entrada()}})

    def test_no_toca_un_archivo_danado(self):
        (self.appdata / "Claude").mkdir()
        claude = self.lista()["Claude Desktop"]
        claude.config.write_text('{"mcpServers": {', encoding="utf-8")
        with self.assertRaisesRegex(c.ErrorConexion, "no la toqué"):
            c.conectar(claude)
        self.assertEqual(claude.config.read_text(encoding="utf-8"), '{"mcpServers": {')

    def test_desactualizado_si_cambio_de_lugar(self):
        (self.appdata / "Claude").mkdir()
        claude = self.lista()["Claude Desktop"]
        claude.config.write_text(json.dumps({"mcpServers": {"estudio-widgets": {"command": "C:/viejo/x.exe"}}}),
                                 encoding="utf-8")
        self.assertEqual(claude.estado, "desactualizado")

    def test_vscode_usa_servers_con_tipo(self):
        (self.appdata / "Code" / "User").mkdir(parents=True)
        vscode = self.lista()["VS Code (Copilot)"]
        vscode.config.write_text(json.dumps({"inputs": [], "servers": {"github": {"type": "http", "url": "u"}}}),
                                 encoding="utf-8")
        c.conectar(vscode)
        datos = json.loads(vscode.config.read_text(encoding="utf-8"))
        self.assertEqual(datos["servers"]["estudio-widgets"], {"type": "stdio", **c.entrada()})
        self.assertEqual(datos["servers"]["github"], {"type": "http", "url": "u"})
        self.assertEqual(datos["inputs"], [])
        self.assertEqual(vscode.estado, "conectado")
        c.desconectar(vscode)
        self.assertEqual(set(json.loads(vscode.config.read_text(encoding="utf-8"))["servers"]), {"github"})

    def test_vscode_con_comentarios_no_se_toca(self):
        (self.appdata / "Code" / "User").mkdir(parents=True)
        vscode = self.lista()["VS Code (Copilot)"]
        vscode.config.write_text('{\n  // mis servidores\n  "servers": {}\n}', encoding="utf-8")
        with self.assertRaisesRegex(c.ErrorConexion, "comentarios"):
            c.conectar(vscode)

    def test_continue_bloque_yaml(self):
        (self.inicio / ".continue").mkdir()
        cont = self.lista()["Continue (VS Code)"]
        original = "name: Main Config\nversion: 1.0.0\nschema: v1\nmodels: []\n"
        cont.config.write_text(original, encoding="utf-8")
        self.assertEqual(cont.estado, "sin conectar")
        c.conectar(cont)
        texto = cont.config.read_text(encoding="utf-8")
        self.assertTrue(texto.startswith(original))
        self.assertIn("mcpServers:\n  - name: estudio-widgets\n    command: ", texto)
        self.assertEqual(cont.estado, "conectado")
        c.conectar(cont)                                       # reconectar no duplica el bloque
        self.assertEqual(cont.config.read_text(encoding="utf-8").count("mcpServers:"), 1)
        c.desconectar(cont)
        self.assertEqual(cont.config.read_text(encoding="utf-8"), original)
        cont.config.write_text(original + "mcpServers:\n  - name: otro\n    command: x\n", encoding="utf-8")
        with self.assertRaisesRegex(c.ErrorConexion, "ya tiene su propia lista"):
            c.conectar(cont)

    def test_comando_instalado_y_en_desarrollo(self):
        programa, args = c.comando_servidor()
        self.assertTrue(args[0].endswith("servidor_mcp.py"))
        self.assertTrue(programa.lower().endswith(("python.exe", "python")))
        with mock.patch.object(c.sys, "frozen", True, create=True), \
                mock.patch.object(c.sys, "executable", r"C:\Programas\Estudio de Widgets\EstudioWidgets.exe"):
            self.assertEqual(c.comando_servidor(),
                             (r"C:\Programas\Estudio de Widgets\EstudioWidgets-IA.exe", []))
            self.assertIn('"C:\\Programas\\Estudio de Widgets\\EstudioWidgets-IA.exe"', c.comando_claude_code())
        self.assertIn('"estudio-widgets"', c.fragmento_json())


if __name__ == "__main__":
    unittest.main()
