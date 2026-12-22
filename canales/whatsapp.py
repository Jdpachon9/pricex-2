"""Lili en WhatsApp: el mismo equipo de agentes de la página, atendiendo por chat.

Cómo funciona
1. Meta llama a este servidor (webhook) cada vez que alguien le escribe al número de Lili.
2. El servidor comprueba que el aviso viene de Meta (firma), marca el mensaje como leído, muestra «escribiendo…»,
   lo atiende con el mismo código de la página y responde por la API de WhatsApp de Meta (Cloud API).
3. Cada persona tiene su conversación, que se olvida tras 30 minutos sin mensajes. Los teléfonos no se guardan:
   en memoria se usan disfrazados y en la hoja de uso cada conversación tiene un código al azar que empieza por «wa-».

Variables de entorno (en Cloud Run)
- WHATSAPP_TOKEN y WHATSAPP_PHONE_ID: el token de la app de Meta y el identificador del número (Phone Number ID).
- WHATSAPP_VERIFY_TOKEN: una palabra que tú inventas, para que Meta confirme el webhook.
- WHATSAPP_APP_SECRET: la clave secreta de la app de Meta; con ella se comprueba que cada aviso viene de Meta.
- GEMINI_API_KEY (opcional): sin ella, Lili atiende con la versión sin IA. MODELO cambia el modelo.
- HOJA_DE_USO_URL y HOJA_DE_USO_CUENTA (opcionales): la hoja de uso, la misma de la página.
- MAX_MENSAJES_DIA (opcional): mensajes con IA al día entre todas las personas; después sigue sin IA.
- LILI_ENLACES=1 (opcional): manda el enlace de cada opción. Va apagado mientras el catálogo sea simulado.
- LILI_MODO=tienda (opcional): atiende como asesora de la tienda (canales/tienda.py), en vez de comparar productos.

Uso local: python3 -m canales.whatsapp
"""

import hashlib
import hmac
import json
import os
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import OrderedDict
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from pricex.agente import Asistente
from pricex.catalogo import CatalogoSimulado
from pricex.linea_base import interpretar_sin_ia
from pricex.multiagente import Conversacion, Equipo, atender_uniendo
from pricex.respuesta import nombre_publicacion, texto_calificacion, texto_vendedor
from pricex.tablero import evento_de, marcas_del_catalogo
from pricex.texto import fecha_larga, palabras, pesos

RAIZ = Path(__file__).resolve().parents[1]
API = "https://graph.facebook.com/v25.0"
COLOMBIA = timezone(timedelta(hours=-5))  # los límites diarios se cuentan en hora de Colombia
MINUTOS_DE_CONVERSACION = 30
MAX_MENSAJES_POR_PERSONA_AL_DIA = 30
MAX_MENSAJES_IA_AL_DIA = 300    # igual que la página
MAX_CARACTERES = 300            # igual que la página
MAX_CARACTERES_WHATSAPP = 4000  # WhatsApp acepta hasta 4.096 en un mensaje de texto

BIENVENIDA = ("Hola, soy Lili, tu asistente de compras. Dime qué quieres comprar y te muestro las 3 mejores opciones. "
              "Para acertar, incluye el producto (con marca y modelo, si ya sabes cuál), cuánto quieres gastar como "
              "máximo y tu ciudad.")
AVISO = ("Por ahora trabajo con un catálogo de prueba: precios, vendedores y entregas son de ejemplo, y no estoy "
         "afiliada a Mercado Libre. No me escribas datos personales.")
AVISO_IA = " En el plan gratuito, Google puede usar los mensajes para mejorar sus productos."
OTRA_VEZ = "Hola de nuevo. ¿Qué quieres comprar hoy?"
DE_NADA = "Con gusto. Cuando quieras comparar otra cosa, aquí estoy."
SOLO_TEXTO = "Por ahora solo leo mensajes de texto: no escucho audios ni veo fotos. Escríbeme qué quieres comprar."
LIMITE = "Por hoy llegaste al límite de mensajes. Mañana sigo ayudándote."
ERROR = "Tuve un problema para responderte. ¿Me lo escribes de nuevo?"
DE_NUEVO = "Listo, empecemos de nuevo. ¿Qué quieres comprar hoy?"
SIN_ENLACES = "Son publicaciones de prueba, así que todavía no tienen enlace de compra."

SALUDOS = {"hola", "holi", "ola", "buenas", "buenos dias", "buenas tardes", "buenas noches", "buen dia", "hey", "hi",
           "hello", "que tal", "hola lili", "hola lily", "hola buenas", "hola buenos dias", "hola buenas tardes",
           "hola buenas noches"}
GRACIAS = {"gracias", "muchas gracias", "mil gracias", "ok gracias", "listo gracias", "gracias lili", "dale gracias",
           "perfecto gracias", "super gracias"}
NUEVO = {"nuevo", "nueva", "nueva busqueda", "empezar de nuevo", "empecemos de nuevo", "otra cosa", "borrar",
         "reiniciar", "otra busqueda"}
IGNORADOS = {"reaction", "system"}  # una reacción con emoji no necesita respuesta


def dia_de(segundos):
    return datetime.fromtimestamp(segundos, COLOMBIA).date().isoformat()


# ---------------------------------------------------------------- lo que llega de Meta
def firma_valida(cuerpo, firma, secreto):
    """Meta firma cada aviso con la clave secreta de la app (encabezado X-Hub-Signature-256)."""
    if not secreto or not firma or not firma.startswith("sha256="):
        return False
    esperada = hmac.new(secreto.encode(), cuerpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperada, firma[len("sha256="):])


def mensajes_de(payload):
    """Los mensajes que trae un aviso de Meta. Los avisos de estado (enviado, entregado, leído) no traen mensajes."""
    salida = []
    for entrada in payload.get("entry") or []:
        for cambio in entrada.get("changes") or []:
            valor = cambio.get("value") or {}
            for m in valor.get("messages") or []:
                salida.append({"id": m.get("id"), "de": m.get("from"), "tipo": m.get("type"),
                               "texto": (m.get("text") or {}).get("body", "")})
    return [m for m in salida if m["id"] and m["de"]]


# ---------------------------------------------------------------- lo que sale hacia la persona
def linea_de_precio(o):
    """Igual que en la página."""
    envio = "envío gratis" if not o.get("costo_envio") else f"{pesos(o['costo_envio'])} de envío incluido"
    llega = f"llega el {fecha_larga(o['llega'])}" if o.get("llega") else "sin fecha de entrega"
    return f"{pesos(o['total'])} con {envio} · {llega}"


def texto_para_whatsapp(respuesta, con_enlaces=False):
    """El mensaje de Lili y, debajo, cada opción. En WhatsApp las negritas van entre asteriscos."""
    partes = [respuesta.get("mensaje") or ""]
    opciones = (respuesta.get("decision") or {}).get("opciones") or []
    for o in opciones:
        detalles = [texto_vendedor(o), texto_calificacion(o)]
        if o.get("cuotas"):
            detalles.append(f"{o['cuotas']} cuotas sin interés")
        lineas = [f"*{o['puesto']}. {nombre_publicacion(o)}*", linea_de_precio(o), " · ".join(detalles)]
        if con_enlaces and o.get("enlace"):
            lineas.append(o["enlace"])
        partes.append("\n".join(lineas))
    if opciones and not con_enlaces:
        partes.append(SIN_ENLACES)
    return "\n\n".join(p for p in partes if p)[:MAX_CARACTERES_WHATSAPP]


def _publicar(cuerpo, token, phone_id, api=API, tiempo=15):
    pedido = urllib.request.Request(f"{api}/{phone_id}/messages", data=json.dumps(cuerpo).encode(), method="POST",
                                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=tiempo) as r:
        return r.status


def enviar_por_whatsapp(telefono, texto, token, phone_id, api=API):
    return _publicar({"messaging_product": "whatsapp", "recipient_type": "individual", "to": telefono,
                      "type": "text", "text": {"body": texto, "preview_url": False}}, token, phone_id, api)


def marcar_leido(id_mensaje, token, phone_id, api=API):
    """Los dos chulos azules y el «escribiendo…», que se quita al responder o a los 25 segundos."""
    return _publicar({"messaging_product": "whatsapp", "status": "read", "message_id": id_mensaje,
                      "typing_indicator": {"type": "text"}}, token, phone_id, api)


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
    """La misma consulta a Gemini que hace la página (app.py, consultar_gemini)."""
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


# ---------------------------------------------------------------- Lili
class Lili:
    """Atiende los mensajes de WhatsApp. 'enviar(telefono, texto)' manda la respuesta y 'leer(id)' muestra
    «escribiendo…»; en las pruebas los dos son falsos y no sale nada a internet."""

    def __init__(self, catalogo, llamar=None, enviar=None, leer=None, registro=None, reloj=time.time, sal=None,
                 con_enlaces=False, max_ia_al_dia=MAX_MENSAJES_IA_AL_DIA,
                 max_por_persona=MAX_MENSAJES_POR_PERSONA_AL_DIA):
        self.catalogo, self.llamar, self.enviar, self.leer = catalogo, llamar, enviar, leer
        self.registro, self.reloj, self.con_enlaces = registro, reloj, con_enlaces
        self.max_ia_al_dia, self.max_por_persona = max_ia_al_dia, max_por_persona
        self.marcas = marcas_del_catalogo(catalogo)
        self.sal = sal or os.urandom(16).hex()  # disfraza los teléfonos; sin LILI_SAL cambia al reiniciar
        self._candado = threading.Lock()
        self._candados = {}                    # los mensajes de una persona se atienden en orden, uno a la vez
        self._conversaciones = {}              # clave -> [Conversacion, último mensaje, sesión]
        self._vistos = OrderedDict()           # Meta puede repetir un aviso: cada mensaje se atiende una vez
        self._por_dia = {}                     # clave -> (día, mensajes)
        self._ia_hoy = (None, 0)               # (día, mensajes con IA entre todos)
        self._sin_ia_el = None                 # día en que se acabó la cuota gratuita de Gemini

    def clave(self, telefono):
        return hashlib.sha256((self.sal + telefono).encode()).hexdigest()[:16]

    def bienvenida(self):
        return BIENVENIDA + "\n\n" + AVISO + (AVISO_IA if self.llamar else "")

    # ------------------------------------------------ recibir
    def recibir(self, payload):
        atendidos = 0
        for m in mensajes_de(payload):
            with self._candado:
                if m["id"] in self._vistos:
                    continue
                self._vistos[m["id"]] = True
                while len(self._vistos) > 5000:
                    self._vistos.popitem(last=False)
            self.atender_mensaje(m)
            atendidos += 1
        return atendidos

    def atender_mensaje(self, m):
        if m["tipo"] in IGNORADOS:
            return
        clave = self.clave(m["de"])
        with self._candado:
            candado = self._candados.setdefault(clave, threading.Lock())
        with candado:
            n = self._contar(clave)
            if n > self.max_por_persona:
                if n == self.max_por_persona + 1:  # se avisa una vez; después, silencio hasta mañana
                    self._mandar(m["de"], LIMITE)
                return
            saludo = self.bienvenida() + "\n\n" if n == 1 else ""
            texto = (m["texto"] or "").strip()[:MAX_CARACTERES] if m["tipo"] == "text" else ""
            if not texto:
                return self._mandar(m["de"], saludo + SOLO_TEXTO)
            corto = " ".join(palabras(texto))
            if corto in SALUDOS:
                return self._mandar(m["de"], saludo.strip() or OTRA_VEZ)
            if corto in GRACIAS:
                return self._mandar(m["de"], DE_NADA)
            entrada = self._conversacion(clave)
            if corto in NUEVO:
                entrada[0] = Conversacion()
                return self._mandar(m["de"], saludo + DE_NUEVO)
            self._leer(m["id"])
            try:
                respuesta = self._responder(texto, entrada)
            except Exception as error:
                print(f"No se pudo atender un mensaje: {type(error).__name__}")
                return self._mandar(m["de"], ERROR)
            self._mandar(m["de"], saludo + texto_para_whatsapp(respuesta, self.con_enlaces))
            self._registrar(respuesta, entrada[2])

    # ------------------------------------------------ memoria y límites
    def _contar(self, clave):
        """Cuántos mensajes lleva hoy la persona, contando este."""
        hoy = dia_de(self.reloj())
        with self._candado:
            dia, n = self._por_dia.get(clave, (hoy, 0))
            n = n + 1 if dia == hoy else 1
            self._por_dia[clave] = (hoy, n)
            if len(self._por_dia) > 10000:
                self._por_dia = {k: v for k, v in self._por_dia.items() if v[0] == hoy}
            return n

    def _conversacion(self, clave):
        """[Conversacion, último mensaje, sesión] de la persona; tras 30 minutos sin mensajes empieza otra."""
        ahora = self.reloj()
        with self._candado:
            for vieja in [k for k, (_, t, _) in self._conversaciones.items()
                          if ahora - t > 60 * MINUTOS_DE_CONVERSACION]:
                del self._conversaciones[vieja]
            if clave not in self._conversaciones:
                self._conversaciones[clave] = [Conversacion(), ahora, "wa-" + uuid.uuid4().hex[:12]]
            self._conversaciones[clave][1] = ahora
            return self._conversaciones[clave]

    def _usar_ia(self):
        """Como en la página: con IA mientras haya clave, cuota de Gemini y cupo del día; si no, sin IA."""
        hoy = dia_de(self.reloj())
        if not self.llamar or self._sin_ia_el == hoy:
            return False
        with self._candado:
            dia, n = self._ia_hoy
            n = n if dia == hoy else 0
            if n >= self.max_ia_al_dia:
                return False
            self._ia_hoy = (hoy, n + 1)
            return True

    def _llamar(self, instrucciones, mensaje):
        try:
            return self.llamar(instrucciones, mensaje)
        except Exception as error:
            if "429" in str(error) or "RESOURCE_EXHAUSTED" in str(error):
                self._sin_ia_el = dia_de(self.reloj())  # el resto del día atiende la versión sin IA
            raise

    def _responder(self, texto, entrada):
        if self._usar_ia():  # con IA, el Coordinador decide si el mensaje ajusta el pedido o empieza otro
            try:
                return Equipo(self.catalogo, self._llamar, tolerar_errores=True).atender(texto, entrada[0])
            except Exception as error:
                print(f"El equipo de agentes falló ({type(error).__name__}); responde la versión sin IA.")
        # Sin IA la memoria pega los mensajes. En la página hay un botón para empezar de nuevo; aquí, si el mensaje
        # pide otro producto, la conversación empieza otra vez para no mezclar, por ejemplo, un celular y una freidora.
        vigente = entrada[0].pedido_vigente
        if vigente:
            antes, ahora = interpretar_sin_ia(vigente).get("producto"), interpretar_sin_ia(texto).get("producto")
            if antes and ahora and antes != ahora:
                entrada[0] = Conversacion()
        return atender_uniendo(Asistente(self.catalogo), entrada[0], texto)

    # ------------------------------------------------ salidas (nunca registran teléfonos ni textos)
    def _mandar(self, telefono, texto):
        try:
            self.enviar(telefono, texto)
        except Exception as error:
            print(f"No se pudo enviar la respuesta: {motivo(error)}")

    def _leer(self, id_mensaje):
        if not self.leer:
            return
        try:
            self.leer(id_mensaje)
        except Exception as error:
            print(f"No se pudo marcar como leído: {motivo(error)}")

    def _registrar(self, respuesta, sesion):
        if not self.registro:
            return
        try:  # como en la página: solo datos estructurados, nunca lo que escribió la persona
            self.registro.agregar(evento_de(respuesta, sesion=sesion, marcas=self.marcas))
        except Exception as error:
            print(f"No se pudo guardar el uso: {type(error).__name__}")


# ---------------------------------------------------------------- el servidor
def crear_servidor(lili, verify_token, app_secret, puerto):
    class Manejador(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path != "/webhook":
                return self._responder(200, "Lili está despierta")
            q = parse_qs(url.query)
            token = q.get("hub.verify_token", [""])[0]
            if (q.get("hub.mode", [""])[0] == "subscribe" and verify_token
                    and hmac.compare_digest(token.encode(), verify_token.encode())):
                return self._responder(200, q.get("hub.challenge", [""])[0])
            return self._responder(403, "token incorrecto")

        def do_POST(self):
            if urlparse(self.path).path != "/webhook":
                return self._responder(404, "")
            largo = int(self.headers.get("Content-Length") or 0)
            if largo > 1_000_000:
                return self._responder(413, "")
            cuerpo = self.rfile.read(largo)
            if not firma_valida(cuerpo, self.headers.get("X-Hub-Signature-256", ""), app_secret):
                return self._responder(401, "firma inválida")
            try:
                payload = json.loads(cuerpo)
            except ValueError:
                return self._responder(400, "")
            # Se atiende antes de contestar a Meta: así Cloud Run no frena el trabajo. Si Meta se cansa de esperar
            # y repite el aviso, el mensaje repetido se reconoce y no se responde dos veces.
            lili.recibir(payload)
            self._responder(200, "ok")

        def _responder(self, codigo, texto):
            datos = texto.encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def log_message(self, *args):  # no se guardan rutas ni parámetros
            pass

    return ThreadingHTTPServer(("", puerto), Manejador)


def main():
    requeridas = ["WHATSAPP_TOKEN", "WHATSAPP_PHONE_ID", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_APP_SECRET"]
    faltan = [v for v in requeridas if not os.environ.get(v)]
    if faltan:
        print("Faltan estas variables: " + ", ".join(faltan))
        return 2
    token, phone_id = os.environ["WHATSAPP_TOKEN"], os.environ["WHATSAPP_PHONE_ID"]
    clave = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    llamar = crear_llamar(clave, os.environ.get("MODELO") or "gemini-3.5-flash-lite") if clave else None
    registro = None
    if os.environ.get("HOJA_DE_USO_URL") and os.environ.get("HOJA_DE_USO_CUENTA"):
        try:
            from pricex.hoja import conectar
            registro = conectar(os.environ["HOJA_DE_USO_URL"], os.environ["HOJA_DE_USO_CUENTA"])
        except Exception as error:
            print(f"No se pudo abrir la hoja de uso: {type(error).__name__}")
    atencion = Lili
    if os.environ.get("LILI_MODO") == "tienda":
        from canales.tienda import LiliTienda
        atencion = LiliTienda
    lili = atencion(CatalogoSimulado(RAIZ / "datos" / "catalogo_simulado.json"), llamar,
                    enviar=lambda telefono, texto: enviar_por_whatsapp(telefono, texto, token, phone_id),
                    leer=lambda id_mensaje: marcar_leido(id_mensaje, token, phone_id),
                    registro=registro, sal=os.environ.get("LILI_SAL"), con_enlaces=os.environ.get("LILI_ENLACES") == "1",
                    max_ia_al_dia=int(os.environ.get("MAX_MENSAJES_DIA") or MAX_MENSAJES_IA_AL_DIA))
    puerto = int(os.environ.get("PORT") or 8080)
    print(f"Lili escucha en el puerto {puerto} ({'con IA' if llamar else 'sin IA'}"
          f"{', con hoja de uso' if registro else ''}).")
    crear_servidor(lili, os.environ["WHATSAPP_VERIFY_TOKEN"], os.environ["WHATSAPP_APP_SECRET"], puerto).serve_forever()


if __name__ == "__main__":
    raise SystemExit(main())
