/* La página de la óptica: marcos, probador, examen, apartados, panel y chat. Las decisiones están en lili.js e inventario.js. */
{
const $ = id => document.getElementById(id), I = Inventario;
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const {pesos, plural} = I, may = s => s[0].toUpperCase() + s.slice(1);
let CAT = null, BASE = null, INV = null, MIOS = [];

/* ---------- Lo que se recuerda en este navegador ---------- */
const LLAVE = 'lili-optica-1';
const guardar = () => { try { localStorage.setItem(LLAVE, JSON.stringify({inv: INV, mios: MIOS, productos: CAT.productos, t: Date.now()})); } catch (e) {} };
function cargar() {
  let g = null;
  try { g = JSON.parse(localStorage.getItem(LLAVE)); } catch (e) {}
  CAT = {...BASE};
  if (g && g.inv && Array.isArray(g.productos) && Date.now() - g.t < 7 * I.DIA) { INV = g.inv; MIOS = g.mios || []; CAT.productos = g.productos; }
  else { INV = I.ejemplo(CAT, Date.now()); MIOS = []; }
}
const cambiar = S => { INV = S; guardar(); repintar(); };
const prod = id => I.prod(CAT, id), hay = id => I.disponible(INV, id, Date.now()), precio = id => I.precio(CAT, INV, id);
const img = p => p.foto || p.id;
const ic = n => `<svg class="i" aria-hidden="true"><use href="#i-${n}"/></svg>`;
const foto = (p, alt) => `<img src="marcos/${img(p)}.webp" alt="${alt ? esc('Marco ' + p.nombre) : ''}" width="960" height="640" loading="lazy">`;
let tT;
function toast(t) { $('toast').textContent = t; $('toast').classList.add('on'); clearTimeout(tT); tT = setTimeout(() => $('toast').classList.remove('on'), 2800); }

/* ---------- Marcos ---------- */
const ficha = p => { const n = hay(p.id); return `<article class="pr"><div class="im">${foto(p)}${n < 2 ? `<span class="etq${n ? '' : ' no'}">${n ? 'Queda 1' : 'Agotado'}</span>` : ''}</div><h3><a href="#m-${p.id}">${esc(p.nombre)}</a></h3><div class="pie"><div><b class="num">${pesos(precio(p.id))}</b><small>${esc(may(p.forma))}, ${esc(p.datos.Material.toLowerCase())}</small></div></div></article>`; };
let forma = '', consulta = '', orden = 'rec';
function catalogo() {
  $('catT').textContent = consulta ? `Resultados para «${consulta}»` : forma ? CAT.formas[forma] : 'Marcos';
  const fs = Object.keys(CAT.formas).filter(f => CAT.productos.some(p => p.forma === f));
  $('fil').innerHTML = `<a href="#marcos" aria-current="${!forma}">Todos</a>` + fs.map(k => `<a href="#f-${encodeURIComponent(k)}" aria-current="${forma === k}">${esc(CAT.formas[k])}</a>`).join('')
    + '<select class="sel" id="ord" aria-label="Ordenar"><option value="rec">Disponibles primero</option><option value="men">Menor precio</option><option value="may">Mayor precio</option><option value="liv">Más livianos</option></select>';
  $('ord').value = orden; $('ord').onchange = e => { orden = e.target.value; catalogo(); };
  let ps = CAT.productos.slice();
  if (consulta) { const c = Lili.criterios(I.norm(consulta)), h = I.hallar(CAT, I.norm(consulta)); ps = h ? [h] : Object.keys(c).length ? (Lili.recomendar(CAT, INV, Lili.nuevo(), c, {ahora: Date.now()}).respuestas[1] || {ids: []}).ids.map(prod) : []; }
  if (forma) ps = ps.filter(p => p.forma === forma);
  if (orden === 'men') ps.sort((a, b) => precio(a.id) - precio(b.id)); else if (orden === 'may') ps.sort((a, b) => precio(b.id) - precio(a.id)); else if (orden === 'liv') ps.sort((a, b) => (a.peso || 99) - (b.peso || 99)); else if (!consulta) ps.sort((a, b) => !hay(a.id) - !hay(b.id));
  $('gCat').innerHTML = ps.map(ficha).join(''); $('catVacio').hidden = !!ps.length;
  if (!ps.length) $('catVacio').innerHTML = `<h3>No encontré marcos con esas palabras</h3><p class="mut" style="margin:6px 0 16px">Cuéntale a Lili cómo eres o para qué las necesitas.</p><button class="pill pri" type="button" data-chat="${esc(consulta)}">Preguntarle a Lili</button>`;
}
function marco(p) {
  const n = hay(p.id), par = CAT.productos.filter(x => x.id !== p.id && hay(x.id) && (x.forma === p.forma || x.estilo === p.estilo)).sort((a, b) => (b.forma === p.forma) - (a.forma === p.forma)).slice(0, 4);
  $('ficha').innerHTML = `<div class="fich"><div><div class="gran">${foto(p, 1)}</div><img class="frente" src="marcos/${img(p)}-f.webp" alt="${esc(p.nombre)} de frente" width="1000" height="440"><div class="med"><span>Aro <b>${p.medidas[0]} mm</b></span><span>Puente <b>${p.medidas[1]} mm</b></span><span>Varilla <b>${p.medidas[2]} mm</b></span></div></div><div>
<a class="peq" href="#f-${encodeURIComponent(p.forma)}">${esc(CAT.formas[p.forma])}</a><h1 tabindex="-1" style="margin-top:8px">${esc(p.nombre)}</h1><p class="pre num">${pesos(precio(p.id))}</p><p class="mut">Solo el marco. Los lentes se cotizan con tu fórmula.</p>
<p style="margin-top:14px;font-size:18px">${esc(p.corto)}</p><p style="margin-top:10px;font-weight:600;color:var(--${n ? 'ok' : 'bad'})">${n ? (n === 1 ? 'Queda 1 disponible' : `${n} disponibles`) : 'Agotado por ahora'}</p>
<div class="linea"><button class="pill pri" type="button" style="flex:1 1 170px" data-quiero="${p.id}">${n ? 'Apartar sin pagar' : 'Buscar uno parecido'}</button><button class="pill" type="button" style="flex:1 1 150px" data-probar="${p.id}">Pruébatelo</button></div>
<button class="pill w100" type="button" style="margin-top:10px" data-chat="¿Qué debo saber antes de comprar ${esc(p.nombre)}?">Preguntarle a Lili por este marco</button>
<div class="sin"><div><b>Lo bueno</b>${esc(may(p.bueno))}.</div><div><b>Lo que debes saber antes</b>${esc(may(p.ojo))}.</div></div>
<dl class="dl">${Object.entries(p.datos).concat([['Referencia', p.codigo]]).map(([k, v]) => `<div><dt>${esc(k)}</dt><dd>${esc(v)}</dd></div>`).join('')}</dl></div></div>
${par.length ? `<div class="sec" style="padding-top:36px"><h2 style="margin-bottom:22px">Parecidos</h2><div class="grid">${par.map(ficha).join('')}</div></div>` : ''}`;
}

/* ---------- Probador: todo ocurre en el dispositivo ---------- */
const CARA = 'data:image/svg+xml,' + encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><rect width="400" height="400" fill="#E8E5E6"/><path d="M60 400c8-60 60-84 104-92h72c44 8 96 32 104 92z" fill="#B9AEB2"/><path d="M165 270h70v52c-18 20-52 20-70 0z" fill="#C99B7F"/><path d="M200 62c58 0 86 42 84 104-2 74-38 132-84 132s-82-58-84-132c-2-62 26-104 84-104z" fill="#DDB196"/><path d="M200 40c72 0 102 52 90 128-8-44-34-66-90-66s-82 22-90 66C98 92 128 40 200 40z" fill="#4A3A36"/><path d="M144 172q16-9 32 0M224 172q16-9 32 0" stroke="#4A3A36" stroke-width="5" fill="none" stroke-linecap="round"/><ellipse cx="160" cy="190" rx="7" ry="6" fill="#33292A"/><ellipse cx="240" cy="190" rx="7" ry="6" fill="#33292A"/><path d="M200 196l-9 34q9 6 18 0" stroke="#B98468" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/><path d="M176 258q24 14 48 0" stroke="#A65D54" stroke-width="5" fill="none" stroke-linecap="round"/></svg>');
let PR = {id: null, x: .5, y: .475, s: .58, g: 0}, urlFoto = null;
function acomodar() { const e = $('esc').getBoundingClientRect(), lado = Math.min(e.width, e.height), w = lado * PR.s * 1.12, h = w * .44; Object.assign($('prM').style, {width: w + 'px', transform: `translate(${e.width * PR.x - w / 2}px,${e.height * PR.y - h / 2}px) rotate(${PR.g}deg)`}); }
function probar(id) {
  const p = prod(id); PR.id = id; $('prT').textContent = p.nombre; $('prM').src = `marcos/${img(p)}-f.webp`; $('prA').textContent = hay(id) ? 'Lo quiero' : 'Buscar parecido';
  if (!$('prC').src) $('prC').src = CARA;
  if (!$('prob').open) $('prob').showModal();
  acomodar();
}
$('prS').oninput = e => { PR.s = e.target.value / 100; acomodar(); };
$('prG').oninput = e => { PR.g = +e.target.value; acomodar(); };
$('prX').onclick = () => $('prob').close();
$('prob').onclick = e => { if (e.target === $('prob')) $('prob').close(); };
$('prA').onclick = () => { $('prob').close(); querer(PR.id); };
$('prF').onchange = e => { const f = e.target.files[0]; if (!f) return; if (urlFoto) URL.revokeObjectURL(urlFoto); urlFoto = URL.createObjectURL(f); $('prC').onerror = () => { $('prC').onerror = null; $('prC').src = CARA; toast('No pude abrir esa foto. Prueba con otra.'); }; $('prC').src = urlFoto; e.target.value = ''; };
{ let a = null; const esc_ = $('esc');
  esc_.onpointerdown = e => { a = [e.clientX, e.clientY, PR.x, PR.y]; esc_.setPointerCapture(e.pointerId); };
  esc_.onpointermove = e => { if (!a) return; const r = esc_.getBoundingClientRect(); PR.x = Math.max(.05, Math.min(.95, a[2] + (e.clientX - a[0]) / r.width)); PR.y = Math.max(.05, Math.min(.95, a[3] + (e.clientY - a[1]) / r.height)); acomodar(); };
  esc_.onpointerup = esc_.onpointercancel = () => { a = null; }; }
addEventListener('resize', () => { if ($('prob').open) acomodar(); });

/* ---------- Examen ---------- */
let EX = {fecha: null, hora: null};
function examen() {
  const e = CAT.examen, ds = I.proximos(CAT, INV, Date.now(), 10);
  $('exT').textContent = `Lo hace un optómetra y dura unos ${e.minutos} minutos. ${e.precio ? `Cuesta ${pesos(e.precio)}${e.se_abona ? ' y se descuenta si compras tus gafas' : ''}.` : 'No tiene costo.'}`;
  if (!ds.includes(EX.fecha)) EX = {fecha: ds[0], hora: null};
  const ls = I.libres(CAT, INV, EX.fecha, Date.now());
  if (!ls.includes(EX.hora)) EX.hora = null;
  $('exD').innerHTML = ds.map(f => `<button type="button" data-dia="${f}" aria-pressed="${f === EX.fecha}" aria-label="${I.decirFecha(f)}">${may(I.DIAS[I.diaSem(f)].slice(0, 3))}<b>${+f.slice(8)}</b>${I.MESES[+f.slice(5, 7) - 1].slice(0, 3)}</button>`).join('');
  $('exH').innerHTML = ls.map(h => `<button type="button" data-hora="${h}" aria-pressed="${h === EX.hora}">${I.decirHora(h)}</button>`).join('');
}
function falla(id, texto) { const e = $('e-' + id), c = $(id); e.hidden = !texto; e.textContent = texto || ''; if (c && c.type !== 'checkbox') { c.setAttribute('aria-invalid', !!texto); c.setAttribute('aria-describedby', 'e-' + id); } return !!texto; }
$('exF').onsubmit = e => {
  e.preventDefault();
  const n = $('xn').value.trim(), c = Lili.celular($('xc').value), mal = [falla('hora', EX.hora ? '' : 'Elige una hora.'), falla('xn', n.length < 3 || /\d/.test(n) ? 'Escribe tu nombre y apellido.' : ''), falla('xc', c ? '' : 'Escribe un celular de 10 dígitos que empiece por 3.'), falla('xa', $('xa').checked ? '' : 'Necesitamos tu autorización para agendar.')], i = mal.indexOf(true);
  if (i >= 0) return ($(['', 'xn', 'xc', 'xa'][i]) || $('exH').querySelector('button')).focus();
  const r = I.agendar(CAT, INV, {fecha: EX.fecha, hora: EX.hora, nombre: n, celular: c}, {ahora: Date.now(), canal: 'página'});
  if (!r.cita) { EX.hora = null; examen(); return falla('hora', 'Esa hora se acaba de ocupar. Elige otra.'); }
  MIOS.push(r.cita.codigo); EX = {fecha: null, hora: null}; $('exF').reset(); cambiar(r.S); location.hash = 'mios'; toast('Cita de prueba agendada');
};

/* ---------- Lo mío ---------- */
function mios() {
  const cs = INV.citas.filter(c => MIOS.includes(c.codigo) && c.estado === 'agendada'), ps = INV.pedidos.filter(p => MIOS.includes(p.codigo)), ahora = Date.now();
  $('mis').innerHTML = cs.map(c => `<article class="ped"><div class="enc" style="margin:0"><div><h2 style="font-size:23px">${esc(may(I.decirFecha(c.fecha)))}, ${I.decirHora(c.hora)}</h2><p class="mut" style="margin-top:4px">Examen de la vista. ${esc(c.codigo)}, a nombre de ${esc(c.nombre)}</p></div><button class="pill" type="button" data-cita="${esc(c.codigo)}">Cancelar la cita</button></div></article>`).join('')
    + ps.map(p => { const m = prod(p.p), e = I.nombreEstado(p, ahora), vivo = p.estado >= 0 && e !== 'Vencido', pasos = I.ESTADOS.map((s, i) => [s, i]).filter(([, i]) => p.lentes !== 'marco' || i !== 2);
      return `<article class="ped"><div class="enc"><div style="display:flex;gap:16px;align-items:center"><span style="flex:none;width:112px;border-radius:12px;overflow:hidden">${foto(m).replace('<img', '<img style="display:block;width:100%;height:auto"')}</span><div><h2 style="font-size:23px">${esc(m.nombre)}</h2><p class="mut" style="margin-top:2px">${esc(p.codigo)}. ${esc(I.LENTES[p.lentes])}</p></div></div><b class="num" style="font-size:21px">${pesos(p.precio)}</b></div>
${vivo ? `<ol class="est est5" style="grid-template-columns:${matchMedia('(max-width:760px)').matches ? '' : `repeat(${pasos.length},minmax(0,1fr))`}">${pasos.map(([s, i]) => `<li class="${i <= p.estado ? 'h' : ''}"${i === p.estado ? ' aria-current="step"' : ''}><b>${s[0]}</b><small>${s[1]}</small></li>`).join('')}</ol>` : `<p style="font-weight:600">${e}. El marco volvió a la venta.</p>`}
${vivo && p.estado === 0 ? `<p class="mut" style="margin-top:16px">Está guardado hasta el ${esc(I.decirFecha(I.fecha(p.vence)))}.</p><div class="pills" style="margin-top:14px"><button class="pill" type="button" data-soltar="${esc(p.codigo)}">Ya no lo quiero</button></div>` : ''}</article>`; }).join('')
    || `<div class="caja" style="margin-top:8px"><h3>Todavía no tienes nada guardado</h3><p class="mut" style="margin:6px 0 16px">Aparta un marco o agenda tu examen, y aparecerán aquí.</p><div class="pills"><button class="pill pri" type="button" data-chat="Ayúdame a elegir">Elegir con Lili</button><a class="pill" href="#examen" style="background:#fff">Agendar examen</a></div></div>`;
}

/* ---------- Panel ---------- */
let descargas = null; // dentro de Claude, los archivos se guardan con su propio permiso; en una página normal, con un enlace
try { if (window.claude && window.claude.use) Promise.resolve(window.claude.use('downloads')).then(d => { descargas = d; }).catch(() => {}); } catch (e) {}
function bajarLista() {
  const filename = 'inventario-optica.csv', data = I.aCSV(CAT, INV);
  if (descargas) return descargas.save({filename, data}).catch(() => toast('No se guardó el archivo'));
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([data], {type: 'text/csv;charset=utf-8'})); a.download = filename; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
}
let tab = 'hoy';
const TABS = {hoy: 'Hoy', inv: 'Inventario', ped: 'Pedidos y citas', mov: 'Movimientos'};
const cuando = t => { const d = I.fecha(t), h = I.fecha(Date.now()); return (d === h ? 'Hoy' : d === I.sumar(h, -1) ? 'Ayer' : `${+d.slice(8)} ${I.MESES[+d.slice(5, 7) - 1].slice(0, 3)}`) + ', ' + I.decirHora(I.horaDe(t)); };
function panel() {
  const ahora = Date.now(), hoy = I.fecha(ahora);
  $('tabs').innerHTML = Object.entries(TABS).map(([k, v]) => `<button type="button" role="tab" data-tab="${k}" aria-selected="${tab === k}">${v}</button>`).join('');
  if (tab === 'hoy') {
    const al = I.alertas(CAT, INV, ahora), ms = I.mensajes(CAT, INV, ahora), cs = INV.citas.filter(c => c.estado === 'agendada' && c.fecha >= hoy).sort((a, b) => a.fecha + a.hora < b.fecha + b.hora ? -1 : 1).slice(0, 6);
    const un = CAT.productos.reduce((a, p) => a + I.existencias(INV, p.id), 0), ap = INV.pedidos.filter(p => p.estado === 0 && p.vence > ahora).length;
    $('pan').innerHTML = `<div class="cif"><div><b class="num">${un}</b><span>marcos en la óptica</span></div><div><b class="num">${ap}</b><span>${ap === 1 ? 'apartado' : 'apartados'}</span></div><div><b class="num">${INV.citas.filter(c => c.estado === 'agendada' && c.fecha >= hoy).length}</b><span>citas por atender</span></div><div><b class="num">${al.length}</b><span>avisos</span></div></div>
<div class="cols"><div><h2 style="font-size:22px;margin-bottom:10px">Por revisar</h2>${al.map(a => `<div class="lin"><div style="display:flex;align-items:baseline"><span class="pto n${a.nivel}"></span><span>${esc(a.texto)}.</span></div></div>`).join('') || '<p class="mut">Nada pendiente.</p>'}
<h2 style="font-size:22px;margin:30px 0 4px">Cuenta estos cinco esta semana</h2><p class="mut" style="margin-bottom:10px">Toma unos minutos y evita el gran conteo de fin de año.</p>${I.conteo(CAT, INV, ahora).map(id => `<div class="lin"><div><b style="font-weight:600">${esc(prod(id).nombre)}</b><small>El sistema dice ${I.existencias(INV, id)}</small></div><button class="bt" type="button" data-contar="${id}">Contar</button></div>`).join('') || '<p class="mut">El conteo de esta semana está completo.</p>'}</div>
<div><h2 style="font-size:22px;margin-bottom:10px">Próximas citas</h2>${cs.map(c => `<div class="lin"><div><b style="font-weight:600">${esc(c.nombre)}</b><small>${esc(may(I.decirFecha(c.fecha)))}, ${I.decirHora(c.hora)}</small></div></div>`).join('') || '<p class="mut">No hay citas.</p>'}
<h2 style="font-size:22px;margin:30px 0 4px">Mensajes que Lili enviaría</h2><p class="mut" style="margin-bottom:10px">${I.sePuedeEscribir(ahora) ? 'Está dentro del horario permitido.' : 'Esperan al horario permitido: lunes a viernes de 7 a 7 y sábados de 8 a 3.'} En la demostración no se envía nada.</p>${ms.map(m => `<div class="lin"><div><b style="font-weight:600">${esc(m.motivo)}: ${esc(m.para)}</b><small>${esc(m.texto)}</small></div></div>`).join('') || '<p class="mut">No hay mensajes por enviar.</p>'}</div></div>`;
  }
  if (tab === 'inv') $('pan').innerHTML = `<div class="enc" style="margin-bottom:12px"><p class="mut" style="max-width:60ch">La lista se puede llevar en Excel: descárgala, cámbiala y vuelve a cargarla.</p><div class="bts"><button class="bt" type="button" id="bajarL">Descargar lista</button><label class="bt p" for="csv" style="cursor:pointer">Cargar lista</label></div></div>
<table class="inv"><thead><tr><th scope="col"><span class="sr">Foto</span></th><th scope="col">Marco</th><th scope="col" class="n">En la óptica</th><th scope="col" class="n">Apartados</th><th scope="col" class="n">Disponibles</th><th scope="col"><span class="sr">Acciones</span></th></tr></thead><tbody>${CAT.productos.map(p => { const d = hay(p.id); return `<tr class="${d ? '' : 'cero'}"><td>${foto(p)}</td><td><b>${esc(p.nombre)}</b><br><span class="mut peq">${esc(p.codigo)} · ${pesos(precio(p.id))}</span></td><td class="n" data-r="Físicos">${I.existencias(INV, p.id)}</td><td class="n" data-r="Apart.">${I.apartadas(INV, p.id, ahora)}</td><td class="n" data-r="Dispon.">${d}</td><td><div class="bts"><button class="bt" type="button" data-mov="venta" data-p="${p.id}">Vendí 1</button><button class="bt" type="button" data-mov="entrada" data-p="${p.id}">Llegó 1</button><button class="bt" type="button" data-contar="${p.id}">Contar</button></div></td></tr>`; }).join('')}</tbody></table>`;
  if (tab === 'ped') $('pan').innerHTML = `<div class="cols" style="margin-top:0"><div><h2 style="font-size:22px;margin-bottom:10px">Pedidos</h2>${INV.pedidos.map(p => { const e = I.nombreEstado(p, ahora), sig = p.estado >= 0 && p.estado < 4 && e !== 'Vencido' ? I.ESTADOS[p.estado === 1 && p.lentes === 'marco' ? 3 : p.estado + 1][0] : null; return `<div class="lin"><div><b style="font-weight:600">${esc(prod(p.p) ? prod(p.p).nombre : p.p)}, ${esc(p.nombre)}</b><small>${esc(p.codigo)} · ${esc(e)} · ${esc(I.LENTES[p.lentes])}</small></div>${sig ? `<div class="bts"><button class="bt p" type="button" data-av="${esc(p.codigo)}">${esc(sig)}</button><button class="bt" type="button" data-soltar="${esc(p.codigo)}">Cancelar</button></div>` : ''}</div>`; }).join('') || '<p class="mut">No hay pedidos.</p>'}</div>
<div><h2 style="font-size:22px;margin-bottom:10px">Citas</h2>${INV.citas.slice().sort((a, b) => a.fecha + a.hora < b.fecha + b.hora ? -1 : 1).map(c => `<div class="lin"><div><b style="font-weight:600">${esc(c.nombre)}</b><small>${esc(may(I.decirFecha(c.fecha)))}, ${I.decirHora(c.hora)} · ${esc(may(c.estado))}</small></div>${c.estado === 'agendada' ? `<div class="bts"><button class="bt" type="button" data-vino="${esc(c.codigo)}">Vino</button><button class="bt" type="button" data-novino="${esc(c.codigo)}">No vino</button></div>` : ''}</div>`).join('') || '<p class="mut">No hay citas.</p>'}</div></div>`;
  if (tab === 'mov') $('pan').innerHTML = `<p class="mut" style="margin-bottom:8px;max-width:62ch">Las existencias son la suma de estos movimientos. Si te equivocas, escribe «deshacer» o registra otro movimiento.</p>${INV.movs.filter(m => m.canal !== 'inicial').slice(-60).reverse().map(m => `<div class="lin"><div><b style="font-weight:600">${esc(prod(m.p) ? prod(m.p).nombre : m.p)}</b><small>${esc(I.TIPOS[m.tipo][0])}${m.nota ? '. ' + esc(m.nota) : ''}</small></div><span class="mut peq">${cuando(m.t)}</span><b class="num" style="min-width:36px;text-align:right">${m.n > 0 ? '+' : '−'}${Math.abs(m.n)}</b></div>`).join('')}`;
  const b = $('bajarL'); if (b) b.onclick = bajarLista;
}
$('dC').innerHTML = ['Vendí un Cocora', 'Llegaron 5 Nevado', '¿Qué se está acabando?', '¿Cuánto vendí este mes?'].map(t => `<button type="button">${t}</button>`).join('');
const decirle = t => { if (!t.trim()) return; const r = I.ordenar(CAT, INV, t, Date.now()); $('dR').hidden = false; $('dR').textContent = r.texto; if (r.cambio) cambiar(r.S); };
$('dC').onclick = e => { if (e.target.tagName === 'BUTTON') decirle(e.target.textContent); };
$('dF').onsubmit = e => { e.preventDefault(); decirle($('dI').value); $('dI').value = ''; };
$('csv').onchange = e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; if (f.size > 1e6) return toast('El archivo es demasiado grande'); f.text().then(t => { const r = I.deCSV(CAT, INV, t, Date.now()); if (r.nuevos + r.cambios) { CAT = r.cat; cambiar(r.S); } $('dR').hidden = false; $('dR').textContent = [r.nuevos || r.cambios ? `Lista cargada: ${plural(r.nuevos, 'marco nuevo', 'marcos nuevos')} y ${plural(r.cambios, 'actualizado', 'actualizados')}.` : 'La lista no trae cambios.'].concat(r.errores.slice(0, 6)).join('\n'); $('dR').scrollIntoView({block: 'center'}); }); };

/* ---------- Creador ---------- */
document.querySelectorAll('[data-creador]').forEach((c, i) => {
  c.innerHTML = `<div class="cre"><div class="jd-foto"><img src="juan-david-perfil.jpg" alt="Juan David Pachón Moya" width="800" height="800"><img class="jd-sello" src="../marca/jd-icono-redondo.svg" alt="" width="50" height="50"></div><div><${i ? 'h1 tabindex="-1"' : 'h2'}>Juan David Pachón Moya, creador de Lili</${i ? 'h1' : 'h2'}><p style="margin-top:14px;font-size:18px">Soy ingeniero industrial y trabajo en producto digital, datos y procesos. Desde 2018 construyo productos para el comercio colombiano: primero PriceX, después Tecompro.co y ahora Lili. También lidero <a href="https://quilate.com.co/" target="_blank" rel="noopener">Quilate</a>, una fintech para la pequeña y mediana minería.</p><p>En 2023 trabajé en la Red Nacional de Protección al Consumidor de la Superintendencia de Industria y Comercio. De ahí viene que Lili explique lo bueno y lo malo de cada marco antes de venderlo.</p>
<div class="pills" style="margin-top:20px">${i ? '' : '<a class="pill pri" href="#creador">Ver mi trayectoria</a>'}<a class="pill" href="https://www.linkedin.com/in/juan-david-pachon-moya-00554417b/" target="_blank" rel="noopener">LinkedIn</a><a class="pill" href="https://github.com/Jdpachon9" target="_blank" rel="noopener">GitHub</a></div></div></div>`;
});
$('borrar').onclick = () => { try { localStorage.removeItem(LLAVE); } catch (e) {} cargar(); reiniciar(); repintar(); toast('Demostración reiniciada'); };

/* ---------- Chat ---------- */
let volverA = null, abierto = false;
function abrir() { if (abierto) return; volverA = document.activeElement; abierto = true; $('chat').hidden = false; $('velo').hidden = false; document.body.classList.add('lock'); if (!log.childElementCount) saludar(); if (matchMedia('(hover:hover)').matches) $('cI').focus(); else $('chat').querySelector('[data-cerrar]').focus({preventScroll: true}); bajar(); }
function cerrar() { if (!abierto) return; abierto = false; $('chat').hidden = true; $('velo').hidden = true; document.body.classList.remove('lock'); if (volverA && volverA.isConnected) volverA.focus({preventScroll: true}); }
$('velo').onclick = cerrar;
addEventListener('keydown', e => {
  if (!abierto) return;
  if (e.key === 'Escape') cerrar();
  if (e.key === 'Tab') { const f = [...$('chat').querySelectorAll('button,a[href],input')].filter(x => !x.disabled && x.offsetParent), a = f[0], z = f[f.length - 1]; if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); } else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); } }
});
const log = $('log');
let E = Lili.nuevo(), gen = 0, ocupado = false, ia = null, iaPausa = 0;
const mk = (c, t) => { const d = document.createElement('div'); d.className = c; if (t != null) d.textContent = t; log.appendChild(d); return d; };
const bajar = () => { log.scrollTop = log.scrollHeight; };
function pintar(r) {
  r.respuestas.forEach(x => { if (x.t === 'texto') return mk('g l', x.texto); x.ids.forEach(id => { const p = prod(id), d = mk('mini'); d.innerHTML = `${foto(p)}<div><b>${esc(p.nombre)}</b><span class="num">${pesos(precio(id))}</span><div class="pills"><button class="pill pri" type="button" data-quiero="${id}">Lo quiero</button><button class="pill" type="button" data-probar="${id}">Probar</button></div></div>`; }); });
  if (r.chips.length) { const d = mk('chs'); r.chips.forEach(c => { const b = document.createElement('button'); b.type = 'button'; b.textContent = c; b.onclick = () => decir(c); d.appendChild(b); }); }
  bajar();
}
function aplicar(r) { E = r.estado; r.acciones.forEach(a => { if (a.a === 'inventario') { MIOS.push(...a.codigos); cambiar(a.inv); } }); pintar(r); }
const ctx = () => ({catalogo: CAT, inv: INV, mios: MIOS, canal: 'chat', ahora: Date.now()});
async function decir(texto) {
  const t = String(texto || '').trim();
  if (!t || ocupado) return;
  const g = gen;
  ocupado = true; log.querySelectorAll('.chs').forEach(x => x.remove()); mk('g y', t);
  const punto = mk('g l mut', 'Escribiendo…'); bajar();
  const r = Lili.responder(E, t, ctx());
  let final = r;
  if (!r.entendido && !E.paso && ia && Date.now() > iaPausa) { // la IA solo interpreta lo que las reglas no entendieron
    try { final = Lili.conInterpretacion(E, await ia.json([{role: 'user', content: Lili.instrucciones(CAT) + '\n<mensaje>' + t.replace(/[<>]/g, ' ') + '</mensaje>'}], {modelTier: 'default', cache: false}), ctx()) || r; }
    catch (e) { if (e && e.code === 'not_granted') { ia = null; estadoIA(); } else if (e && e.code === 'rate_limited') iaPausa = Date.now() + 6e4; }
  } else await new Promise(f => setTimeout(f, 380));
  if (g !== gen) return;
  punto.remove(); ocupado = false; aplicar(final);
}
const saludar = () => aplicar(Lili.responder(E, 'hola', ctx()));
function reiniciar() { gen++; ocupado = false; E = Lili.nuevo(); log.textContent = ''; if (abierto) saludar(); }
function estadoIA() { $('iaE').textContent = ia ? 'Asesora virtual con IA' : 'Asesora virtual'; }
try { const c = window.claude; if (c && c.use) Promise.resolve(c.use('sample')).then(s => { ia = s; estadoIA(); }).catch(() => {}); } catch (e) {}
$('cF').onsubmit = e => { e.preventDefault(); if (ocupado) return; const t = $('cI').value; $('cI').value = ''; decir(t); };
$('chatR').onclick = reiniciar; $('fab').onclick = abrir;
$('heroF').onsubmit = e => { e.preventDefault(); const t = $('heroQ').value.trim() || $('heroQ').placeholder; $('heroQ').value = ''; abrir(); decir(t); };
$('busF').onsubmit = e => { e.preventDefault(); consulta = $('bus').value.trim(); forma = ''; if (location.hash === '#marcos') catalogo(); else { buscando = true; location.hash = 'marcos'; } };
let buscando = false;
function querer(id) { E.foco = id; E.vistos = [id]; E.paso = null; E.plan = null; abrir(); decir(hay(id) ? `Quiero apartar ${prod(id).nombre}` : 'Muéstrame algo parecido'); }

document.addEventListener('click', e => {
  const b = e.target.closest('[data-quiero],[data-probar],[data-chat],[data-cerrar],[data-dia],[data-hora],[data-cita],[data-soltar],[data-tab],[data-mov],[data-contar],[data-av],[data-vino],[data-novino],.lado a[href^="#"]');
  if (!b) return;
  const d = b.dataset, ahora = Date.now();
  if (d.quiero) querer(d.quiero);
  else if (d.probar) probar(d.probar);
  else if (d.chat != null) { abrir(); if (d.chat) decir(d.chat); }
  else if (d.dia) { EX = {fecha: d.dia, hora: null}; examen(); $('exD').querySelector('[aria-pressed=true]').focus(); }
  else if (d.hora) { EX.hora = d.hora; falla('hora', ''); examen(); $('exH').querySelector('[aria-pressed=true]').focus(); }
  else if (d.cita) { cambiar(I.marcarCita(INV, d.cita, 'cancelada')); toast('Cita cancelada'); }
  else if (d.soltar) { cambiar(I.cancelar(INV, d.soltar, ahora)); toast('Cancelado. El marco volvió a la venta'); }
  else if (d.tab) { tab = d.tab; panel(); $('tabs').querySelector('[aria-selected=true]').focus(); }
  else if (d.mov) { cambiar(I.mover(INV, {tipo: d.mov, p: d.p, n: 1, ahora, canal: 'dueño'})); toast(`${I.TIPOS[d.mov][0]}: ${prod(d.p).nombre}. Quedan ${I.existencias(INV, d.p)}`); }
  else if (d.contar) { // el conteo se escribe en la misma fila
    const f = document.createElement('form'); f.className = 'cnt';
    f.innerHTML = `<input type="number" min="0" max="999" inputmode="numeric" value="${I.existencias(INV, d.contar)}" aria-label="Cuántos ${esc(prod(d.contar).nombre)} hay en la óptica"><button class="bt p" type="submit">Guardar</button>`;
    f.onsubmit = x => { x.preventDefault(); const v = f.firstChild.value.trim(), antes = I.existencias(INV, d.contar); if (!/^\d{1,3}$/.test(v)) return toast('Escribe cuántos hay, del 0 al 999'); cambiar(I.contar(INV, d.contar, +v, Date.now())); toast(antes === +v ? 'El conteo cuadra' : `${prod(d.contar).nombre}: de ${antes} a ${+v}`); };
    b.replaceWith(f); f.firstChild.focus(); f.firstChild.select();
  }
  else if (d.av) { const p = INV.pedidos.find(x => x.codigo === d.av); cambiar(I.avanzar(INV, d.av, ahora)); toast(`${p.codigo}: ${I.nombreEstado(INV.pedidos.find(x => x.codigo === d.av), ahora).toLowerCase()}`); }
  else if (d.vino) cambiar(I.marcarCita(INV, d.vino, 'asistió'));
  else if (d.novino) cambiar(I.marcarCita(INV, d.novino, 'no asistió'));
  else cerrar();
});

/* ---------- Tres chats a la vez: el mismo cerebro con un inventario compartido ---------- */
const GUION = [['WhatsApp', 'Laura', 'chat', ['Busco algo muy liviano para la oficina', 'Quiero el Nevado', 'Con lentes, ya tengo fórmula', 'Laura Díaz, 300 111 2233', 'Sí, confirmo']],
  ['Instagram', 'Camilo', 'foto', ['¿Todavía hay del Nevado?', 'Lo quiero', 'Solo el marco', 'Camilo Rojas, 301 222 3344', 'Sí']],
  ['Messenger', 'Rosa', 'env', ['Necesito el examen de la vista', '+', '+', 'Rosa Vélez, 302 333 4455', 'Sí, confirmo']]];
let turno3 = 0;
async function tresChats(caja) {
  const yo = ++turno3, quieto = matchMedia('(prefers-reduced-motion:reduce)').matches, pausa = ms => quieto ? 0 : new Promise(f => setTimeout(f, ms)), ahora = Date.now();
  const cat = BASE; let inv = I.ejemplo(cat, ahora);
  caja.innerHTML = `<div class="tres" tabindex="0" role="region" aria-label="Tres conversaciones de ejemplo al mismo tiempo">${GUION.map(([c, n, i]) => `<div class="tel"><header><span class="can">${ic(i)}</span><div><b>${n}</b><small>${c}</small></div></header><div class="hilo"></div></div>`).join('')}</div><div class="pills" style="margin-top:16px"><button class="pill" type="button" data-otra>Ver otra vez</button></div>`;
  caja.querySelector('[data-otra]').onclick = () => tresChats(caja);
  const hilos = [...caja.querySelectorAll('.hilo')], est = GUION.map(() => ({st: Lili.nuevo(), mios: [], chips: []}));
  const pon = (h, c, t) => { const d = document.createElement('div'); d.className = c; d.textContent = t; h.appendChild(d); h.scrollTop = h.scrollHeight; return d; };
  for (let k = 0; k < 5; k++) for (let j = 0; j < 3; j++) {
    await pausa(k ? 700 : 350); if (yo !== turno3) return;
    const e = est[j], h = hilos[j], dicho = GUION[j][3][k], t = dicho === '+' ? e.chips[1] || e.chips[0] : dicho;
    pon(h, 'g y', t);
    const r = Lili.responder(e.st, t, {catalogo: cat, inv, mios: e.mios, canal: GUION[j][0], ahora, real: true});
    e.st = r.estado; e.chips = r.chips; r.acciones.filter(a => a.a === 'inventario').forEach(a => { inv = a.inv; e.mios.push(...a.codigos); });
    const p = pon(h, 'g l mut', 'Escribiendo…'); await pausa(420); if (yo !== turno3) return; p.remove();
    r.respuestas.forEach(x => { if (x.t === 'texto') return pon(h, 'g l', x.texto); const d = document.createElement('div'); d.className = 'fotos'; d.innerHTML = x.ids.map(id => { const m = I.prod(cat, id); return `<figure><img src="marcos/${img(m)}.webp" alt="" width="960" height="640">${esc(m.nombre)}</figure>`; }).join(''); h.appendChild(d); h.scrollTop = h.scrollHeight; });
  }
}
const mirar = 'IntersectionObserver' in window ? new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { mirar.unobserve(e.target); tresChats(e.target); } }), {threshold: .15}) : null;

/* ---------- Navegación ---------- */
let vista = 'inicio', actual = null;
function inicio() {
  $('nMar').textContent = CAT.productos.length;
  $('gIni').innerHTML = ['guatape', 'cocora', 'chicamocha', 'tayrona', 'sumapaz', 'monserrate', 'barichara', 'macondo'].map(prod).filter(Boolean).map(ficha).join('');
}
function repintar() { ({inicio, marcos: catalogo, ficha: () => actual && marco(prod(actual)), examen, mios, panel})[vista]?.(); }
function mostrar() {
  let h = location.hash.slice(1); try { h = decodeURIComponent(h); } catch (e) { h = ''; } // un enlace mal escrito abre el inicio
  let v = h || 'inicio';
  actual = null;
  if (h.startsWith('m-')) { actual = prod(h.slice(2)) ? h.slice(2) : prod(h) ? h : null; v = actual ? 'ficha' : 'marcos'; }
  if (h.startsWith('f-')) { forma = Object.keys(CAT.formas).includes(h.slice(2)) ? h.slice(2) : ''; v = 'marcos'; } else forma = '';
  if (![...document.querySelectorAll('[data-v]')].some(s => s.dataset.v === v)) v = 'inicio';
  if (!(v === 'marcos' && buscando)) { consulta = ''; $('bus').value = ''; }
  buscando = false;
  const antes = vista; vista = v;
  document.querySelectorAll('[data-v]').forEach(s => { s.hidden = s.dataset.v !== v; });
  document.querySelectorAll('.nav a').forEach(a => { if (a.dataset.n === v || (v === 'ficha' && a.dataset.n === 'marcos')) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current'); });
  $('fab').hidden = v === 'panel'; // el panel es del dueño; ahí se le habla a Lili en su propia casilla
  repintar();
  document.title = (actual ? prod(actual).nombre + ' · ' : '') + 'Lili, asesora de tu óptica';
  cerrar(); scrollTo(0, 0);
  if (antes !== v) { const t = document.querySelector(`[data-v="${v}"] h1`); if (t) { t.style.outline = 'none'; t.focus({preventScroll: true}); } }
}
fetch('catalogo.json').then(r => r.json()).then(c => {
  BASE = c; cargar();
  const rep = {'redondo': 'cocora', 'cuadrado': 'sumapaz', 'rectangular': 'barichara', 'aviador': 'chicamocha', 'ojo de gato': 'tayrona', 'hexagonal': 'guatape', 'ovalado': 'cristales', 'mariposa': 'macondo', 'ceja': 'monserrate'};
  $('formas').innerHTML = Object.entries(rep).map(([f, id]) => `<a href="#f-${encodeURIComponent(f)}"><img src="marcos/${id}-f.webp" alt="" width="1000" height="440" loading="lazy">${esc(CAT.formas[f])}</a>`).join('') + '<a href="#marcos" style="align-content:center">Ver todos</a>';
  $('heroS').innerHTML = ['Algo liviano para todo el día', 'Quiero el examen de la vista', 'No sé cuál me queda'].map(t => `<button type="button" data-chat="${t}">${t}</button>`).join('');
  /* Un enlace puede llegar con la pregunta hecha: optica/#cara-redonda */
  const pregunta = {'cara-redonda': 'Tengo la cara redonda. ¿Qué gafas me quedan bien?'}[location.hash.slice(1)];
  mostrar(); addEventListener('hashchange', mostrar);
  if (pregunta) { history.replaceState(null, '', location.pathname); abrir(); decir(pregunta); }
  document.querySelectorAll('[data-tres]').forEach(c => mirar ? mirar.observe(c) : tresChats(c));
}).catch(e => { console.error(e); $('gIni').innerHTML = '<p>No se pudo cargar el catálogo. Recarga la página.</p>'; });
}
