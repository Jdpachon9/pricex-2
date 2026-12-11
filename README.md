# Lili (antes PriceX 2.0)

Un asistente de compras. Uno le escribe como habla («tele de 55 que no pase de 2 palos») y responde con tres opciones y por qué las escogió. La conversación sigue («¿y en azul?») sin tener que repetir todo.

Funciona sobre un catálogo inventado que imita el de la API de Mercado Libre. No tiene ninguna relación con ellos.

- [Probarlo](https://pricex-2.streamlit.app/) (si está dormido, tarda unos segundos)
- [Ver respuestas grabadas](https://jdpachon9.github.io/pricex-2/demo/)

## La idea

Cuando uno busca un celular en un marketplace salen fundas, reacondicionados, el modelo que no era. En el catálogo de prueba, buscar «Samsung Galaxy S26 de 256 GB negro» trae 40 publicaciones y solo 3 sirven.

La IA se usa para entender lo que la persona pide. Qué publicación sirve y en qué orden sale lo deciden reglas escritas, que se pueden revisar una por una. El asistente no compra ni paga: entrega el enlace.

## Cómo le fue

Hay tres versiones con los mismos exámenes. Veces que la mejor opción salió de primera:

| | Sin IA | Un agente | Varios agentes |
|---|---:|---:|---:|
| Pedidos de diseño | 25 de 25 | 25 de 25 | 25 de 25 |
| Lo mismo dicho de otra forma | 13 de 25 | 25 de 25 | 25 de 25 |
| Conversaciones | 6 de 9 | 8 de 9 | 9 de 9 |

El primer renglón no dice mucho de la versión sin IA, porque se escribió mirando esos pedidos.

A esto se llegó en la segunda corrida. En la primera, el equipo de agentes no le ganó a un solo agente y costaba 15 % más. Un agente revisor hizo 64 consultas sin cambiar nada, así que quedó apagado. Y tres fallos que parecían de la IA eran de una regla mal escrita, que no aceptaba «Paperwhite» de Amazon como Kindle Paperwhite.

Cada pedido cuesta unos $4. Con una comisión de afiliado supuesta del 4 % sobre una compra de $1.000.000, una sola venta paga unos 10.000 pedidos. Lo difícil no es el costo de la IA sino conseguir usuarios, y por eso creo que tiene más sentido dentro de un marketplace que como app aparte.

## Lo que falta

Conectarlo al catálogo real y probarlo con pedidos de personas reales.

## Para correrlo

Sin IA, solo con Python:

```bash
python3 datos/generar_datos.py
python3 datos/generar_conversaciones.py
python3 -m unittest discover -s pruebas
python3 scripts/correr_sin_ia.py
```

Con IA: se sube la carpeta a Google Drive, se abre `agente/pricex2_agente.ipynb` en Colab, se guarda la clave como `GEMINI_API_KEY` y se ejecuta todo.

El asistente está en `pricex/`, la página en `app.py`, la prueba de WhatsApp en `canales/` y los controles de seguridad en [`gobierno/`](gobierno/README.md). La política de datos de la prueba está en [PRIVACIDAD.md](PRIVACIDAD.md).

El código lo escribió casi todo la IA. Yo planteé el problema, probé cada entrega y decidí qué cambiar.

[LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
