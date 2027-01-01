"""Pruebas de seguridad: la política de cada página (qué puede cargar y ejecutar el navegador) y el servidor de la óptica ante
pedidos mal hechos. Si una página empieza a usar algo que su política no permite, estas pruebas lo dicen antes de publicarla.

Uso: python3 -m unittest discover -s pruebas
"""
import base64
import contextlib
import hashlib
import hmac
import io
import re
import socket
import sys
import threading
import unittest
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
PAGINAS = ["index.html", "demo/index.html", "tienda/index.html", "optica/index.html", "proceso/index.html"]


class Pagina(HTMLParser):
    """Lo que importa de una página: su política, lo que carga y los programas escritos dentro del HTML."""

    def __init__(self, ruta):
        super().__init__()
        self.politica, self.carga, self.dentro, self._script = {}, [], [], False
        self.feed((RAIZ / ruta).read_text(encoding="utf-8"))

    def handle_starttag(self, etiqueta, atributos):
        a = dict(atributos)
        if etiqueta == "meta" and (a.get("http-equiv") or "").lower() == "content-security-policy":
            self.politica = {p.split()[0]: p.split()[1:] for p in a["content"].split(";") if p.strip()}
        self.dentro += [f"{etiqueta} {n}" for n, v in atributos
                        if n.startswith("on") or (v or "").strip().lower().startswith("javascript:")]
        self._script = etiqueta == "script" and "src" not in a
        tipo = {"script": "script-src", "img": "img-src", "video": "media-src", "source": "media-src"}.get(etiqueta)
        if tipo and a.get("src"):
            self.carga.append((tipo, a["src"]))
        if etiqueta == "link" and a.get("rel") in ("stylesheet", "icon"):
            self.carga.append(("style-src" if a["rel"] == "stylesheet" else "img-src", a["href"]))

    def handle_data(self, texto):
        if self._script and texto.strip():  # solo vale un programa cuya huella está en la política
            huella = "'sha256-" + base64.b64encode(hashlib.sha256(texto.encode()).digest()).decode() + "'"
            if huella not in self.politica.get("script-src", []):
                self.dentro.append("script: " + texto.strip()[:60])


class Paginas(unittest.TestCase):
    def test_cada_pagina_tiene_politica_y_la_cumple(self):
        for ruta in PAGINAS:
            p = Pagina(ruta)
            with self.subTest(pagina=ruta):
                self.assertEqual(p.politica.get("default-src"), ["'none'"])
                self.assertEqual(p.politica.get("base-uri"), ["'none'"])
                self.assertNotIn("'unsafe-inline'", p.politica.get("script-src", []))
                self.assertEqual(p.dentro, [], "los programas van en archivos .js, nunca dentro del HTML")
                for tipo, origen in p.carga:
                    sitio = re.match(r"https://[^/]+|data:", origen)
                    self.assertIn(sitio.group(0) if sitio else "'self'", p.politica.get(tipo, []), f"{tipo} {origen[:80]}")
                    if not sitio:
                        self.assertTrue((RAIZ / ruta).parent.joinpath(origen).exists(), origen)


try:
    from canales.optica import CABECERAS, crear_servidor  # necesita quickjs, como el servidor
except ModuleNotFoundError:
    crear_servidor = None


@unittest.skipUnless(crear_servidor, "falta quickjs: pip install quickjs")
class Servidor(unittest.TestCase):
    class Falsa:
        def recibir(self, payload):
            return len(payload["entry"])

    def setUp(self):
        self.servidor = crear_servidor(self.Falsa(), "palabra", "secreto", "tarea", 0)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()

    def pedir(self, inicio, cabeceras=(), cuerpo=b""):
        with socket.create_connection(("127.0.0.1", self.servidor.server_address[1]), 5) as s:
            s.sendall("\r\n".join([inicio + " HTTP/1.1", "Host: x", *cabeceras, "", ""]).encode("latin-1") + cuerpo)
            s.shutdown(socket.SHUT_WR)
            partes = []
            while parte := s.recv(65536):
                partes.append(parte)
        cabeza = b"".join(partes).decode("utf-8", "replace").partition("\r\n\r\n")[0]
        return int(cabeza.split()[1]), cabeza

    def firmado(self, cuerpo):
        firma = "sha256=" + hmac.new(b"secreto", cuerpo, hashlib.sha256).hexdigest()
        return self.pedir("POST /webhook", [f"X-Hub-Signature-256: {firma}", f"Content-Length: {len(cuerpo)}"], cuerpo)[0]

    def test_todas_las_respuestas_llevan_las_cabeceras(self):
        for pedido in ("GET /", "GET /webhook", "TRACE /", "POST /no-existe"):
            cabeza = self.pedir(pedido)[1]
            for nombre, valor in CABECERAS.items():
                self.assertIn(f"{nombre}: {valor}", cabeza, pedido)
            self.assertNotIn("Python", cabeza)

    def test_los_pedidos_mal_hechos_se_rechazan(self):
        for largo, codigo in (("-1", 400), ("abc", 400), ("9" * 30, 400), ("2000000", 413)):
            self.assertEqual(self.pedir("POST /webhook", [f"Content-Length: {largo}"])[0], codigo, largo)
        self.assertEqual(self.pedir("POST /webhook", ["X-Hub-Signature-256: sha256=ñ", "Content-Length: 2"], b"{}")[0], 401)
        self.assertEqual(self.pedir("POST /tareas", ["X-Tareas: ñ"])[0], 401)
        with contextlib.redirect_stdout(io.StringIO()):
            for cuerpo, codigo in ((b"[]", 400), (b"null", 400), (b"{", 400), (b"{}", 500), (b'{"entry": []}', 200)):
                self.assertEqual(self.firmado(cuerpo), codigo, cuerpo)


if __name__ == "__main__":
    unittest.main()
