# Lili

Lili es un asistente de compras. La persona escribe en lenguaje cotidiano («tele de 55 que no pase de 2 palos») y recibe tres opciones con la razón de cada elección. La conversación continúa («¿y en azul?») sin necesidad de repetir el pedido.

Funciona sobre un catálogo simulado que replica la estructura de la API de Mercado Libre. El proyecto no tiene relación con esa empresa.

- [Probar el asistente](https://pricex-2.streamlit.app/) (si la aplicación está inactiva, tarda unos segundos en cargar)
- [Ver respuestas grabadas](https://jdpachon9.github.io/pricex-2/demo/)

## El problema

Al buscar un celular en un *marketplace* aparecen fundas, equipos reacondicionados y modelos distintos al solicitado. En el catálogo de prueba, la búsqueda «Samsung Galaxy S26 de 256 GB negro» devuelve 40 publicaciones, de las cuales solo 3 cumplen el pedido.

La IA se encarga de interpretar lo que la persona pide. Qué publicaciones cumplen y en qué orden se presentan lo deciden reglas explícitas, que pueden auditarse una por una. El asistente no compra ni procesa pagos: entrega el enlace de la publicación.

## Resultados

Se evaluaron tres versiones con los mismos casos de prueba. La tabla muestra cuántas veces la mejor opción quedó en primer lugar:

| | Sin IA | Un agente | Varios agentes |
|---|---:|---:|---:|
| Pedidos de diseño | 25 de 25 | 25 de 25 | 25 de 25 |
| El mismo pedido formulado de otra forma | 13 de 25 | 25 de 25 | 25 de 25 |
| Conversaciones | 6 de 9 | 8 de 9 | 9 de 9 |

La primera fila dice poco sobre la versión sin IA, porque sus reglas se escribieron a partir de esos mismos pedidos.

Estos resultados corresponden a la segunda ejecución. En la primera, el equipo de agentes no superó a un solo agente y costaba 15 % más. Un agente revisor hizo 64 consultas sin modificar ninguna respuesta, por lo que se desactivó. Además, tres fallas que parecían atribuibles a la IA provenían de una regla mal escrita, que no reconocía «Paperwhite» de Amazon como Kindle Paperwhite.

Cada pedido cuesta cerca de $4. Con una comisión de afiliado supuesta del 4 % sobre una compra de $1.000.000, una sola venta cubre unos 10.000 pedidos. El reto no es el costo de la IA sino la adquisición de usuarios; por eso considero que el producto tiene más sentido integrado a un *marketplace* que como aplicación independiente.

## Próximos pasos

Conectar el asistente al catálogo real y evaluarlo con pedidos de usuarios reales.

## Ejecución

Sin IA, solo con Python:

```bash
python3 datos/generar_datos.py
python3 datos/generar_conversaciones.py
python3 -m unittest discover -s pruebas
python3 scripts/correr_sin_ia.py
```

Con IA: se sube la carpeta a Google Drive, se abre `agente/pricex2_agente.ipynb` en Colab, se guarda la clave como `GEMINI_API_KEY` y se ejecuta el cuaderno completo.

El asistente está en `pricex/`, la página en `app.py`, el canal de WhatsApp en `canales/` y los controles de seguridad en [`gobierno/`](gobierno/README.md). La política de datos está en [PRIVACIDAD.md](PRIVACIDAD.md).

El código se desarrolló con asistencia de inteligencia artificial. El planteamiento del problema, la evaluación de cada versión y las decisiones de diseño son de mi autoría.

[LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
