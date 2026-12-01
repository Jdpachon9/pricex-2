# Lili en WhatsApp

Lili atiende por WhatsApp con el mismo código de la página: el mismo equipo de agentes, las mismas reglas y la misma hoja de uso. Por ahora funciona como prueba, con el número gratis de Meta y hasta 5 personas.

## Qué necesitas

- Una cuenta de Facebook para entrar a Meta for Developers.
- Un proyecto **nuevo** de Google Cloud con la facturación activa: Cloud Run la exige, aunque una prueba como esta cabe en su capa gratuita. No la actives en el proyecto donde está la clave de Gemini: con facturación, ese proyecto puede pasar del plan gratuito al de pago.
- Los archivos de esta versión subidos a la rama `main` de pricex-2.

## 1. La app de Meta

1. En [developers.facebook.com](https://developers.facebook.com), entra a *Mis apps* y crea una app con el caso de uso de WhatsApp («Conectarte con los clientes a través de WhatsApp»). Si te lo pide, crea un portafolio comercial.
2. En *Casos de uso*, toca el lápiz de WhatsApp y abre *Paso 1. Pruébalo*. Ahí está el número de prueba. Guarda su identificador («identificador del número de teléfono»): es `WHATSAPP_PHONE_ID`.
3. En el campo *Para*, agrega tu número y los de hasta 4 personas más. A cada uno le llega un código por WhatsApp para confirmarlo.
4. En *Configuración de la app > Básica*, copia la clave secreta de la app: es `WHATSAPP_APP_SECRET`.
5. Inventa una palabra sin espacios para `WHATSAPP_VERIFY_TOKEN`. Sirve para que Meta compruebe que el servidor es tuyo.
6. Saca el token sin vencimiento, `WHATSAPP_TOKEN`. En [business.facebook.com/settings](https://business.facebook.com/settings), entra a *Usuarios > Usuarios del sistema* y crea uno con rol de administrador (por ejemplo, `lili-servidor`). Asígnale la app y la cuenta de WhatsApp con acceso total y toca *Generar token*: vencimiento *Nunca* y permisos `whatsapp_business_messaging` y `whatsapp_business_management`. Meta lo muestra una sola vez. Para una prueba rápida también sirve el token temporal de *Paso 1. Pruébalo*, pero vence a las 24 horas.

Estos datos son como contraseñas: van solo en Cloud Run, nunca en el código ni en capturas de pantalla.

## 2. El servidor en Cloud Run

1. En [console.cloud.google.com](https://console.cloud.google.com), crea el proyecto nuevo (por ejemplo, «lili-whatsapp») y vincúlale una cuenta de facturación. En *Facturación > Presupuestos y alertas*, crea un presupuesto con tope de gasto para Cloud Run y avisos por correo.
2. Abre *Cloud Run* y crea un servicio que se implemente de forma continua desde un repositorio. Configúralo con Cloud Build: conecta GitHub, elige `Jdpachon9/pricex-2`, la rama `main` y el tipo de compilación *Dockerfile* (`/Dockerfile`).
3. Ponle de nombre `lili`, elige la región `us-central1` y estas opciones:
   - Autenticación: permitir el acceso público, porque Meta tiene que poder llamar al servidor.
   - Facturación: basada en solicitudes.
   - Instancias: mínimo 0 y máximo 1. Las conversaciones viven en la memoria de una sola copia.
   - Cuenta de servicio (en *Contenedores, redes y seguridad > Seguridad*): crea una nueva sin roles, por ejemplo `lili-run`. Cloud Run la exige, y sin permisos es lo más seguro: Gemini y la hoja entran con sus propias claves.
4. En *Contenedores > Variables y secretos*, agrega `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_ID`, `WHATSAPP_APP_SECRET` y `WHATSAPP_VERIFY_TOKEN`. Para que atienda con IA, agrega también `GEMINI_API_KEY`. Para que la mesa ejecutiva cuente el uso de WhatsApp, agrega `HOJA_DE_USO_URL` y `HOJA_DE_USO_CUENTA`, los mismos de la página.
5. Crea el servicio. Cuando termine, copia su URL (termina en `run.app`). Si la abres en el navegador, debe decir «Lili está despierta».

Cada vez que subas cambios a `main`, Cloud Run vuelve a armar y publicar el servidor solo.

## 3. El webhook

1. En Meta, dentro del caso de uso de WhatsApp, abre *Paso 2: Configuración de producción > Configurar webhooks*:
   - URL de devolución de llamada: la URL de Cloud Run seguida de `/webhook`;
   - token de verificación: tu palabra de `WHATSAPP_VERIFY_TOKEN`.

   Deja apagado el certificado de cliente: el servidor ya revisa la firma de cada mensaje.
2. Verifica y guarda. Después, en los campos del webhook, suscríbete a `messages`.
3. Publica la app. Mientras esté sin publicar, Meta solo entrega los webhooks de prueba del panel, ni siquiera los mensajes de los administradores. Antes de publicarla, en *Configuración de la app > Básica*, pon como URL de la política de privacidad `https://github.com/Jdpachon9/pricex-2/blob/main/PRIVACIDAD.md`.

## 4. La prueba

Desde un número de la lista, escríbele «hola» al número de prueba. Lili responde con la bienvenida; después pídele algo, por ejemplo «Samsung Galaxy S26 de 256 GB negro, máximo 4 millones». Para pasárselo a otras personas de la lista, comparte el enlace `https://wa.me/` seguido del número de prueba, sin el signo + ni espacios.

Lo que Lili hace en el chat:

- Marca el mensaje como leído y muestra «escribiendo…» mientras el equipo trabaja.
- Recuerda la conversación durante 30 minutos sin mensajes. Si le escriben «nuevo», o si sin IA le piden otro producto, empieza otra conversación.
- Atiende hasta 30 mensajes por persona al día. Los primeros 300 del día, entre todos, van con IA; después sigue sin IA, como la página.
- No guarda teléfonos ni textos. En la hoja, cada conversación tiene un código al azar que empieza por `wa-`.
- Mientras el catálogo sea simulado, no manda enlaces de compra. Con el catálogo real, `LILI_ENLACES=1` los enciende.

## Si algo falla

Abre el servicio en Cloud Run y mira *Registros*. Lili escribe ahí qué falló, sin teléfonos ni textos:

- «Faltan estas variables…»: falta un dato del paso 2.4.
- «No se pudo enviar la respuesta: HTTP 401…»: el token venció o se revocó; genera otro.
- «…HTTP 400… (código 131030)»: ese número no está en la lista del paso 1.3.

Si Meta no verifica el webhook, revisa que la URL termine en `/webhook` y que la palabra sea igual en Meta y en Cloud Run. Si lo verifica pero los mensajes reales no llegan, revisa que la app esté publicada (paso 3.3).

## Antes de abrirla al público

- Un número propio (una SIM prepago solo para Lili, registrada por la API), la verificación del negocio, el nombre visible aprobado y una política de privacidad completa: la de `PRIVACIDAD.md` cubre solo la prueba.
- El catálogo real con enlaces de afiliado, y la confirmación de Mercado Libre de que un chat privado es un canal permitido para su programa.
- Lili solo responde sobre compras. Así se mantiene dentro de la regla de Meta de 2026, que no permite asistentes de IA de uso general en WhatsApp.
