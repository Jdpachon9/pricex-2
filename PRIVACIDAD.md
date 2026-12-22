# Política de privacidad de Lili

*Última actualización: 21 de diciembre de 2026*

Lili es una asistente de compras de prueba. Recomienda productos de un catálogo de ejemplo por WhatsApp y en la página [pricex-2.streamlit.app](https://pricex-2.streamlit.app). No vende, no cobra, no hace pagos y no está afiliada a Mercado Libre ni a ninguna tienda. Es un proyecto de portafolio sin fines comerciales. En WhatsApp funciona con el número de prueba de Meta, que solo atiende a un máximo de cinco personas invitadas.

Responsable: el autor del proyecto, dueño del perfil de GitHub [Jdpachon9](https://github.com/Jdpachon9).

## Qué datos recibe

- **En WhatsApp**, Meta le entrega al servidor tu número, tu nombre de perfil y tus mensajes con su hora.
- **En la página**, solo lo que escribes.

Lili no pide datos personales ni los necesita para buscar un producto. Si escribes un número de tarjeta, un correo o un celular, se tapa antes de llegar al modelo de IA.

## Para qué los usa

- Para entender lo que buscas y responderte. Tu número solo sirve para contestarte.
- Para seguir la conversación. El pedido se recuerda en la memoria del servidor y se borra tras 30 minutos sin mensajes, cuando escribes «nuevo» o cuando el servidor se reinicia. No queda en ninguna base de datos.
- Para el límite de mensajes por día. Se cuenta con tu número disfrazado, solo en la memoria del servidor, y vuelve a cero cada día.

## Qué se guarda

Solo un registro de uso, sin textos, sin números de teléfono y sin nombres: qué tipo de producto se pidió, la marca y el presupuesto si los dijiste, cuántas opciones se revisaron, si respondió con IA, tiempos y costos. Cada conversación queda con un código al azar. El registro está en una hoja privada de Google Sheets y sirve para medir cómo funciona la asistente.

## La tienda de demostración

La [tienda](tienda/) y el modo de ventas de WhatsApp toman pedidos de prueba, que piden nombre, ciudad, dirección y celular. No hace falta que sean reales.

- En la página, esos datos quedan solo en tu navegador y se borran desde «Políticas y datos».
- En WhatsApp, quedan en la memoria del servidor hasta que se reinicia. No se guardan en ninguna base de datos ni en la hoja de uso, y no se envían al modelo de IA.

## Con quién se comparte

- **Meta**, porque WhatsApp lleva los mensajes. Para eso aplica la [política de privacidad de WhatsApp](https://www.whatsapp.com/legal/privacy-policy).
- **Google.** El servidor de WhatsApp corre en Google Cloud, en Estados Unidos, y el registro de uso está en Google Sheets. El texto de tus mensajes, con los datos sensibles ya tapados, va a Gemini, el modelo de IA de Google, para entenderlo y redactar la respuesta. En el plan gratuito de Gemini, Google puede usar esos textos para mejorar sus productos, y personas de Google pueden leerlos. Por eso Lili pide no escribir datos personales.
- **Streamlit**, que aloja la página en Estados Unidos.

No se venden datos ni se usan para publicidad.

## Tus opciones

- Escribe «nuevo» para que Lili olvide la conversación.
- Para hacer una pregunta o pedir que se borre algo, escribe en la sección [Issues](https://github.com/Jdpachon9/pricex-2/issues) de este repositorio. Como el registro no guarda tu número ni tus mensajes, no queda nada con lo que se te pueda identificar.

Si esta política cambia, la nueva versión queda aquí con su fecha.
