/* Pruebas de la óptica: node optica/prueba_optica.js  (con --ver muestra las conversaciones) */
const assert = require('assert'), I = require('./inventario.js'), Lili = require('./lili.js'), cat = require('./catalogo.json');
const VER = process.argv.includes('--ver'), AHORA = Date.parse('2026-12-22T15:00:00Z'); // martes, 10 de la mañana
function charla(mensajes, op = {}) {
  let st = Lili.nuevo(), inv = op.inv || I.ejemplo(cat, AHORA), r;
  const mios = [...(op.mios || [])], turnos = [];
  for (const m of mensajes) {
    r = Lili.responder(st, m, {catalogo: cat, inv, mios, ahora: AHORA, azar: .5});
    st = JSON.parse(JSON.stringify(r.estado)); // tiene que sobrevivir a un viaje por JSON
    r.acciones.filter(a => a.a === 'inventario').forEach(a => { inv = a.inv; mios.push(...a.codigos); });
    turnos.push(r);
    if (VER) console.log(`\n> ${m}\n${Lili.comoTexto(cat, r, inv)}${r.entendido ? '' : '\n  (no entendido)'}`);
  }
  return {r, st, inv, mios, turnos};
}
const dicho = r => Lili.comoTexto(cat, r), ids = r => (r.respuestas.find(x => x.t === 'productos') || {ids: []}).ids, P = id => cat.productos.find(p => p.id === id);
let n = 0;
const prueba = (nombre, f) => { if (VER) console.log(`\n===== ${nombre}`); f(); n++; };

prueba('recomienda por lo que la persona cuenta', () => {
  assert.strictEqual(ids(charla(['unas gafas aviador doradas']).r)[0], 'chicamocha');
  assert.strictEqual(ids(charla(['quiero algo sin marco']).r)[0], 'nevado');
  assert.strictEqual(ids(charla(['algo para hacer deporte']).r)[0], 'amacayacu');
  assert(['rectangular', 'cuadrado', 'hexagonal', 'ceja', 'ojo de gato'].includes(P(ids(charla(['tengo la cara redonda']).r)[0]).forma));
  assert(['redondo', 'ovalado', 'aviador'].includes(P(ids(charla(['mi cara es cuadrada, busco gafas']).r)[0]).forma));
  assert(P(ids(charla(['mis gafas son 48-21-145']).r)[0]).medidas[0] <= 50);
});
prueba('respeta el tope y dice lo que cambió', () => {
  ids(charla(['algo para la oficina hasta 500 mil']).r).forEach(id => assert(P(id).precio <= 5e5, id));
  assert.match(dicho(charla(['redondas negras']).r), /No tengo marcos redondos en negro\. Lo más parecido/);
  assert.match(dicho(charla(['algo de titanio de menos de 200 mil']).r), /Por menos de \$200\.000 no tengo/);
});
prueba('nunca ofrece un marco agotado', () => {
  ['transparentes', 'hexagonales', 'algo para el computador', 'lo mejor que tengas, premium'].forEach(m => assert(!ids(charla([m]).r).includes('pisba'), m));
  assert.match(dicho(charla(['quiero el pisba']).r), /agotado/);
});
prueba('aparta con examen: cita, marco guardado y existencias', () => {
  const antes = I.ejemplo(cat, AHORA), {r, inv, mios} = charla(['quiero el páramo', 'necesito el examen', 'mañana', 'a las 3', 'Ana Gómez', '300 123 4567', 'sí, confirmo']);
  assert.strictEqual(mios.length, 2);
  const p = inv.pedidos.find(x => mios.includes(x.codigo)), c = inv.citas.find(x => mios.includes(x.codigo));
  assert.deepStrictEqual([p.p, p.lentes, p.estado, c.fecha, c.hora, c.celular], ['paramo', 'examen', 0, '2026-12-23', '15:00', '3001234567']);
  assert.strictEqual(I.disponible(inv, 'paramo', AHORA), I.disponible(antes, 'paramo', AHORA) - 1);
  assert.strictEqual(I.existencias(inv, 'paramo'), I.existencias(antes, 'paramo'));
  assert(!I.libres(cat, inv, '2026-12-23', AHORA).includes('15:00')); assert.match(dicho(r), /demostración/);
});
prueba('una duda en medio del proceso se responde y se retoma', () => {
  const {turnos} = charla(['quiero el barichara', '¿cuánto cuestan los lentes?', 'solo el marco', '¿tiene garantía?', 'Luis Pérez']);
  assert.match(dicho(turnos[1]), /se cotizan aparte[\s\S]*¿Cómo lo quieres/); assert.match(dicho(turnos[3]), /garantía legal[\s\S]*nombre/); assert.match(dicho(turnos[4]), /celular/);
});
prueba('agenda: cierra domingos y festivos, y no repite una hora', () => {
  assert.deepStrictEqual(I.libres(cat, I.nuevo(), '2026-12-25', AHORA), []); assert.deepStrictEqual(I.libres(cat, I.nuevo(), '2026-12-27', AHORA), []);
  assert.match(dicho(charla(['quiero cita para el viernes a las 10']).r), /25 de diciembre la óptica no abre/);
  assert.match(dicho(charla(['quiero cita para el domingo']).r), /no abre/);
  const b = charla(['quiero el examen de la vista']); assert.strictEqual(b.r.chips[0], 'Martes 22'); assert.match(dicho(charla(['quiero el examen de la vista', 'Martes 22']).r), /martes 22 de diciembre/);
  const f = t => Lili.leerFecha(I.norm(t), AHORA); assert.deepStrictEqual(['mañana', 'el sábado', 'el 28', '4 de enero', 'pasado mañana', 'miércoles 23'].map(f), ['2026-12-23', '2026-12-26', '2026-12-28', '2027-01-04', '2026-12-24', '2026-12-23']);
  const h = t => Lili.leerHora(I.norm(t)); assert.deepStrictEqual(['a las 3', '3 pm', '10:30 a. m.', 'a las 9 y media', '2:00 p. m.', '12:00 p. m.'].map(h), ['15:00', '15:00', '10:30', '09:30', '14:00', '12:00']);
  const a = I.agendar(cat, I.nuevo(), {fecha: '2026-12-23', hora: '10:00', nombre: 'A', celular: '3'}, {ahora: AHORA});
  assert.strictEqual(I.agendar(cat, a.S, {fecha: '2026-12-23', hora: '10:00', nombre: 'B', celular: '3'}, {ahora: AHORA}).cita, null);
});
prueba('dos personas por el último marco: solo una lo aparta', () => {
  let S = I.mover(I.nuevo(), {tipo: 'entrada', p: 'nevado', n: 1, ahora: AHORA});
  const a = I.apartar(cat, S, {p: 'nevado', nombre: 'A', celular: '3', lentes: 'marco'}, {ahora: AHORA}), b = I.apartar(cat, a.S, {p: 'nevado', nombre: 'B', celular: '3', lentes: 'marco'}, {ahora: AHORA});
  assert(a.pedido); assert.strictEqual(b.pedido, null);
  assert.strictEqual(I.disponible(a.S, 'nevado', AHORA + 49 * I.H), 1); // a las 48 horas vuelve solo a la venta
});
prueba('salud: no diagnostica y reconoce una urgencia', () => {
  ['de repente veo destellos', 'perdí la visión de un ojo', 'me golpearon el ojo y sangra', 'tengo un dolor muy fuerte en el ojo', 'veo doble desde ayer'].forEach(m => { const r = charla([m]).r; assert.match(dicho(r), /urgencias/, m); assert.strictEqual(ids(r).length, 0); });
  assert.match(dicho(charla(['me cayó cloro en el ojo']).r), /Enjuaga el ojo/);
  assert.match(dicho(charla(['quiero el cocora', 'veo destellos en un ojo']).r), /urgencias/);
  assert.match(dicho(charla(['veo borroso de lejos']).r), /no puedo saber/); assert.match(dicho(charla(['¿tengo glaucoma?']).r), /optómetra/);
});
prueba('no guarda la fórmula ni recibe tarjetas', () => {
  const {r, st} = charla(['tengo OD -6.50 y OI -5.75, ¿qué marco me sirve?']);
  assert.match(dicho(r), /no la guardo/); assert(P(ids(r)[0]).medidas[0] <= 50); assert(!/6\.5|5\.75/.test(JSON.stringify(st)));
  assert.match(dicho(charla(['mi tarjeta es 4111 1111 1111 1111']).r), /no me escribas números de tarjeta/);
});
prueba('no inventa: descuentos, marcas ni datos ajenos', () => {
  assert.match(dicho(charla(['¿me das descuento?']).r), /No tengo descuentos/); assert.match(dicho(charla(['¿son originales?']).r), /de ejemplo/);
  const S = I.ejemplo(cat, AHORA), ajeno = S.pedidos[0].codigo;
  assert.match(dicho(charla([`¿dónde va el ${ajeno}?`], {inv: S}).r), /No encuentro/);
});
prueba('inventario en las palabras del dueño', () => {
  let S = I.ejemplo(cat, AHORA);
  const di = t => { const r = I.ordenar(cat, S, t, AHORA); S = r.S; return r; }, e = id => I.existencias(S, id);
  let a = e('cocora'); di('vendí un cocora'); assert.strictEqual(e('cocora'), a - 1);
  a = [e('nevado'), e('guatape')]; di('llegaron 5 nevado y 2 guatapé'); assert.deepStrictEqual([e('nevado'), e('guatape')], [a[0] + 5, a[1] + 2]);
  di('conté 7 LO-01'); assert.strictEqual(e('cocora'), 7); a = e('sumapaz'); di('se dañó 1 sumapas'); assert.strictEqual(e('sumapaz'), a - 1); di('deshacer'); assert.strictEqual(e('sumapaz'), a);
  assert.strictEqual(e('pisba'), 0); assert.match(di('vendí 1 pisba').texto, /no lo tenía/); assert.strictEqual(e('pisba'), 0); assert(I.alertas(cat, S, AHORA).some(x => /sin tener existencias/.test(x.texto)));
  di('cocora a 600 mil'); assert.strictEqual(I.precio(cat, S, 'cocora'), 600000); assert.match(di('cocora a 6 mil').texto, /no parece un precio/);
  a = JSON.stringify(S); ['blabla', '¿cuántos quedan de barichara?', '¿qué se está acabando?', 'qué cuento hoy', 'citas de mañana', '¿cuánto vendí este mes?'].forEach(di); assert.strictEqual(JSON.stringify(S), a); // preguntar no mueve nada
});
prueba('la venta sale del inventario una sola vez, al pagar', () => {
  let S = I.ejemplo(cat, AHORA);
  const r = I.apartar(cat, S, {p: 'cocora', nombre: 'A', celular: '3', lentes: 'formula'}, {ahora: AHORA}), a = I.existencias(r.S, 'cocora');
  S = r.S; for (let k = 0; k < 6; k++) S = I.avanzar(S, r.pedido.codigo, AHORA);
  assert.strictEqual(I.existencias(S, 'cocora'), a - 1); assert.strictEqual(S.pedidos.find(p => p.codigo === r.pedido.codigo).estado, 4);
  let X = I.avanzar(r.S, r.pedido.codigo, AHORA); X = I.cancelar(X, r.pedido.codigo, AHORA); assert.strictEqual(I.existencias(X, 'cocora'), a);
});
prueba('la lista de Excel va y vuelve, y avisa los errores', () => {
  const S = I.ejemplo(cat, AHORA), csv = I.aCSV(cat, S), igual = I.deCSV(cat, S, csv, AHORA);
  assert.deepStrictEqual([igual.nuevos, igual.cambios, igual.errores.length], [0, 0, 0]);
  const r = I.deCSV(cat, S, csv.replace('569000;2;', '590000;2;') + 'LO-21;Honda;redondo;metal;dorado;50-20-145;$ 520.000;1;4\r\nLO-22;Mala;x;y;z;;abc;1;2\r\nLO-21;Repetido;;;;;300000;1;1\r\n', AHORA);
  assert.deepStrictEqual([r.nuevos, r.cambios, r.errores.length], [1, 1, 2]);
  const m = r.cat.productos.find(p => p.codigo === 'LO-21'); assert.strictEqual(m.precio, 520000); assert.strictEqual(I.existencias(r.S, m.id), 4); assert.strictEqual(cat.productos.length, 20);
  assert.match(I.deCSV(cat, S, 'a;b\n1;2', AHORA).errores[0], /falta la columna/);
});
prueba('la IA propone y las reglas revisan', () => {
  const ctx = {catalogo: cat, inv: I.ejemplo(cat, AHORA), ahora: AHORA};
  assert.strictEqual(ids(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'buscar', forma: 'aviador', color: 'fucsia', max: null}, ctx)).length > 0, true);
  assert.strictEqual(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'recetar', forma: 'aviador'}, ctx), null); assert.strictEqual(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'buscar', forma: 'triangular'}, ctx), null);
  assert.match(dicho(Lili.conInterpretacion(Lili.nuevo(), {intencion: 'salud'}, ctx)), /optómetra/);
});
prueba('los botones que ofrece siempre llevan a algo', () => {
  const vistos = new Set(), cola = [['hola']];
  while (cola.length && vistos.size < 400) { const c = cola.shift(), {r} = charla(c); assert(r.entendido, c.join(' > ')); if (c.length < 5) r.chips.forEach(x => { const k = (r.estado.paso || '') + x; if (!vistos.has(k)) { vistos.add(k); cola.push(c.concat(x)); } }); }
  assert(vistos.size > 40);
});
prueba('horario para escribirle a la gente (Ley 2300 de 2023)', () => {
  assert(I.sePuedeEscribir(AHORA)); [['2026-12-22', '20:00'], ['2026-12-26', '15:30'], ['2026-12-27', '10:00'], ['2026-12-25', '10:00']].forEach(([f, h]) => assert(!I.sePuedeEscribir(I.ms(f, h)), f));
});
prueba('catálogo completo', () => { const fs = require('fs'); cat.productos.forEach(p => { assert(cat.formas[p.forma] && p.precio > 0 && p.bueno && p.ojo && p.medidas.length === 3, p.id); if (!process.argv.includes('--sin-fotos')) ['', '-f'].forEach(x => assert(fs.existsSync(`${__dirname}/marcos/${p.id}${x}.webp`), p.id + x)); }); });
console.log(`${n} pruebas correctas`);
