import { comb } from "./probabilidades.js";
import { sortearJogo } from "./antipopular.js";

export const MINIMO = 6;
export const MAXIMO = 20;

export function lerDezenas(texto) {
  const numeros = (texto.match(/\d+/g) || []).map(Number).filter((n) => n >= 1 && n <= 60);
  return [...new Set(numeros)].sort((a, b) => a - b);
}

export function apostaValida(dezenas) {
  return dezenas.length >= MINIMO && dezenas.length <= MAXIMO;
}

export function acertos(aposta, sorteio) {
  const sorteadas = new Set(sorteio);
  return aposta.filter((d) => sorteadas.has(d));
}

export function premiacoes(apostadas, acertadas) {
  const erradas = apostadas - acertadas;
  return {
    sena: comb(acertadas, 6),
    quina: comb(acertadas, 5) * comb(erradas, 1),
    quadra: comb(acertadas, 4) * comb(erradas, 2),
  };
}

function somar(total, premios) {
  for (const faixa of Object.keys(total)) total[faixa] += premios[faixa];
  return total;
}

export function conferirHistorico(aposta, concursos) {
  const porAcertos = new Array(7).fill(0);
  const totais = { sena: 0, quina: 0, quadra: 0 };
  const premiados = [];
  for (const c of concursos) {
    const h = acertos(aposta, c.dezenas).length;
    porAcertos[h]++;
    if (h >= 4) {
      const premios = premiacoes(aposta.length, h);
      somar(totais, premios);
      premiados.push({ numero: c.numero, data: c.data, dezenas: c.dezenas, acertos: h, premios });
    }
  }
  premiados.sort((a, b) => b.acertos - a.acertos || b.numero - a.numero);
  return { porAcertos, totais, premiados };
}

export function simular(aposta, quantidade, aleatorio) {
  const porAcertos = new Array(7).fill(0);
  const totais = { sena: 0, quina: 0, quadra: 0 };
  let ultimo = null;
  for (let i = 0; i < quantidade; i++) {
    ultimo = sortearJogo(aleatorio);
    const h = acertos(aposta, ultimo).length;
    porAcertos[h]++;
    if (h >= 4) somar(totais, premiacoes(aposta.length, h));
  }
  return { porAcertos, totais, ultimo };
}
