export const FAIXAS_DEZENAS = Array.from({ length: 6 }, (_, i) => [i * 10 + 1, i * 10 + 10]);

export function sequencias(dezenas) {
  const ordenadas = [...dezenas].sort((a, b) => a - b);
  let paresSeguidos = 0;
  let maior = 1;
  let atual = 1;
  for (let i = 1; i < ordenadas.length; i++) {
    if (ordenadas[i] === ordenadas[i - 1] + 1) {
      paresSeguidos++;
      atual++;
      maior = Math.max(maior, atual);
    } else {
      atual = 1;
    }
  }
  return [paresSeguidos, maior];
}

export function caracteristicas(dezenas, anterior = null) {
  const [paresSeguidos, maiorSequencia] = sequencias(dezenas);
  const conjuntoAnterior = new Set(anterior || []);
  return {
    pares: dezenas.filter((d) => d % 2 === 0).length,
    soma: dezenas.reduce((a, b) => a + b, 0),
    faixas: FAIXAS_DEZENAS.map(([a, b]) => dezenas.filter((d) => d >= a && d <= b).length),
    pares_seguidos: paresSeguidos,
    maior_sequencia: maiorSequencia,
    repetidas: anterior ? dezenas.filter((d) => conjuntoAnterior.has(d)).length : 0,
  };
}

export function frequencias(sorteios) {
  const contagem = new Array(61).fill(0);
  for (const dezenas of sorteios) for (const d of dezenas) contagem[d]++;
  return contagem.slice(1);
}

export function atrasos(sorteios) {
  const ultimoVisto = new Array(61).fill(-1);
  const maximo = new Array(61).fill(0);
  sorteios.forEach((dezenas, indice) => {
    for (const d of dezenas) {
      maximo[d] = Math.max(maximo[d], indice - ultimoVisto[d] - 1);
      ultimoVisto[d] = indice;
    }
  });
  const total = sorteios.length;
  const atual = [];
  const maior = [];
  for (let d = 1; d <= 60; d++) {
    const a = total - ultimoVisto[d] - 1;
    atual.push(a);
    maior.push(Math.max(maximo[d], a));
  }
  return [atual, maior];
}

function contar(valores, tamanho) {
  const contagem = new Array(tamanho).fill(0);
  for (const v of valores) contagem[Math.min(v, tamanho - 1)]++;
  return contagem;
}

export function resumo(concursos, anteriores) {
  const sorteios = concursos.map((c) => c.dezenas);
  const carac = concursos.map((c, i) => caracteristicas(c.dezenas, anteriores[i]));
  const [atrasoAtual, atrasoMaximo] = atrasos(sorteios);
  const somas = carac.map((c) => c.soma);
  const faixasTotais = FAIXAS_DEZENAS.map((_, i) => carac.reduce((t, c) => t + c.faixas[i], 0));
  return {
    total: concursos.length,
    frequencias: frequencias(sorteios),
    atraso_atual: atrasoAtual,
    atraso_maximo: atrasoMaximo,
    pares: contar(carac.map((c) => c.pares), 7),
    somas,
    faixas: faixasTotais,
    pares_seguidos: contar(carac.map((c) => c.pares_seguidos), 4),
    repetidas: contar(carac.map((c) => c.repetidas), 4),
  };
}

export function histograma(valores, inicio, fim, largura) {
  const rotulos = [];
  const contagem = [];
  for (let a = inicio; a <= fim; a += largura) {
    rotulos.push(`${a}–${a + largura - 1}`);
    contagem.push(valores.filter((v) => v >= a && v < a + largura).length);
  }
  return { rotulos, contagem };
}
