/* El modelo del negocio: cuánto deja cada pedido y cuántos hacen falta para una meta.
   Todos los supuestos están en este archivo y se pueden mover en la página (#negocio). En producción se reemplazan
   por los datos reales de la bodega aliada, la transportadora y las cuentas de publicidad. */
(function (raiz) {
  'use strict';
  const SUPUESTOS = {
    ticket: 139900,      // venta promedio por pedido, IVA y envío incluidos
    costo: 38,           // % del precio que cobra la bodega aliada por el producto
    flete: 16000,        // envío de ida, lo paga el negocio en cada pedido despachado
    novedad: 10000,      // costo adicional cuando el pedido se devuelve
    recaudo: 3,          // % que cobra la transportadora por recibir el efectivo
    publicidad: 22000,   // anuncios por cada pedido que entra
    confirma: 85,        // % de pedidos que se confirman y se despachan
    entrega: 85,         // % de los despachados que el cliente recibe y paga
    atencion: 900,       // IA y mensajes de WhatsApp por pedido
    fijos: 18000000,     // equipo, bodega digital, contabilidad y herramientas, al mes
    meta: 30000000       // utilidad mensual buscada, antes de impuesto de renta
  };
  const IVA = 19 / 119;  // parte del precio que es IVA; se descuenta el IVA que ya cobró la bodega

  /* Por cada pedido que entra: qué se recibe y a dónde va, en promedio */
  function porPedido(s) {
    const c = s.confirma / 100, e = s.entrega / 100, llega = c * e, costo = s.ticket * s.costo / 100;
    const r = {
      venta: llega * s.ticket,
      producto: llega * costo,
      publicidad: s.publicidad,
      flete: c * s.flete,
      devoluciones: c * (1 - e) * s.novedad,
      iva: llega * (s.ticket - costo) * IVA,
      recaudo: llega * s.ticket * s.recaudo / 100,
      atencion: s.atencion
    };
    r.utilidad = r.venta - r.producto - r.publicidad - r.flete - r.devoluciones - r.iva - r.recaudo - r.atencion;
    return r;
  }
  /* Cuántos pedidos hacen falta para pagar los costos fijos y dejar la meta */
  function paraLaMeta(s) {
    const p = porPedido(s);
    if (p.utilidad <= 0) return {alcanza: false, porPedido: p};
    const mes = (s.meta + s.fijos) / p.utilidad;
    return {alcanza: true, porPedido: p, mes, dia: mes / 30, ventas: mes * p.venta, publicidad: mes * p.publicidad,
      entregados: mes * s.confirma * s.entrega / 1e4};
  }
  const Negocio = {SUPUESTOS, porPedido, paraLaMeta};
  raiz.Negocio = Negocio;
  if (typeof module !== 'undefined' && module.exports) module.exports = Negocio;
})(typeof globalThis !== 'undefined' ? globalThis : this);
