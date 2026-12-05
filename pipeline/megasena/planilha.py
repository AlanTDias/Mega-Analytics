import re
import unicodedata
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

from .historico import FAIXAS, Concurso


def normalizar(texto) -> str:
    sem_acento = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", " ", sem_acento.lower()).strip()


def valor_monetario(valor) -> float:
    if valor is None or valor == "":
        return 0.0
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = re.sub(r"[^\d,.-]", "", str(valor))
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    return float(texto) if texto else 0.0


def valor_inteiro(valor) -> int:
    return int(valor_monetario(valor))


def valor_data(valor) -> str:
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    return datetime.strptime(str(valor).strip(), "%d/%m/%Y").date().isoformat()


def localizar_colunas(cabecalho: list) -> dict:
    nomes = [normalizar(c) for c in cabecalho]

    def achar(*partes, obrigatorio=True):
        for i, nome in enumerate(nomes):
            if all(p in nome for p in partes):
                return i
        if obrigatorio:
            raise ValueError(f"coluna não encontrada: {' '.join(partes)}")
        return None

    colunas = {
        "numero": achar("concurso"),
        "data": achar("data"),
        "dezenas": [achar(f"bola{i}") if f"bola{i}" in nomes else achar("bola", str(i)) for i in range(1, 7)],
    }
    for acertos, faixa in zip((6, 5, 4), FAIXAS):
        colunas[f"ganhadores_{faixa}"] = achar("ganhadores", str(acertos), obrigatorio=False)
        colunas[f"premio_{faixa}"] = achar("rateio", str(acertos), obrigatorio=False)
    colunas["arrecadado"] = achar("arrecadacao", obrigatorio=False)
    colunas["acumulado"] = achar("acumulado", "6", obrigatorio=False)
    return colunas


def ler_planilha(caminho: Path) -> list[Concurso]:
    pasta = load_workbook(caminho, read_only=True, data_only=True)
    linhas = pasta.active.iter_rows(values_only=True)
    cabecalho = None
    for linha in linhas:
        if any(normalizar(c) == "concurso" for c in linha):
            cabecalho = list(linha)
            break
    if cabecalho is None:
        raise ValueError("cabeçalho com a coluna 'Concurso' não encontrado")
    colunas = localizar_colunas(cabecalho)

    def celula(linha, chave):
        indice = colunas.get(chave)
        return linha[indice] if indice is not None and indice < len(linha) else None

    concursos = []
    for linha in linhas:
        if not linha or celula(linha, "numero") in (None, ""):
            continue
        acumulado = celula(linha, "acumulado")
        concursos.append(Concurso(
            numero=valor_inteiro(celula(linha, "numero")),
            data=valor_data(celula(linha, "data")),
            dezenas=[valor_inteiro(linha[i]) for i in colunas["dezenas"]],
            ganhadores={f: valor_inteiro(celula(linha, f"ganhadores_{f}")) for f in FAIXAS},
            premios={f: valor_monetario(celula(linha, f"premio_{f}")) for f in FAIXAS},
            acumulado=valor_monetario(acumulado) > 0 if acumulado is not None else False,
            arrecadado=valor_monetario(celula(linha, "arrecadado")),
        ))
    pasta.close()
    return concursos
