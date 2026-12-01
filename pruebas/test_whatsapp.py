"""Pruebas de Lili en WhatsApp: firma de Meta, memoria por persona, límites, privacidad y el servidor completo.

No sale nada a internet: el envío a WhatsApp y el modelo de IA son falsos. Sus respuestas no son resultados del
asistente, solo comprueban que el canal funciona.
Uso: python3 -m unittest discover -s pruebas
"""
import hashlib
import hmac
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "pruebas"))

from canales.whatsapp import (BIENVENIDA, DE_NADA, DE_NUEVO, ERROR, LIMITE, OTRA_VEZ, SIN_ENLACES,  # noqa: E402
                              SOLO_TEXTO, Lili, crear_servidor, firma_valida, mensajes_de, texto_para_whatsapp)
from modelo_falso import ModeloColaborador  # noqa: E402
from pricex.catalogo import CatalogoSimulado  # noqa: E402

CATALOGO = CatalogoSimulado(RAIZ / "datos" / "catalogo_simulado.json")
TELEFONO = "573001112233"
OTRO = "573009998877"
CELULAR = "Samsung Galaxy S26 de 256 GB negro, nuevo. Máximo 4 millones"
FREIDORA = "freidora de aire de 5 litros que me llegue antes del viernes a Ibagué"
LUNES_9AM = 1_764_597_600.0  # lunes 1 de diciembre de 2025, 9:00 a. m. en Colombia


def aviso(id_mensaje, texto=None, de=TELEFONO, tipo="text"):
    """Un aviso de Meta como los que llegan al webhook."""
    mensaje = {"from": de, "id": id_mensaje, "timestamp": "1764597600", "type": tipo}
    if tipo == "text":
        mensaje["text"] = {"body": texto}
    return {"object": "whatsapp_business_account",
            "entry": [{"id": "WABA", "changes": [{"field": "messages", "value": {
                "messaging_product": "whatsapp", "metadata": {"phone_number_id": "123"},
                "contacts": [{"profile": {"name": "Ana"}, "wa_id": de}], "messages": [mensaje]}}]}]}


class Hoja:
    def __init__(self):
        self.eventos = []

    def agregar(self, evento):
        self.eventos.append(evento)


class Reloj:
    def __init__(self, segundos=LUNES_9AM):
        self.segundos = segundos

    def __call__(self):
        return self.segundos


def armar(**opciones):
    enviados, leidos, hoja, reloj = [], [], Hoja(), Reloj()
    lili = Lili(CATALOGO, enviar=lambda telefono, texto: enviados.append((telefono, texto)),
                leer=leidos.append, registro=hoja, reloj=reloj, sal="sal-de-prueba", **opciones)
    return lili, enviados, leidos, hoja, reloj


class PruebaLoQueLlegaDeMeta(unittest.TestCase):
    def test_firma(self):
        cuerpo = json.dumps(aviso("wamid.1", "hola")).encode()
        firma = "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
        self.assertTrue(firma_valida(cuerpo, firma, "secreto"))
        self.assertFalse(firma_valida(cuerpo, firma, "otro secreto"))
        self.assertFalse(firma_valida(cuerpo + b" ", firma, "secreto"))
        self.assertFalse(firma_valida(cuerpo, "", "secreto"))
        self.assertFalse(firma_valida(cuerpo, firma, ""))

    def test_mensajes_y_avisos_de_estado(self):
        self.assertEqual(mensajes_de(aviso("wamid.1", "hola")),
                         [{"id": "wamid.1", "de": TELEFONO, "tipo": "text", "texto": "hola"}])
        estado = {"entry": [{"changes": [{"value": {"statuses": [{"id": "wamid.9", "status": "read"}]}}]}]}
        self.assertEqual(mensajes_de(estado), [])


class PruebaConversacion(unittest.TestCase):
    def test_recomienda_con_bienvenida_y_sin_enlaces(self):
        lili, enviados, leidos, hoja, _ = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        (telefono, texto), = enviados
        self.assertEqual(telefono, TELEFONO)
        self.assertTrue(texto.startswith(BIENVENIDA))
        self.assertIn("*1. Samsung Galaxy S26 (256 GB, negro)*", texto)
        self.assertIn("tienda oficial de la marca", texto)
        self.assertTrue(texto.endswith(SIN_ENLACES))
        self.assertNotIn("http", texto)
        self.assertEqual(leidos, ["wamid.1"])  # mostró «escribiendo…» mientras trabajaba
        self.assertLessEqual(len(texto), 4096)

    def test_recuerda_y_no_repite_la_bienvenida(self):
        lili, enviados, _, _, reloj = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        reloj.segundos += 120
        lili.recibir(aviso("wamid.2", "mejor de 128 GB"))
        self.assertFalse(enviados[1][1].startswith(BIENVENIDA))
        conversacion = lili._conversaciones[lili.clave(TELEFONO)][0]
        self.assertEqual(len(conversacion.turnos), 2)

    def test_otro_producto_empieza_otra_conversacion_sin_ia(self):
        lili, enviados, _, _, _ = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.2", FREIDORA))
        conversacion = lili._conversaciones[lili.clave(TELEFONO)][0]
        self.assertEqual(len(conversacion.turnos), 1)
        self.assertNotIn("Galaxy", enviados[1][1])

    def test_nuevo_y_olvido_tras_30_minutos(self):
        lili, enviados, _, hoja, reloj = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.2", "Nuevo"))
        self.assertEqual(enviados[1][1], DE_NUEVO)
        self.assertEqual(lili._conversaciones[lili.clave(TELEFONO)][0].turnos, [])
        lili.recibir(aviso("wamid.3", CELULAR))
        reloj.segundos += 31 * 60
        lili.recibir(aviso("wamid.4", CELULAR))
        self.assertEqual(len(lili._conversaciones[lili.clave(TELEFONO)][0].turnos), 1)
        self.assertNotEqual(hoja.eventos[0]["sesion"], hoja.eventos[-1]["sesion"])  # otra conversación

    def test_cada_persona_tiene_su_conversacion(self):
        lili, enviados, _, _, _ = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.2", CELULAR, de=OTRO))
        self.assertTrue(enviados[1][1].startswith(BIENVENIDA))
        self.assertEqual(len(lili._conversaciones), 2)

    def test_saludo_gracias_audio_y_reaccion(self):
        lili, enviados, _, hoja, _ = armar()
        lili.recibir(aviso("wamid.1", "¡Hola!"))
        lili.recibir(aviso("wamid.2", "hola"))
        lili.recibir(aviso("wamid.3", "Muchas gracias"))
        lili.recibir(aviso("wamid.4", tipo="audio"))
        lili.recibir(aviso("wamid.5", tipo="reaction"))
        textos = [t for _, t in enviados]
        self.assertTrue(textos[0].startswith(BIENVENIDA))
        self.assertEqual(textos[1:], [OTRA_VEZ, DE_NADA, SOLO_TEXTO])
        self.assertEqual(hoja.eventos, [])  # saludos y audios no son pedidos

    def test_aviso_repetido_se_atiende_una_vez(self):
        lili, enviados, _, _, _ = armar()
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.1", CELULAR))
        self.assertEqual(len(enviados), 1)

    def test_limite_diario_se_avisa_una_vez(self):
        lili, enviados, _, _, reloj = armar(max_por_persona=2)
        for i in range(4):
            lili.recibir(aviso(f"wamid.{i}", CELULAR))
        self.assertEqual(len(enviados), 3)
        self.assertEqual(enviados[-1][1], LIMITE)
        reloj.segundos += 24 * 3600  # al otro día vuelve a atender, con bienvenida
        lili.recibir(aviso("wamid.9", CELULAR))
        self.assertTrue(enviados[-1][1].startswith(BIENVENIDA))

    def test_si_falla_el_envio_no_se_cae(self):
        def falla(telefono, texto):
            raise urllib.error.URLError("sin internet")
        lili = Lili(CATALOGO, enviar=falla, sal="sal")
        self.assertEqual(lili.recibir(aviso("wamid.1", CELULAR)), 1)

    def test_si_falla_la_respuesta_lo_dice(self):
        lili, enviados, _, _, _ = armar()
        lili._responder = lambda texto, entrada: 1 / 0
        lili.recibir(aviso("wamid.1", CELULAR))
        self.assertTrue(enviados[0][1].endswith(ERROR))


class PruebaPrivacidad(unittest.TestCase):
    def test_la_hoja_no_guarda_telefonos_ni_textos(self):
        lili, _, _, hoja, _ = armar()
        lili.recibir(aviso("wamid.1", CELULAR + ". Mi correo es ana@correo.com"))
        evento, = hoja.eventos
        guardado = json.dumps(evento, ensure_ascii=False)
        self.assertEqual(evento["origen"], "visitante")  # la mesa ejecutiva lo cuenta como uso real
        self.assertTrue(evento["sesion"].startswith("wa-"))
        for dato in (TELEFONO, lili.clave(TELEFONO), "ana@correo.com", "Máximo 4 millones", "Ana"):
            self.assertNotIn(dato, guardado)

    def test_los_telefonos_se_disfrazan(self):
        lili, _, _, _, _ = armar()
        self.assertNotIn(TELEFONO, lili.clave(TELEFONO))
        self.assertNotEqual(lili.clave(TELEFONO), Lili(CATALOGO, sal="otra sal").clave(TELEFONO))


class PruebaConIA(unittest.TestCase):
    def test_equipo_de_agentes_y_cupo_diario(self):
        lili, enviados, _, hoja, _ = armar(llamar=ModeloColaborador(), max_ia_al_dia=1)
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.2", CELULAR, de=OTRO))
        self.assertNotEqual(hoja.eventos[0]["version"], "sin IA")
        self.assertEqual(hoja.eventos[1]["version"], "sin IA")  # se acabó el cupo con IA del día
        self.assertIn("Google puede usar los mensajes", enviados[0][1])

    def test_cuota_agotada_sigue_sin_ia(self):
        def agotado(instrucciones, mensaje):
            raise RuntimeError("429 RESOURCE_EXHAUSTED: quota exceeded")
        lili, enviados, _, hoja, _ = armar(llamar=agotado)
        lili.recibir(aviso("wamid.1", CELULAR))
        lili.recibir(aviso("wamid.2", CELULAR, de=OTRO))
        self.assertEqual(len(enviados), 2)
        self.assertEqual(hoja.eventos[1]["version"], "sin IA")


class PruebaTexto(unittest.TestCase):
    def test_con_enlaces(self):
        lili, enviados, _, _, _ = armar(con_enlaces=True)
        lili.recibir(aviso("wamid.1", CELULAR))
        self.assertNotIn(SIN_ENLACES, enviados[0][1])
        self.assertIn("https://", enviados[0][1])

    def test_aclaracion_sin_opciones(self):
        texto = texto_para_whatsapp({"mensaje": "No hago compras ni pagos.", "decision": None})
        self.assertEqual(texto, "No hago compras ni pagos.")


class PruebaServidor(unittest.TestCase):
    """El servidor de verdad, en un puerto local, con el envío a WhatsApp falso."""

    @classmethod
    def setUpClass(cls):
        cls.lili, cls.enviados, _, _, _ = armar()
        cls.servidor = crear_servidor(cls.lili, "palabra", "secreto", 0)
        cls.url = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def pedir(self, ruta, cuerpo=None, firma=None):
        cabeceras = {"Content-Type": "application/json"}
        if firma:
            cabeceras["X-Hub-Signature-256"] = firma
        pedido = urllib.request.Request(self.url + ruta, data=cuerpo, headers=cabeceras,
                                        method="POST" if cuerpo is not None else "GET")
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as error:
            return error.code, error.read().decode()

    def test_verificacion_del_webhook(self):
        ok = self.pedir("/webhook?hub.mode=subscribe&hub.verify_token=palabra&hub.challenge=1158201444")
        self.assertEqual(ok, (200, "1158201444"))
        self.assertEqual(self.pedir("/webhook?hub.mode=subscribe&hub.verify_token=otra&hub.challenge=1")[0], 403)
        self.assertEqual(self.pedir("/")[0], 200)

    def test_mensaje_firmado_y_sin_firmar(self):
        cuerpo = json.dumps(aviso("wamid.servidor", CELULAR)).encode()
        self.assertEqual(self.pedir("/webhook", cuerpo, "sha256=" + "0" * 64)[0], 401)
        self.assertEqual(self.enviados, [])
        firma = "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
        self.assertEqual(self.pedir("/webhook", cuerpo, firma), (200, "ok"))
        self.assertEqual(len(self.enviados), 1)
        self.assertIn("*1. Samsung Galaxy S26", self.enviados[0][1])


if __name__ == "__main__":
    unittest.main()
