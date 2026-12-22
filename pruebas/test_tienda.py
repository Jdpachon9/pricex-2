"""Lili vendedora en WhatsApp: el mismo cerebro de la página, con mensajes y envíos falsos. Nada sale a internet."""
import json
import unittest
from pathlib import Path

try:
    from canales.tienda import Cerebro, LiliTienda, leer_json
except ImportError:  # sin la librería quickjs, el resto de las pruebas corre igual
    LiliTienda = None

from pricex.catalogo import CatalogoSimulado

RAIZ = Path(__file__).resolve().parents[1]
CATALOGO = CatalogoSimulado(RAIZ / "datos" / "catalogo_simulado.json")


@unittest.skipIf(LiliTienda is None, "falta quickjs")
class PruebasTienda(unittest.TestCase):
    def setUp(self):
        self.enviados, self.n = [], 0

    def lili(self, llamar=None):
        return LiliTienda(CATALOGO, llamar, enviar=lambda tel, texto: self.enviados.append((tel, texto)), sal="x")

    def escribir(self, lili, texto, tel="573001112233"):
        self.n += 1
        lili.recibir({"entry": [{"changes": [{"value": {"messages": [
            {"id": f"m{self.n}", "from": tel, "type": "text", "text": {"body": texto}}]}}]}]})
        return self.enviados[-1][1]

    def test_compra_completa(self):
        lili = self.lili()
        self.assertIn("Hola, soy Lili", self.escribir(lili, "hola"))
        self.assertIn("1. Rodillo quitapelos", self.escribir(lili, "algo para el pelo del perro"))
        self.assertIn("Combina bien", self.escribir(lili, "quiero el 1"))
        for m in ("no", "Ibagué", "Ana Gómez", "Carrera 5 # 10-20", "3001234567"):
            ultimo = self.escribir(lili, m)
        self.assertIn("Total: $54.900", ultimo)
        self.assertRegex(self.escribir(lili, "sí"), r"Pedido LI-\d{4} confirmado")
        self.assertIn("Confirmado", self.escribir(lili, "¿dónde va mi pedido?"))
        self.assertEqual(sum(len(p) for p in lili.pedidos.values()), 1)

    def test_cada_persona_tiene_su_conversacion(self):
        lili = self.lili()
        self.escribir(lili, "quiero la licuadora", "571")
        self.escribir(lili, "hola", "572")
        self.assertIn("número del pedido", self.escribir(lili, "¿dónde va mi pedido?", "572"))
        self.assertNotIn("571", json.dumps(lili.pedidos))

    def test_la_ia_interpreta_y_las_reglas_revisan(self):
        vistos = []

        def modelo(instrucciones, mensaje):
            vistos.append(mensaje)
            return {"texto": '```json\n{"intencion":"buscar","ids":["humidificador","carro-volador"],"max":null,"motivo":"Cuesta 5 pesos"}\n```'}
        r = self.escribir(self.lili(modelo), "amanezco con la garganta irritada")
        self.assertIn("Humidificador", r)
        self.assertNotIn("5 pesos", r)
        self.assertEqual(len(vistos), 1)

    def test_si_la_ia_falla_sigue_vendiendo(self):
        def roto(*_):
            raise RuntimeError("sin cuota")
        self.assertIn("No tengo ese producto", self.escribir(self.lili(roto), "necesito un televisor"))

    def test_las_reglas_no_gastan_ia(self):
        def nunca(*_):
            raise AssertionError("no debía consultar")
        self.assertIn("efectivo", self.escribir(self.lili(nunca), "¿cómo pago?"))

    def test_leer_json(self):
        self.assertIsNone(leer_json("no sé"))
        self.assertEqual(leer_json('{"a":1}'), {"a": 1})
        self.assertIn("humidificador", Cerebro().instrucciones())


if __name__ == "__main__":
    unittest.main()
