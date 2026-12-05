import { aoMudarTema } from "./graficos.js";
import { criarConferir } from "./conferir.js";
import { criarPainel } from "./painel.js";
import { criarBacktest, criarCalculadora, criarGerador } from "./telas.js";
import { dataBr, inteiro } from "./util.js";

const aviso = document.querySelector(".aviso");
new ResizeObserver(() => {
  document.body.style.setProperty("--altura-aviso", `${aviso.offsetHeight}px`);
}).observe(aviso);

const ABAS = ["estatisticas", "backtest", "gerador", "conferir", "probabilidades"];
const desenhos = {};

function mostrarAba() {
  const atual = ABAS.includes(location.hash.slice(1)) ? location.hash.slice(1) : ABAS[0];
  for (const aba of ABAS) {
    document.getElementById(`aba-${aba}`).hidden = aba !== atual;
    document.querySelector(`[data-aba="${aba}"]`).setAttribute("aria-selected", String(aba === atual));
  }
  desenhos[atual]?.();
}

async function carregar(caminho) {
  const resposta = await fetch(caminho, { cache: "no-cache" });
  if (!resposta.ok) throw new Error(`${caminho}: ${resposta.status}`);
  return resposta.json();
}

async function iniciar() {
  criarCalculadora();
  window.addEventListener("hashchange", mostrarAba);
  mostrarAba();

  const situacao = document.getElementById("situacao");
  let historico;
  try {
    historico = await carregar("dados/historico.json");
  } catch {
    situacao.textContent = "Não foi possível carregar o histórico de resultados.";
    return;
  }
  const concursos = historico.concursos;
  const ultimo = concursos.at(-1);
  situacao.textContent = `${inteiro(concursos.length)} concursos, do 1º ao ${ultimo.numero} (${dataBr(ultimo.data)})`;

  desenhos.estatisticas = criarPainel(concursos);
  const conferir = criarConferir(concursos);
  criarGerador(concursos, (dezenas) => {
    conferir.definir(dezenas);
    location.hash = "#conferir";
    window.scrollTo(0, 0);
  });

  const backtest = await carregar("dados/backtest.json").catch(() => null);
  desenhos.backtest = criarBacktest(backtest, document.getElementById("backtest-conteudo"));

  aoMudarTema(() => desenhos[location.hash.slice(1) || "estatisticas"]?.());
  mostrarAba();
}

iniciar();
