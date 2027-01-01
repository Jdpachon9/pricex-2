/* Los cuadros de la gráfica: uno azul por cada día de PriceX o Tecompro.co y uno naranja por cada día de Lili */
{
  const fill = (id, n, titles) => {
    const box = document.getElementById(id);
    if (!box) return;
    box.innerHTML = Array.from({ length: n }, (_, i) => titles ? '<i title="' + titles[i] + '"></i>' : '<i></i>').join('');
  };
  fill('years', 2190);
  fill('new', 6, ['21', '22', '23', '24', '25', '26'].map(d => d + ' de noviembre de 2026'));
}
