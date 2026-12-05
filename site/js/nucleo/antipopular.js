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

export function chave(dezenas) {
  return [...dezenas].sort((a, b) => a - b).join("-");
}

const CHAVES_FAMOSAS = new Set(FAMOSOS.map(chave));

const linha = (d) => Math.floor((d - 1) / 10);
const coluna = (d) => (d - 1) % 10;

function maiorGrupo(chaves) {
  const contagem = new Map();
  for (const c of chaves) contagem.set(c, (contagem.get(c) || 0) + 1);
  return Math.max(...contagem.values());
}

export function avaliar(dezenas, jaSorteadas = new Set()) {
  const ordenadas = [...dezenas].sort((a, b) => a - b);
  const penalidades = [];

  const ate31 = ordenadas.filter((d) => d <= 31).length;
  if (ate31 >= 5) penalidades.push([3, `${ate31} dezenas até 31 (parecem datas)`]);
  else if (ate31 === 4) penalidades.push([1, "4 dezenas até 31 (parecem datas)"]);

  const [paresSeguidos, maiorSequencia] = sequencias(ordenadas);
  if (maiorSequencia >= 3) penalidades.push([2, `sequência de ${maiorSequencia} números seguidos`]);
  else if (paresSeguidos >= 2) penalidades.push([1, `${paresSeguidos} pares de números seguidos`]);

  const maxLinha = maiorGrupo(ordenadas.map(linha));
  const maxColuna = maiorGrupo(ordenadas.map(coluna));
  const maxDiagonal = Math.max(
    maiorGrupo(ordenadas.map((d) => linha(d) - coluna(d))),
    maiorGrupo(ordenadas.map((d) => linha(d) + coluna(d))),
  );
  if (maxLinha >= 4) penalidades.push([2, `${maxLinha} dezenas na mesma linha do volante`]);
  if (maxColuna >= 3) penalidades.push([2, `${maxColuna} dezenas na mesma coluna do volante`]);
  if (maxDiagonal >= 3) penalidades.push([2, `${maxDiagonal} dezenas na mesma diagonal do volante`]);

  const diferencas = new Set(ordenadas.slice(1).map((d, i) => d - ordenadas[i]));
  if (diferencas.size === 1) penalidades.push([4, "progressão aritmética"]);
  const divisores = [3, 4, 5, 6, 7, 8, 9, 10].filter((k) => ordenadas.every((d) => d % k === 0));
  if (divisores.length) penalidades.push([2, `todas múltiplas de ${divisores[divisores.length - 1]}`]);

  const pares = ordenadas.filter((d) => d % 2 === 0).length;
  if (pares === 0 || pares === 6) penalidades.push([1, pares === 6 ? "todas pares" : "todas ímpares"]);

  const k = chave(ordenadas);
  if (CHAVES_FAMOSAS.has(k)) penalidades.push([10, "jogo famoso"]);
  if (jaSorteadas.has(k)) penalidades.push([10, "combinação já sorteada"]);

  const motivos = [
    `${6 - ate31} dezenas acima de 31, fora das datas de calendário`,
    paresSeguidos === 0 ? "sem números seguidos" : "só 1 par de números seguidos",
    `no máximo ${maxLinha} por linha, ${maxColuna} por coluna e ${maxDiagonal} por diagonal do volante`,
    `${pares} ${pares === 1 ? "par" : "pares"} e ${6 - pares} ${pares === 5 ? "ímpar" : "ímpares"}`,
    "nunca sorteada e fora da lista de jogos famosos",
  ];
  return {
    dezenas: ordenadas,
    pontos: penalidades.reduce((t, [p]) => t + p, 0),
    penalidades: penalidades.map(([, m]) => m),
    motivos,
  };
}

export function sortearJogo(aleatorio) {
  const pote = Array.from({ length: 60 }, (_, i) => i + 1);
  for (let i = 0; i < 6; i++) {
    const j = i + Math.floor(aleatorio() * (60 - i));
    [pote[i], pote[j]] = [pote[j], pote[i]];
  }
  return pote.slice(0, 6).sort((a, b) => a - b);
}

export function aleatorioSeguro() {
  const buffer = new Uint32Array(1);
  crypto.getRandomValues(buffer);
  return buffer[0] / 2 ** 32;
}

export function gerar(quantidade, jaSorteadas = new Set(), aleatorio = aleatorioSeguro, limiteTentativas = 200000) {
  const jogos = [];
  const vistos = new Set();
  for (let t = 0; t < limiteTentativas && jogos.length < quantidade; t++) {
    const jogo = sortearJogo(aleatorio);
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
