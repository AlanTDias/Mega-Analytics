from collections.abc import Sequence

DEZENAS = range(1, 61)
FAIXAS_DEZENAS = [(i * 10 + 1, i * 10 + 10) for i in range(6)]


def sequencias(dezenas: Sequence[int]) -> tuple[int, int]:
    ordenadas = sorted(dezenas)
    pares_seguidos = 0
    maior = atual = 1
    for a, b in zip(ordenadas, ordenadas[1:]):
        if b == a + 1:
            pares_seguidos += 1
            atual += 1
            maior = max(maior, atual)
        else:
            atual = 1
    return pares_seguidos, maior


def caracteristicas(dezenas: Sequence[int], anterior: Sequence[int] | None = None) -> dict:
    pares_seguidos, maior_sequencia = sequencias(dezenas)
    return {
        "pares": sum(1 for d in dezenas if d % 2 == 0),
        "soma": sum(dezenas),
        "faixas": [sum(1 for d in dezenas if a <= d <= b) for a, b in FAIXAS_DEZENAS],
        "pares_seguidos": pares_seguidos,
        "maior_sequencia": maior_sequencia,
        "repetidas": len(set(dezenas) & set(anterior)) if anterior else 0,
    }


def frequencias(sorteios: Sequence[Sequence[int]]) -> list[int]:
    contagem = [0] * 61
    for dezenas in sorteios:
        for d in dezenas:
            contagem[d] += 1
    return contagem[1:]


def atrasos(sorteios: Sequence[Sequence[int]]) -> tuple[list[int], list[int]]:
    ultimo_visto = [-1] * 61
    maximo = [0] * 61
    for indice, dezenas in enumerate(sorteios):
        for d in dezenas:
            maximo[d] = max(maximo[d], indice - ultimo_visto[d] - 1)
            ultimo_visto[d] = indice
    total = len(sorteios)
    atual = [total - ultimo_visto[d] - 1 for d in DEZENAS]
    maximo = [max(maximo[d], atual[d - 1]) for d in DEZENAS]
    return atual, maximo
