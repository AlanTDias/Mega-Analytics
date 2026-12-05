import math
from dataclasses import dataclass, field
from datetime import datetime, timezone

import numpy as np

from .antipopular import mascara, pouco_popular
from .historico import Concurso
from .probabilidades import FAIXAS_ACERTOS, distribuicao_acertos, um_em

TAMANHO_GRUPO = 15
MINIMO_ANTERIORES = 10

ESTRATEGIAS = {
    "aleatoria": ("Aleatória (linha de base)", "6 dezenas sorteadas ao acaso entre as 60."),
    "frequentes": ("Mais frequentes", f"6 dezenas ao acaso entre as {TAMANHO_GRUPO} que mais saíram até o concurso anterior."),
    "atrasadas": ("Mais atrasadas", f"6 dezenas ao acaso entre as {TAMANHO_GRUPO} há mais tempo sem sair até o concurso anterior."),
    "equilibrio": ("Equilíbrio", "Jogos com quantidade de pares entre as 3 mais comuns e soma entre os quartis 25% e 75% do histórico anterior."),
    "antipopular": ("Anti-popular", "Jogos aprovados pelo filtro anti-popular, evitando combinações já sorteadas até o concurso anterior."),
}

BITS = np.left_shift(np.uint64(1), np.arange(61, dtype=np.uint64))


@dataclass
class Contexto:
    frequencias: np.ndarray = field(default_factory=lambda: np.zeros(61, dtype=np.int64))
    ultimo_visto: np.ndarray = field(default_factory=lambda: np.full(61, -1, dtype=np.int64))
    contagem_pares: np.ndarray = field(default_factory=lambda: np.zeros(7, dtype=np.int64))
    somas: list[int] = field(default_factory=list)
    sorteadas: set[int] = field(default_factory=set)
    indice: int = 0

    def registrar(self, dezenas: list[int]) -> None:
        self.frequencias[dezenas] += 1
        self.ultimo_visto[dezenas] = self.indice
        self.contagem_pares[sum(1 for d in dezenas if d % 2 == 0)] += 1
        self.somas.append(sum(dezenas))
        self.sorteadas.add(mascara(dezenas))
        self.indice += 1

    def mais_frequentes(self) -> np.ndarray:
        dezenas = np.arange(1, 61)
        return dezenas[np.lexsort((dezenas, -self.frequencias[1:]))][:TAMANHO_GRUPO]

    def mais_atrasadas(self) -> np.ndarray:
        dezenas = np.arange(1, 61)
        atraso = self.indice - self.ultimo_visto[1:] - 1
        return dezenas[np.lexsort((dezenas, -atraso))][:TAMANHO_GRUPO]


def sortear(rng: np.random.Generator, grupo: np.ndarray, quantidade: int) -> np.ndarray:
    indices = rng.random((quantidade, len(grupo))).argsort(axis=1)[:, :6]
    return np.sort(grupo[indices], axis=1)


def para_mascaras(jogos: np.ndarray) -> np.ndarray:
    return np.bitwise_or.reduce(BITS[jogos], axis=1)


def gerar_equilibrio(rng, contexto: Contexto, quantidade: int) -> np.ndarray:
    pares_aceitos = np.argsort(-contexto.contagem_pares, kind="stable")[:3]
    minimo, maximo = np.percentile(contexto.somas, [25, 75])
    aceitos = []
    total = 0
    while total < quantidade:
        candidatos = sortear(rng, np.arange(1, 61), quantidade * 4)
        pares = (candidatos % 2 == 0).sum(axis=1)
        somas = candidatos.sum(axis=1)
        filtro = np.isin(pares, pares_aceitos) & (somas >= minimo) & (somas <= maximo)
        aceitos.append(candidatos[filtro])
        total += int(filtro.sum())
    return np.concatenate(aceitos)[:quantidade]


def gerar_antipopular(rng, contexto: Contexto, quantidade: int) -> np.ndarray:
    aceitos = []
    while len(aceitos) < quantidade:
        for jogo in sortear(rng, np.arange(1, 61), quantidade * 3):
            if pouco_popular(jogo.tolist(), contexto.sorteadas):
                aceitos.append(jogo)
                if len(aceitos) == quantidade:
                    break
    return np.array(aceitos)


def gerar(estrategia: str, rng, contexto: Contexto, quantidade: int) -> np.ndarray:
    if estrategia == "aleatoria":
        return sortear(rng, np.arange(1, 61), quantidade)
    if estrategia == "frequentes":
        return sortear(rng, contexto.mais_frequentes(), quantidade)
    if estrategia == "atrasadas":
        return sortear(rng, contexto.mais_atrasadas(), quantidade)
    if estrategia == "equilibrio":
        return gerar_equilibrio(rng, contexto, quantidade)
    if estrategia == "antipopular":
        return gerar_antipopular(rng, contexto, quantidade)
    raise ValueError(f"estratégia desconhecida: {estrategia}")


def sorteios_ficticios(rng, quantidade: int) -> np.ndarray:
    return para_mascaras(sortear(rng, np.arange(1, 61), quantidade))


def simular(concursos: list[Concurso], jogos: int, simulacoes: int, semente: int, inicio: int,
            sorteios_nulos: int = 30, progresso=None) -> dict:
    contexto = Contexto()
    rng = np.random.default_rng(semente)
    rng_nulo = np.random.default_rng(semente + 1)
    testados = [c for c in concursos if c.numero >= inicio]
    distribuicoes = {e: np.zeros((simulacoes, 7), dtype=np.int64) for e in ESTRATEGIAS}
    metricas = {e: {m: {"soma": 0.0, "variancia_nula": 0.0} for m in METRICAS} for e in ESTRATEGIAS}
    posicao = 0
    for concurso in concursos:
        if concurso.numero >= inicio:
            mascara_sorteio = np.uint64(mascara(concurso.dezenas))
            nulos = sorteios_ficticios(rng_nulo, sorteios_nulos)
            for estrategia in ESTRATEGIAS:
                mascaras = para_mascaras(gerar(estrategia, rng, contexto, jogos * simulacoes))
                acertos = np.bitwise_count(mascaras & mascara_sorteio).reshape(simulacoes, jogos)
                for k in range(7):
                    distribuicoes[estrategia][:, k] += (acertos == k).sum(axis=1)
                acertos_nulos = np.bitwise_count(mascaras[None, :] & nulos[:, None])
                for metrica, funcao in METRICAS.items():
                    metricas[estrategia][metrica]["soma"] += funcao(acertos)
                    metricas[estrategia][metrica]["variancia_nula"] += float(np.var(funcao(acertos_nulos, eixo=1), ddof=1))
            posicao += 1
            if progresso:
                progresso(posicao, len(testados))
        contexto.registrar(concurso.dezenas)
    return {"distribuicoes": distribuicoes, "metricas": metricas, "testados": testados}


def media_acertos(acertos: np.ndarray, eixo=None):
    return acertos.mean(axis=eixo) if eixo is not None else float(acertos.mean())


def taxa_premiados(acertos: np.ndarray, eixo=None):
    return (acertos >= 4).mean(axis=eixo) if eixo is not None else float((acertos >= 4).mean())


METRICAS = {"acertos_por_jogo": media_acertos, "premiados": taxa_premiados}
ESPERADO_NULO = {
    "acertos_por_jogo": 0.6,
    "premiados": sum(distribuicao_acertos()[4:]),
}


def teste_contra_acaso(soma: float, variancia_nula: float, concursos: int, esperado: float) -> dict:
    observado = soma / concursos
    erro = math.sqrt(variancia_nula) / concursos
    z = (observado - esperado) / erro if erro > 0 else 0.0
    return {
        "observado": observado,
        "esperado": esperado,
        "ic95": [observado - 1.96 * erro, observado + 1.96 * erro],
        "z": z,
        "p_valor": math.erfc(abs(z) / math.sqrt(2)),
    }


def resumir(valores: np.ndarray) -> dict:
    return {"media": float(valores.mean()), "desvio": float(valores.std(ddof=1)) if len(valores) > 1 else 0.0}


def relatorio(resultado: dict, jogos: int, simulacoes: int, semente: int, inicio: int) -> dict:
    distribuicoes = resultado["distribuicoes"]
    testados = resultado["testados"]
    jogos_por_simulacao = len(testados) * jogos
    alfa = 0.05 / (len(ESTRATEGIAS) * len(METRICAS))

    estrategias = []
    for chave, (nome, descricao) in ESTRATEGIAS.items():
        dist = distribuicoes[chave]
        testes = {
            m: teste_contra_acaso(v["soma"], v["variancia_nula"], len(testados), ESPERADO_NULO[m])
            for m, v in resultado["metricas"][chave].items()
        }
        item = {
            "id": chave,
            "nome": nome,
            "descricao": descricao,
            "jogos": jogos_por_simulacao * simulacoes,
            "acertos_por_jogo": resumir((dist * np.arange(7)).sum(axis=1) / jogos_por_simulacao),
            "distribuicao": dist.sum(axis=0).tolist(),
            "teste_acaso": testes,
            "significativo": any(t["p_valor"] < alfa for t in testes.values()),
        }
        for faixa, acertos in FAIXAS_ACERTOS.items():
            item[faixa] = {**resumir(dist[:, acertos].astype(float)), "esperado": jogos_por_simulacao / um_em(6, acertos)}
        estrategias.append(item)

    base = estrategias[0]["teste_acaso"]
    for item in estrategias[1:]:
        item["vs_aleatoria"] = {m: item["teste_acaso"][m]["observado"] - base[m]["observado"] for m in METRICAS}

    return {
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "parametros": {"jogos_por_concurso": jogos, "simulacoes": simulacoes, "semente": semente, "inicio": inicio},
        "concursos_testados": {"total": len(testados), "primeiro": testados[0].numero, "ultimo": testados[-1].numero},
        "jogos_por_simulacao": jogos_por_simulacao,
        "teoria": {"distribuicao": distribuicao_acertos(), **ESPERADO_NULO, "alfa_corrigido": alfa},
        "estrategias": estrategias,
        "conclusao": conclusao(estrategias, alfa),
    }


def conclusao(estrategias: list[dict], alfa: float) -> str:
    significativas = [e["nome"] for e in estrategias if e["significativo"]]
    if not significativas:
        return (
            "Nenhuma estratégia teve desempenho estatisticamente diferente do acaso — nem melhor nem pior que o jogo aleatório. "
            "Isso é o esperado: cada sorteio é independente, e o passado não altera a chance dos próximos. "
            "A única vantagem real de evitar jogos populares é dividir menos o prêmio se ganhar — não ganhar mais vezes."
        )
    return (
        f"{', '.join(significativas)} se afastou do esperado pelo acaso neste teste "
        f"(limiar corrigido p < {alfa:.4f}). Com várias estratégias testadas, desvios assim aparecem por acaso de tempos em tempos; "
        "um efeito real teria de se repetir nos sorteios futuros. Não há mecanismo que permita prever sorteios independentes."
    )


def executar(concursos: list[Concurso], jogos: int = 10, simulacoes: int = 30, semente: int = 2026,
             inicio: int = 101, progresso=None) -> dict:
    anteriores = sum(1 for c in concursos if c.numero < inicio)
    testados = sum(1 for c in concursos if c.numero >= inicio)
    if anteriores < MINIMO_ANTERIORES or testados < 2 or jogos < 1 or simulacoes < 2:
        raise ValueError(f"backtest precisa de ao menos {MINIMO_ANTERIORES} concursos anteriores, 2 testados, 1 jogo e 2 simulações")
    resultado = simular(concursos, jogos, simulacoes, semente, inicio, progresso=progresso)
    return relatorio(resultado, jogos, simulacoes, semente, inicio)
