import { sequencias } from "./estatisticas.js";

export const FAMOSOS = [
  [1, 2, 3, 4, 5, 6],
  [55, 56, 57, 58, 59, 60],
  [4, 8, 15, 16, 23, 42],
  [5, 10, 15, 20, 25, 30],
  [10, 20, 30, 40, 50, 60],
  [6, 12, 18, 24, 30, 36],
  [7, 14, 21, 28, 35, 42],
];

export const LIMITES = {
  6: [3, 1, 3, 4, 3, 3],
  7: [3, 2, 4, 5, 4, 4],
  8: [4, 2, 4, 5, 4, 4],
  9: [4, 3, 4, 5, 4, 4],
  10: [5, 3, 4, 6, 4, 4],
  11: [5, 4, 5, 6, 4, 4],
  12: [6, 4, 5, 6, 5, 5],
  13: [6, 5, 5, 6, 5, 5],
  14: [7, 5, 5, 7, 5, 5],
  15: [7, 6, 5, 7, 5, 5],
  16: [8, 7, 6, 7, 5, 5],
  17: [8, 7, 6, 7, 5, 5],
  18: [9, 8, 6, 7, 5, 5],
  19: [9, 8, 6, 8, 5, 5],
  20: [10, 9, 6, 8, 6, 6],
};
const CAMPOS_LIMITE = ["ate31", "pares_seguidos", "sequencia", "linha", "coluna", "diagonal"];

export function limites(quantidade) {
  if (!LIMITES[quantidade]) throw new Error(`jogos devem ter de 6 a 20 dezenas, recebido ${quantidade}`);
  return Object.fromEntries(CAMPOS_LIMITE.map((c, i) => [c, LIMITES[quantidade][i]]));
}

export function chave(dezenas) {
  return [...dezenas].sort((a, b) => a - b).join("-");
}

function mascara(dezenas) {
  let baixa = 0;
  let alta = 0;
  for (const d of dezenas) {
    if (d <= 30) baixa |= 1 << d;
    else alta |= 1 << (d - 30);
  }
  return [baixa >>> 0, alta >>> 0];
}

export function prepararSorteadas(sorteios) {
  return { chaves: new Set(sorteios.map(chave)), mascaras: sorteios.map(mascara) };
}

const FAMOSOS_PREPARADOS = prepararSorteadas(FAMOSOS);
const NENHUMA = prepararSorteadas([]);

function contemAlguma(dezenas, conjunto) {
  if (dezenas.length === 6) return conjunto.chaves.has(chave(dezenas));
  const [b, a] = mascara(dezenas);
  return conjunto.mascaras.some(([mb, ma]) => ((mb & b) >>> 0) === mb && ((ma & a) >>> 0) === ma);
}

const plural = (n, singular, plural_) => `${n} ${n === 1 ? singular : plural_}`;
const linha = (d) => Math.floor((d - 1) / 10);
const coluna = (d) => (d - 1) % 10;

function maiorGrupo(chaves) {
  const contagem = new Map();
  for (const c of chaves) contagem.set(c, (contagem.get(c) || 0) + 1);
  return Math.max(...contagem.values());
}

export function avaliar(dezenas, jaSorteadas = NENHUMA) {
  const ordenadas = [...dezenas].sort((a, b) => a - b);
  const k = ordenadas.length;
  const limite = limites(k);
  const penalidades = [];

  const ate31 = ordenadas.filter((d) => d <= 31).length;
  const excesso = ate31 - limite.ate31;
  if (excesso > 0) penalidades.push([excesso >= 2 ? 3 : 1, `${ate31} dezenas até 31 (parecem datas)`]);

  const [paresSeguidos, maiorSequencia] = sequencias(ordenadas);
  if (maiorSequencia >= limite.sequencia) penalidades.push([2, `sequência de ${maiorSequencia} números seguidos`]);
  else if (paresSeguidos > limite.pares_seguidos) penalidades.push([1, `${paresSeguidos} pares de números seguidos`]);

  const maxLinha = maiorGrupo(ordenadas.map(linha));
  const maxColuna = maiorGrupo(ordenadas.map(coluna));
  const maxDiagonal = Math.max(
    maiorGrupo(ordenadas.map((d) => linha(d) - coluna(d))),
    maiorGrupo(ordenadas.map((d) => linha(d) + coluna(d))),
  );
  if (maxLinha >= limite.linha) penalidades.push([2, `${maxLinha} dezenas na mesma linha do volante`]);
  if (maxColuna >= limite.coluna) penalidades.push([2, `${maxColuna} dezenas na mesma coluna do volante`]);
  if (maxDiagonal >= limite.diagonal) penalidades.push([2, `${maxDiagonal} dezenas na mesma diagonal do volante`]);

  const diferencas = new Set(ordenadas.slice(1).map((d, i) => d - ordenadas[i]));
  if (diferencas.size === 1) penalidades.push([4, "progressão aritmética"]);
  const divisores = [3, 4, 5, 6, 7, 8, 9, 10].filter((n) => ordenadas.every((d) => d % n === 0));
  if (divisores.length) penalidades.push([2, `todas múltiplas de ${divisores[divisores.length - 1]}`]);

  const pares = ordenadas.filter((d) => d % 2 === 0).length;
  if (pares === 0 || pares === k) penalidades.push([1, pares === k ? "todas pares" : "todas ímpares"]);

  const simples = k === 6;
  if (contemAlguma(ordenadas, FAMOSOS_PREPARADOS)) penalidades.push([10, simples ? "jogo famoso" : "contém um jogo famoso"]);
  if (contemAlguma(ordenadas, jaSorteadas)) {
    penalidades.push([10, simples ? "combinação já sorteada" : "contém uma combinação já sorteada"]);
  }

  const motivos = [
    `${k - ate31} dezenas acima de 31, fora das datas de calendário`,
    paresSeguidos === 0 ? "sem números seguidos" : `só ${plural(paresSeguidos, "par", "pares")} de números seguidos`,
    `no máximo ${maxLinha} por linha, ${maxColuna} por coluna e ${maxDiagonal} por diagonal do volante`,
    `${plural(pares, "par", "pares")} e ${plural(k - pares, "ímpar", "ímpares")}`,
    simples ? "nunca sorteada e fora da lista de jogos famosos" : "não contém nenhuma combinação já sorteada nem jogo famoso",
  ];
  return {
    dezenas: ordenadas,
    pontos: penalidades.reduce((t, [p]) => t + p, 0),
    penalidades: penalidades.map(([, m]) => m),
    motivos,
  };
}

export function sortearJogo(aleatorio, dezenas = 6) {
  const pote = Array.from({ length: 60 }, (_, i) => i + 1);
  for (let i = 0; i < dezenas; i++) {
    const j = i + Math.floor(aleatorio() * (60 - i));
    [pote[i], pote[j]] = [pote[j], pote[i]];
  }
  return pote.slice(0, dezenas).sort((a, b) => a - b);
}

export function aleatorioSeguro() {
  const buffer = new Uint32Array(1);
  crypto.getRandomValues(buffer);
  return buffer[0] / 2 ** 32;
}

export function gerar(quantidade, jaSorteadas = NENHUMA, dezenas = 6, aleatorio = aleatorioSeguro, limiteTentativas = 200000) {
  limites(dezenas);
  const jogos = [];
  const vistos = new Set();
  for (let t = 0; t < limiteTentativas && jogos.length < quantidade; t++) {
    const jogo = sortearJogo(aleatorio, dezenas);
    const k = chave(jogo);
    if (vistos.has(k)) continue;
    const avaliacao = avaliar(jogo, jaSorteadas);
    if (avaliacao.pontos === 0) {
      vistos.add(k);
      jogos.push(avaliacao);
    }
  }
  return jogos;
}
