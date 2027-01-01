/* Evita que otro sitio muestre esta página dentro de la suya para engañar a quien la visita (clickjacking). GitHub Pages no permite
   enviar el encabezado que lo impide, así que se comprueba aquí: en un marco ajeno solo aparece un enlace para abrir el sitio. */
(() => {
  'use strict';
  if (window.top === window.self) return;
  try { if (window.top.location.origin === location.origin) return; } catch (e) { /* el marco es de otro sitio */ }
  const a = document.createElement('a');
  a.href = location.href; a.target = '_top'; a.rel = 'noopener'; a.textContent = `Abrir ${location.host}`;
  a.style.cssText = 'position:fixed;inset:0;display:grid;place-content:center;background:#5A0833;color:#fff;font:600 18px system-ui,sans-serif';
  document.body.style.setProperty('display', 'none', 'important');
  document.documentElement.append(a);
})();
