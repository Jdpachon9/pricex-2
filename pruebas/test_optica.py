"""Lili para la óptica en tres canales, con mensajes y envíos falsos. Nada sale a internet."""
import hashlib
import hmac
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import warnings
from pathlib import Path

try:
    from canales.optica import Almacen, Cerebro, LiliOptica, Meta, crear_servidor, cuerpos_whatsapp, mensajes_de, tapar
except ImportError:  # sin la librería quickjs, el resto de las pruebas corre igual
    LiliOptica = None

AHORA = 1797951600.0  # martes 22 de diciembre de 2026, 10 a. m. en Colombia


def aviso(canal, de, texto, ident, **extra):
    if canal == "whatsapp":
        m = {"id": ident, "from": de, "type": "text", "text": {"body": texto}, **extra}
        return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {"messages": [m]}}]}]}
    return {"object": "instagram" if canal == "instagram" else "page", "entry": [{"messaging": [
        {"sender": {"id": de}, "recipient": {"id": "pagina"}, "message": {"mid": ident, "text": texto, **extra}}]}]}


@unittest.skipIf(LiliOptica is None, "falta quickjs")
class PruebasOptica(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore", ResourceWarning)  # cada hilo abre su conexión a la base de prueba
        self.carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(self.carpeta.cleanup)
        self.t, self.n, self.enviados, self._c = AHORA, 0, [], threading.Lock()
        inv = Cerebro().inicial(int((AHORA - 86400) * 1000))
        self.almacen = Almacen(Path(self.carpeta.name) / "p.db", inv)
        self.lili = LiliOptica(self.almacen, self.enviar, duenos=["573009998877"], app_id="77", sal="x", reloj=lambda: self.t)

    def enviar(self, canal, cuerpo):
        with self._c:
            self.enviados.append((canal, cuerpo.get("to") or cuerpo["recipient"]["id"], cuerpo))

    def escribir(self, canal, de, texto, **extra):
        with self._c:
            self.n += 1
            ident = f"m{self.n}"
        self.lili.recibir(aviso(canal, de, texto, ident, **extra))
        return self.ultimo(canal, de)

    def ultimo(self, canal, de):
        return "\n".join(json.dumps(c, ensure_ascii=False) for k, d, c in self.enviados if (k, d) == (canal, de))[-3000:]

    def dejar(self, producto, n):
        v, inv = self.almacen.inventario()
        inv["movs"] = [m for m in inv["movs"] if m["p"] != producto] + [{"k": 999, "t": 1, "tipo": "entrada", "p": producto, "n": n, "nota": "", "ref": "", "canal": "inicial"}]
        self.assertTrue(self.almacen.guardar_inventario(v, inv))

    def test_los_tres_canales_apartan_y_agendan(self):
        for i, canal in enumerate(("whatsapp", "instagram", "messenger")):
            de = f"57300000000{i}" if canal == "whatsapp" else f"id{i}"
            self.assertIn("Lili", self.escribir(canal, de, "hola"))
            for texto in ("quiero el cocora", "necesito el examen", "mañana", f"{9 + i}:00 am", "Ana Gómez", "300 123 4567", "sí, confirmo"):
                r = self.escribir(canal, de, texto)
            self.assertIn("quedó guardado a tu nombre", r)
            self.assertNotIn("demostración", r)
        _, inv = self.almacen.inventario()
        self.assertEqual({p["canal"] for p in inv["pedidos"]}, {"whatsapp", "instagram", "messenger"})
        self.assertEqual([c["hora"] for c in inv["citas"]], ["09:00", "10:00", "11:00"])

    def test_treinta_personas_a_la_vez_por_el_ultimo_marco(self):
        self.dejar("nevado", 1)
        canales = [("whatsapp", "instagram", "messenger")[i % 3] for i in range(30)]
        barrera = threading.Barrier(30)

        def comprar(i):
            for texto in ("quiero el nevado", "solo el marco", f"Persona {chr(65 + i % 26)}aa", "3001234567"):
                self.escribir(canales[i], f"p{i}", texto)
            barrera.wait()
            self.escribir(canales[i], f"p{i}", "sí")
        hilos = [threading.Thread(target=comprar, args=(i,)) for i in range(30)]
        [h.start() for h in hilos]
        [h.join() for h in hilos]
        _, inv = self.almacen.inventario()
        self.assertEqual(sum(p["p"] == "nevado" for p in inv["pedidos"]), 1)
        self.assertEqual(sum("quedó guardado" in self.ultimo(canales[i], f"p{i}") for i in range(30)), 1)
        self.assertEqual(sum("Se llevaron el último Nevado" in self.ultimo(canales[i], f"p{i}") for i in range(30)), 29)

    def test_el_dueno_lleva_el_inventario_por_whatsapp(self):
        self.assertIn("Quedan 4", self.escribir("whatsapp", "573009998877", "vendí un cocora"))
        self.assertIn("Quedan 8", self.escribir("whatsapp", "573009998877", "llegaron 5 nevado"))
        self.assertIn("4 disponibles", self.escribir("whatsapp", "573009998877", "¿cuántos quedan de cocora?"))
        self.assertNotIn("Quedan", self.escribir("instagram", "573009998877", "vendí un cocora"))  # solo su WhatsApp da órdenes

    def test_pedir_una_persona_avisa_y_pausa(self):
        r = self.escribir("instagram", "ana", "quiero hablar con una persona")
        self.assertIn("Ya le avisé", r)
        self.assertIn("pide hablar contigo por Instagram", self.ultimo("whatsapp", "573009998877"))
        antes = len(self.enviados)
        self.escribir("instagram", "ana", "hola?")
        self.assertEqual(len(self.enviados), antes)
        self.assertEqual(self.almacen.bandeja()[0]["persona"], 1)
        self.t += 13 * 3600
        self.assertIn("Redondo", self.escribir("instagram", "ana", "unas gafas redondas"))

    def test_si_contesta_el_equipo_lili_se_calla(self):
        self.escribir("messenger", "luis", "hola")
        eco = lambda app: {"object": "page", "entry": [{"messaging": [{"sender": {"id": "pagina"}, "recipient": {"id": "luis"}, "message": {"mid": "e" + app, "is_echo": True, "app_id": app, "text": "x"}}]}]}
        antes = len(self.enviados)
        self.lili.recibir(eco("77"))  # lo envió la misma Lili
        self.escribir("messenger", "luis", "¿son originales?")
        self.assertGreater(len(self.enviados), antes)
        self.lili.recibir(eco("263902037430900"))  # lo escribió alguien en la bandeja de Meta
        antes = len(self.enviados)
        self.escribir("messenger", "luis", "¿y el examen?")
        self.assertEqual(len(self.enviados), antes)

    def test_un_aviso_repetido_se_atiende_una_vez(self):
        a = aviso("whatsapp", "57311", "hola", "igual")
        self.assertEqual([self.lili.recibir(a), self.lili.recibir(a)], [1, 0])

    def test_no_guarda_formulas_tarjetas_ni_telefonos(self):
        self.escribir("whatsapp", "573111111111", "tengo OD -6.50 y OI -5.75")
        self.escribir("whatsapp", "573111111111", "mi tarjeta es 4111 1111 1111 1111")
        todo = " ".join(str(f) for t in ("mensajes", "conversaciones") for f in self.almacen.db().execute(f"select * from {t}"))
        for x in ("6.50", "5.75", "4111", "573111111111"):
            self.assertNotIn(x, todo)
        self.assertEqual(tapar("escríbeme a ana@correo.com o al 300 123 4567"), "escríbeme a [correo] o al [número] ")

    def test_recordatorios_una_vez_y_en_horario(self):
        for texto in ("quiero el examen de la vista", "mañana", "9:00 am", "Ana Gómez", "300 123 4567", "sí"):
            self.escribir("instagram", "ana", texto)
        self.enviados.clear()
        self.assertEqual([self.lili.recordatorios(), self.lili.recordatorios()], [1, 0])
        canal, para, cuerpo = self.enviados[0]
        self.assertEqual((canal, para, cuerpo["type"], cuerpo["template"]["name"]), ("whatsapp", "573001234567", "template", "cita_manana"))
        self.t += 10 * 3600 + 1800  # 8:30 p. m.: fuera del horario permitido
        self.almacen.db().execute("delete from enviados")
        self.assertEqual(self.lili.recordatorios(), 0)

    def test_botones_y_fotos_caben_en_cada_canal(self):
        for canal in ("whatsapp", "instagram", "messenger"):
            for texto in ("Ayúdame a elegir", "Computador y oficina", "redonda", "sin tope", "quiero el primero", "necesito el examen", "mañana"):
                self.escribir(canal, "z", texto)
        for canal, _, c in self.enviados:
            i = c.get("interactive") or {}
            for b in (i.get("action") or {}).get("buttons", []):
                self.assertLessEqual(len(b["reply"]["title"]), 20)
            for s in (i.get("action") or {}).get("sections", []):
                self.assertLessEqual(len(s["rows"]), 10)
                self.assertTrue(all(len(f["title"]) <= 24 for f in s["rows"]))
            m = c.get("message") or {}
            self.assertLessEqual(len(m.get("text", "")), 1000 if canal == "instagram" else 2000)
            self.assertTrue(all(len(q["title"]) <= 20 for q in m.get("quick_replies", [])))
        fotos = [c["image"]["link"] for _, _, c in self.enviados if c.get("type") == "image"]
        self.assertTrue(fotos)
        for f in fotos:
            self.assertTrue((Path(__file__).resolve().parents[1] / "optica" / f.split("/optica/")[1]).exists(), f)
        self.assertEqual(mensajes_de(aviso("whatsapp", "1", "", "b", type="interactive", interactive={"list_reply": {"id": "Con lentes, ya tengo fórmula", "title": "Con lentes, ya tengo fó…"}}))[0]["texto"], "Con lentes, ya tengo fórmula")

    def test_la_ia_interpreta_y_las_reglas_revisan(self):
        vistos = []
        self.lili.llamar = lambda ins, msg: vistos.append(msg) or {"texto": '{"intencion":"buscar","forma":"aviador"}'}
        self.assertIn("Chicamocha", self.escribir("messenger", "eva", "me encanta top gun jaja, soy el 3001234567"))
        self.assertNotIn("3001234567", vistos[0])

    def test_servidor_firma_y_canales_apagados(self):
        s = crear_servidor(self.lili, "palabra", "secreto", "tarea", 0)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        base = f"http://127.0.0.1:{s.server_address[1]}"

        def pedir(ruta, cuerpo=None, **h):
            try:
                with urllib.request.urlopen(urllib.request.Request(base + ruta, data=cuerpo, headers=h)) as r:
                    return r.status, r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code, ""
        cuerpo = json.dumps(aviso("instagram", "s", "hola", "s1")).encode()
        firma = "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
        self.assertEqual(pedir("/webhook?hub.mode=subscribe&hub.verify_token=palabra&hub.challenge=42"), (200, "42"))
        self.assertEqual(pedir("/webhook?hub.mode=subscribe&hub.verify_token=otra&hub.challenge=42")[0], 403)
        self.assertEqual(pedir("/webhook", cuerpo)[0], 401)
        self.assertEqual(pedir("/webhook", cuerpo, **{"X-Hub-Signature-256": firma})[0], 200)
        self.assertEqual(pedir("/tareas", b"")[0], 401)
        self.assertEqual(pedir("/tareas", b"", **{"X-Tareas": "tarea"})[0], 200)
        self.assertEqual(set(Meta({"WHATSAPP_TOKEN": "a", "WHATSAPP_PHONE_ID": "b"}).rutas), {"whatsapp"})
        self.assertEqual(len(cuerpos_whatsapp("1", ["x" * 9000], [], [], "")), 3)


if __name__ == "__main__":
    unittest.main()
