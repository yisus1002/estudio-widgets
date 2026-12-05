"""Pruebas de la detección de errores y del lector del registro de Rainmeter."""
import unittest

from estudio import registro
from estudio.diagnostico import AVISO, ERROR, analizar


def revisar(texto, variables=("ColorTexto",), secciones=()):
    lineas = texto.strip("\n").split("\n")
    return [(p.linea + 1, p.severidad, p.mensaje, lineas[p.linea][p.inicio:p.fin])
            for p in analizar(lineas, list(variables), list(secciones))]


def mensajes(texto, **kw):
    return " | ".join(m for _l, _s, m, _t in revisar(texto, **kw))


class Diagnostico(unittest.TestCase):
    def test_archivo_correcto_no_da_problemas(self):
        texto = """
[Rainmeter]
Update=1000

[Variables]
Tamano=14

[MedidaCPU]
Measure=CPU
IfCondition=(MedidaCPU > 80)
IfTrueAction=[!SetOption Texto FontColor "255,0,0"][!Redraw]
IfCondition2=(MedidaCPU <= 80)
IfTrueAction2=[!SetOption Texto FontColor "#ColorTexto#"]

[Estilo]
FontFace=Segoe UI

[Texto]
Meter=String
MeterStyle=Estilo
MeasureName=MedidaCPU
Text=CPU %1% :)
FontSize=#Tamano#
FontColor=#ColorTexto#
X=(10 + 5)
W=[MedidaCPU]
DynamicVariables=1
Shape=Rectangle 0,0,10,10 | Extend MiRelleno
MiRelleno=Fill Color 255,255,255
"""
        self.assertEqual(revisar(texto), [])

    def test_errores_de_tipeo(self):
        r = revisar("[A]\nMeter=Strng\nFontSzie=12")
        self.assertEqual(r[0][:2], (2, ERROR))
        self.assertIn("String", r[0][2])
        self.assertEqual(r[0][3], "Strng")                      # subraya solo el valor
        self.assertIn("FontSize", r[1][2])
        self.assertEqual(r[1][3], "FontSzie")                   # subraya solo la opción

    def test_tipo_desconocido_sin_parecido_es_aviso(self):
        r = revisar("[A]\nMeasure=MiPluginNuevo")
        self.assertEqual(r[0][1], AVISO)

    def test_referencias_rotas(self):
        m = mensajes("[MedidaCPU]\nMeasure=CPU\n[A]\nMeter=String\nMeasureName=MedidaCPUU\nMeterStyle=NoExiste")
        self.assertIn("No existe ninguna medida llamada [MedidaCPUU]", m)
        self.assertIn("¿Quisiste decir «MedidaCPU»?", m)
        self.assertIn("No existe ningún estilo llamado [NoExiste]", m)

    def test_measurename_a_un_meter(self):
        self.assertIn("no es una medida", mensajes("[B]\nMeter=String\n[A]\nMeter=String\nMeasureName=B"))

    def test_secciones_externas_de_include(self):
        self.assertEqual(revisar("[A]\nMeter=String\nMeterStyle=EstiloComun", secciones=["EstiloComun"]), [])

    def test_variables(self):
        r = revisar("[A]\nMeter=String\nFontColor=#ColorTxto#")
        self.assertEqual(r[0][1], AVISO)
        self.assertIn("#ColorTexto#", r[0][2])                  # sugiere la parecida
        self.assertEqual(revisar("[A]\nMeter=String\nW=#SCREENAREAWIDTH@2#\nText=#CRLF#"), [])
        # definida con !SetVariable en algún lado del archivo
        self.assertEqual(revisar('[A]\nMeter=String\nText=#Modo#\nLeftMouseUpAction=[!SetVariable Modo "1"]'), [])

    def test_seccion_sin_dynamicvariables(self):
        texto = "[M]\nMeasure=CPU\n[A]\nMeter=String\nW=[M]"
        self.assertIn("DynamicVariables=1", mensajes(texto))
        # en acciones no hace falta
        self.assertEqual(revisar("[M]\nMeasure=CPU\n[A]\nMeter=String\nLeftMouseUpAction=[!Log [M]]"), [])
        # heredada de un estilo
        self.assertEqual(revisar("[E]\nDynamicVariables=1\n[M]\nMeasure=CPU\n[A]\nMeter=String\nMeterStyle=E\nW=[M]"), [])

    def test_medida_sin_corchetes_en_meter(self):
        texto = "[Pulso]\nMeasure=Calc\nFormula=(Pulso % 100) + 1\n[A]\nMeter=Shape\nShape=Ellipse 0,0,4 | Fill Color (Pulso < 50 ? 1 : 2)"
        r = revisar(texto)
        self.assertEqual(len(r), 1)                              # en Formula= sí es válido
        self.assertEqual((r[0][0], r[0][3]), (6, "Pulso"))
        self.assertIn("[Pulso]", r[0][2])

    def test_repetidas(self):
        m = mensajes("[A]\nMeter=String\nX=1\nX=2\n[A]\nMeter=String")
        self.assertIn("«X» está repetida", m)
        self.assertIn("Sección repetida", m)
        # IfCondition2 e IfCondition3 son opciones distintas
        self.assertEqual(revisar("[M]\nMeasure=CPU\nIfCondition2=(M>1)\nIfCondition3=(M>2)"), [])

    def test_parentesis_corchetes_y_colores(self):
        m = mensajes('[A]\nMeter=String\nX=(10+\nLeftMouseUpAction=[!Redraw\nFontColor=300,0,0\nSolidColor=rojo')
        self.assertIn("paréntesis", m)
        self.assertIn("corchetes", m)
        self.assertIn("entre 0 y 255", m)
        self.assertIn("Color no válido", m)
        # los íconos [\xE8B7] no cuentan como corchetes abiertos
        self.assertEqual(revisar('[A]\nMeter=String\nText=[\\xE8B7]\nLeftMouseUpAction=["x.exe"]'), [])

    def test_lineas_sueltas(self):
        m = mensajes("Update=1000\n[A]\nMeter=String\nesto no es nada")
        self.assertIn("fuera de cualquier [Sección]", m)
        self.assertIn("Línea sin «=»", m)

    def test_seccion_vacia_solo_si_no_es_estilo(self):
        self.assertIn("no tiene «Meter=»", mensajes("[Solo]\nX=1"))
        self.assertEqual(revisar("[E]\nX=1\n[A]\nMeter=String\nMeterStyle=E"), [])


class Registro(unittest.TestCase):
    LINEAS = ["[Rainmeter]", "Update=1000", "", "[MedidaX]", "Measure=CPUU", "", "[Pulso]", "Measure=Calc",
              "Formula=(Pulso % 100) + 1", "", "[Punto]", "Meter=Shape",
              "Shape=Ellipse 0,0,4 | Fill Color (Pulso < 50 ? #A# : #B#)"]

    def test_problemas_del_registro(self):
        entradas = [
            registro.Entrada("NOTE", "1", r"Tema\W\W.ini", "Refreshing skin"),
            registro.Entrada("ERRO", "2", r"Tema\W\W.ini", "Measure=CPUU is not valid in [MedidaX]"),
            registro.Entrada("ERRO", "3", "", 'Formula: "Pulso" is unknown: (Pulso < 50 ? 1,2,3 : 4,5,6)'),
            registro.Entrada("ERRO", "4", r"Otro\X\X.ini", "Meter=Foo is not valid in [Z]"),   # de otro widget
        ]
        ps = registro.problemas_de(entradas, r"Tema\W\W.ini", self.LINEAS)
        self.assertEqual([(p.linea + 1, p.origen) for p in ps], [(5, "rainmeter"), (13, "rainmeter")])
        self.assertIn("Rainmeter no acepta «Measure=CPUU»", ps[0].mensaje)
        self.assertIn("[Pulso]", ps[1].mensaje)

    def test_traduccion_desconocida(self):
        self.assertEqual(registro.traducir("Something odd"), "Rainmeter dice: Something odd")


if __name__ == "__main__":
    unittest.main()
