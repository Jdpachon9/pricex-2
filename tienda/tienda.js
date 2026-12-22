/* La tienda: pantallas, carrito, compra, pedidos, calculadora y chat. La venta por chat la decide lili.js. */
{
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const {pesos, plural, ESTADOS} = Lili;
const ic = n => `<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const mill = n => '$' + (n / 1e6).toLocaleString('es-CO', {maximumFractionDigits: n < 1e7 ? 1 : 0}) + '\u00a0millones';
let CAT = null;

/* ---------- Lo que se recuerda en este navegador ---------- */
const LLAVE = 'lili-tienda-1';
let D = {carrito: [], pedidos: [], sup: null};
try { D = {...D, ...JSON.parse(localStorage.getItem(LLAVE) || '{}')}; } catch (e) {}
const guardar = () => { try { localStorage.setItem(LLAVE, JSON.stringify(D)); } catch (e) {} };
const prod = id => CAT.productos.find(p => p.id === id);
const foto = (p, alt) => `<img src="productos/${p.id}.webp" alt="${alt ? esc(p.nombre) : ''}" width="800" height="800" loading="lazy">`;

let tT;
function toast(t) { $('toast').textContent = t; $('toast').classList.add('on'); clearTimeout(tT); tT = setTimeout(() => $('toast').classList.remove('on'), 2600); }

/* ---------- Productos ---------- */
const ficha = p => `<article class="pr"><div class="im">${foto(p)}</div><h3><a href="#p-${p.id}">${esc(p.nombre)}</a></h3><div class="pie"><b class="num">${pesos(p.precio)}</b><button class="mas" type="button" data-mas="${p.id}" aria-label="Agregar ${esc(p.nombre)}">${ic('mas')}</button></div></article>`;
let filtro = '', consulta = '', orden = 'rec';
function catalogo() {
  const c = CAT.categorias[filtro];
  $('catT').textContent = consulta ? `Resultados para «${consulta}»` : c ? c.nombre : 'Tienda';
  $('fil').innerHTML = `<a href="#catalogo" aria-current="${!filtro}">Todo</a>` + Object.keys(CAT.categorias).map(k => `<a href="#cat-${k}" aria-current="${filtro === k}">${esc(CAT.categorias[k].corto)}</a>`).join('')
    + `<select class="sel" id="ord" aria-label="Ordenar"><option value="rec">Recomendados</option><option value="men">Menor precio</option><option value="may">Mayor precio</option></select>`;
  $('ord').value = orden;
  $('ord').onchange = e => { orden = e.target.value; catalogo(); };
  let ps = consulta ? Lili.buscar(CAT, consulta).filter(x => x.s >= 2).map(x => x.p) : CAT.productos.slice();
  if (filtro) ps = ps.filter(p => p.cat === filtro);
  if (orden !== 'rec') ps.sort((a, b) => orden === 'men' ? a.precio - b.precio : b.precio - a.precio);
  $('gCat').innerHTML = ps.map(ficha).join('');
  $('catVacio').hidden = !!ps.length;
  if (!ps.length) $('catVacio').innerHTML = `<h3>No encontré productos con esas palabras</h3><p class="mut" style="margin:6px 0 16px">Cuéntale a Lili qué necesitas resolver; a veces la solución tiene otro nombre.</p><button class="pill pri" type="button" data-chat="${esc(consulta)}">Preguntarle a Lili</button>`;
}
let nCant = 1;
function producto(p) {
  const c = prod(p.comp), t = Lili.total(CAT, [{id: p.id, n: 1}, {id: c.id, n: 1}], 'contraentrega');
  nCant = 1;
  $('ficha').innerHTML = `<div class="fich"><div class="gran">${foto(p, 1)}</div><div>
<a class="peq" href="#cat-${p.cat}">${esc(CAT.categorias[p.cat].nombre)}</a>
<h1 tabindex="-1" style="margin-top:8px">${esc(p.nombre)}</h1><p class="pre num">${pesos(p.precio)}</p><p class="mut">Envío incluido. Pagas al recibir.</p>
<p style="margin-top:16px;font-size:18px">${esc(p.detalle)}</p>
<div class="linea"><div class="cant" role="group" aria-label="Cantidad"><button type="button" data-c="-1" aria-label="Menos">−</button><output id="pC">1</output><button type="button" data-c="1" aria-label="Más">+</button></div>
<button class="pill pri" type="button" id="pA" style="flex:1 1 170px">Agregar al carrito</button></div>
<button class="pill w100" type="button" style="margin-top:10px" data-sobre="${p.id}">Preguntarle a Lili por este producto</button>
<div class="sin"><div><b>Lo bueno</b>${esc(p.bueno[0].toUpperCase() + p.bueno.slice(1))}.</div><div><b>Lo que debes saber antes</b>${esc(p.ojo[0].toUpperCase() + p.ojo.slice(1))}.</div></div>
<div class="caja lleg"><label for="pCiu" style="font-weight:600">¿A dónde lo enviamos?</label><select id="pCiu">${Object.entries(CAT.envios.ciudades).sort((a, b) => a[1][0].localeCompare(b[1][0], 'es')).map(([k, v]) => `<option value="${k}"${k === 'bogota' ? ' selected' : ''}>${v[0]}</option>`).join('')}<option value="">Otro municipio</option></select><span id="pLle" aria-live="polite"></span></div>
<dl class="dl">${Object.entries(p.datos).map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl></div></div>
<div class="comb" style="margin-bottom:clamp(40px,6vw,64px)"><div class="par" aria-hidden="true">${foto(p)}${ic('mas')}${foto(c)}</div><div class="tx"><h2 style="font-size:23px">Combina bien con ${c.art} ${esc(c.nombre.toLowerCase())}</h2><p style="margin-top:6px">Los dos por <b class="num">${pesos(t.total)}</b>. Ahorras ${pesos(t.dos)} en el segundo producto.</p></div><button class="pill pri" type="button" id="pDos">Llevar los dos</button></div>`;
  const lle = () => { const v = CAT.envios.ciudades[$('pCiu').value], [a, b] = v ? v.slice(1) : CAT.envios.otras; $('pLle').textContent = `Llega en ${a} a ${b} días hábiles`; };
  $('pCiu').onchange = lle; lle();
  $('ficha').querySelectorAll('[data-c]').forEach(b => b.onclick = () => { nCant = Math.max(1, Math.min(CAT.reglas.max_unidades, nCant + +b.dataset.c)); $('pC').textContent = nCant; });
  $('pA').onclick = () => { poner(p.id, nCant); abrir('carro'); };
  $('pDos').onclick = () => { poner(p.id, 1); poner(c.id, 1); abrir('carro'); };
}

/* ---------- Carrito ---------- */
function poner(id, n) {
  const i = D.carrito.find(x => x.id === id), tope = Math.min(CAT.reglas.max_unidades, prod(id).existencias);
  if (i) i.n = Math.min(tope, i.n + n); else D.carrito.push({id, n: Math.min(tope, n)});
  D.carrito = D.carrito.filter(x => x.n > 0);
  guardar(); carrito();
}
const filas = (items, editar) => items.map(i => { const p = prod(i.id); return `<div class="it">${foto(p)}<div><b style="font-weight:600">${esc(p.nombre)}</b>${editar ? `<div class="cant" role="group" aria-label="Cantidad de ${esc(p.nombre)}"><button type="button" data-q="${p.id}" data-d="-1" aria-label="Menos">−</button><output>${i.n}</output><button type="button" data-q="${p.id}" data-d="1" aria-label="Más">+</button></div>` : `<div class="mut">${plural(i.n, 'unidad', 'unidades')}</div>`}</div><span class="num">${pesos(p.precio * i.n)}</span></div>`; }).join('');
function totales(items, pago) {
  const c = Lili.total(CAT, items, pago);
  return `<div class="tot"><div><span>Productos</span><span class="num">${pesos(c.bruto)}</span></div>${c.dos ? `<div><span>10 % en el segundo producto</span><span class="num">−${pesos(c.dos)}</span></div>` : ''}${c.anticipo ? `<div><span>5 % por pago anticipado</span><span class="num">−${pesos(c.anticipo)}</span></div>` : ''}<div><span>Envío</span><span>Incluido</span></div><div class="f"><span>Total</span><span class="num">${pesos(c.total)}</span></div></div>`;
}
function carrito() {
  const n = D.carrito.reduce((a, i) => a + i.n, 0);
  $('carN').hidden = !n; $('carN').textContent = n; $('carB').setAttribute('aria-label', n ? `Abrir carrito, ${plural(n, 'producto', 'productos')}` : 'Abrir carrito');
  $('carC').innerHTML = n ? filas(D.carrito, true) : `<p style="padding:28px 0 6px;font-size:18px;font-weight:600">Todavía no hay productos</p><p class="mut">Mira el catálogo o cuéntale a Lili qué necesitas.</p>`;
  $('carP').innerHTML = n ? totales(D.carrito, 'contraentrega') + `<a class="pill pri w100" href="#pagar" style="margin-top:16px">Continuar</a>` : `<div class="pills"><a class="pill pri" href="#catalogo">Ver catálogo</a><button class="pill" type="button" data-chat="">Hablar con Lili</button></div>`;
  if (vista === 'pagar') resumenPago();
}

/* ---------- Pago ---------- */
const pago = () => document.querySelector('[name=pago]:checked').value;
function resumenPago() {
  const hay = D.carrito.length;
  $('pagB').disabled = !hay;
  $('pagR').innerHTML = hay ? `<h3 style="margin-bottom:8px">Tu pedido</h3>${filas(D.carrito)}${totales(D.carrito, pago())}` : `<h3>Tu carrito está vacío</h3><p class="mut" style="margin:6px 0 14px">Agrega un producto para continuar.</p><a class="pill pri" href="#catalogo">Ver catálogo</a>`;
}
function falla(id, texto) { const e = $('e-' + id), c = $(id); e.hidden = !texto; e.textContent = texto || ''; if (c.type !== 'checkbox') { c.setAttribute('aria-invalid', !!texto); c.setAttribute('aria-describedby', 'e-' + id); } return !!texto; }
document.querySelectorAll('[name=pago]').forEach(r => r.onchange = resumenPago);
$('pagF').onsubmit = e => {
  e.preventDefault();
  if (!D.carrito.length) return;
  const v = id => $(id).value.trim(), mal = [
    falla('fn', v('fn').length < 3 || /\d/.test(v('fn')) ? 'Escribe el nombre de quien recibe.' : ''),
    falla('fc', Lili.celular(v('fc')) ? '' : 'Escribe un celular de 10 dígitos que empiece por 3.'),
    falla('fu', v('fu').length < 3 ? 'Escribe la ciudad o el municipio.' : ''),
    falla('fd', /\d/.test(v('fd')) || /vereda|finca|manzana/i.test(v('fd')) ? '' : 'Escribe la dirección con su número.'),
    falla('fa', $('fa').checked ? '' : 'Necesitamos tu autorización para gestionar el pedido.')];
  const i = mal.indexOf(true);
  if (i >= 0) return $(['fn', 'fc', 'fu', 'fd', 'fa'][i]).focus();
  const z = Lili.ciudad(CAT, Lili.norm(v('fu')));
  registrar(Lili.crearPedido(CAT, {items: D.carrito, pago: pago(), canal: 'tienda', datos: {nombre: v('fn'), celular: Lili.celular(v('fc')), ciudad: z ? z.nombre : v('fu'), direccion: v('fd')}}, {}));
  D.carrito = []; guardar(); carrito(); $('pagF').reset();
  location.hash = 'pedidos';
  toast('Pedido de prueba confirmado');
};
function registrar(p) { D.pedidos.unshift(p); D.pedidos = D.pedidos.slice(0, 30); guardar(); if (vista === 'pedidos') pedidos(); if (vista === 'negocio') tablero(); }

/* ---------- Pedidos ---------- */
const lista = p => p.items.filter(i => prod(i.id)).map(i => (i.n > 1 ? i.n + ' x ' : '') + prod(i.id).nombre).join(', ');
function pedidos() {
  $('peds').innerHTML = D.pedidos.length ? D.pedidos.map(p => `<article class="ped"><div class="enc"><div><h2 style="font-size:24px">${esc(p.codigo)}</h2><p class="mut" style="margin-top:4px">${esc(lista(p))}</p></div><div><b class="num" style="font-size:21px">${pesos(p.total)}</b><p class="mut peq">${p.pago === 'anticipado' ? 'Bre‑B o PSE' : 'Efectivo al recibir'}</p></div></div>
<ol class="est">${ESTADOS.map((s, i) => `<li class="${i <= p.estado ? 'h' : ''}"${i === p.estado ? ' aria-current="step"' : ''}><b>${s[0]}</b><small>${s[1]}</small></li>`).join('')}</ol>
<p class="mut" style="margin-top:16px">Para ${esc(p.nombre)}, ${esc(p.direccion)}, ${esc(p.ciudad)}. Llega en ${p.llega[0]} a ${p.llega[1]} días hábiles.</p>
<div class="pills" style="margin-top:16px">${p.estado < 3 ? `<button class="pill pri" type="button" data-av="${esc(p.codigo)}">Simular la siguiente etapa</button>` : ''}<button class="pill" type="button" data-chat="¿Dónde va el ${esc(p.codigo)}?">Preguntarle a Lili</button></div></article>`).join('')
    : `<div class="caja" style="margin-top:8px"><h3>Aún no hay pedidos</h3><p class="mut" style="margin:6px 0 16px">Haz una compra de prueba en la tienda o pídele a Lili que la tome por ti.</p><div class="pills"><a class="pill pri" href="#catalogo">Ver catálogo</a><button class="pill" type="button" data-chat="Algo para mi mascota" style="background:#fff">Comprar con Lili</button></div></div>`;
}

/* ---------- El negocio ---------- */
const CAMPOS = [['ticket', 'Venta promedio por pedido', 59900, 249900, 5000, pesos], ['costo', 'Costo del producto', 25, 60, 1, v => v + ' % de la venta'], ['publicidad', 'Publicidad por pedido', 8000, 40000, 1000, pesos],
  ['confirma', 'Pedidos que se confirman', 60, 98, 1, v => v + ' %'], ['entrega', 'Despachos que se entregan y pagan', 60, 98, 1, v => v + ' %'], ['flete', 'Flete de ida', 9000, 28000, 500, pesos],
  ['fijos', 'Costos fijos al mes', 4e6, 5e7, 1e6, mill], ['meta', 'Utilidad buscada al mes', 5e6, 1e8, 5e6, mill]];
const PARTES = [['producto', 'Producto', '#4B4549'], ['publicidad', 'Publicidad', '#F0A21B'], ['flete', 'Flete', '#8CC5DD'], ['iva', 'IVA por pagar', '#A9A2A6'], ['recaudo', 'Recaudo', '#8FA58F'], ['devoluciones', 'Devoluciones', '#D9705A'], ['atencion', 'IA y mensajes', '#C9B7D6'], ['utilidad', 'Queda para fijos y utilidad', '#9A1459']];
let S = {...Negocio.SUPUESTOS};
if (D.sup) for (const k in S) if (Number.isFinite(D.sup[k])) S[k] = D.sup[k];
function supuestos() {
  $('nSup').innerHTML = CAMPOS.map(([k, n, a, b, p]) => `<label class="ra" for="s-${k}"><span>${n}<b class="num" id="v-${k}"></b></span><input type="range" id="s-${k}" min="${a}" max="${b}" step="${p}"></label>`).join('');
  CAMPOS.forEach(([k]) => { $('s-' + k).value = S[k]; $('s-' + k).oninput = e => { S[k] = +e.target.value; D.sup = S; guardar(); negocio(); }; });
}
const alDia = r => r.alcanza ? Math.ceil(r.dia) : null;
function negocio() {
  CAMPOS.forEach(([k, , , , , f]) => { $('v-' + k).textContent = f(S[k]); $('s-' + k).setAttribute('aria-valuetext', f(S[k])); });
  const r = Negocio.paraLaMeta(S), p = r.porPedido, n = alDia(r);
  $('nDia').textContent = n == null ? 'No da' : n.toLocaleString('es-CO');
  $('nDiaT').textContent = n == null ? 'Con estos supuestos cada pedido pierde dinero: ningún volumen alcanza la meta.' : `pedidos al día para pagar los costos fijos y dejar ${mill(S.meta)} al mes.`;
  $('nKp').innerHTML = [[pesos(Math.max(0, p.utilidad)), 'deja cada pedido que entra'], [n == null ? '—' : mill(r.ventas), 'en ventas entregadas al mes'], [n == null ? '—' : mill(r.publicidad), 'en publicidad al mes']].map(([a, b]) => `<div><b class="num">${a}</b><span>${b}</span></div>`).join('');
  const base = Math.max(p.venta, PARTES.reduce((a, [k]) => a + Math.max(0, p[k]), 0));
  $('nBar').innerHTML = PARTES.map(([k, , c]) => `<i style="width:${Math.max(0, p[k]) / base * 100}%;background:${c}"></i>`).join('');
  $('nLey').innerHTML = PARTES.map(([k, t, c]) => `<li><i style="background:${c}"></i><span>${t}</span><b class="num">${p[k] < 0 ? '−' : ''}${pesos(Math.abs(p[k]))}</b></li>`).join('');
  const pal = [['Punto de partida', {}], ['Sin confirmar: se entrega el 70\u00a0%', {entrega: Math.min(S.entrega, 70)}], [`Venta promedio de ${pesos(S.ticket + 20000)}`, {ticket: S.ticket + 20000}], ['Publicidad 25 % más barata', {publicidad: S.publicidad * .75}], ['Entrega cinco puntos mayor', {entrega: Math.min(100, S.entrega + 5)}],
    ['Las tres mejoras juntas', {ticket: S.ticket + 20000, publicidad: S.publicidad * .75, entrega: Math.min(100, S.entrega + 5)}]].map(([t, o]) => [t, alDia(Negocio.paraLaMeta({...S, ...o}))]);
  const tope = Math.max(1, ...pal.map(x => Math.min(x[1] || 0, (n || 100) * 3)));
  $('nPal').innerHTML = pal.map(([t, v]) => { const fuera = v == null || v > tope; return `<li class="${fuera ? 'no' : ''}"><span>${t}</span><div class="t"><i style="width:${fuera ? 100 : v / tope * 100}%"></i></div><b class="num">${v == null ? 'No da' : v.toLocaleString('es-CO')}</b></li>`; }).join('');
}
function tablero() {
  const ps = D.pedidos.filter(p => p.items.every(i => prod(i.id)));
  if (!ps.length) { $('nPed').innerHTML = '<div class="caja" style="margin-top:0"><p>Cuando hagas una compra de prueba, aquí verás cuánto dejaría ese pedido con los supuestos de arriba.</p></div>'; return; }
  const deja = p => { const c = p.total * S.costo / 100; return p.total - c - S.publicidad - S.flete - S.atencion - (p.total - c) * 19 / 119 - (p.pago === 'anticipado' ? 0 : p.total * S.recaudo / 100); };
  const tv = ps.reduce((a, p) => a + p.total, 0), td = ps.reduce((a, p) => a + deja(p), 0);
  $('nPed').innerHTML = `<div class="kp" style="margin:0 0 18px"><div><b class="num">${ps.length}</b><span>${ps.length === 1 ? 'pedido' : 'pedidos'}, ${ps.filter(p => p.canal === 'chat').length} por el chat</span></div><div><b class="num">${pesos(tv / ps.length)}</b><span>venta promedio</span></div><div><b class="num">${td < 0 ? '−' : ''}${pesos(Math.abs(td))}</b><span>dejarían si todos se entregan</span></div></div>
<ul class="ley">${ps.map(p => `<li style="grid-template-columns:minmax(0,1fr) auto"><span><b>${esc(p.codigo)}</b> <span class="mut">${esc(lista(p))}, ${pesos(p.total)}</span></span><b class="num">${deja(p) < 0 ? '−' : ''}${pesos(Math.abs(deja(p)))}</b></li>`).join('')}</ul>`;
}
$('nRes').onclick = () => { S = {...Negocio.SUPUESTOS}; D.sup = null; guardar(); supuestos(); negocio(); tablero(); };
$('nSup').addEventListener('change', tablero);

/* ---------- Creador ---------- */
document.querySelectorAll('[data-creador]').forEach((c, i) => {
  c.innerHTML = `<div class="cre"><img src="juan-david-perfil.jpg?v=2" alt="Juan David Pachón Moya" width="800" height="800"><div><${i ? 'h1 tabindex="-1"' : 'h2'} >Juan David Pachón Moya, creador de Lili</${i ? 'h1' : 'h2'}><p style="margin-top:14px;font-size:18px">Soy ingeniero industrial y trabajo en producto digital, datos y procesos. Desde 2018 construyo productos para el comercio colombiano: primero PriceX, después Tecompro.co y ahora Lili. También lidero <a href="https://quilate.com.co/" target="_blank" rel="noopener">Quilate</a>, una fintech para la pequeña y mediana minería.</p><p>En 2023 trabajé en la Red Nacional de Protección al Consumidor de la Superintendencia de Industria y Comercio. De ahí viene que esta tienda explique lo bueno y lo malo de cada producto antes de venderlo.</p>
<div class="pills" style="margin-top:20px">${i ? '' : '<a class="pill pri" href="#creador">Ver mi trayectoria</a>'}<a class="pill" href="https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/" target="_blank" rel="noopener">LinkedIn</a><a class="pill" href="https://github.com/Jdpachon9" target="_blank" rel="noopener">GitHub</a></div></div></div>`;
});
$('borrar').onclick = () => { D = {carrito: [], pedidos: [], sup: null}; guardar(); S = {...Negocio.SUPUESTOS}; carrito(); reiniciar(); toast('Datos borrados de este navegador'); };

/* ---------- Paneles laterales ---------- */
let abierto = null, volverA = null;
function abrir(id) {
  if (abierto) $(abierto).hidden = true; else volverA = document.activeElement;
  abierto = id; $(id).hidden = false; $('velo').hidden = false; document.body.classList.add('lock');
  if (id === 'chat') { if (!log.childElementCount) saludar(); if (matchMedia('(hover:hover)').matches) $('cI').focus(); else $(id).querySelector('[data-cerrar]').focus({preventScroll: true}); bajar(); }
  else $(id).querySelector('[data-cerrar]').focus();
}
function cerrar() { if (!abierto) return; $(abierto).hidden = true; $('velo').hidden = true; abierto = null; document.body.classList.remove('lock'); if (volverA && volverA.isConnected) volverA.focus({preventScroll: true}); }
$('velo').onclick = cerrar;
addEventListener('keydown', e => {
  if (e.key === 'Escape') cerrar();
  if (e.key === 'Tab' && abierto) {
    const f = [...$(abierto).querySelectorAll('button,a[href],input')].filter(x => !x.disabled && x.offsetParent), a = f[0], z = f[f.length - 1];
    if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
  }
});

/* ---------- Chat con Lili ---------- */
const log = $('log');
let E = Lili.nuevo(), gen = 0, ocupado = false, ia = null, iaPausa = 0;
const mk = (c, t) => { const d = document.createElement('div'); d.className = c; if (t != null) d.textContent = t; log.appendChild(d); return d; };
const bajar = () => { log.scrollTop = log.scrollHeight; };
const sinBotones = () => log.querySelectorAll('.chs').forEach(x => x.remove());
function botones(cs) { if (!cs.length) return; const d = mk('chs'); cs.forEach(c => { const b = document.createElement('button'); b.type = 'button'; b.textContent = c; b.onclick = () => decir(c); d.appendChild(b); }); }
function pintar(r) {
  r.respuestas.forEach(x => {
    if (x.t === 'texto') return mk('g l', x.texto);
    x.ids.forEach(id => { const p = prod(id), d = mk('mini'); d.innerHTML = `${foto(p)}<div><b>${esc(p.nombre)}</b><span class="num">${pesos(p.precio)}</span><div class="pills"><button class="pill pri" type="button" data-quiero="${p.id}">Lo quiero</button><a class="pill" href="#p-${p.id}">Ver</a></div></div>`; });
  });
  botones(r.chips); bajar();
}
function aplicar(r) {
  E = r.estado;
  r.acciones.forEach(a => {
    if (a.a === 'pedido') registrar({...a.pedido, canal: 'chat'});
    if (a.a === 'carrito') { D.carrito = a.items; guardar(); carrito(); }
  });
  pintar(r);
}
const ctx = () => ({catalogo: CAT, pedidos: D.pedidos, canal: 'chat'});
const espera = ms => new Promise(f => setTimeout(f, ms));
async function decir(texto) {
  const t = String(texto || '').trim();
  if (!t || ocupado) return;
  const g = gen;
  ocupado = true; sinBotones(); mk('g y', t); bajar();
  E.items = D.carrito.map(i => ({...i})); // el carrito es uno solo, en la página y en el chat
  if (!E.items.length) E.paso = null;
  const punto = mk('g l mut', 'Escribiendo…'); bajar();
  const r = Lili.responder(E, t, ctx());
  let final = r;
  if (!r.entendido && !E.paso && ia && Date.now() > iaPausa) { // la IA solo interpreta lo que las reglas no entendieron
    try {
      const d = await ia.json([{role: 'user', content: Lili.instrucciones(CAT) + '\n<mensaje>' + t.replace(/[<>]/g, ' ') + '</mensaje>'}], {modelTier: 'default', cache: false});
      final = Lili.conInterpretacion(E, d, ctx()) || r;
    } catch (e) { if (e && e.code === 'not_granted') { ia = null; estadoIA(); } else if (e && e.code === 'rate_limited') iaPausa = Date.now() + 6e4; }
  } else await espera(380);
  if (g !== gen) return;
  punto.remove(); ocupado = false;
  aplicar(final);
}
function saludar() { aplicar(Lili.responder(E, 'hola', ctx())); }
function reiniciar() { gen++; ocupado = false; E = Lili.nuevo(); log.textContent = ''; if (abierto === 'chat') saludar(); }
function estadoIA() { $('iaE').textContent = ia ? 'Asesora virtual con IA' : 'Asesora virtual'; }
try { const c = window.claude; if (c && c.use) Promise.resolve(c.use('sample')).then(s => { ia = s; estadoIA(); }).catch(() => {}); } catch (e) {}
$('cF').onsubmit = e => { e.preventDefault(); if (ocupado) return; const t = $('cI').value; $('cI').value = ''; decir(t); };
$('chatR').onclick = reiniciar;
$('fab').onclick = () => abrir('chat');
$('carB').onclick = () => abrir('carro');
$('heroF').onsubmit = e => { e.preventDefault(); const t = $('heroQ').value.trim() || $('heroQ').placeholder; $('heroQ').value = ''; abrir('chat'); decir(t); };
$('busF').onsubmit = e => { e.preventDefault(); consulta = $('bus').value.trim(); filtro = ''; if (location.hash === '#catalogo') catalogo(); else { const q = consulta; location.hash = 'catalogo'; consulta = q; buscando = true; } };
$('bus').oninput = () => { if (vista === 'catalogo') { consulta = $('bus').value.trim(); catalogo(); } };
let buscando = false;

document.addEventListener('click', e => {
  const b = e.target.closest('[data-mas],[data-q],[data-av],[data-chat],[data-sobre],[data-quiero],[data-cerrar],.lado a[href^="#"]');
  if (!b) return;
  const d = b.dataset;
  if (d.mas) { poner(d.mas, 1); toast('Agregado al carrito'); }
  else if (d.q) { poner(d.q, +d.d); const x = $('carC').querySelector(`[data-q="${d.q}"][data-d="${d.d}"]`); (x || $('carro').querySelector('[data-cerrar]')).focus(); }
  else if (d.av) { const p = D.pedidos.find(x => x.codigo === d.av); if (p) { p.estado = Math.min(3, p.estado + 1); guardar(); pedidos(); toast(`${p.codigo}: ${ESTADOS[p.estado][0].toLowerCase()}`); } }
  else if (d.sobre) { E.foco = d.sobre; E.vistos = [d.sobre]; abrir('chat'); decir(`¿Qué debo saber antes de comprar ${prod(d.sobre).art} ${prod(d.sobre).nombre.toLowerCase()}?`); }
  else if (d.quiero) { E.foco = d.quiero; E.vistos = [d.quiero]; decir('Lo quiero'); }
  else if (d.chat != null) { abrir('chat'); if (d.chat) decir(d.chat); }
  else cerrar();
});

/* ---------- Navegación ---------- */
let vista = 'inicio';
function mostrar() {
  const h = decodeURIComponent(location.hash.slice(1)), sec = {video: 'inicio'};
  let v = sec[h] || h || 'inicio', p = null;
  if (h.startsWith('p-')) { p = prod(h.slice(2)); v = p ? 'producto' : 'catalogo'; }
  if (h.startsWith('cat-')) { filtro = CAT.categorias[h.slice(4)] ? h.slice(4) : ''; v = 'catalogo'; } else filtro = '';
  if (!document.querySelector(`[data-v="${v}"]`)) v = 'inicio';
  if (!(v === 'catalogo' && buscando)) { consulta = ''; $('bus').value = ''; }
  buscando = false;
  const antes = vista; vista = v;
  document.querySelectorAll('[data-v]').forEach(s => { s.hidden = s.dataset.v !== v; });
  document.querySelectorAll('.nav a').forEach(a => { if (a.dataset.n === v || (v === 'producto' && a.dataset.n === 'catalogo')) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  if (v !== 'inicio') { const pv = document.querySelector('video'); if (pv) pv.pause(); }
  if (v === 'catalogo') catalogo();
  if (v === 'producto') producto(p);
  if (v === 'pagar') resumenPago();
  if (v === 'pedidos') pedidos();
  if (v === 'negocio') { supuestos(); negocio(); tablero(); }
  document.title = (p ? p.nombre + ' · ' : '') + 'Lili, tienda con asesora';
  cerrar();
  if (h === 'video') return $('video').scrollIntoView();
  scrollTo(0, 0);
  if (antes !== v) { const t = document.querySelector(`[data-v="${v}"] h1`); if (t) { t.style.outline = 'none'; t.focus({preventScroll: true}); } }
}

fetch('catalogo.json').then(r => r.json()).then(c => {
  CAT = c;
  D.carrito = D.carrito.filter(i => prod(i.id)); 
  $('cats').innerHTML = Object.keys(CAT.categorias).map(k => { const p = {hogar: 'organizador', bienestar: 'cuello', mascotas: 'cama', carro: 'inflador'}[k]; return `<a href="#cat-${k}"><span>${esc(CAT.categorias[k].nombre)}</span>${foto(prod(p))}</a>`; }).join('');
  $('gIni').innerHTML = ['cepillo', 'cuello', 'aspiradora', 'lampara', 'licuadora', 'fuente', 'pistola', 'soporte'].map(id => ficha(prod(id))).join('');
  $('heroS').innerHTML = ['Un regalo de menos de 100 mil', 'Mi gato no toma agua', 'Me tensiona el cuello'].map(t => `<button type="button" data-chat="${t}">${t}</button>`).join('');
  $('ciu').innerHTML = Object.values(CAT.envios.ciudades).map(v => `<option value="${esc(v[0])}">`).join('');
  carrito(); mostrar();
  addEventListener('hashchange', mostrar);
}).catch(() => { $('gIni').innerHTML = '<p>No se pudo cargar el catálogo. Recarga la página.</p>'; });
}
