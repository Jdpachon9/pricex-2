/* Inventario, apartados y agenda de la óptica. No toca la pantalla ni la red: recibe el estado y devuelve uno nuevo.

   Está pensado para un negocio que no lleva el inventario al día:
   - Las existencias no se escriben a mano: son la suma de los movimientos, y cada movimiento queda con fecha y motivo.
   - Si alguien vende algo que el sistema daba por agotado, la venta se registra igual y queda un aviso de descuadre.
   - En lugar de un gran conteo al año, cada semana se cuentan cinco marcos.
   - El dueño puede escribirlo como lo diría: «vendí un Cocora», «llegaron 5 Nevado», «conté 3 Pisba». */
(function (raiz) {
  'use strict';

  /* ---------- Texto y dinero ---------- */
  const norm = s => String(s || '').replace(/[👍👌✅🙌💯]/gu, ' si ').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9#$.,:+\- ]+/g, ' ').replace(/\bq\b/g, 'que').replace(/\b(pa|pal)\b/g, 'para').replace(/\bxq\b/g, 'porque').replace(/\s+/g, ' ').trim();
  function cerca(a, b) { // dedazos: una letra de más, de menos, cambiada o invertida (dos en palabras largas)
    const max = Math.min(a.length, b.length) >= 9 ? 2 : 1;
    if (Math.abs(a.length - b.length) > max) return false;
    const d = Array.from({length: a.length + 1}, (_, i) => [i]);
    for (let k = 0; k <= b.length; k++) d[0][k] = k;
    for (let i = 1; i <= a.length; i++) for (let k = 1; k <= b.length; k++) {
      d[i][k] = Math.min(d[i - 1][k] + 1, d[i][k - 1] + 1, d[i - 1][k - 1] + (a[i - 1] === b[k - 1] ? 0 : 1));
      if (i > 1 && k > 1 && a[i - 1] === b[k - 2] && a[i - 2] === b[k - 1]) d[i][k] = Math.min(d[i][k], d[i - 2][k - 2] + 1);
    }
    return d[a.length][b.length] <= max;
  }
  const pesos = n => '$' + String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  const plural = (n, a, b) => n + ' ' + (n === 1 ? a : b);
  function monto(t) {
    let m = t.match(/(\d+(?:[.,]\d+)?)\s*(millon(?:es)?|palos?)\b/);
    if (m) return parseFloat(m[1].replace(',', '.')) * 1e6;
    m = t.match(/(\d+(?:[.,]\d{1,2})?)\s*(mil|lucas?|k)\b/);
    if (m) return parseFloat(m[1].replace(',', '.')) * 1e3;
    m = t.match(/\$?\s*(\d{1,3}(?:[.,]\d{3})+)\b/);
    if (m) return +m[1].replace(/[.,]/g, '');
    m = t.match(/\$?\s*\b(\d{5,7})\b/);
    return m ? +m[1] : null;
  }

  /* ---------- Fechas en hora de Colombia (UTC-5, sin horario de verano) ---------- */
  const DIA = 864e5, H = 36e5, DIAS = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'];
  const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];
  const local = ms => new Date(ms - 5 * H);
  const fecha = ms => local(ms).toISOString().slice(0, 10);
  const horaDe = ms => local(ms).toISOString().slice(11, 16);
  const ms = (f, h) => Date.parse(f + 'T' + (h || '00:00') + ':00Z') + 5 * H;
  const diaSem = f => new Date(f + 'T00:00:00Z').getUTCDay();
  const sumar = (f, n) => new Date(Date.parse(f + 'T00:00:00Z') + n * DIA).toISOString().slice(0, 10);
  const decirFecha = f => `${DIAS[diaSem(f)]} ${+f.slice(8)} de ${MESES[+f.slice(5, 7) - 1]}`;
  const decirHora = h => { const [a, b] = h.split(':').map(Number); return `${a % 12 || 12}:${String(b).padStart(2, '0')} ${a < 12 ? 'a. m.' : 'p. m.'}`; };
  const FEST = {};
  function festivos(anio) { // Ley 51 de 1983: unos caen en su día y otros pasan al lunes
    if (FEST[anio]) return FEST[anio];
    const f = (m, d) => `${anio}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`, lunes = x => sumar(x, (8 - diaSem(x)) % 7);
    const a = anio % 19, b = anio / 100 | 0, c = anio % 100, d = b / 4 | 0, e = b % 4, g = (8 * b + 13) / 25 | 0, h = (19 * a + b - d - g + 15) % 30;
    const i = c / 4 | 0, k = c % 4, l = (32 + 2 * e + 2 * i - h - k) % 7, m = (a + 11 * h + 19 * l) / 433 | 0, mes = (h + l - 7 * m + 90) / 25 | 0;
    const pascua = f(mes, (h + l - 7 * m + 33 * mes + 19) % 32);
    return FEST[anio] = new Set([f(1, 1), f(5, 1), f(7, 20), f(8, 7), f(12, 8), f(12, 25), lunes(f(1, 6)), lunes(f(3, 19)), lunes(f(6, 29)), lunes(f(8, 15)), lunes(f(10, 12)), lunes(f(11, 1)), lunes(f(11, 11)),
      sumar(pascua, -3), sumar(pascua, -2), sumar(pascua, 43), sumar(pascua, 64), sumar(pascua, 71)]);
  }
  const habil = f => diaSem(f) !== 0 && !festivos(+f.slice(0, 4)).has(f);

  /* ---------- Movimientos y existencias ---------- */
  const TIPOS = {entrada: ['Entrada', 1], venta: ['Venta', -1], devolucion: ['Devolución', 1], dano: ['Dañado o perdido', -1], ajuste: ['Ajuste por conteo', 0]};
  const nuevo = () => ({movs: [], pedidos: [], citas: [], contado: {}, precios: {}, sec: 0});
  const copia = S => JSON.parse(JSON.stringify(S));
  const prod = (cat, id) => cat.productos.find(p => p.id === id) || null;
  const existencias = (S, id) => S.movs.reduce((a, m) => a + (m.p === id ? m.n : 0), 0);
  const activo = (p, ahora) => p.estado === 0 && p.vence > ahora;
  const apartadas = (S, id, ahora) => S.pedidos.filter(p => p.p === id && activo(p, ahora)).length;
  const disponible = (S, id, ahora) => Math.max(0, existencias(S, id) - apartadas(S, id, ahora));

  function mover(S0, {tipo, p, n, nota, ref, ahora, canal}) {
    if (!TIPOS[tipo] || !p) throw new Error('Movimiento sin tipo o sin marco');
    if (!Number.isInteger(n) || (tipo !== 'ajuste' && (n < 1 || n > 999)) || !n) throw new Error('Cantidad no válida');
    const S = copia(S0), signo = TIPOS[tipo][1] || 1, hay = existencias(S, p);
    const meter = (t, k, nt) => S.movs.push({k: ++S.sec, t: ahora, tipo: t, p, n: k, nota: nt || '', ref: ref || '', canal: canal || 'panel'});
    if (signo < 0 && hay < n) meter('ajuste', n - hay, 'Descuadre: salió un marco que el sistema daba por agotado');
    meter(tipo, signo * n, nota);
    return S;
  }
  function contar(S0, p, real, ahora) {
    if (!Number.isInteger(real) || real < 0 || real > 999) throw new Error('Cantidad no válida');
    const dif = real - existencias(S0, p);
    const S = dif ? mover(S0, {tipo: 'ajuste', p, n: dif, nota: dif < 0 ? 'Conteo: faltaban' : 'Conteo: sobraban', ahora}) : copia(S0);
    S.contado[p] = ahora;
    return S;
  }
  function deshacer(S0) { // borra el último movimiento escrito por el dueño y el ajuste que lo acompañe
    const S = copia(S0), u = S.movs[S.movs.length - 1];
    if (!u || u.canal === 'inicial' || u.ref) return null;
    S.movs.pop();
    const a = S.movs[S.movs.length - 1];
    if (a && a.tipo === 'ajuste' && a.t === u.t && a.p === u.p && u.tipo !== 'ajuste') S.movs.pop();
    if (u.tipo === 'ajuste') delete S.contado[u.p];
    return S;
  }

  /* ---------- Apartados y pedidos ---------- */
  const ESTADOS = [['Apartado', 'El marco está guardado a tu nombre.'], ['Pagado', 'La óptica recibió el pago.'], ['En laboratorio', 'Están montando los lentes con tu fórmula.'],
    ['Listo para recoger', 'Ya puedes pasar por tus gafas.'], ['Entregado', 'Recibiste tus gafas.']];
  const LENTES = {formula: 'Con lentes, trae su fórmula', examen: 'Con lentes, primero el examen', marco: 'Solo el marco'};
  const codigo = (pre, usados, azar) => { let n = 1000 + ((azar != null ? azar : Math.random()) * 9000 | 0); while (usados.some(x => x.codigo === pre + n)) n = n === 9999 ? 1000 : n + 1; return pre + n; };
  function apartar(cat, S0, {p, nombre, celular, lentes, cita}, ctx) {
    if (disponible(S0, p, ctx.ahora) < 1) return {S: S0, pedido: null};
    const S = copia(S0), base = ctx.ahora + cat.reglas.horas_apartado * H;
    const pedido = {codigo: codigo('LO-A', S.pedidos, ctx.azar), p, nombre, celular, lentes, cita: cita ? cita.codigo : null, precio: precio(cat, S, p), estado: 0, creado: ctx.ahora,
      vence: cita ? Math.max(base, ms(cita.fecha, '23:59')) : base, canal: ctx.canal || 'chat'}; // con cita, se guarda hasta el día del examen
    S.pedidos.unshift(pedido);
    return {S, pedido};
  }
  function avanzar(S0, cod, ahora) {
    const p0 = S0.pedidos.find(x => x.codigo === cod);
    if (!p0 || p0.estado < 0 || p0.estado > 3) return S0;
    let S = copia(S0);
    const p = S.pedidos.find(x => x.codigo === cod);
    p.estado = p.estado === 1 && p.lentes === 'marco' ? 3 : p.estado + 1;
    return p.estado === 1 ? mover(S, {tipo: 'venta', p: p.p, n: 1, nota: 'Pedido ' + cod, ref: cod, ahora, canal: 'pedido'}) : S; // el marco sale del inventario cuando se paga
  }
  function cancelar(S0, cod, ahora) {
    const p0 = S0.pedidos.find(x => x.codigo === cod);
    if (!p0 || p0.estado < 0 || p0.estado > 3) return S0;
    const S = p0.estado > 0 ? mover(S0, {tipo: 'devolucion', p: p0.p, n: 1, nota: 'Se canceló ' + cod, ref: cod, ahora, canal: 'pedido'}) : copia(S0);
    S.pedidos.find(x => x.codigo === cod).estado = -1;
    return S;
  }
  const nombreEstado = (p, ahora) => p.estado < 0 ? 'Cancelado' : p.estado === 0 && p.vence <= ahora ? 'Vencido' : ESTADOS[p.estado][0];

  /* ---------- Agenda del examen ---------- */
  const min = h => +h.slice(0, 2) * 60 + +h.slice(3), hhmm = m => String(m / 60 | 0).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
  function libres(cat, S, f, ahora) {
    const e = cat.examen, d = e.dias[diaSem(f)];
    if (!d || !habil(f) || f < fecha(ahora) || f > sumar(fecha(ahora), 60)) return [];
    const ocupadas = new Set(S.citas.filter(c => c.fecha === f && c.estado === 'agendada').map(c => c.hora)), out = [];
    for (let m = min(d[0]); m + e.minutos <= min(d[1]); m += e.minutos) {
      const h = hhmm(m), almuerzo = diaSem(f) !== 6 && m + e.minutos > min(e.almuerzo[0]) && m < min(e.almuerzo[1]);
      if (!almuerzo && !ocupadas.has(h) && ms(f, h) > ahora + H) out.push(h); // con una hora de anticipación
    }
    return out;
  }
  function proximos(cat, S, ahora, n) {
    const out = [];
    for (let f = fecha(ahora), i = 0; i < 45 && out.length < n; i++, f = sumar(f, 1)) if (libres(cat, S, f, ahora).length) out.push(f);
    return out;
  }
  function agendar(cat, S0, {fecha: f, hora, nombre, celular}, ctx) {
    if (!libres(cat, S0, f, ctx.ahora).includes(hora)) return {S: S0, cita: null};
    const S = copia(S0), cita = {codigo: codigo('LO-E', S.citas, ctx.azar), fecha: f, hora, nombre, celular, estado: 'agendada', creado: ctx.ahora, canal: ctx.canal || 'chat'};
    S.citas.push(cita);
    return {S, cita};
  }
  function marcarCita(S0, cod, estado) {
    const S = copia(S0), c = S.citas.find(x => x.codigo === cod);
    if (c) c.estado = estado;
    return S;
  }

  /* ---------- Lo que hay que mirar hoy ---------- */
  const precio = (cat, S, id) => S.precios[id] || prod(cat, id).precio;
  function alertas(cat, S, ahora) {
    const out = [];
    cat.productos.forEach(p => {
      const d = disponible(S, p.id, ahora), e = existencias(S, p.id);
      if (d === 0) out.push({nivel: 2, p: p.id, texto: e ? `${p.nombre}: ${plural(e, 'unidad', 'unidades')}, y ya está apartada` : `${p.nombre}: agotado. Lili dejó de ofrecerlo`});
      else if (d <= p.minimo) out.push({nivel: 1, p: p.id, texto: `${p.nombre}: ${plural(d, 'disponible', 'disponibles')}; el mínimo es ${p.minimo}`});
    });
    S.pedidos.filter(p => p.estado === 0 && p.vence > ahora && p.vence < ahora + 12 * H).forEach(p => out.push({nivel: 1, pedido: p.codigo, texto: `El apartado de ${p.nombre} vence a las ${decirHora(horaDe(p.vence))}`}));
    S.movs.filter(m => m.tipo === 'ajuste' && /^Descuadre/.test(m.nota) && m.t > ahora - 7 * DIA).forEach(m => out.push({nivel: 2, p: m.p, texto: `${prod(cat, m.p).nombre}: se vendió sin tener existencias registradas. Cuéntalo`}));
    return out.sort((a, b) => b.nivel - a.nivel);
  }
  // Cinco marcos por semana: primero los que nunca se han contado y, entre ellos, los que más se mueven
  function conteo(cat, S, ahora, n) {
    const mov = id => S.movs.filter(m => m.p === id && m.canal !== 'inicial' && m.t > ahora - 60 * DIA).length;
    return cat.productos.filter(p => !(S.contado[p.id] > ahora - 7 * DIA)).sort((a, b) => (S.contado[a.id] || 0) - (S.contado[b.id] || 0) || mov(b.id) - mov(a.id)).slice(0, n || 5).map(p => p.id);
  }
  // Los mensajes que Lili enviaría. Los horarios son los de la Ley 2300 de 2023: lunes a viernes de 7 a 7, sábado de 8 a 3
  function mensajes(cat, S, ahora) {
    const hoy = fecha(ahora), manana = sumar(hoy, 1), out = [];
    S.citas.filter(c => c.estado === 'agendada' && c.fecha === manana).forEach(c => out.push({para: c.nombre, celular: c.celular, motivo: 'Cita de mañana', texto: `Hola, ${c.nombre.split(' ')[0]}. Mañana a las ${decirHora(c.hora)} es tu examen de la vista. Si no puedes venir, respóndenos y lo cambiamos.`}));
    S.pedidos.forEach(p => {
      const m = prod(cat, p.p);
      if (m && p.estado === 0 && p.vence > ahora && p.vence < ahora + DIA) out.push({para: p.nombre, celular: p.celular, motivo: 'Apartado por vencer', texto: `Hola, ${p.nombre.split(' ')[0]}. Tu marco ${m.nombre} está guardado hasta el ${decirFecha(fecha(p.vence))}. ¿Lo dejamos listo?`});
      if (m && p.estado === 3) out.push({para: p.nombre, celular: p.celular, motivo: 'Gafas listas', texto: `Hola, ${p.nombre.split(' ')[0]}. Tus gafas ${m.nombre} ya están listas para recoger.`});
    });
    return out;
  }
  function sePuedeEscribir(ahora) {
    const f = fecha(ahora), h = min(horaDe(ahora)), d = diaSem(f);
    return habil(f) && (d === 6 ? h >= 480 && h < 900 : h >= 420 && h < 1140);
  }
  function resumen(cat, S, desde, ahora) {
    const v = S.movs.filter(m => m.tipo === 'venta' && m.t >= desde && m.t <= ahora);
    return {unidades: -v.reduce((a, m) => a + m.n, 0), valor: -v.reduce((a, m) => a + m.n * precio(cat, S, m.p), 0)};
  }

  /* ---------- «Dile a Lili»: el inventario en las palabras del dueño ---------- */
  const NUM = {un: 1, una: 1, uno: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10, once: 11, doce: 12, quince: 15, veinte: 20};
  function hallar(cat, t) { // por nombre, por código (LO-07) o con un dedazo
    const c = t.match(/\blo[- ]?(\d{1,3})\b/);
    if (c) return cat.productos.find(p => +p.codigo.replace(/\D/g, '') === +c[1]) || null;
    const n = p => norm(p.nombre), directo = cat.productos.filter(p => new RegExp('\\b' + n(p) + 's?\\b').test(t)).sort((a, b) => n(b).length - n(a).length)[0];
    if (directo) return directo;
    const ws = t.split(/[^a-z0-9]+/).filter(w => w.length > 4 && !/^(vendi\w*|llegaron|quedan|cuanto\w*|cuento|contamos|marcos?)$/.test(w));
    return cat.productos.find(p => n(p).split(' ').some(k => k.length > 4 && ws.some(w => w[0] === k[0] && cerca(w, k)))) || null;
  }
  const ACCIONES = [
    ['dano', /\b(se )?(dan(o|aron|ado|ada|ados)|rompi\w*|partio|partieron|perdi\w*|robaron)\b/], ['devolucion', /\b(devolvi\w*|devolucion|regresaron)\b/],
    ['venta', /\b(vend\w*|salio|salieron|se fue|se fueron|entregue)\b/], ['entrada', /\b(lleg\w*|compr\w*|entr(o|aron)|recibi\w*|trajeron|ingres\w*|sum\w*|agreg\w*)\b/],
    ['conteo', /\b(cont(e|amos|eo)|hay|quedan|queda|tengo|tenemos|son)\b/]];
  function ordenar(cat, S, texto, ahora) {
    const t = norm(texto), nada = (tx, ok) => ({S, texto: tx, cambio: false, entendido: ok !== false});
    if (!t) return nada('Escríbeme qué pasó. Por ejemplo: «vendí un Cocora» o «llegaron 5 Nevado».', false);
    if (/^(deshacer|deshaz|borra(r)? eso|me equivoque)\b/.test(t)) { const X = deshacer(S); return X ? {S: X, texto: 'Listo, deshice el último movimiento.', cambio: true, entendido: true} : nada('No hay un movimiento reciente que se pueda deshacer.'); }
    if (/\b(que|cuales?) .*(acab\w*|agot\w*|pido|pedir|faltan?|reponer)\b|^(agotados|que falta)/.test(t)) {
      const a = alertas(cat, S, ahora).filter(x => x.p && !/Cuéntalo/.test(x.texto));
      return nada(a.length ? 'Para reponer:\n' + a.map(x => '· ' + x.texto + '.').join('\n') : 'Todo está por encima del mínimo.');
    }
    if (/\b(que|cuales?) .*(cont|cuent)\w*|\bconteo (de|que|toca)|toca contar/.test(t)) return nada('Esta semana cuenta estos cinco: ' + conteo(cat, S, ahora).map(id => prod(cat, id).nombre).join(', ') + '. Cuando los tengas, escríbeme «conté 3 Cocora».');
    if (/\bcitas?\b/.test(t)) {
      const f = /manana/.test(t) ? sumar(fecha(ahora), 1) : fecha(ahora), c = S.citas.filter(x => x.fecha === f && x.estado === 'agendada').sort((a, b) => a.hora < b.hora ? -1 : 1);
      return nada(c.length ? `Citas del ${decirFecha(f)}:\n` + c.map(x => `· ${decirHora(x.hora)}, ${x.nombre}`).join('\n') : `No hay citas para el ${decirFecha(f)}.`);
    }
    if (/\bcuant[oa]s?\b.*\bvend\w*/.test(t) && !hallar(cat, t)) {
      const d = local(ahora), hoy = ms(fecha(ahora)), desde = /mes/.test(t) ? ms(fecha(ahora).slice(0, 8) + '01') : /semana/.test(t) ? hoy - ((d.getUTCDay() + 6) % 7) * DIA : hoy, r = resumen(cat, S, desde, ahora);
      return nada(`${/mes/.test(t) ? 'Este mes' : /semana/.test(t) ? 'Esta semana' : 'Hoy'}: ${plural(r.unidades, 'marco vendido', 'marcos vendidos')}, por ${pesos(r.valor)}.`);
    }
    const partes = t.split(/\s*(?:,|;| y (?=(?:\d|un|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|vend|lleg|cont|se )))\s*/).filter(Boolean);
    if (/\b(cuant\w+|hay|quedan?)\b/.test(t) && (/[?¿]/.test(texto) || /\bcuant/.test(t))) {
      const p = hallar(cat, t);
      if (p) { const e = existencias(S, p.id), a = apartadas(S, p.id, ahora); return nada(`${p.nombre} (${p.codigo}): ${plural(e, 'unidad', 'unidades')} en la óptica${a ? `, ${plural(a, 'apartada', 'apartadas')}` : ''}. ${plural(disponible(S, p.id, ahora), 'disponible', 'disponibles')} para vender.`); }
    }
    const valor = monto(t), pp = hallar(cat, t);
    if (pp && valor && /\b(precio|sub\w*|baj\w*|cuesta|vale|a \$?[\d.,]+|pon\w*)(?= |$)/.test(t) && !/\b(vend|lleg)/.test(t)) {
      if (valor < 20000 || valor > 1e7) return nada(`${pesos(valor)} no parece un precio de marco. Escríbelo completo, por ejemplo «${pp.nombre} a 590.000».`);
      const X = copia(S), antes = precio(cat, S, pp.id);
      X.precios[pp.id] = valor;
      return {S: X, texto: `${pp.nombre} pasó de ${pesos(antes)} a ${pesos(valor)}. Lili ya da el precio nuevo.`, cambio: true, entendido: true};
    }
    let X = S, accion = null;
    const hechas = [], dudas = [];
    partes.forEach(x => {
      const a = ACCIONES.find(([, re]) => re.test(x));
      if (a) accion = a[0];
      const p = hallar(cat, x);
      if (!accion || !p) return dudas.push(x);
      const sinCod = x.replace(/\blo[- ]?\d{1,3}\b/g, ' '), m = sinCod.match(/\b(\d{1,3})\b/), w = Object.keys(NUM).find(k => new RegExp('\\b' + k + '\\b').test(sinCod)), n = m ? +m[1] : w ? NUM[w] : /\bcero|ningun/.test(sinCod) ? 0 : null;
      if (accion === 'conteo') {
        if (n == null) return dudas.push(x);
        const antes = existencias(X, p.id);
        X = contar(X, p.id, n, ahora);
        return hechas.push(antes === n ? `${p.nombre}: el conteo cuadra, ${plural(n, 'unidad', 'unidades')}` : `${p.nombre}: había ${antes} en el sistema y contaste ${n}. Quedó en ${n}`);
      }
      const k = n == null ? 1 : n;
      if (k < 1) return dudas.push(x);
      const antes = existencias(X, p.id);
      X = mover(X, {tipo: accion, p: p.id, n: k, ahora, canal: 'dueño'});
      hechas.push(`${TIPOS[accion][0]}: ${k} ${p.nombre}. ${plural(existencias(X, p.id), 'Queda', 'Quedan').replace(/^(\d+) (\w+)$/, '$2 $1')}`
        + (accion === 'venta' && antes < k ? '. El sistema no lo tenía: cuéntalo cuando puedas' : ''));
    });
    if (!hechas.length) return nada('No entendí. Prueba con «vendí un Cocora», «llegaron 5 Nevado», «conté 3 Pisba» o «¿qué se está acabando?».', false);
    return {S: X, texto: hechas.map(h => h + '.').join('\n') + (dudas.length ? `\nNo entendí «${dudas.join('», «')}».` : ''), cambio: true, entendido: true};
  }

  /* ---------- Lista de Excel: CSV con punto y coma, que es como lo abre Excel en español ---------- */
  const COLS = ['codigo', 'nombre', 'forma', 'material', 'color', 'medidas', 'precio', 'minimo', 'existencias'];
  const celda = v => { const s = String(v == null ? '' : v); return /[;"\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : /^[=+\-@]/.test(s) ? "'" + s : s; };
  const aCSV = (cat, S) => '\ufeff' + [COLS.join(';')].concat(cat.productos.map(p => [p.codigo, p.nombre, p.forma, p.material, p.color, p.medidas.join('-'), precio(cat, S, p.id), p.minimo, existencias(S, p.id)].map(celda).join(';'))).join('\r\n') + '\r\n';
  function leerCSV(txt) {
    const s = String(txt).replace(/^\ufeff/, ''), sep = (s.split('\n')[0].match(/;/g) || []).length >= (s.split('\n')[0].match(/,/g) || []).length ? ';' : ',', filas = [[]];
    let v = '', q = false;
    for (let i = 0; i < s.length; i++) {
      const c = s[i];
      if (q) { if (c === '"' && s[i + 1] === '"') { v += '"'; i++; } else if (c === '"') q = false; else v += c; }
      else if (c === '"') q = true;
      else if (c === sep) { filas[filas.length - 1].push(v); v = ''; }
      else if (c === '\n') { filas[filas.length - 1].push(v.replace(/\r$/, '')); v = ''; filas.push([]); }
      else v += c;
    }
    filas[filas.length - 1].push(v.replace(/\r$/, ''));
    return filas.filter(f => f.some(x => x.trim()));
  }
  function deCSV(cat0, S0, txt, ahora) {
    const filas = leerCSV(txt), cab = (filas[0] || []).map(c => norm(c)), i = k => cab.indexOf(k), errores = [];
    const falta = ['codigo', 'nombre', 'precio', 'existencias'].filter(k => i(k) < 0);
    if (falta.length) return {cat: cat0, S: S0, nuevos: 0, cambios: 0, errores: [`Al archivo le falta la columna ${falta.join(', ')}.`]};
    const cat = copia(cat0), vistos = new Set();
    let S = copia(S0), nuevos = 0, cambios = 0;
    filas.slice(1).forEach((f, k) => {
      const v = c => i(c) < 0 ? '' : String(f[i(c)] || '').trim().replace(/^'/, ''), ln = `Fila ${k + 2}`, cod = v('codigo').toUpperCase(), num = c => { const x = v(c).replace(/[$\s.]/g, '').replace(/,\d{1,2}$/, ''); return /^\d+$/.test(x) ? +x : NaN; };
      const pr = num('precio'), ex = num('existencias'), mi = v('minimo') ? num('minimo') : 1;
      if (!cod || !v('nombre')) return errores.push(`${ln}: falta el código o el nombre.`);
      if (vistos.has(cod)) return errores.push(`${ln}: el código ${cod} está repetido.`);
      if (!(pr >= 20000 && pr <= 1e7)) return errores.push(`${ln}: revisa el precio de ${v('nombre')}.`);
      if (!(ex >= 0 && ex <= 999)) return errores.push(`${ln}: revisa las existencias de ${v('nombre')}.`);
      vistos.add(cod);
      let p = cat.productos.find(x => x.codigo === cod);
      if (!p) {
        const forma = Object.keys(cat.formas).find(x => norm(x) === norm(v('forma'))) || 'rectangular', med = (v('medidas').match(/\d+/g) || [52, 18, 145]).slice(0, 3).map(Number);
        const parecido = cat0.productos.find(x => x.forma === forma) || cat0.productos[0];
        p = {id: 'm-' + norm(cod).replace(/[^a-z0-9]+/g, '-'), codigo: cod, nombre: v('nombre').slice(0, 60), forma, material: norm(v('material')) || 'acetato', color: norm(v('color')) || 'negro', medidas: med.length === 3 ? med : [52, 18, 145], foto: parecido.id,
          talla: 'mediana', precio: pr, minimo: 1, estilo: 'clasico', usos: ['diario'], corto: `${v('nombre')}, ${forma}.`, bueno: `es ${forma} y combina con uso diario`, ojo: 'la foto es de un marco parecido; falta la foto real', datos: {Material: v('material') || 'Por confirmar', Color: v('color') || 'Por confirmar', Medidas: (v('medidas') || 'Por confirmar')}};
        cat.productos.push(p); nuevos++;
      } else if (p.precio !== pr || existencias(S, p.id) !== ex || (v('minimo') && p.minimo !== mi)) cambios++;
      p.precio = pr; delete S.precios[p.id];
      if (Number.isFinite(mi)) p.minimo = mi;
      const dif = ex - existencias(S, p.id);
      if (dif) S = mover(S, {tipo: dif > 0 ? 'entrada' : 'ajuste', p: p.id, n: dif, nota: 'Lista cargada', ahora, canal: 'lista'});
    });
    return {cat, S, nuevos, cambios, errores};
  }

  /* ---------- Datos de ejemplo para la demostración ---------- */
  function ejemplo(cat, ahora) {
    let S = nuevo();
    const t0 = ahora - 24 * DIA;
    cat.productos.forEach(p => { S = mover(S, {tipo: 'entrada', p: p.id, n: p.inicial, nota: 'Inventario inicial', ahora: t0, canal: 'inicial'}); });
    [['cocora', 1, 19], ['barichara', 2, 16], ['cristales', 1, 13], ['amacayacu', 1, 11], ['paramo', 2, 9], ['tatacoa', 1, 8], ['cocora', 1, 6], ['barichara', 1, 5], ['nevado', 2, 4], ['mompox', 1, 3], ['cristales', 1, 2], ['pisba', 3, 1]]
      .forEach(([p, n, d]) => { S = mover(S, {tipo: 'venta', p, n, nota: 'Venta en la óptica', ahora: ahora - d * DIA, canal: 'ejemplo'}); });
    ['cocora', 'barichara', 'cristales'].forEach(p => { S.contado[p] = ahora - 10 * DIA; });
    const dias = proximos(cat, S, ahora, 2), pon = (f, i, nombre, celular) => { const h = libres(cat, S, f, ahora)[i]; const r = agendar(cat, S, {fecha: f, hora: h, nombre, celular}, {ahora: ahora - DIA, azar: .1 + .07 * S.citas.length, canal: 'ejemplo'}); S = r.S; return r.cita; };
    const c = pon(dias[0], 1, 'Marta Ruiz', '3000000001'); pon(dias[0], 3, 'Óscar León', '3000000002'); pon(dias[1], 0, 'Lucía Peña', '3000000003');
    S = apartar(cat, S, {p: 'guatape', nombre: 'Marta Ruiz', celular: '3000000001', lentes: 'examen', cita: c}, {ahora: ahora - DIA, azar: .21, canal: 'ejemplo'}).S;
    S = apartar(cat, S, {p: 'monserrate', nombre: 'Iván Castro', celular: '3000000004', lentes: 'formula'}, {ahora: ahora - 40 * H, azar: .32, canal: 'ejemplo'}).S;
    const l = apartar(cat, S, {p: 'gorgona', nombre: 'Diana Mora', celular: '3000000005', lentes: 'formula'}, {ahora: ahora - 5 * DIA, azar: .43, canal: 'ejemplo'});
    S = l.S;
    for (let k = 0; k < 3; k++) S = avanzar(S, l.pedido.codigo, ahora - (4 - k) * DIA);
    return S;
  }

  const Inventario = {nuevo, ejemplo, mover, contar, deshacer, existencias, apartadas, disponible, apartar, avanzar, cancelar, nombreEstado, libres, proximos, agendar, marcarCita, alertas, conteo, mensajes, sePuedeEscribir, resumen,
    ordenar, aCSV, deCSV, precio, prod, hallar, TIPOS, ESTADOS, LENTES, norm, cerca, pesos, plural, monto, fecha, horaDe, ms, sumar, diaSem, decirFecha, decirHora, festivos, habil, DIAS, MESES, DIA, H};
  raiz.Inventario = Inventario;
  if (typeof module !== 'undefined' && module.exports) module.exports = Inventario;
})(typeof globalThis !== 'undefined' ? globalThis : this);
