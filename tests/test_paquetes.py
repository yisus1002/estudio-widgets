"""Pruebas del exportador .rmskin y de qué se borra al eliminar un widget."""
import struct
import tempfile
import unittest
from pathlib import Path

from estudio import paquetes, plantillas
from estudio.rainmeter import Tema, Widget


class Exportar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.tema = self.base / "Skins" / "MiTema"
        plantillas.crear_tema(self.tema, ["Reloj", "Nota"])

    def tearDown(self):
        self.tmp.cleanup()

    def test_paquete_valido(self):
        destino = paquetes.exportar(self.tema, self.base / "MiTema_1.0.rmskin", "Mi Tema", "Jesús", "1.0",
                                    cargar="MiTema\\Reloj\\Reloj.ini")
        datos = destino.read_bytes()
        self.assertEqual(datos[-8:], b"\x00RMSKIN\x00")                       # pie que exige Rainmeter
        self.assertEqual(struct.unpack("<Q", datos[-16:-8])[0], len(datos) - 16)
        ini, nombres = paquetes.leer_rmskin(destino)
        self.assertIn("Name=Mi Tema", ini)
        self.assertIn("Author=Jesús", ini)                                     # tildes (UTF-16)
        self.assertIn("LoadType=Skin", ini)
        self.assertIn("Load=MiTema\\Reloj\\Reloj.ini", ini)
        self.assertIn("VariableFiles=MiTema\\@Resources\\Variables.inc", ini)
        self.assertEqual(nombres[0], "RMSKIN.ini")
        for esperado in ("Skins/MiTema/Reloj/Reloj.ini", "Skins/MiTema/Nota/Nota.ini",
                         "Skins/MiTema/@Resources/Variables.inc", "Skins/MiTema/@Resources/Estilos.inc"):
            self.assertIn(esperado, nombres)

    def test_sin_widget_al_instalar(self):
        ini, _ = paquetes.leer_rmskin(paquetes.exportar(self.tema, self.base / "x.rmskin", "X", "Y", "2"))
        self.assertNotIn("Load", ini)

    def test_con_disposicion(self):
        # como el Rainmeter.ini real: saltos \r\n y una sección vacía «[]»
        rainmeter_ini = ("[Rainmeter]\r\nSkinPath=C:\\x\r\n[]\r\n\n[MiTema\\Reloj]\nActive=1\nWindowX=100\nWindowY=50\n\n"
                         "[MiTema\\Nota]\nActive=0\n\n[Otro\\Cosa]\nActive=1\n")
        layout = paquetes.texto_layout("MiTema", rainmeter_ini)
        self.assertIn("[MiTema\\Reloj]\nActive=1\nWindowX=100", layout)
        self.assertNotIn("MiTema\\Nota", layout)          # apagado
        self.assertNotIn("Otro", layout)                  # de otro tema
        self.assertNotIn("SkinPath", layout)              # ajustes personales de Rainmeter
        ini, nombres = paquetes.leer_rmskin(
            paquetes.exportar(self.tema, self.base / "l.rmskin", "L", "A", "1", layout=layout))
        self.assertIn("LoadType=Layout", ini)
        self.assertIn("Load=MiTema", ini)
        self.assertIn("Layouts/MiTema/Rainmeter.ini", nombres)

    def test_paquete_roto(self):
        malo = self.base / "malo.rmskin"
        malo.write_bytes(b"PK\x05\x06" + b"\x00" * 18)
        with self.assertRaises(ValueError):
            paquetes.leer_rmskin(malo)

    def test_plugins_externos(self):
        (self.tema / "Reloj" / "Reloj.ini").write_text(
            "[A]\nMeasure=Plugin\nPlugin=WebParser\n[B]\nMeasure=Plugin\nPlugin=Plugins\\HotKey.dll\n", encoding="utf-8")
        self.assertEqual(paquetes.plugins_externos(self.tema), ["HotKey"])


class Eliminar(unittest.TestCase):
    def test_que_se_borra(self):
        raiz = Path("C:/Skins/T")
        reloj = Widget("T\\Reloj", raiz / "Reloj", ["Reloj.ini"])
        en_raiz = Widget("T", raiz, ["Principal.ini", "Otro.ini"])
        padre = Widget("T\\Panel", raiz / "Panel", ["Panel.ini"])
        hijo = Widget("T\\Panel\\Extra", raiz / "Panel" / "Extra", ["Extra.ini"])
        tema = Tema("T", raiz, [en_raiz, reloj, padre, hijo])
        self.assertEqual(paquetes.rutas_de_widget(tema, reloj), [raiz / "Reloj"])           # la carpeta entera
        self.assertEqual(paquetes.rutas_de_widget(tema, en_raiz),                          # nunca la del tema
                         [raiz / "Principal.ini", raiz / "Otro.ini"])
        self.assertEqual(paquetes.rutas_de_widget(tema, padre), [raiz / "Panel" / "Panel.ini"])
        self.assertEqual(paquetes.rutas_de_widget(tema, hijo), [raiz / "Panel" / "Extra"])


if __name__ == "__main__":
    unittest.main()
