<p><a href="https://juandavidpachonmoya.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="marca/jd-linea-claro.svg"><img src="marca/jd-linea.svg" alt="Juan David Pachón Moya" height="32"></picture></a></p>

# Lili se mudó

Lili, la asesora virtual de compras, tiene repositorio y página propios:

- **Página:** [jdpachon9.github.io/lili](https://jdpachon9.github.io/lili/)
- **Código:** [github.com/Jdpachon9/lili](https://github.com/Jdpachon9/lili)
- **La evaluación de la primera versión** (reglas, un agente y varios agentes): [lili/evaluacion](https://github.com/Jdpachon9/lili/tree/main/evaluacion)

Las direcciones anteriores llevan a la página nueva.

## Qué queda aquí

| Carpeta | Contenido |
|---|---|
| `optica/` | Una [demostración de Lili para una óptica](https://jdpachon9.github.io/pricex-2/optica/): recomienda marcos, los prueba sobre una foto y agenda el examen. La óptica, los marcos y los precios son de ejemplo |
| `canales/` | El servidor de la óptica para WhatsApp, Instagram y Messenger, probado con mensajes simulados |
| `proceso/` | La [bitácora](https://jdpachon9.github.io/pricex-2/proceso/) de la primera versión: qué se planteó, qué construyó la IA y cómo se midió |

```bash
python3 -m http.server 8000                      # http://localhost:8000/optica/
node optica/prueba_optica.js
pip install quickjs && python3 -m unittest pruebas.test_optica
```

El código se desarrolló con asistencia de inteligencia artificial. El planteamiento, la evaluación de cada versión y las decisiones de diseño son de mi autoría.

[LinkedIn](https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/)
