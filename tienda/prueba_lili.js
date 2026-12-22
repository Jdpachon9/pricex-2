/* Pruebas de la asesora: node tienda/prueba_lili.js  (con --ver muestra las conversaciones) */
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const Lili = require('./lili.js');
const cat = JSON.parse(fs.readFileSync(path.join(__dirname, 'catalogo.json'), 'utf8'));
const VER = process.argv.includes('--ver');

function charla(mensajes, ctx = {}) {
  let st = Lili.nuevo(), r;
  const pedidos = [...(ctx.pedidos || [])], turnos = [];
  for (const m of mensajes) {
    r = Lili.responder(st, m, {catalogo: cat, pedidos, azar: .5, ahora: 0});
    st = JSON.parse(JSON.stringify(r.estado)); // el estado tiene que sobrevivir a un viaje por JSON
    r.acciones.filter(a => a.a === 'pedido').forEach(a => pedidos.push(a.pedido));
    turnos.push(r);
    if (VER) console.log(`\n> ${m}\n${Lili.comoTexto(cat, r)}\n  [${r.chips.join(' | ')}]${r.entendido ? '' : '  (no entendido)'}`);
  }
  return {r, st, pedidos, turnos};
}
const primero = r => (r.respuestas.find(x => x.t === 'productos') || {ids: []}).ids[0];
const dicho = r => Lili.comoTexto(cat, r);
let n = 0;
const prueba = (nombre, f) => { if (VER) console.log(`\n===== ${nombre}`); f(); n++; };

prueba('recomienda según la necesidad, no solo por el nombre', () => {
  const casos = {
    'algo para el pelo del perro en los muebles': 'cepillo', 'mi gato no toma agua': 'fuente', 'me duele el cuello por el computador': 'cuello',
    'quiero hacer batidos en la oficina': 'licuadora', 'tengo las llantas bajitas': 'inflador', 'una lampara para leer de noche': 'lampara',
    'no puedo dormir, el cuarto es muy seco': 'humidificador', 'para ordenar las especias': 'organizador', 'algo para poner el celular en el carro': 'soporte',
    'para limpiar las migas del carro': 'aspiradora', 'una cama para mi perrito': 'cama', 'masaje para las piernas después de correr': 'pistola'
  };
  for (const [m, id] of Object.entries(casos)) assert.strictEqual(primero(charla([m]).r), id, m);
});
prueba('respeta el presupuesto y lo dice cuando no alcanza', () => {
  const a = charla(['algo para mi perro de menos de 60 mil']).r;
  assert.deepStrictEqual(a.respuestas[1].ids, ['cepillo']);
  const b = charla(['una fuente para el gato hasta 50 lucas']).r;
  assert.match(dicho(b), /no tengo algo que cumpla/);
  const c = charla(['un regalo de menos de 100 mil']).r;
  c.respuestas[1].ids.forEach(id => assert(cat.productos.find(p => p.id === id).precio <= 100000));
});
prueba('compra completa con complemento y descuento', () => {
  const {pedidos, r} = charla(['algo para el pelo del perro', 'lo quiero', 'sí, súmalo', 'Ibagué', 'Ana Gómez', 'Carrera 5 # 10-20, Belén', '300 123 4567', 'sí, confirmo']);
  assert.strictEqual(pedidos.length, 1);
  const p = pedidos[0];
  assert.deepStrictEqual(p.items, [{id: 'cepillo', n: 1}, {id: 'aspiradora', n: 1}]);
  assert.strictEqual(p.total, 54900 + 139900 - 5500);
  assert.strictEqual(p.ciudad, 'Ibagué'); assert.deepStrictEqual(p.llega, [2, 3]); assert.strictEqual(p.celular, '3001234567');
  assert.match(dicho(r), /LI-5500/);
});
prueba('una duda en medio de la compra se responde y se retoma', () => {
  const {turnos, pedidos} = charla(['quiero la licuadora', 'no, solo ese', '¿y cómo pago?', 'Medellín', '¿tiene garantía?', 'Luis Pérez', 'Calle 10 # 4-5', '3109876543', 'pagar antes con 5 % menos', 'sí']);
  assert.match(dicho(turnos[2]), /efectivo[\s\S]*ciudad/); assert.match(dicho(turnos[4]), /garantía legal[\s\S]*nombre/);
  assert.strictEqual(pedidos[0].total, 94900); assert.strictEqual(pedidos[0].pago, 'anticipado');
});
prueba('elige por posición y cantidad', () => {
  const {st} = charla(['algo para mi gato', 'quiero el segundo']);
  assert.strictEqual(st.items.length, 1);
  assert.strictEqual(charla(['quiero dos soportes para celular']).st.items[0].n, 2);
});
prueba('cancelar no deja nada pendiente', () => {
  const {st, pedidos} = charla(['quiero el inflador', 'no', 'cancelar']);
  assert.strictEqual(st.paso, null); assert.strictEqual(st.items.length, 0); assert.strictEqual(pedidos.length, 0);
});
prueba('no inventa: datos, descuentos ni productos', () => {
  assert.match(dicho(charla(['quiero ver la lámpara', '¿cuánto ruido hace?']).r), /prefiero no inventarlo/);
  assert.match(dicho(charla(['¿me das descuento?']).r), /10 %[\s\S]*5 %/);
  const r = charla(['necesito un televisor de 55']).r;
  assert.strictEqual(r.entendido, false); assert.strictEqual(primero(r), undefined);
});
prueba('no recibe tarjetas', () => assert.match(dicho(charla(['mi tarjeta es 4111 1111 1111 1111']).r), /no me escribas números de tarjeta/));
prueba('seguimiento', () => {
  assert.match(dicho(charla(['¿dónde va mi pedido?']).r), /número del pedido/);
  assert.match(dicho(charla(['¿dónde va el LI-2048?'], {pedidos: [{codigo: 'LI-2048', estado: 2, ciudad: 'Cali', llega: [2, 3]}]}).r), /En camino/);
});
prueba('la IA propone y las reglas revisan', () => {
  const ctx = {catalogo: cat, pedidos: []};
  const ok = Lili.conInterpretacion(Lili.nuevo(), {intencion: 'buscar', ids: ['humidificador', 'inventado'], max: null, motivo: 'Hace más llevaderas las noches secas'}, ctx);
  assert.deepStrictEqual(ok.respuestas[1].ids, ['humidificador']); assert.match(dicho(ok), /noches secas\. Cuesta \$94\.900/);
  const mal = Lili.conInterpretacion(Lili.nuevo(), {intencion: 'buscar', ids: ['cuello'], motivo: 'Cura la migraña y vale 20.000'}, ctx);
  assert(!/migraña|20\.000/.test(dicho(mal)));
  assert.strictEqual(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'regalar', ids: ['cuello']}, ctx), null);
  assert.strictEqual(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'buscar', ids: ['pistola'], max: 50000}, ctx), null);
});
prueba('los botones que ofrece siempre llevan a algo', () => {
  ['Algo para mi mascota', 'Es para mi mamá', 'Tiene mascota', 'Maneja todo el día', 'Hogar y cocina', 'Bienestar', 'Mascotas', 'Carro y viaje', 'Ver catálogo',
    'Seguir comprando', 'Envío a Ibagué', '¿Cuándo llega?', 'Quiero devolverlo', '¿Cómo pago?'].forEach(c => assert(charla([c]).r.entendido, c));
  assert(primero(charla(['Es para mi mamá']).r)); assert(primero(charla(['Bienestar']).r));
});
prueba('catálogo completo', () => cat.productos.forEach(p => {
  assert(cat.categorias[p.cat], p.id); assert(cat.productos.some(x => x.id === p.comp && x.id !== p.id), p.id);
  assert(p.precio > 0 && p.existencias > 0 && p.bueno && p.ojo, p.id);
}));
console.log(`${n} pruebas correctas`);
