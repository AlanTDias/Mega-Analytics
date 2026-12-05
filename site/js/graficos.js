const instancias = new Map();

function cores() {
  const estilo = getComputedStyle(document.documentElement);
  const ler = (nome) => estilo.getPropertyValue(nome).trim();
  return {
    destaque: ler("--destaque"),
    secundaria: ler("--secundaria"),
    texto: ler("--texto-suave"),
    borda: ler("--borda"),
  };
}

export function desenhar(id, configuracao) {
  const c = cores();
  const Chart = window.Chart;
  Chart.defaults.color = c.texto;
  Chart.defaults.borderColor = c.borda;
  Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
  instancias.get(id)?.destroy();
  const contexto = document.getElementById(id);
  const grafico = new Chart(contexto, {
    ...configuracao,
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: "index", intersect: false },
      ...configuracao.options,
      plugins: {
        ...configuracao.options?.plugins,
        legend: { position: "bottom", labels: { boxWidth: 12 }, ...configuracao.options?.plugins?.legend },
      },
    },
  });
  instancias.set(id, grafico);
  return grafico;
}

export function serieBarras(rotulo, dados, principal = true) {
  const c = cores();
  return {
    type: "bar",
    label: rotulo,
    data: dados,
    backgroundColor: principal ? c.destaque : c.secundaria,
    borderRadius: 2,
    order: 2,
  };
}

export function serieLinha(rotulo, dados) {
  const c = cores();
  return {
    type: "line",
    label: rotulo,
    data: dados,
    borderColor: c.texto,
    borderDash: [5, 4],
    borderWidth: 1.5,
    pointRadius: 0,
    order: 1,
  };
}

export function aoMudarTema(callback) {
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", callback);
}
