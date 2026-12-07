"""Pruebas de las acciones del servidor MCP, sobre una carpeta de skins temporal (no toca Rainmeter)."""
import os
import tempfile
import unittest
from pathlib import Path

from estudio import asistente as a
from estudio.asistente import ErrorAsistente
from tests.test_piezas import problemas


class Asistente(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        raiz = Path(self.tmp.name)
        self.skins = raiz / "Skins"
        self.skins.mkdir()
        self._local = os.environ.get("LOCALAPPDATA")
        os.environ["LOCALAPPDATA"] = str(raiz / "local")          # los respaldos, dentro de la carpeta temporal
        self.kw = {"skins": self.skins, "recargar": None}
        a.crear_widget("TemaIA", "Panel", 300, 200, **self.kw)
        self.w = "TemaIA\\Panel"

    def tearDown(self):
        if self._local is None:
            os.environ.pop("LOCALAPPDATA", None)
        else:
            os.environ["LOCALAPPDATA"] = self._local
        self.tmp.cleanup()

    def doc(self):
        return a.abrir(self.w, self.skins).doc

    def test_crear_y_ver(self):
        r = a.resumen(a.abrir("TemaIA/Panel", self.skins))
        self.assertIn("TemaIA\\Panel  (301×201 px", r)
        self.assertIn("- Titulo · texto «Panel»", r)
        self.assertIn("TemaIA: TemaIA\\Panel", a.listar(self.skins))
        with self.assertRaises(ErrorAsistente):
            a.crear_widget("TemaIA", "Panel", **self.kw)
        with self.assertRaises(ErrorAsistente):
            a.crear_widget("Tema/../x", "Panel", **self.kw)

    def test_agregar_de_todo(self):
        r = a.agregar(self.w, "medidor", dato="cpu", etiqueta="CPU", **self.kw)
        self.assertIn("MedidorCPU · medidor [cpu]", r)
        self.assertIn("etiqueta «CPU»", r)
        r = a.agregar(self.w, "dato", dato="bajada", texto="Red:", **self.kw)
        self.assertIn("texto «Red: 120.6 kB/s» [bajada]", r)
        a.agregar(self.w, "barra", dato="ram", ancho=200, **self.kw)
        a.agregar(self.w, "icono", icono="música", **self.kw)
        a.agregar(self.w, "forma", forma="Hexágono", **self.kw)
        a.agregar(self.w, "texto", texto="Hola", x=10, y=12, **self.kw)
        resumen = a.resumen(a.abrir(self.w, self.skins))
        for parte in ("MedidorCPU", "barra [ram]", "ícono", "forma (hexagono)", "texto «Hola» · 10,12"):
            self.assertIn(parte, resumen)
        self.assertNotIn("MedidorCPUValor", resumen)            # las partes del medidor no se listan
        self.assertEqual(problemas(self.doc()), [])
        # sin x/y, cada pieza queda debajo de la anterior
        d = a.abrir(self.w, self.skins).diseno()
        self.assertGreater(d.buscar("Bajada").y, d.buscar("MedidorCPU").y + 100)

    def test_errores_claros(self):
        with self.assertRaisesRegex(ErrorAsistente, "cpu, ram"):
            a.agregar(self.w, "dato", dato="temperatura", **self.kw)
        with self.assertRaisesRegex(ErrorAsistente, "tipo debe ser"):
            a.agregar(self.w, "grafica", **self.kw)
        a.agregar(self.w, "medidor", dato="cpu", **self.kw)
        with self.assertRaises(ErrorAsistente) as e:
            a.cambiar(self.w, "NoExiste", color="1,2,3", **self.kw)
        self.assertIn("MedidorCPU", str(e.exception))
        self.assertNotIn("MedidorCPUBrillo", str(e.exception))
        with self.assertRaisesRegex(ErrorAsistente, "No existe el widget"):
            a.abrir("TemaIA\\Otro", self.skins)

    def test_cambiar_medidor(self):
        a.agregar(self.w, "medidor", dato="cpu", x=20, y=50, **self.kw)
        r = a.cambiar(self.w, "MedidorCPUTexto", color="52,211,153", etiqueta="Procesador", marcas=24,
                      forma="Media luna (arriba)", aguja="ram", mover_x=10, **self.kw)
        self.assertIn("✔ Cambiado", r)
        self.assertIn("arco 180°+180°", r)
        self.assertIn("aguja MedidaRAM", r)
        doc = self.doc()
        self.assertEqual(doc.opciones("MedidorCPUValor")["linecolor"], "52,211,153")
        self.assertEqual(doc.opciones("MedidorCPU")["x"], "30")
        self.assertEqual(problemas(doc), [])
        a.cambiar(self.w, "MedidorCPU", aguja="", etiqueta="", **self.kw)
        self.assertIsNone(self.doc().seccion("MedidorCPUAguja"))
        self.assertIsNone(self.doc().seccion("MedidorCPUEtiqueta"))

    def test_cambiar_texto_forma_y_opciones(self):
        a.cambiar(self.w, "Titulo", texto="Mi panel", tamano=20, color="255,0,0", negrita=False,
                  alineacion="derecha", **self.kw)
        o = self.doc().opciones("Titulo")
        self.assertEqual((o["text"], o["fontsize"], o["fontcolor"], o["stringalign"]),
                         ("Mi panel", "20", "255,0,0", "Right"))
        # x junto con alineación: la x pedida es la final (antes la alineación la corría)
        a.cambiar(self.w, "Titulo", x=280, alineacion="derecha", **self.kw)
        self.assertEqual(self.doc().opciones("Titulo")["x"], "280")
        a.cambiar(self.w, "Titulo", x=20, alineacion="izquierda", **self.kw)
        self.assertEqual((self.doc().opciones("Titulo")["x"], self.doc().opciones("Titulo")["stringalign"]),
                         ("20", "Left"))
        a.cambiar(self.w, "Titulo", dato="hora", **self.kw)
        self.assertTrue(self.doc().opciones("Titulo")["measurename"].startswith("MedidaHora"))
        a.cambiar(self.w, "Titulo", dato="ninguno", **self.kw)
        self.assertNotIn("measurename", self.doc().opciones("Titulo"))
        self.assertIsNone(self.doc().seccion("MedidaHora"))
        r = a.cambiar(self.w, "Fondo", forma="Esquinas cortadas", **self.kw)
        self.assertIn("forma (caja)", r)
        a.cambiar(self.w, "Titulo", opciones={"FontFace": "Arial", "StringCase": ""}, **self.kw)
        self.assertEqual(self.doc().opciones("Titulo")["fontface"], "Arial")
        with self.assertRaises(ErrorAsistente):
            a.cambiar(self.w, "Titulo", opciones={"X=1\n[Malo]": "1"}, **self.kw)
        self.assertIn("Nada que cambiar", a.cambiar(self.w, "Titulo", **self.kw))

    def test_borrar_deshacer_y_codigo(self):
        a.agregar(self.w, "medidor", dato="cpu", **self.kw)
        codigo = a.codigo(self.w, "MedidorCPU", self.skins)
        self.assertIn("[MedidorCPUValor]", codigo)
        self.assertIn("[MedidorCPUTexto]", codigo)
        a.borrar(self.w, "MedidorCPUValor", **self.kw)
        doc = self.doc()
        self.assertIsNone(doc.seccion("MedidorCPU"))
        self.assertIsNone(doc.seccion("MedidaCPU"))
        r = a.deshacer(self.w, **self.kw)
        self.assertIn("MedidorCPU · medidor [cpu]", r)        # volvió el medidor
        a.deshacer(self.w, **self.kw)
        self.assertNotIn("MedidorCPU", a.resumen(a.abrir(self.w, self.skins)))     # y antes no estaba
        with self.assertRaises(ErrorAsistente):
            a.deshacer(self.w, **self.kw)

    def test_colores_del_tema(self):
        r = a.colores_tema("TemaIA", skins=self.skins, recargar=None)
        self.assertIn("ColorAcento=", r)
        r = a.colores_tema("TemaIA", {"ColorAcento": "52,211,153"}, skins=self.skins, recargar=None)
        self.assertIn("✔ Cambiado: ColorAcento", r)
        self.assertIn("ColorAcento=52,211,153", r)
        with self.assertRaises(ErrorAsistente):
            a.colores_tema("TemaIA", {"NoExiste": "1"}, skins=self.skins, recargar=None)

    def test_reintenta_si_rainmeter_bloquea_el_archivo(self):
        from estudio.archivos import con_reintentos
        intentos = []

        def accion():
            intentos.append(1)
            if len(intentos) < 3:
                raise PermissionError(13, "Permission denied")
            return "listo"
        self.assertEqual(con_reintentos(accion, pausa=0), "listo")
        self.assertEqual(len(intentos), 3)
        with self.assertRaises(PermissionError):
            con_reintentos(lambda: (_ for _ in ()).throw(PermissionError()), intentos=2, pausa=0)


if __name__ == "__main__":
    unittest.main()
