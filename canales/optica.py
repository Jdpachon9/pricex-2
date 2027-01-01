"""Lili para la óptica en tres canales a la vez: WhatsApp, Instagram y Messenger.

Los tres llegan al mismo webhook y los atiende el mismo cerebro de la página (optica/lili.js, ejecutado con QuickJS).
Comparten inventario y agenda: si dos personas quieren el último marco al mismo tiempo, en canales distintos, solo una
lo aparta. A la otra se le dice y se le ofrece uno parecido.

Además
- El dueño lleva el inventario por WhatsApp: «vendí un Cocora», «llegaron 5 Nevado», «¿qué se está acabando?».
- Cuando alguien pide una persona, Lili le avisa al dueño y deja de responder en esa conversación.
- Si el equipo contesta desde la bandeja de Meta, Lili se calla doce horas en ese chat.
- Los recordatorios salen por WhatsApp, una sola vez y dentro del horario de la Ley 2300 de 2023.

Variables de entorno
- META_VERIFY_TOKEN y META_APP_SECRET: la palabra del webhook y la clave secreta de la app de Meta.
- WHATSAPP_TOKEN y WHATSAPP_PHONE_ID: el canal de WhatsApp.
- PAGE_TOKEN y PAGE_ID: la página de Facebook. Con la cuenta de Instagram vinculada, el mismo token atiende los dos.
- META_APP_ID: distingue lo que envía Lili de lo que escribe el equipo en la bandeja de Meta.
- DUENO_WHATSAPP: números del dueño, separados por coma. TAREAS_TOKEN: clave de /tareas, la ruta de los recordatorios.
- BASE_DE_DATOS (ruta de SQLite), URL_PUBLICA (de donde salen las fotos) y GEMINI_API_KEY (opcional).
Un canal sin sus variables queda apagado y los demás siguen funcionando.

En Cloud Run va con una sola instancia (--max-instances 1): el inventario y los topes diarios viven en el servidor. Con varias
se descuadrarían, y un abuso subiría la cuenta. Las claves van en Secret Manager (--set-secrets).

Uso local: python3 -m canales.optica
"""
import hashlib
import hmac
import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import quickjs

API = "https://graph.facebook.com/v25.0"
COLOMBIA = timezone(timedelta(hours=-5))
MAX_AVISO = 1_000_000  # lo máximo que se acepta en un aviso, en bytes
ESPERA = 20  # segundos que una conexión puede pasar callada antes de cerrarla
# Van en todas las respuestas: el servidor no se puede mostrar dentro de otra página y el navegador no adivina el tipo de archivo
CABECERAS = {
    "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=31536000", "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
}


def dia_de(segundos):
    return datetime.fromtimestamp(segundos, COLOMBIA).date().isoformat()


def firma_valida(cuerpo, firma, secreto):
    """Meta firma cada aviso con la clave secreta de la app (encabezado X-Hub-Signature-256)."""
    if not secreto or not firma or not firma.startswith("sha256="):
        return False
    esperada = hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    # En bytes: una firma inventada con tildes u otros símbolos se rechaza en vez de causar un error
    return hmac.compare_digest(esperada.encode(), firma[len("sha256="):].encode("utf-8", "replace"))


def motivo(error):
    """Qué falló, sin teléfonos ni textos: el código HTTP y el mensaje de error de Meta."""
    if isinstance(error, urllib.error.HTTPError):
        try:
            detalle = json.loads(error.read() or b"{}").get("error") or {}
            return f"HTTP {error.code}: {detalle.get('message', '')} (código {detalle.get('code', '?')})"[:200]
        except Exception:
            return f"HTTP {error.code}"
    return type(error).__name__


def crear_llamar(clave, modelo):
    """Una consulta a Gemini."""
    from google import genai
    from google.genai import types
    cliente = genai.Client(api_key=clave)

    def llamar(instrucciones, mensaje):
        inicio = time.time()
        r = cliente.models.generate_content(
            model=modelo, contents=mensaje,
            config=types.GenerateContentConfig(system_instruction=instrucciones, response_mime_type="application/json"))
        uso = getattr(r, "usage_metadata", None)
        return {"texto": r.text or "", "segundos": round(time.time() - inicio, 2),
                "tokens_entrada": getattr(uso, "prompt_token_count", None),
                "tokens_salida": (getattr(uso, "candidates_token_count", None) or 0)
                + (getattr(uso, "thoughts_token_count", None) or 0)}
    return llamar


OPTICA = Path(__file__).resolve().parents[1] / "optica"
URL_PUBLICA = "https://jdpachon9.github.io/pricex-2/optica/"
CANALES = ("whatsapp", "instagram", "messenger")
LARGO = {"whatsapp": 4000, "instagram": 900, "messenger": 1900}  # cada canal corta en un punto distinto
MAX_POR_PERSONA_AL_DIA, MAX_IA_AL_DIA, MAX_CARACTERES = 60, 500, 400
HORAS_DE_PAUSA, DIAS_DE_MENSAJES = 12, 30
PRIVACIDAD = ("Uso tu nombre y tu celular solo para tu cita o tu apartado. No me escribas tu fórmula ni datos de tarjetas. "
              "Más en " + URL_PUBLICA + "#politicas")
SOLO_TEXTO = "Por ahora solo leo texto. Escríbeme qué necesitas y te ayudo."
LIMITE = "Por hoy llegaste al límite de mensajes. Mañana sigo ayudándote."
ERROR = "Tuve un problema para responderte. ¿Me lo escribes de nuevo?"


# ---------------------------------------------------------------- lo que llega de Meta
def mensajes_de(payload):
    """Los mensajes de los tres canales con una sola forma: {canal, id, de, texto, tipo}. tipo: texto, otro o equipo."""
    salida, objeto = [], payload.get("object")
    for entrada in payload.get("entry") or []:
        for cambio in entrada.get("changes") or []:  # WhatsApp
            for m in (cambio.get("value") or {}).get("messages") or []:
                if m.get("type") in ("reaction", "system"):
                    continue
                i = m.get("interactive") or {}
                eleccion = i.get("button_reply") or i.get("list_reply") or {}
                texto = (m.get("text") or {}).get("body") or eleccion.get("id") or (m.get("button") or {}).get("text")
                salida.append({"canal": "whatsapp", "id": m.get("id"), "de": m.get("from"), "texto": texto or "",
                               "tipo": "texto" if texto else "otro"})
        for e in entrada.get("messaging") or []:  # Messenger e Instagram
            canal = "instagram" if objeto == "instagram" else "messenger"
            m, boton = e.get("message") or {}, e.get("postback") or {}
            if m.get("is_echo"):  # lo que salió de la página: de Lili o de una persona del equipo
                salida.append({"canal": canal, "id": m.get("mid"), "de": (e.get("recipient") or {}).get("id"), "texto": "",
                               "tipo": "equipo", "app": str(m.get("app_id") or "")})
            elif m or boton:
                texto = (m.get("quick_reply") or {}).get("payload") or m.get("text") or boton.get("payload") or boton.get("title")
                salida.append({"canal": canal, "id": m.get("mid") or boton.get("mid") or f"{e.get('timestamp')}-{(e.get('sender') or {}).get('id')}",
                               "de": (e.get("sender") or {}).get("id"), "texto": texto or "", "tipo": "texto" if texto else "otro"})
    return [m for m in salida if m["id"] and m["de"]]


# ---------------------------------------------------------------- lo que sale hacia la persona
def _partir(texto, largo):
    """Corta en un salto de línea o en un espacio, nunca en medio de una palabra."""
    partes = []
    while len(texto) > largo:
        corte = max(texto.rfind("\n", 0, largo), texto.rfind(" ", 0, largo))
        corte = corte if corte > largo // 2 else largo
        partes.append(texto[:corte].strip())
        texto = texto[corte:].strip()
    return partes + ([texto] if texto else [])


def cuerpos_whatsapp(de, respuestas, botones, productos, url):
    base = {"messaging_product": "whatsapp", "recipient_type": "individual", "to": de}
    salida = []
    for texto in respuestas:
        salida += [{**base, "type": "text", "text": {"body": t, "preview_url": False}} for t in _partir(texto, LARGO["whatsapp"])]
    for i, p in enumerate(productos, 1):
        salida.append({**base, "type": "image", "image": {"link": url + p["foto"], "caption": f"*{i}. {p['nombre']}*\n{p['precio']}, solo el marco\n{p['corto']}"}})
    if botones:
        ultimo = salida[-1] if salida and salida[-1]["type"] == "text" and len(salida[-1]["text"]["body"]) <= 1000 else None
        cuerpo = {"text": ultimo["text"]["body"] if ultimo else "¿Qué quieres hacer?"}
        if ultimo:
            salida.pop()  # el texto y los botones van en un solo mensaje
        if len(botones) <= 3 and all(len(b) <= 20 for b in botones):
            accion = {"type": "button", "body": cuerpo, "action": {"buttons": [{"type": "reply", "reply": {"id": b, "title": b}} for b in botones]}}
        else:
            filas = [{"id": b[:200], "title": b if len(b) <= 24 else b[:23] + "…", **({"description": b[:72]} if len(b) > 24 else {})} for b in botones[:10]]
            accion = {"type": "list", "body": cuerpo, "action": {"button": "Ver opciones", "sections": [{"rows": filas}]}}
        salida.append({**base, "type": "interactive", "interactive": accion})
    return salida


def cuerpos_pagina(canal, de, respuestas, botones, productos, url):
    base = {"recipient": {"id": de}, "messaging_type": "RESPONSE"}
    salida = []
    for texto in respuestas:
        salida += [{**base, "message": {"text": t}} for t in _partir(texto, LARGO[canal])]
    if productos:
        salida.append({**base, "message": {"attachment": {"type": "template", "payload": {"template_type": "generic", "elements": [
            {"title": f"{p['nombre']}, {p['precio']}"[:80], "subtitle": f"Solo el marco. {p['corto']}"[:80], "image_url": url + p["foto"],
             "buttons": [{"type": "postback", "title": "Lo quiero", "payload": f"Quiero apartar {p['nombre']}"}]} for p in productos]}}}})
    if botones:  # hasta 13 respuestas rápidas de 20 letras; van pegadas al último mensaje
        rapidas = [{"content_type": "text", "title": b if len(b) <= 20 else b[:19] + "…", "payload": b} for b in botones[:13]]
        salida[-1]["message"]["quick_replies"] = rapidas
    return salida


class Meta:
    """Envía por la API de Meta. En las pruebas se reemplaza por una versión falsa y no sale nada a internet."""

    def __init__(self, entorno, api=API):
        self.api, self.rutas = api, {}
        if entorno.get("WHATSAPP_TOKEN") and entorno.get("WHATSAPP_PHONE_ID"):
            self.rutas["whatsapp"] = (entorno["WHATSAPP_PHONE_ID"], entorno["WHATSAPP_TOKEN"])
        if entorno.get("PAGE_TOKEN") and entorno.get("PAGE_ID"):
            self.rutas["messenger"] = self.rutas["instagram"] = (entorno["PAGE_ID"], entorno["PAGE_TOKEN"])

    def __call__(self, canal, cuerpo):
        if canal not in self.rutas:
            raise RuntimeError(f"El canal {canal} no está configurado")
        ident, token = self.rutas[canal]
        pedido = urllib.request.Request(f"{self.api}/{ident}/messages", data=json.dumps(cuerpo).encode(), method="POST",
                                        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=15) as r:
            return r.status


# ---------------------------------------------------------------- el cerebro y la memoria
class Cerebro:
    """optica/inventario.js y optica/lili.js vistos desde Python. Todo entra y sale como JSON."""

    def __init__(self, carpeta=OPTICA):
        self._js = quickjs.Context()
        for nombre in ("inventario.js", "lili.js"):
            self._js.eval((carpeta / nombre).read_text(encoding="utf-8"))
        self._js.eval("var CAT = " + (carpeta / "catalogo.json").read_text(encoding="utf-8"))
        self._js.eval("""
            var J = JSON.parse, contexto = c => ({...c, catalogo: CAT, real: true});
            var salida = (r, c) => r ? JSON.stringify({...r, fichas: r.respuestas.filter(x => x.t === 'productos').flatMap(x => x.ids).map(id => {
              var p = Inventario.prod(CAT, id); return {id, nombre: p.nombre, corto: p.corto, precio: Inventario.pesos(Inventario.precio(CAT, c.inv, id)), foto: 'marcos/' + (p.foto || p.id) + '.jpg'}; })}) : 'null';
            var responder = (e, t, c) => { c = contexto(J(c)); return salida(Lili.responder(J(e), J(t), c), c); };
            var interpretada = (e, d, c) => { c = contexto(J(c)); return salida(Lili.conInterpretacion(J(e), J(d), c), c); };
            var ordenar = (S, t, a) => JSON.stringify(Inventario.ordenar(CAT, J(S), J(t), J(a)));
            var mensajes = (S, a) => JSON.stringify(Inventario.sePuedeEscribir(J(a)) ? Inventario.mensajes(CAT, J(S), J(a)) : []);
            var inicial = a => { var S = Inventario.nuevo(); CAT.productos.forEach(p => { S = Inventario.mover(S, {tipo: 'entrada', p: p.id, n: p.inicial, nota: 'Inventario inicial', ahora: J(a), canal: 'inicial'}); }); return JSON.stringify(S); };
        """)

    def __getattr__(self, funcion):
        return lambda *a: json.loads(self._js.get(funcion)(*(json.dumps(x, ensure_ascii=False) for x in a)))

    def instrucciones(self):
        return self._js.eval("Lili.instrucciones(CAT)")


def tapar(texto):
    """Lo que no se guarda ni se le envía a la IA: tarjetas, celulares, correos y números de una fórmula."""
    texto = re.sub(r"(?:\d[ -]?){9,19}", "[número] ", texto)
    texto = re.sub(r"[^\s@]+@[^\s@]+", "[correo]", texto)
    return re.sub(r"[+\-−]\s?\d{1,2}(?:[.,]\d{1,2})?", "[fórmula]", texto)


class Almacen:
    """Inventario, agenda y conversaciones en una base compartida por los tres canales.

    El inventario se guarda con número de versión: quien llega con una versión vieja no escribe, y su mensaje se atiende
    otra vez con los datos nuevos. Así dos chats en paralelo no se pisan."""

    def __init__(self, ruta, inicial):
        self._ruta, self._local = str(ruta), threading.local()
        with self.db() as c:
            c.executescript("""
                create table if not exists inventario (id integer primary key check (id = 1), version integer not null, datos text not null);
                create table if not exists conversaciones (clave text primary key, canal text not null, estado text not null, mios text not null default '[]',
                    pausa real not null default 0, persona integer not null default 0, dia text not null default '', n integer not null default 0, t real not null);
                create table if not exists mensajes (id integer primary key, clave text not null, canal text not null, quien text not null, texto text not null, t real not null);
                create table if not exists vistos (id text primary key, t real not null);
                create table if not exists enviados (id text primary key, t real not null);""")
            c.execute("insert or ignore into inventario values (1, 1, ?)", (json.dumps(inicial),))

    def db(self):
        if not hasattr(self._local, "c"):  # una conexión por hilo
            self._local.c = sqlite3.connect(self._ruta, timeout=30)
            self._local.c.execute("pragma journal_mode=wal")
        return self._local.c

    def inventario(self):
        version, datos = self.db().execute("select version, datos from inventario where id = 1").fetchone()
        return version, json.loads(datos)

    def guardar_inventario(self, version, datos):
        with self.db() as c:
            return c.execute("update inventario set datos = ?, version = version + 1 where id = 1 and version = ?",
                             (json.dumps(datos, ensure_ascii=False), version)).rowcount == 1

    def con_inventario(self, f, intentos=60):
        """f(inventario) -> (respuesta, inventario nuevo o None). Se repite si otro chat cambió el inventario entretanto."""
        for _ in range(intentos):
            version, inv = self.inventario()
            respuesta, nuevo = f(inv)
            if nuevo is None or self.guardar_inventario(version, nuevo):
                return respuesta
        raise RuntimeError("El inventario está muy ocupado")

    def primera_vez(self, tabla, ident, t):
        with self.db() as c:
            return c.execute(f"insert or ignore into {tabla} values (?, ?)", (ident, t)).rowcount == 1

    def conversacion(self, clave, canal, t):
        with self.db() as c:
            c.execute("insert or ignore into conversaciones (clave, canal, estado, t) values (?, ?, 'null', ?)", (clave, canal, t))
        fila = self.db().execute("select estado, mios, pausa, persona, dia, n from conversaciones where clave = ?", (clave,)).fetchone()
        return dict(zip(("estado", "mios", "pausa", "persona", "dia", "n"), (json.loads(fila[0]), json.loads(fila[1]), *fila[2:])))

    def guardar(self, clave, **campos):
        campos = {k: json.dumps(v, ensure_ascii=False) if k in ("estado", "mios") else v for k, v in campos.items()}
        with self.db() as c:
            c.execute(f"update conversaciones set {', '.join(k + ' = ?' for k in campos)} where clave = ?", (*campos.values(), clave))

    def anotar(self, clave, canal, quien, texto, t):
        with self.db() as c:
            c.execute("insert into mensajes (clave, canal, quien, texto, t) values (?, ?, ?, ?, ?)", (clave, canal, quien, tapar(texto)[:1000], t))

    def bandeja(self):
        """Una fila por conversación, de la más reciente a la más vieja: la bandeja única de los tres canales."""
        return [dict(zip(("clave", "canal", "persona", "ultimo", "t"), f)) for f in self.db().execute(
            "select c.clave, c.canal, c.persona, (select texto from mensajes m where m.clave = c.clave order by m.id desc limit 1), c.t "
            "from conversaciones c order by c.persona desc, c.t desc")]

    def limpiar(self, t):
        with self.db() as c:
            c.execute("delete from mensajes where t < ?", (t - DIAS_DE_MENSAJES * 86400,))
            c.execute("delete from vistos where t < ?", (t - 3 * 86400,))


# ---------------------------------------------------------------- Lili
class LiliOptica:
    def __init__(self, almacen, enviar, llamar=None, duenos=(), app_id="", url=URL_PUBLICA, sal="", reloj=time.time, azar=None):
        self.almacen, self.enviar, self.llamar, self.url, self.reloj, self.azar = almacen, enviar, llamar, url, reloj, azar
        self.duenos, self.app_id, self.sal = {re.sub(r"\D", "", d) for d in duenos if d}, str(app_id or ""), sal
        self._candado, self._candados, self._ia = threading.Lock(), {}, ("", 0)

    def clave(self, canal, de):  # el identificador de la persona no se guarda, solo su huella
        return canal[:2] + "-" + hashlib.sha256((self.sal + canal + de).encode()).hexdigest()[:16]

    def recibir(self, payload):
        n = 0
        for m in mensajes_de(payload):
            if self.almacen.primera_vez("vistos", m["canal"][:2] + m["id"], self.reloj()):  # Meta puede repetir un aviso
                self.atender(m)
                n += 1
        return n

    def atender(self, m):
        clave, t = self.clave(m["canal"], m["de"]), self.reloj()
        with self._candado:
            candado = self._candados.setdefault(clave, threading.Lock())
        with candado:  # los mensajes de una persona van en orden; los de personas distintas, en paralelo
            if m["tipo"] == "equipo":
                if m["app"] != self.app_id or not self.app_id:
                    self.almacen.conversacion(clave, m["canal"], t)
                    self.almacen.guardar(clave, pausa=t + HORAS_DE_PAUSA * 3600, persona=0, t=t)
                return
            try:
                if m["canal"] == "whatsapp" and m["de"] in self.duenos:
                    return self._dueno(m, t)
                self._cliente(m, clave, t)
            except Exception as error:
                print(f"No se pudo atender un mensaje de {m['canal']}: {type(error).__name__}")
                self._mandar(m["canal"], m["de"], [ERROR])

    # ------------------------------------------------ el cliente
    def _cliente(self, m, clave, t):
        c, hoy = self.almacen.conversacion(clave, m["canal"], t), dia_de(t)
        texto = m["texto"].strip()[:MAX_CARACTERES]
        self.almacen.anotar(clave, m["canal"], "cliente", texto or "[archivo]", t)
        n = c["n"] + 1 if c["dia"] == hoy else 1
        self.almacen.guardar(clave, dia=hoy, n=n, t=t)
        if c["pausa"] > t:
            return  # lo está atendiendo una persona
        if n > MAX_POR_PERSONA_AL_DIA:
            return self._mandar(m["canal"], m["de"], [LIMITE]) if n == MAX_POR_PERSONA_AL_DIA + 1 else None
        primero = not c["dia"]
        if not texto:
            return self._mandar(m["canal"], m["de"], [SOLO_TEXTO] + ([PRIVACIDAD] if primero else []))
        r = self.almacen.con_inventario(lambda inv: self._pensar(c, texto, inv, m["canal"], t))
        cambios = {"estado": r["estado"], "mios": c["mios"] + [k for a in r["acciones"] if a["a"] == "inventario" for k in a["codigos"]]}
        if any(a["a"] == "persona" for a in r["acciones"]):
            cambios.update(persona=1, pausa=t + HORAS_DE_PAUSA * 3600)
            for d in self.duenos:
                self._mandar("whatsapp", d, [f"Una persona pide hablar contigo por {m['canal'].capitalize()}. Dijo: «{tapar(texto)[:200]}». Respóndele desde la bandeja de Meta."])
        self.almacen.guardar(clave, **cambios)
        textos = [x["texto"] for x in r["respuestas"] if x["t"] == "texto"] + ([PRIVACIDAD] if primero else [])
        self.almacen.anotar(clave, m["canal"], "lili", " ".join(textos), t)
        self._mandar(m["canal"], m["de"], textos, r["chips"], r["fichas"])

    def _pensar(self, c, texto, inv, canal, t):
        cerebro, ctx = Cerebro(), {"inv": inv, "mios": c["mios"], "canal": canal, "ahora": int(t * 1000)}
        if self.azar is not None:
            ctx["azar"] = self.azar
        r = cerebro.responder(c["estado"], texto, ctx)
        if not r["entendido"] and not (c["estado"] or {}).get("paso") and self._usar_ia(t):
            try:  # la IA solo interpreta; lo que propone lo revisan las reglas
                uso = self.llamar(cerebro.instrucciones(), f"<mensaje>{re.sub('[<>]', ' ', tapar(texto))}</mensaje>")
                dato = re.search(r"\{.*\}", uso.get("texto") if isinstance(uso, dict) else uso, re.S)
                r = (cerebro.interpretada(c["estado"], json.loads(dato.group(0)), ctx) if dato else None) or r
            except Exception as error:
                print(f"La IA no respondió ({type(error).__name__}); se usa la respuesta de las reglas.")
        nuevo = next((a["inv"] for a in r["acciones"] if a["a"] == "inventario"), None)
        return r, nuevo

    def _usar_ia(self, t):
        if not self.llamar:
            return False
        with self._candado:
            dia, n = self._ia
            n = n if dia == dia_de(t) else 0
            self._ia = (dia_de(t), n + 1)
            return n < MAX_IA_AL_DIA

    # ------------------------------------------------ el dueño
    def _dueno(self, m, t):
        def f(inv):
            r = Cerebro().ordenar(inv, m["texto"][:MAX_CARACTERES], int(t * 1000))
            return r["texto"], r["S"] if r["cambio"] else None
        self._mandar("whatsapp", m["de"], [self.almacen.con_inventario(f)])

    # ------------------------------------------------ recordatorios
    def recordatorios(self):
        """Se llama una vez por hora. Fuera de la ventana de 24 horas, WhatsApp exige una plantilla aprobada por Meta."""
        t, n = self.reloj(), 0
        self.almacen.limpiar(t)
        for r in Cerebro().mensajes(self.almacen.inventario()[1], int(t * 1000)):
            ident = hashlib.sha256((r["motivo"] + r["celular"] + r["texto"]).encode()).hexdigest()
            if not self.almacen.primera_vez("enviados", ident, t):
                continue
            nombre = {"Cita de mañana": "cita_manana", "Apartado por vencer": "apartado_por_vencer", "Gafas listas": "gafas_listas"}[r["motivo"]]
            try:
                self.enviar("whatsapp", {"messaging_product": "whatsapp", "to": "57" + r["celular"], "type": "template", "template": {
                    "name": nombre, "language": {"code": "es_CO"}, "components": [{"type": "body", "parameters": [{"type": "text", "text": r["texto"]}]}]}})
                n += 1
            except Exception as error:
                print(f"No se pudo enviar un recordatorio: {motivo(error)}")
        return n

    def _mandar(self, canal, de, textos, botones=(), productos=()):
        hacer = cuerpos_whatsapp(de, textos, list(botones), productos, self.url) if canal == "whatsapp" else cuerpos_pagina(canal, de, textos, list(botones), productos, self.url)
        for cuerpo in hacer:
            try:
                self.enviar(canal, cuerpo)
            except Exception as error:  # nunca se registran teléfonos ni textos
                print(f"No se pudo enviar por {canal}: {motivo(error)}")


# ---------------------------------------------------------------- el servidor
def crear_servidor(lili, verify_token, app_secret, tareas_token, puerto):
    igual = lambda a, b: bool(b) and hmac.compare_digest(a.encode(), b.encode())

    class Manejador(BaseHTTPRequestHandler):
        timeout = ESPERA

        def version_string(self):  # sin decir qué programa ni qué versión corre
            return "Lili"

        def end_headers(self):
            for nombre, valor in CABECERAS.items():
                self.send_header(nombre, valor)
            super().end_headers()

        def do_GET(self):
            url, q = urlparse(self.path), parse_qs(urlparse(self.path).query)
            if url.path != "/webhook":
                return self._fin(200, "Lili está despierta")
            ok = q.get("hub.mode", [""])[0] == "subscribe" and igual(q.get("hub.verify_token", [""])[0], verify_token)
            return self._fin(200, q.get("hub.challenge", [""])[0]) if ok else self._fin(403, "token incorrecto")

        def do_POST(self):
            ruta, largo = urlparse(self.path).path, self.headers.get("Content-Length") or "0"
            if not re.fullmatch(r"[0-9]{1,15}", largo):  # un tamaño negativo haría leer sin límite
                return self._fin(400, "")
            if int(largo) > MAX_AVISO:
                return self._fin(413, "")
            cuerpo = self.rfile.read(int(largo))
            if ruta == "/tareas":
                return self._fin(200, str(lili.recordatorios())) if igual(self.headers.get("X-Tareas", ""), tareas_token) else self._fin(401, "")
            if ruta != "/webhook":
                return self._fin(404, "")
            if not firma_valida(cuerpo, self.headers.get("X-Hub-Signature-256", ""), app_secret):
                return self._fin(401, "firma inválida")
            try:
                payload = json.loads(cuerpo)
            except (ValueError, RecursionError):
                return self._fin(400, "")
            if not isinstance(payload, dict):
                return self._fin(400, "")
            try:
                lili.recibir(payload)
            except Exception as error:
                print(f"No se pudo leer un aviso de Meta: {type(error).__name__}")
                return self._fin(500, "")
            self._fin(200, "ok")

        def _fin(self, codigo, texto):
            datos = texto.encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("", puerto), Manejador)


def main(entorno=os.environ):
    enviar = Meta(entorno)
    faltan = [v for v in ("META_VERIFY_TOKEN", "META_APP_SECRET") if not entorno.get(v)]
    if faltan or not enviar.rutas:
        print("Faltan variables: " + ", ".join(faltan + ([] if enviar.rutas else ["las de al menos un canal"])))
        return 2
    clave = entorno.get("GEMINI_API_KEY")
    lili = LiliOptica(Almacen(entorno.get("BASE_DE_DATOS") or "optica.db", Cerebro().inicial(int(time.time() * 1000))), enviar,
                      crear_llamar(clave, entorno.get("MODELO") or "gemini-3.5-flash-lite") if clave else None,
                      (entorno.get("DUENO_WHATSAPP") or "").split(","), entorno.get("META_APP_ID"), entorno.get("URL_PUBLICA") or URL_PUBLICA,
                      entorno.get("LILI_SAL") or entorno["META_APP_SECRET"])
    puerto = int(entorno.get("PORT") or 8080)
    print(f"Lili escucha en el puerto {puerto}: {', '.join(c for c in CANALES if c in enviar.rutas)}.")
    crear_servidor(lili, entorno["META_VERIFY_TOKEN"], entorno["META_APP_SECRET"], entorno.get("TAREAS_TOKEN"), puerto).serve_forever()


if __name__ == "__main__":
    raise SystemExit(main())
