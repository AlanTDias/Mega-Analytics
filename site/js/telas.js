import { gerar, prepararSorteadas } from "./nucleo/antipopular.js";
import { tabela } from "./nucleo/probabilidades.js";
import { desenhar, serieBarras, serieLinha } from "./graficos.js";
import { bolas, dataBr, elemento, formatar, indicador, inteiro } from "./util.js";

const pValor = (p) => (p < 0.001 ? "< 0,001" : formatar(p, 3));

export function criarBacktest(dados, alvo) {
  if (!dados) {
    alvo.replaceChildren(elemento("p", { classe: "nota" }, "O backtest ainda não foi gerado."));
    return () => {};
  }
  const p = dados.parametros;
  const alfa = dados.teoria.alfa_corrigido;
  const cabecalho = ["Estratégia", "Acertos por jogo", "p", "Quadras", "Quinas", "Senas", "Quadra+ por 10 mil jogos", "p", "Resultado"];

  const linhas = dados.estrategias.map((e) => {
    const t = e.teste_acaso;
    const media = (faixa) => `${formatar(e[faixa].media, 1)} ± ${formatar(e[faixa].desvio, 1)}`;
    const resultado = e.significativo
      ? elemento("span", { classe: "selo atencao" }, "Desvio (provável acaso)")
      : elemento("span", { classe: "selo" }, "Sem diferença significativa");
    return elemento(
      "tr",
      {},
      elemento("td", { title: e.descricao }, e.nome),
      elemento("td", {}, formatar(t.acertos_por_jogo.observado, 4)),
      elemento("td", {}, pValor(t.acertos_por_jogo.p_valor)),
      elemento("td", {}, media("quadra")),
      elemento("td", {}, media("quina")),
      elemento("td", {}, media("sena")),
      elemento("td", {}, formatar(t.premiados.observado * 10000, 2)),
      elemento("td", {}, pValor(t.premiados.p_valor)),
      elemento("td", {}, resultado),
    );
  });

  const esperado = dados.estrategias[0];
  const linhaEsperada = elemento(
    "tr",
    {},
    elemento("td", {}, elemento("em", {}, "Esperado pelo acaso")),
    elemento("td", {}, formatar(dados.teoria.acertos_por_jogo, 4)),
    elemento("td", {}, "—"),
    ...["quadra", "quina", "sena"].map((f) => elemento("td", {}, formatar(esperado[f].esperado, 1))),
    elemento("td", {}, formatar(dados.teoria.premiados * 10000, 2)),
    elemento("td", {}, "—"),
    elemento("td", {}, ""),
  );

  alvo.replaceChildren(
    elemento(
      "article",
      { classe: "cartao conclusao" },
      elemento("h2", {}, "Conclusão"),
      elemento("p", {}, dados.conclusao),
    ),
    elemento(
      "div",
      { classe: "indicadores" },
      indicador("Concursos testados", inteiro(dados.concursos_testados.total), `do ${dados.concursos_testados.primeiro} ao ${dados.concursos_testados.ultimo}`),
      indicador("Jogos por concurso", inteiro(p.jogos_por_concurso), `em cada uma das ${p.simulacoes} simulações`),
      indicador("Jogos por estratégia", inteiro(dados.estrategias[0].jogos), "somando todas as simulações"),
      indicador("Limiar de significância", formatar(alfa, 3), "0,05 corrigido para 10 comparações"),
    ),
    elemento(
      "article",
      { classe: "cartao" },
      elemento("h2", {}, "Resultado por estratégia"),
      elemento(
        "p",
        { classe: "nota" },
        "Quadras, quinas e senas: média ± desvio entre as simulações, cada uma com todos os concursos testados. ",
        "O p mede a chance de um desvio desse tamanho aparecer só por acaso; abaixo do limiar, o desvio é marcado.",
      ),
      elemento(
        "div",
        { classe: "tabela-rolagem" },
        elemento(
          "table",
          {},
          elemento("thead", {}, elemento("tr", {}, cabecalho.map((c) => elemento("th", {}, c)))),
          elemento("tbody", {}, linhas, linhaEsperada),
        ),
      ),
    ),
    elemento(
      "article",
      { classe: "cartao" },
      elemento("h2", {}, "Quadras ou mais a cada 10 mil jogos"),
      elemento("p", { classe: "nota" }, "Barras: cada estratégia no histórico real. Linha: o esperado pelo acaso."),
      elemento("div", { classe: "grafico" }, elemento("canvas", { id: "g-backtest" })),
    ),
    elemento(
      "article",
      { classe: "cartao" },
      elemento("h2", {}, "Como o teste funciona"),
      elemento(
        "ul",
        {},
        elemento("li", {}, "Walk-forward: para cada concurso, os jogos são gerados usando apenas os resultados anteriores a ele, e depois conferidos com o sorteio real."),
        ...dados.estrategias.map((e) => elemento("li", {}, elemento("strong", {}, `${e.nome}: `), e.descricao)),
        elemento("li", {}, "Cada estratégia é comparada com a chance exata de um sorteio aleatório e com a estratégia aleatória, que serve de linha de base."),
        elemento("li", {}, `Semente ${p.semente}. Gerado em ${dataBr(dados.gerado_em.slice(0, 10))}.`),
      ),
    ),
  );

  const redesenhar = () =>
    desenhar("g-backtest", {
      data: {
        labels: dados.estrategias.map((e) => e.nome),
        datasets: [
          serieBarras("Observado", dados.estrategias.map((e) => e.teste_acaso.premiados.observado * 10000)),
          serieLinha("Esperado pelo acaso", dados.estrategias.map(() => dados.teoria.premiados * 10000)),
        ],
      },
      options: { scales: { y: { beginAtZero: true } } },
    });
  return redesenhar;
}

export function criarGerador(concursos, aoConferir) {
  const jaSorteadas = prepararSorteadas(concursos.map((c) => c.dezenas));
  const chances = new Map(tabela().map((l) => [l.dezenas, l]));
  const form = document.getElementById("form-gerador");
  const dezenas = document.getElementById("dezenas-jogo");
  const quantidade = document.getElementById("qtd-jogos");
  const chance = document.getElementById("chance-gerador");
  const lista = document.getElementById("lista-jogos");
  const copiar = document.getElementById("copiar-jogos");
  let atuais = [];

  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
    const n = Math.min(50, Math.max(1, Number(quantidade.value) || 1));
    quantidade.value = n;
    const k = Number(dezenas.value);
    const l = chances.get(k);
    chance.textContent =
      k === 6
        ? `Cada jogo de 6 dezenas: sena 1 em ${inteiro(l.sena)}, quina 1 em ${inteiro(l.quina)}, quadra 1 em ${inteiro(l.quadra)}.`
        : `Cada jogo de ${k} dezenas equivale a ${inteiro(l.jogos_simples)} jogos simples: sena 1 em ${inteiro(l.sena)}, quina 1 em ${inteiro(l.quina)}, quadra 1 em ${inteiro(l.quadra)}.`;
    atuais = gerar(n, jaSorteadas, k);
    lista.replaceChildren(
      ...atuais.map((jogo) =>
        elemento(
          "li",
          {},
          bolas(jogo.dezenas),
          elemento("ul", {}, jogo.motivos.map((m) => elemento("li", {}, m))),
          botaoConferir(jogo.dezenas, aoConferir),
        ),
      ),
    );
    copiar.hidden = !atuais.length;
  });
  dezenas.addEventListener("change", () => form.requestSubmit());
  form.requestSubmit();

  copiar.addEventListener("click", async () => {
    const texto = atuais.map((j) => j.dezenas.map((d) => String(d).padStart(2, "0")).join(" ")).join("\n");
    try {
      await navigator.clipboard.writeText(texto);
      copiar.textContent = "Copiado!";
    } catch {
      copiar.textContent = "Não foi possível copiar";
    }
    setTimeout(() => (copiar.textContent = "Copiar jogos"), 2000);
  });
}

function botaoConferir(dezenas, aoConferir) {
  const botao = elemento("button", { type: "button", classe: "botao secundario pequeno" }, "Conferir este jogo");
  botao.addEventListener("click", () => aoConferir(dezenas));
  return botao;
}

export function criarCalculadora() {
  const linhas = tabela();
  const controle = document.getElementById("dezenas-apostadas");
  const saida = document.getElementById("dezenas-valor");
  const chances = document.getElementById("chances");
  const corpo = document.querySelector("#tabela-probabilidades tbody");

  corpo.replaceChildren(
    ...linhas.map((l) =>
      elemento(
        "tr",
        { "data-dezenas": l.dezenas },
        elemento("td", {}, String(l.dezenas)),
        elemento("td", {}, inteiro(l.jogos_simples)),
        ...["sena", "quina", "quadra"].map((f) => elemento("td", {}, `1 em ${inteiro(l[f])}`)),
      ),
    ),
  );

  function atualizar() {
    const k = Number(controle.value);
    saida.value = k;
    const l = linhas.find((x) => x.dezenas === k);
    chances.replaceChildren(
      indicador("Sena", `1 em ${inteiro(l.sena)}`),
      indicador("Quina", `1 em ${inteiro(l.quina)}`),
      indicador("Quadra", `1 em ${inteiro(l.quadra)}`),
      indicador("Jogos simples equivalentes", inteiro(l.jogos_simples)),
    );
    for (const tr of corpo.rows) tr.classList.toggle("selecionada", Number(tr.dataset.dezenas) === k);
  }

  controle.addEventListener("input", atualizar);
  atualizar();
}
