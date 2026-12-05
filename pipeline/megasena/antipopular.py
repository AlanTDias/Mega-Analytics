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


def avaliar(dezenas: Sequence[int], ja_sorteadas: Collection[int] = frozenset()) -> dict:
    ordenadas = sorted(dezenas)
    penalidades = []

    ate31 = sum(1 for d in ordenadas if d <= 31)
    if ate31 >= 5:
        penalidades.append((3, f"{ate31} dezenas até 31 (parecem datas)"))
    elif ate31 == 4:
        penalidades.append((1, "4 dezenas até 31 (parecem datas)"))

    pares_seguidos, maior_sequencia = sequencias(ordenadas)
    if maior_sequencia >= 3:
        penalidades.append((2, f"sequência de {maior_sequencia} números seguidos"))
    elif pares_seguidos >= 2:
        penalidades.append((1, f"{pares_seguidos} pares de números seguidos"))

    max_linha = maior_grupo(linha(d) for d in ordenadas)
    max_coluna = maior_grupo(coluna(d) for d in ordenadas)
    max_diagonal = max(
        maior_grupo(linha(d) - coluna(d) for d in ordenadas),
        maior_grupo(linha(d) + coluna(d) for d in ordenadas),
    )
    if max_linha >= 4:
        penalidades.append((2, f"{max_linha} dezenas na mesma linha do volante"))
    if max_coluna >= 3:
        penalidades.append((2, f"{max_coluna} dezenas na mesma coluna do volante"))
    if max_diagonal >= 3:
        penalidades.append((2, f"{max_diagonal} dezenas na mesma diagonal do volante"))

    diferencas = {b - a for a, b in zip(ordenadas, ordenadas[1:])}
    if len(diferencas) == 1:
        penalidades.append((4, "progressão aritmética"))
    divisores = [k for k in range(3, 11) if all(d % k == 0 for d in ordenadas)]
    if divisores:
        penalidades.append((2, f"todas múltiplas de {divisores[-1]}"))

    pares = sum(1 for d in ordenadas if d % 2 == 0)
    if pares in (0, 6):
        penalidades.append((1, "todas pares" if pares == 6 else "todas ímpares"))

    chave = mascara(ordenadas)
    if chave in MASCARAS_FAMOSAS:
        penalidades.append((10, "jogo famoso"))
    if chave in ja_sorteadas:
        penalidades.append((10, "combinação já sorteada"))

    motivos = [
        f"{6 - ate31} dezenas acima de 31, fora das datas de calendário",
        "sem números seguidos" if pares_seguidos == 0 else "só 1 par de números seguidos",
        f"no máximo {max_linha} por linha, {max_coluna} por coluna e {max_diagonal} por diagonal do volante",
        f"{pares} {'par' if pares == 1 else 'pares'} e {6 - pares} {'ímpar' if pares == 5 else 'ímpares'}",
        "nunca sorteada e fora da lista de jogos famosos",
    ]
    return {
        "dezenas": ordenadas,
        "pontos": sum(p for p, _ in penalidades),
        "penalidades": [m for _, m in penalidades],
        "motivos": motivos,
    }


def pouco_popular(dezenas: Sequence[int], ja_sorteadas: Collection[int] = frozenset()) -> bool:
    return avaliar(dezenas, ja_sorteadas)["pontos"] == 0
