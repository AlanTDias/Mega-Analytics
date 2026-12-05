import { aleatorioSeguro, sortearJogo } from "./nucleo/antipopular.js";
import { acertos, apostaValida, conferirHistorico, lerDezenas, MAXIMO, MINIMO, premiacoes, simular } from "./nucleo/conferencia.js";
import { chance } from "./nucleo/probabilidades.js";
import { dataBr, elemento, formatar, indicador, inteiro } from "./util.js";

const dois = (d) => String(d).padStart(2, "0");

function bolasMarcadas(dezenas, destaque) {
  return elemento(
    "div",
    { classe: "bolas" },
    dezenas.map((d) => elemento("span", { classe: destaque.has(d) ? "bola" : "bola apagada" }, dois(d))),
  );
}

function descreverPremios(premios) {
  const partes = [];
  if (premios.sena) partes.push(`${inteiro(premios.sena)} ${premios.sena === 1 ? "sena" : "senas"}`);
  if (premios.quina) partes.push(`${inteiro(premios.quina)} ${premios.quina === 1 ? "quina" : "quinas"}`);
  if (premios.quadra) partes.push(`${inteiro(premios.quadra)} ${premios.quadra === 1 ? "quadra" : "quadras"}`);
  if (!partes.length) return "sem prêmio";
  return partes.length === 1 ? partes[0] : `${partes.slice(0, -1).join(", ")} e ${partes.at(-1)}`;
}

const umEmTexto = (p) => (p > 0 ? `1 em ${inteiro(1 / p)}` : "—");

export function criarConferir(concursos) {
  const porNumero = new Map(concursos.map((c) => [c.numero, c]));
  const ultimo = concursos.at(-1);
  const campo = document.getElementById("dezenas-conferir");
  const status = document.getElementById("status-aposta");
  const volante = document.getElementById("volante");
  const numeroConcurso = document.getElementById("concurso-conferir");
  const alvoConcurso = document.getElementById("resultado-concurso");
  const alvoHistorico = document.getElementById("resultado-historico");
  const alvoSimulacao = document.getElementById("resultado-simulacao");
  let aposta = [];
  let simulacao = null;

  numeroConcurso.max = ultimo.numero;
  numeroConcurso.value = ultimo.numero;

  const botoes = Array.from({ length: 60 }, (_, i) => {
    const botao = elemento("button", { type: "button", "aria-pressed": "false", "aria-label": `Dezena ${i + 1}` }, dois(i + 1));
    botao.addEventListener("click", () => alternar(i + 1));
    volante.append(botao);
    return botao;
  });

  function alternar(dezena) {
    if (aposta.includes(dezena)) definir(aposta.filter((d) => d !== dezena));
    else if (aposta.length < MAXIMO) definir([...aposta, dezena]);
    else status.textContent = `Máximo de ${MAXIMO} dezenas.`;
  }

  function definir(dezenas, atualizarCampo = true) {
    aposta = [...dezenas].sort((a, b) => a - b);
    if (atualizarCampo) campo.value = aposta.map(dois).join(" ");
    botoes.forEach((b, i) => b.setAttribute("aria-pressed", String(aposta.includes(i + 1))));
    simulacao = null;
    atualizar();
  }

  function atualizar() {
    const valida = apostaValida(aposta);
    if (!aposta.length) status.textContent = `Escolha de ${MINIMO} a ${MAXIMO} dezenas.`;
    else if (!valida) status.textContent = `${aposta.length} ${aposta.length === 1 ? "dezena marcada" : "dezenas marcadas"} — escolha de ${MINIMO} a ${MAXIMO}.`;
    else {
      status.textContent = `${aposta.length} dezenas: sena ${umEmTexto(chance(aposta.length, 6))}, quina ${umEmTexto(chance(aposta.length, 5))}, quadra ${umEmTexto(chance(aposta.length, 4))} por concurso.`;
    }
    const aviso = elemento("p", { classe: "nota" }, "Marque um jogo válido para ver o resultado.");
    if (!valida) {
      alvoConcurso.replaceChildren(aviso);
      alvoHistorico.replaceChildren(aviso.cloneNode(true));
      alvoSimulacao.replaceChildren(aviso.cloneNode(true));
      return;
    }
    mostrarConcurso();
    mostrarHistorico();
    mostrarSimulacao();
  }

  function mostrarConcurso() {
    const concurso = porNumero.get(Number(numeroConcurso.value));
    if (!concurso) {
      alvoConcurso.replaceChildren(elemento("p", { classe: "nota" }, `Informe um concurso de 1 a ${ultimo.numero}.`));
      return;
    }
    const certos = new Set(acertos(aposta, concurso.dezenas));
    const premios = premiacoes(aposta.length, certos.size);
    alvoConcurso.replaceChildren(
      elemento("p", { classe: "nota" }, `Concurso ${concurso.numero}, ${dataBr(concurso.data)} — dezenas sorteadas:`),
      bolasMarcadas(concurso.dezenas, certos),
      elemento("p", { classe: "nota" }, "Seu jogo:"),
      bolasMarcadas(aposta, certos),
      elemento("p", { classe: "faixa-acertos" }, `${certos.size} ${certos.size === 1 ? "acerto" : "acertos"} — ${descreverPremios(premios)}`),
    );
  }

  function mostrarHistorico() {
    const resultado = conferirHistorico(aposta, concursos);
    const k = aposta.length;
    const esperado = (h) => concursos.length * chance(k, h);
    const linhas = resultado.premiados.slice(0, 50).map((p) =>
      elemento(
        "tr",
        {},
        elemento("td", {}, String(p.numero)),
        elemento("td", {}, dataBr(p.data)),
        elemento("td", {}, p.dezenas.map(dois).join(" ")),
        elemento("td", {}, String(p.acertos)),
        elemento("td", {}, descreverPremios(p.premios)),
      ),
    );
    const conteudo = [
      elemento(
        "div",
        { classe: "indicadores" },
        ...[6, 5, 4].map((h) =>
          indicador(
            `Concursos com ${h} acertos`,
            inteiro(resultado.porAcertos[h]),
            `esperado pelo acaso: ${formatar(esperado(h), esperado(h) < 10 ? 2 : 0)}`,
          ),
        ),
        indicador("Concursos conferidos", inteiro(concursos.length), `do 1 ao ${ultimo.numero}`),
      ),
      resultado.premiados.length
        ? elemento(
            "div",
            { classe: "tabela-rolagem" },
            elemento(
              "table",
              {},
              elemento("thead", {}, elemento("tr", {}, ["Concurso", "Data", "Sorteadas", "Acertos", "Prêmios"].map((c) => elemento("th", {}, c)))),
              elemento("tbody", {}, linhas),
            ),
          )
        : elemento("p", { classe: "nota" }, "Este jogo nunca teria feito quadra ou mais em nenhum concurso."),
      resultado.premiados.length > 50
        ? elemento("p", { classe: "nota" }, `Mostrando os 50 melhores de ${inteiro(resultado.premiados.length)} concursos premiados.`)
        : null,
      elemento("p", { classe: "nota" }, "Acertar no passado não muda a chance deste jogo nos próximos sorteios."),
    ];
    alvoHistorico.replaceChildren(...conteudo.filter(Boolean));
  }

  function mostrarSimulacao(ultimoSorteio = null) {
    if (!simulacao) {
      alvoSimulacao.replaceChildren(elemento("p", { classe: "nota" }, "Nenhum sorteio simulado ainda."));
      return;
    }
    const k = aposta.length;
    const n = simulacao.total;
    const melhor = simulacao.porAcertos.findLastIndex((v) => v > 0);
    const filhos = [];
    if (ultimoSorteio) {
      const certos = new Set(acertos(aposta, ultimoSorteio));
      filhos.push(
        elemento("p", { classe: "nota" }, "Último sorteio simulado:"),
        bolasMarcadas(ultimoSorteio, certos),
        elemento("p", { classe: "faixa-acertos" }, `${certos.size} ${certos.size === 1 ? "acerto" : "acertos"} — ${descreverPremios(premiacoes(k, certos.size))}`),
      );
    }
    filhos.push(
      elemento(
        "div",
        { classe: "indicadores" },
        indicador("Sorteios simulados", inteiro(n), `melhor resultado: ${melhor} ${melhor === 1 ? "acerto" : "acertos"}`),
        ...[["Senas", "sena", 6], ["Quinas", "quina", 5], ["Quadras", "quadra", 4]].map(([rotulo, faixa, h]) =>
          indicador(rotulo, inteiro(simulacao.totais[faixa]), `concursos com ${h} acertos: ${inteiro(simulacao.porAcertos[h])} (esperado ${formatar(n * chance(k, h), 2)})`),
        ),
      ),
    );
    alvoSimulacao.replaceChildren(...filhos);
  }

  campo.addEventListener("input", () => definir(lerDezenas(campo.value).slice(0, MAXIMO), false));
  campo.addEventListener("change", () => definir(lerDezenas(campo.value).slice(0, MAXIMO)));
  document.getElementById("limpar-aposta").addEventListener("click", () => definir([]));
  document.getElementById("aposta-aleatoria").addEventListener("click", () => {
    const k = apostaValida(aposta) ? aposta.length : MINIMO;
    definir(sortearJogo(aleatorioSeguro, k));
  });
  numeroConcurso.addEventListener("input", () => apostaValida(aposta) && mostrarConcurso());
  document.getElementById("ultimo-concurso").addEventListener("click", () => {
    numeroConcurso.value = ultimo.numero;
    if (apostaValida(aposta)) mostrarConcurso();
  });
  for (const botao of document.querySelectorAll("[data-simular]")) {
    botao.addEventListener("click", () => {
      if (!apostaValida(aposta)) return;
      const quantidade = Number(botao.dataset.simular);
      const lote = simular(aposta, quantidade, aleatorioSeguro);
      simulacao ??= { total: 0, porAcertos: new Array(7).fill(0), totais: { sena: 0, quina: 0, quadra: 0 } };
      simulacao.total += quantidade;
      lote.porAcertos.forEach((v, i) => (simulacao.porAcertos[i] += v));
      for (const f of Object.keys(simulacao.totais)) simulacao.totais[f] += lote.totais[f];
      mostrarSimulacao(quantidade === 1 ? lote.ultimo : null);
    });
  }
  document.getElementById("zerar-simulacao").addEventListener("click", () => {
    simulacao = null;
    mostrarSimulacao();
  });

  atualizar();
  return { definir };
}
