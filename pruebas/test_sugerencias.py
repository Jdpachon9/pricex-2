"""Pruebas de la versión 3: la opción que sí cabe, la cuota mensual y los complementos compatibles.

Todo es código y catálogo simulado: no hay modelo de IA en estas pruebas, así que sus resultados no son resultados
del asistente, solo comprueban las reglas.
Uso: python3 -m unittest discover -s pruebas
"""
import json
import sys
import unittest
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from pricex.agente import Asistente  # noqa: E402
from pricex.catalogo import CatalogoSimulado, armar_consulta  # noqa: E402
from pricex.linea_base import interpretar_sin_ia  # noqa: E402
from pricex.multiagente import Conversacion, Equipo  # noqa: E402
from pricex.reglas import decidir  # noqa: E402
from pricex.respuesta import datos_para_explicar, explicar_con_ia, mensaje_plantilla  # noqa: E402
from pricex.sugerencias import (alternativa_en_presupuesto, complementos, cuota_mensual, enriquecer,  # noqa: E402
                                nombra_el_modelo)
from pricex.tablero import columnas, evento_de, evento_de_fila, fila_de  # noqa: E402

HOY = date(2026, 11, 22)
CATALOGO = CatalogoSimulado(RAIZ / "datos" / "catalogo_simulado.json")


def decision_para(texto):
    pedido = interpretar_sin_ia(texto, HOY)
    decision = decidir(pedido, CATALOGO.buscar(armar_consulta(pedido)), HOY, "Bogotá")
    return pedido, enriquecer(decision, pedido, CATALOGO, HOY, "Bogotá")


def nombres(decision):
    return [c["nombre_complemento"] for c in decision["complementos"]]


class Compatibilidad(unittest.TestCase):
    def test_el_mismo_modelo_y_nada_mas(self):
        s26 = {"modelo": "Galaxy S26", "color": "negro"}
        self.assertTrue(nombra_el_modelo("Funda Silicona Samsung Galaxy S26 256 GB Negra", s26))
        self.assertFalse(nombra_el_modelo("Funda Silicona Samsung Galaxy S26 256 GB Negra", {"modelo": "Galaxy S26+"}))
        self.assertFalse(nombra_el_modelo("Funda Silicona Samsung Galaxy S26 256 GB Negra",
                                          {"modelo": "Galaxy S26 Ultra"}))
        self.assertFalse(nombra_el_modelo("Funda Silicona Samsung Galaxy S26 Ultra", s26))
        self.assertTrue(nombra_el_modelo("Pulsos de Silicona para Xiaomi Smart Band 9 x3", {"modelo": "Smart Band 9"}))
        self.assertFalse(nombra_el_modelo("Funda Magnética para Kindle Paperwhite", {"modelo": "Kindle"}))
        self.assertTrue(nombra_el_modelo("Lector de Discos para PlayStation 5 Slim Digital",
                                         {"modelo": "PlayStation 5 Slim", "edicion": "digital"}))
        self.assertFalse(nombra_el_modelo("Lector de Discos para PlayStation 5 Slim Digital",
                                          {"modelo": "PlayStation 5 Slim", "edicion": "estandar"}))


class Complementos(unittest.TestCase):
    def test_celular_funda_del_modelo_y_cargador_de_la_marca(self):
        _, d = decision_para("Samsung Galaxy S26 de 256 GB negro, máximo 4 millones")
        self.assertEqual(d["situacion"], "recomendar")
        self.assertEqual(nombres(d)[0], "funda para Galaxy S26")
        self.assertTrue(nombres(d)[1].startswith("cargador Samsung"))
        self.assertLessEqual(len(d["complementos"]), 2)

    def test_soporte_solo_si_el_tamano_cabe(self):
        self.assertEqual(nombres(decision_para("tele de 55 pulgadas que no pase de 2 palos")[1]),
                         ["soporte de pared de 32 a 55 pulgadas"])
        self.assertEqual(nombres(decision_para("tele de 65 pulgadas")[1]), [])

    def test_sin_compatibles_no_se_propone_nada(self):
        _, d = decision_para("lavadora de 18 kilos")
        self.assertEqual(d["complementos"], [])

    def test_los_complementos_pasan_las_mismas_reglas(self):
        pedido, d = decision_para("iphone 16 de 128 gb")
        for c in d["complementos"]:
            self.assertEqual(c["condicion"], "nuevo")
            self.assertNotIn(c["reputacion"], ("1_red", "2_orange"))

    def test_con_fecha_limite_el_complemento_tambien_llega_a_tiempo(self):
        elegida = decision_para("tele de 55 pulgadas")[1]["opciones"][0]
        sin_fecha = complementos(elegida, {}, CATALOGO, "Bogotá", HOY)
        imposible = complementos(elegida, {"fecha_limite": HOY.isoformat()}, CATALOGO, "Bogotá", HOY)
        self.assertTrue(sin_fecha)
        self.assertEqual(imposible, [])  # nada llega el mismo día


class CuandoNoAlcanza(unittest.TestCase):
    def test_otro_modelo_que_si_cabe(self):
        pedido, d = decision_para("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        self.assertEqual(d["situacion"], "fuera_de_presupuesto")
        alternativa = d["alternativa"]
        self.assertIsNotNone(alternativa)
        self.assertLessEqual(alternativa["opcion"]["total"], pedido["presupuesto_max"])
        self.assertEqual(alternativa["opcion"]["marca"], "Samsung")
        self.assertEqual(alternativa["cambia"], ["otro modelo"])

    def test_si_nada_cabe_no_hay_alternativa(self):
        pedido, d = decision_para("nevera de 300 litros máximo 1 millón")
        self.assertEqual(d["situacion"], "fuera_de_presupuesto")
        self.assertIsNone(d["alternativa"])
        self.assertIsNone(alternativa_en_presupuesto({"producto": "nevera"}, CATALOGO, HOY, "Bogotá"))

    def test_cuota_mensual_sin_interes(self):
        self.assertEqual(cuota_mensual({"total": 3799000, "cuotas": 6}), 633167)
        self.assertIsNone(cuota_mensual({"total": 3799000, "cuotas": None}))

    def test_el_mensaje_sin_ia_lo_dice(self):
        pedido, d = decision_para("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        datos = datos_para_explicar("Samsung Galaxy S26 256 GB negro, máximo 3 millones", pedido, d, HOY)
        mensaje = mensaje_plantilla(datos)
        self.assertIn("quedaría en $633.167 al mes", mensaje)
        self.assertIn("Si te sirve otro modelo, el Samsung Galaxy A36", mensaje)
        self.assertIn("sí cabe en tu presupuesto", mensaje)
        self.assertNotIn("Tiene 6 cuotas", mensaje)  # la cuota mensual reemplaza la frase de las cuotas

    def test_complementos_al_final_del_mensaje(self):
        pedido, d = decision_para("tele de 55 pulgadas que no pase de 2 palos")
        mensaje = mensaje_plantilla(datos_para_explicar("tele de 55", pedido, d, HOY))
        self.assertIn("también te puede servir un soporte de pared de 32 a 55 pulgadas ($59.900)", mensaje)
        self.assertLess(mensaje.index("también te puede servir"), mensaje.index("Tú decides"))


class Redaccion(unittest.TestCase):
    def test_el_redactor_puede_citar_las_cifras_nuevas(self):
        pedido, d = decision_para("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        datos = datos_para_explicar("Samsung Galaxy S26 256 GB negro, máximo 3 millones", pedido, d, HOY)
        a = datos["alternativa_en_presupuesto"]
        texto = (f"Con {datos['presupuesto']} no alcanza para el Galaxy S26: el más cercano cuesta "
                 f"{datos['opciones'][0]['total']}, {datos['exceso_sobre_presupuesto']} por encima. Con sus "
                 f"{datos['opciones'][0]['cuotas']} quedaría en {datos['cuota_mensual']} al mes. Si te sirve otro "
                 f"modelo, {a['nombre_en_frase']} sí cabe: {a['total']}. Tú decides y compras desde el enlace.")
        mensaje, meta = explicar_con_ia(datos, lambda instrucciones, contenido: json.dumps({"mensaje": texto}))
        self.assertEqual(meta["usado"], "ia", meta["problemas"])
        self.assertEqual(mensaje, texto)

    def test_una_cifra_inventada_sigue_frenada(self):
        pedido, d = decision_para("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        datos = datos_para_explicar("S26", pedido, d, HOY)
        texto = "Con 24 cuotas de $150.000 te queda fácil. Tú decides y compras desde el enlace."
        _, meta = explicar_con_ia(datos, lambda instrucciones, contenido: json.dumps({"mensaje": texto}))
        self.assertEqual(meta["usado"], "plantilla")


class RecorridoCompleto(unittest.TestCase):
    def test_equipo_sin_modelo_tambien_propone(self):
        def caido(instrucciones, mensaje):
            raise RuntimeError("sin red en las pruebas")
        r = Equipo(CATALOGO, caido, hoy=HOY, tolerar_errores=True).atender("tele de 55 pulgadas que no pase de 2 palos",
                                                                           Conversacion())
        self.assertEqual(len(r["decision"]["complementos"]), 1)
        self.assertTrue(any("complementos compatibles" in p["que"] for p in r["traza"]))
        self.assertIn("también te puede servir", r["mensaje"])

    def test_version_sin_ia(self):
        r = Asistente(CATALOGO, hoy=HOY).atender("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        self.assertIsNotNone(r["decision"]["alternativa"])
        self.assertIn("sí cabe en tu presupuesto", r["mensaje"])

    def test_el_tablero_cuenta_sin_guardar_texto(self):
        r = Asistente(CATALOGO, hoy=HOY).atender("Samsung Galaxy S26 256 GB negro, máximo 3 millones")
        evento = evento_de(r, sesion="prueba")
        self.assertEqual((evento["alternativa"], evento["complementos"]), (1, 0))
        fila = dict(zip(columnas(), fila_de(evento)))
        self.assertEqual(evento_de_fila(fila)["alternativa"], 1)
        vieja = {c: v for c, v in fila.items() if c not in ("alternativa", "complementos")}  # hoja sin las columnas
        self.assertEqual(evento_de_fila(vieja)["complementos"], 0)


if __name__ == "__main__":
    unittest.main()
