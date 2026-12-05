import { FAIXAS_DEZENAS, frequencias, histograma, resumo } from "./nucleo/estatisticas.js";
import { distribuicaoHipergeometrica } from "./nucleo/probabilidades.js";
import { desenhar, serieBarras, serieLinha } from "./graficos.js";
import { bolas, dataBr, formatar, indicador, inteiro, percentual } from "./util.js";

const DEZENAS = Array.from({ length: 60 }, (_, i) => String(i + 1).padStart(2, "0"));

function selecionar(concursos, periodo, inicio, fim) {
  if (periodo === "datas") {
    return concursos.filter((c) => (!inicio || c.data >= inicio) && (!fim || c.data <= fim));
  }
  if (periodo === "todos") return concursos;
  return concursos.slice(-Number(periodo));
}

function proporcoes(contagem, total) {
  return contagem.map((v) => (total ? v / total : 0));
}

function rotulosAte(limite) {
  return Array.from({ length: limite + 1 }, (_, i) => (i === limite ? `${i}+` : String(i)));
}

function desenharIndicadores(alvo, selecionados, estat) {
  alvo.replaceChildren();
  if (!selecionados.length) {
    alvo.append(indicador("Concursos no período", "0", "Nenhum concurso nesse intervalo"));
    return;
  }
  const primeiro = selecionados[0];
  const ultimo = selecionados.at(-1);
  const ordem = estat.frequencias.map((f, i) => [f, i + 1]).sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  const [maisF, maisD] = ordem[0];
  const [menosF, menosD] = ordem.at(-1);
  const ultimoResultado = indicador(`Concurso ${ultimo.numero}`, "", dataBr(ultimo.data));
  ultimoResultado.querySelector(".valor").replaceWith(bolas(ultimo.dezenas));
  alvo.append(
    indicador("Concursos no período", inteiro(selecionados.length), `${dataBr(primeiro.data)} a ${dataBr(ultimo.data)}`),
    ultimoResultado,
    indicador("Mais sorteada no período", String(maisD).padStart(2, "0"), `${inteiro(maisF)} vezes (${percentual(maisF / selecionados.length)})`),
    indicador("Menos sorteada no período", String(menosD).padStart(2, "0"), `${inteiro(menosF)} vezes (${percentual(menosF / selecionados.length)})`),
  );
}

export function criarPainel(concursos) {
  const anteriorDe = new Map(concursos.map((c, i) => [c.numero, i ? concursos[i - 1].dezenas : null]));
  const freqGeral = proporcoes(frequencias(concursos.map((c) => c.dezenas)), concursos.length);
  const campos = {
    periodo: document.getElementById("periodo"),
    inicio: document.getElementById("data-inicio"),
    fim: document.getElementById("data-fim"),
  };
  campos.inicio.min = campos.fim.min = concursos[0].data;
  campos.inicio.max = campos.fim.max = concursos.at(-1).data;

  function atualizar() {
    const usandoDatas = campos.periodo.value === "datas";
    campos.inicio.disabled = campos.fim.disabled = !usandoDatas;
    const selecionados = selecionar(concursos, campos.periodo.value, campos.inicio.value, campos.fim.value);
    if (!usandoDatas && selecionados.length) {
      campos.inicio.value = selecionados[0].data;
      campos.fim.value = selecionados.at(-1).data;
    }
    const estat = resumo(selecionados, selecionados.map((c) => anteriorDe.get(c.numero)));
    const total = estat.total;
    desenharIndicadores(document.getElementById("indicadores"), selecionados, estat);

    desenhar("g-frequencia", {
      data: {
        labels: DEZENAS,
        datasets: [
          serieBarras("No período", proporcoes(estat.frequencias, total).map((v) => v * 100)),
          serieBarras("Todo o histórico", freqGeral.map((v) => v * 100), false),
          serieLinha("Esperado (10%)", DEZENAS.map(() => 10)),
        ],
      },
      options: { scales: { y: { title: { display: true, text: "% dos concursos" } } } },
    });

    desenhar("g-atraso", {
      data: {
        labels: DEZENAS,
        datasets: [
          serieBarras("Atraso atual", estat.atraso_atual),
          serieBarras("Maior atraso no período", estat.atraso_maximo, false),
        ],
      },
      options: { scales: { y: { title: { display: true, text: "concursos" } } } },
    });

    desenhar("g-pares", {
      data: {
        labels: Array.from({ length: 7 }, (_, i) => `${i} pares`),
        datasets: [
          serieBarras("Observado", proporcoes(estat.pares, total).map((v) => v * 100)),
          serieLinha("Esperado pelo acaso", distribuicaoHipergeometrica(30).map((v) => v * 100)),
        ],
      },
      options: { scales: { y: { title: { display: true, text: "% dos concursos" } } } },
    });

    const somas = histograma(estat.somas, 20, 340, 20);
    desenhar("g-soma", {
      data: { labels: somas.rotulos, datasets: [serieBarras("Concursos", somas.contagem)] },
      options: { plugins: { legend: { display: false } } },
    });

    desenhar("g-faixas", {
      data: {
        labels: FAIXAS_DEZENAS.map(([a, b]) => `${a}–${b}`),
        datasets: [
          serieBarras("Média por concurso", estat.faixas.map((v) => (total ? v / total : 0))),
          serieLinha("Esperado (1,0)", FAIXAS_DEZENAS.map(() => 1)),
        ],
      },
    });

    const repetidasEsperadas = distribuicaoHipergeometrica(6);
    desenhar("g-sequencias", {
      data: {
        labels: rotulosAte(3),
        datasets: [
          serieBarras("Pares de números seguidos", proporcoes(estat.pares_seguidos, total).map((v) => v * 100)),
          serieBarras("Repetidas do concurso anterior", proporcoes(estat.repetidas, total).map((v) => v * 100), false),
          serieLinha("Repetidas: esperado", [...repetidasEsperadas.slice(0, 3), repetidasEsperadas.slice(3).reduce((a, b) => a + b, 0)].map((v) => v * 100)),
        ],
      },
      options: {
        scales: { y: { title: { display: true, text: "% dos concursos" } } },
        plugins: { tooltip: { callbacks: { label: (ctx) => `${ctx.dataset.label}: ${formatar(ctx.parsed.y, 1)}%` } } },
      },
    });
  }

  for (const campo of Object.values(campos)) campo.addEventListener("change", atualizar);
  atualizar();
  return atualizar;
}
