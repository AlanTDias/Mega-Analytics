const numero = new Intl.NumberFormat("pt-BR");
const data = new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC" });

export const formatar = (valor, casas = 0) =>
  new Intl.NumberFormat("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas }).format(valor);

export const inteiro = (valor) => numero.format(Math.round(valor));

export const dataBr = (iso) => data.format(new Date(`${iso}T00:00:00Z`));

export const percentual = (valor, casas = 1) => `${formatar(valor * 100, casas)}%`;

export function elemento(tag, atributos = {}, ...filhos) {
  const el = document.createElement(tag);
  for (const [chave, valor] of Object.entries(atributos)) {
    if (chave === "classe") el.className = valor;
    else el.setAttribute(chave, valor);
  }
  for (const filho of filhos.flat()) {
    if (filho !== null && filho !== undefined) el.append(filho);
  }
  return el;
}

export function bolas(dezenas) {
  return elemento("div", { classe: "bolas" }, dezenas.map((d) => elemento("span", { classe: "bola" }, String(d).padStart(2, "0"))));
}

export function indicador(rotulo, valor, detalhe = null) {
  return elemento(
    "div",
    { classe: "indicador" },
    elemento("div", { classe: "rotulo" }, rotulo),
    elemento("div", { classe: "valor" }, valor),
    detalhe ? elemento("div", { classe: "detalhe" }, detalhe) : null,
  );
}
