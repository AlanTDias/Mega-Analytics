export const TOTAL_DEZENAS = 60;
export const SORTEADAS = 6;
export const FAIXAS_ACERTOS = { sena: 6, quina: 5, quadra: 4 };

export function comb(n, k) {
  if (k < 0 || k > n) return 0;
  let resultado = 1;
  for (let i = 1; i <= k; i++) resultado = (resultado * (n - k + i)) / i;
  return Math.round(resultado);
}

export const TOTAL_COMBINACOES = comb(TOTAL_DEZENAS, SORTEADAS);

export function casosFavoraveis(apostadas, acertos) {
  return comb(apostadas, acertos) * comb(TOTAL_DEZENAS - apostadas, SORTEADAS - acertos);
}

export function chance(apostadas, acertos) {
  return casosFavoraveis(apostadas, acertos) / TOTAL_COMBINACOES;
}

export function umEm(apostadas, acertos) {
  return TOTAL_COMBINACOES / casosFavoraveis(apostadas, acertos);
}

export function tabela(minimo = 6, maximo = 20) {
  const linhas = [];
  for (let apostadas = minimo; apostadas <= maximo; apostadas++) {
    const linha = { dezenas: apostadas, jogos_simples: comb(apostadas, SORTEADAS) };
    for (const [faixa, acertos] of Object.entries(FAIXAS_ACERTOS)) {
      linha[faixa] = Math.round(umEm(apostadas, acertos));
    }
    linhas.push(linha);
  }
  return linhas;
}

export function distribuicaoHipergeometrica(sucessos, extraidas = SORTEADAS, total = TOTAL_DEZENAS) {
  const base = comb(total, extraidas);
  return Array.from({ length: extraidas + 1 }, (_, k) => (comb(sucessos, k) * comb(total - sucessos, extraidas - k)) / base);
}
