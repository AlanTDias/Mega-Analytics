from math import comb

TOTAL_DEZENAS = 60
SORTEADAS = 6
TOTAL_COMBINACOES = comb(TOTAL_DEZENAS, SORTEADAS)
FAIXAS_ACERTOS = {"sena": 6, "quina": 5, "quadra": 4}


def casos_favoraveis(apostadas: int, acertos: int) -> int:
    return comb(apostadas, acertos) * comb(TOTAL_DEZENAS - apostadas, SORTEADAS - acertos)


def chance(apostadas: int, acertos: int) -> float:
    return casos_favoraveis(apostadas, acertos) / TOTAL_COMBINACOES


def um_em(apostadas: int, acertos: int) -> float:
    return TOTAL_COMBINACOES / casos_favoraveis(apostadas, acertos)


def tabela(minimo: int = 6, maximo: int = 20) -> list[dict]:
    linhas = []
    for apostadas in range(minimo, maximo + 1):
        linha = {"dezenas": apostadas, "jogos_simples": comb(apostadas, SORTEADAS)}
        for faixa, acertos in FAIXAS_ACERTOS.items():
            linha[faixa] = round(um_em(apostadas, acertos))
        linhas.append(linha)
    return linhas


def distribuicao_acertos(apostadas: int = 6) -> list[float]:
    return [chance(apostadas, k) for k in range(SORTEADAS + 1)]
