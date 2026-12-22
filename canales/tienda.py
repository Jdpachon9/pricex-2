"""Lili vendedora en WhatsApp: la asesora de la tienda (tienda/lili.js) atendiendo por chat.

El cerebro es el mismo archivo que usa la página, así las dos responden igual. Aquí se ejecuta con QuickJS, un motor
de JavaScript pequeño que se instala como una librería de Python, y se reutiliza todo lo que ya estaba probado en
canales/whatsapp.py: la firma de Meta, los límites por persona, los mensajes repetidos y el disfraz de los teléfonos.

Se activa con la variable LILI_MODO=tienda; sin ella, el servicio sigue atendiendo como comparador.
Los pedidos son de prueba: viven en la memoria del servidor y se borran al reiniciar.
"""
import json
import re
import threading
from pathlib import Path

import quickjs

from canales.whatsapp import (AVISO_IA, ERROR, IGNORADOS, LIMITE, MAX_CARACTERES, MAX_CARACTERES_WHATSAPP, SOLO_TEXTO,
                              Lili)

TIENDA = Path(__file__).resolve().parents[1] / "tienda"
BIENVENIDA = ("Hola, soy Lili, la asesora de la tienda. Cuéntame qué necesitas o para quién es y cuánto quieres gastar. "
              "Te recomiendo, tomo tu pedido y lo pagas cuando llegue.")
AVISO = "Esta es una demostración: los productos son de ejemplo y ningún pedido se cobra ni se despacha."
MAX_PEDIDOS = 5  # por persona


class Cerebro:
    """tienda/lili.js visto desde Python. Todo entra y sale como JSON."""

    def __init__(self, carpeta=TIENDA):
        self._js = quickjs.Context()
        self._js.eval((carpeta / "lili.js").read_text(encoding="utf-8"))
        self._js.eval("var CAT = " + (carpeta / "catalogo.json").read_text(encoding="utf-8"))
        self._js.eval("""
            var N = e => e || Lili.nuevo();
            var salida = r => r ? JSON.stringify({...r, texto: Lili.comoTexto(CAT, r)}) : 'null';
            var responder = (e, t, p) => salida(Lili.responder(N(JSON.parse(e)), JSON.parse(t), {catalogo: CAT, pedidos: JSON.parse(p), canal: 'whatsapp'}));
            var interpretada = (e, d, p) => salida(Lili.conInterpretacion(N(JSON.parse(e)), JSON.parse(d), {catalogo: CAT, pedidos: JSON.parse(p), canal: 'whatsapp'}));
        """)

    def _llamar(self, funcion, *args):
        return json.loads(self._js.get(funcion)(*(json.dumps(a, ensure_ascii=False) for a in args)))

    def responder(self, estado, texto, pedidos=()):
        return self._llamar("responder", estado, texto, list(pedidos))

    def con_interpretacion(self, estado, dato, pedidos=()):
        return self._llamar("interpretada", estado, dato, list(pedidos))

    def instrucciones(self):
        return self._js.eval("Lili.instrucciones(CAT)")


def leer_json(texto):
    """El JSON que devolvió la IA, aunque venga entre comillas de código. None si no sirve."""
    m = re.search(r"\{.*\}", texto or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


class LiliTienda(Lili):
    """La misma atención por WhatsApp, con la conversación de venta en lugar de la comparación."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pedidos = {}  # clave de la persona -> sus pedidos de prueba

    def bienvenida(self):
        return BIENVENIDA + "\n\n" + AVISO + (AVISO_IA if self.llamar else "")

    def _conversacion(self, clave):
        entrada = super()._conversacion(clave)
        if not isinstance(entrada[0], dict):  # conversación nueva: aquí se guarda el estado de lili.js
            entrada[0] = {}
        return entrada

    def atender_mensaje(self, m):
        if m["tipo"] in IGNORADOS:
            return
        clave = self.clave(m["de"])
        with self._candado:
            candado = self._candados.setdefault(clave, threading.Lock())
        with candado:
            n = self._contar(clave)
            if n > self.max_por_persona:
                if n == self.max_por_persona + 1:
                    self._mandar(m["de"], LIMITE)
                return
            saludo = self.bienvenida() + "\n\n" if n == 1 else ""
            texto = (m["texto"] or "").strip()[:MAX_CARACTERES] if m["tipo"] == "text" else ""
            if not texto:
                return self._mandar(m["de"], saludo + SOLO_TEXTO)
            self._leer(m["id"])
            entrada = self._conversacion(clave)
            try:
                r = self.vender(texto, entrada, self.pedidos.setdefault(clave, []))
            except Exception as error:
                print(f"No se pudo atender un mensaje: {type(error).__name__}")
                return self._mandar(m["de"], ERROR)
            es_saludo = r["texto"].startswith("Hola, soy Lili")
            self._mandar(m["de"], (saludo.strip() if saludo and es_saludo else saludo + r["texto"])[:MAX_CARACTERES_WHATSAPP])

    def vender(self, texto, entrada, pedidos):
        cerebro = Cerebro()  # QuickJS no se comparte entre hilos; crearlo toma unos milisegundos
        estado = entrada[0] or None
        r = cerebro.responder(estado, texto, pedidos)
        if not r["entendido"] and not (estado or {}).get("paso") and self._usar_ia():
            try:
                uso = self._llamar(cerebro.instrucciones(), f"<mensaje>{texto.replace('<', ' ').replace('>', ' ')}</mensaje>")
                dato = leer_json(uso.get("texto") if isinstance(uso, dict) else uso)
                r = (cerebro.con_interpretacion(estado, dato, pedidos) if dato else None) or r
            except Exception as error:
                print(f"La IA no respondió ({type(error).__name__}); se usa la respuesta de las reglas.")
        entrada[0] = r["estado"]
        for accion in r["acciones"]:
            if accion["a"] == "pedido":
                pedidos.insert(0, accion["pedido"])
                del pedidos[MAX_PEDIDOS:]
        return r
