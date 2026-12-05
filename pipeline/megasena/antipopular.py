from collections import Counter
from collections.abc import Collection, Sequence

from .estatisticas import sequencias

FAMOSOS = [
    (1, 2, 3, 4, 5, 6),
    (55, 56, 57, 58, 59, 60),
    (4, 8, 15, 16, 23, 42),
    (5, 10, 15, 20, 25, 30),
    (10, 20, 30, 40, 50, 60),
    (6, 12, 18, 24, 30, 36),
    (7, 14, 21, 28, 35, 42),
]


def mascara(dezenas: Sequence[int]) -> int:
    resultado = 0
    for d in dezenas:
        resultado |= 1 << d
    return resultado


MASCARAS_FAMOSAS = frozenset(mascara(j) for j in FAMOSOS)


def linha(d: int) -> int:
    return (d - 1) // 10


def coluna(d: int) -> int:
    return (d - 1) % 10


def maior_grupo(chaves) -> int:
    return max(Counter(chaves).values())


LIMITES = {
    6: (3, 1, 3, 4, 3, 3),
    7: (3, 2, 4, 5, 4, 4),
    8: (4, 2, 4, 5, 4, 4),
    9: (4, 3, 4, 5, 4, 4),
    10: (5, 3, 4, 6, 4, 4),
    11: (5, 4, 5, 6, 4, 4),
    12: (6, 4, 5, 6, 5, 5),
    13: (6, 5, 5, 6, 5, 5),
    14: (7, 5, 5, 7, 5, 5),
    15: (7, 6, 5, 7, 5, 5),
    16: (8, 7, 6, 7, 5, 5),
    17: (8, 7, 6, 7, 5, 5),
    18: (9, 8, 6, 7, 5, 5),
    19: (9, 8, 6, 8, 5, 5),
    20: (10, 9, 6, 8, 6, 6),
}
CAMPOS_LIMITE = ("ate31", "pares_seguidos", "sequencia", "linha", "coluna", "diagonal")


def limites(quantidade: int) -> dict:
    if quantidade not in LIMITES:
        raise ValueError(f"jogos devem ter de 6 a 20 dezenas, recebido {quantidade}")
    return dict(zip(CAMPOS_LIMITE, LIMITES[quantidade]))


def contem_alguma(chave: int, mascaras: Collection[int], quantidade: int) -> bool:
    if quantidade == 6:
        return chave in mascaras
    return any(m & chave == m for m in mascaras)


def plural(n: int, singular: str, plural_: str) -> str:
    return f"{n} {singular if n == 1 else plural_}"


def avaliar(dezenas: Sequence[int], ja_sorteadas: Collection[int] = frozenset()) -> dict:
    ordenadas = sorted(dezenas)
    k = len(ordenadas)
    limite = limites(k)
    penalidades = []

    ate31 = sum(1 for d in ordenadas if d <= 31)
    excesso = ate31 - limite["ate31"]
    if excesso > 0:
        penalidades.append((3 if excesso >= 2 else 1, f"{ate31} dezenas até 31 (parecem datas)"))

    pares_seguidos, maior_sequencia = sequencias(ordenadas)
    if maior_sequencia >= limite["sequencia"]:
        penalidades.append((2, f"sequência de {maior_sequencia} números seguidos"))
    elif pares_seguidos > limite["pares_seguidos"]:
        penalidades.append((1, f"{pares_seguidos} pares de números seguidos"))

    max_linha = maior_grupo(linha(d) for d in ordenadas)
    max_coluna = maior_grupo(coluna(d) for d in ordenadas)
    max_diagonal = max(
        maior_grupo(linha(d) - coluna(d) for d in ordenadas),
        maior_grupo(linha(d) + coluna(d) for d in ordenadas),
    )
    if max_linha >= limite["linha"]:
        penalidades.append((2, f"{max_linha} dezenas na mesma linha do volante"))
    if max_coluna >= limite["coluna"]:
        penalidades.append((2, f"{max_coluna} dezenas na mesma coluna do volante"))
    if max_diagonal >= limite["diagonal"]:
        penalidades.append((2, f"{max_diagonal} dezenas na mesma diagonal do volante"))

    diferencas = {b - a for a, b in zip(ordenadas, ordenadas[1:])}
    if len(diferencas) == 1:
        penalidades.append((4, "progressão aritmética"))
    divisores = [n for n in range(3, 11) if all(d % n == 0 for d in ordenadas)]
    if divisores:
        penalidades.append((2, f"todas múltiplas de {divisores[-1]}"))

    pares = sum(1 for d in ordenadas if d % 2 == 0)
    if pares in (0, k):
        penalidades.append((1, "todas pares" if pares == k else "todas ímpares"))

    chave = mascara(ordenadas)
    simples = k == 6
    if contem_alguma(chave, MASCARAS_FAMOSAS, k):
        penalidades.append((10, "jogo famoso" if simples else "contém um jogo famoso"))
    if contem_alguma(chave, ja_sorteadas, k):
        penalidades.append((10, "combinação já sorteada" if simples else "contém uma combinação já sorteada"))

    if pares_seguidos == 0:
        seguidos = "sem números seguidos"
    else:
        seguidos = f"só {plural(pares_seguidos, 'par', 'pares')} de números seguidos"
    motivos = [
        f"{k - ate31} dezenas acima de 31, fora das datas de calendário",
        seguidos,
        f"no máximo {max_linha} por linha, {max_coluna} por coluna e {max_diagonal} por diagonal do volante",
        f"{plural(pares, 'par', 'pares')} e {plural(k - pares, 'ímpar', 'ímpares')}",
        "nunca sorteada e fora da lista de jogos famosos" if simples
        else "não contém nenhuma combinação já sorteada nem jogo famoso",
    ]
    return {
        "dezenas": ordenadas,
        "pontos": sum(p for p, _ in penalidades),
        "penalidades": [m for _, m in penalidades],
        "motivos": motivos,
    }


def pouco_popular(dezenas: Sequence[int], ja_sorteadas: Collection[int] = frozenset()) -> bool:
    return avaliar(dezenas, ja_sorteadas)["pontos"] == 0
